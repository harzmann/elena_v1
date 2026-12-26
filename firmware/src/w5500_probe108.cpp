// Copyright (c) 2026 Joerg Harzmann. Diagnostic-only wrappers; original SDK methods and return values retained.
#ifdef ELENA_W5500_PROBE108
#include <Arduino.h>
#include <ETH.h>
#include <esp_eth.h>
#include <esp_eth_mac.h>
#include <driver/spi_master.h>
#include <esp_timer.h>
#include <esp_attr.h>
#include <freertos/task.h>
#include "w5500_probe108.h"

extern "C" esp_err_t __real_esp_eth_driver_install(const esp_eth_config_t*,esp_eth_handle_t*);
extern "C" esp_err_t __real_spi_device_polling_transmit(spi_device_handle_t,spi_transaction_t*);
extern "C" int64_t __real_esp_timer_get_time();
namespace probe108 {
struct Event {uint32_t id,us,kind;uint32_t data[13];};
static Event events[128]={};
static uint32_t total=0;
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
struct TxContext {
    uint32_t busy,active;TaskHandle_t task;
    uint32_t seq,kind,spiCalls,spiErrors,lastCmd,lastCtrl,lastRet;
    uint32_t phy,phyRet,ir,crCleared,timerReads,startUs,checkUs,injectTicks,phyReads,irReads;
};
static DRAM_ATTR TxContext tx={};
static DRAM_ATTR uintptr_t txBegin=0,txEnd=0;
static DRAM_ATTR uint32_t armedTicks=0;
static uint32_t txCalls=0,txErrors=0,overlaps=0,spiErrors=0,phyBad=0,phyChanges=0;
static uint32_t lastPhy=0xffffffff,lastPhyUs=0;
static bool rangeValid=false;
static esp_err_t (*realTransmit)(esp_eth_mac_t*,uint8_t*,uint32_t)=nullptr;
static esp_err_t (*realGetLink)(esp_eth_phy_t*)=nullptr;

static void record(uint32_t kind,uint32_t a=0,uint32_t b=0,uint32_t c=0,uint32_t d=0,uint32_t e=0,uint32_t f=0,uint32_t g=0,uint32_t h=0,uint32_t i=0,uint32_t j=0,uint32_t k=0,uint32_t l=0,uint32_t m=0){
    Event event={0,uint32_t(__real_esp_timer_get_time()),kind,{a,b,c,d,e,f,g,h,i,j,k,l,m}};
    portENTER_CRITICAL(&mux);event.id=++total;events[(event.id-1)%128]=event;portEXIT_CRITICAL(&mux);
}
static bool inTx(){return __atomic_load_n(&tx.active,__ATOMIC_ACQUIRE)&&!xPortInIsrContext()&&tx.task==xTaskGetCurrentTaskHandle();}
static uint32_t be32(const uint8_t* p){return (uint32_t(p[0])<<24)|(uint32_t(p[1])<<16)|(uint32_t(p[2])<<8)|p[3];}
static void envelope(uint8_t* data,uint32_t length,uint32_t& kind,uint32_t& seq){
    kind=seq=0;if(length<66||data[12]!=8||data[13]!=0||data[23]!=17)return;
    unsigned off=14+(data[14]&15)*4+8;if(length<off+24||memcmp(data+off,"N9A1",4))return;
    kind=data[off+5];seq=be32(data+off+16);
}
static esp_err_t transmit(esp_eth_mac_t* mac,uint8_t* data,uint32_t length){
    ++txCalls;uint32_t expected=0;
    if(!__atomic_compare_exchange_n(&tx.busy,&expected,1,false,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED)){++overlaps;return realTransmit(mac,data,length);}
    tx.active=0;tx.task=xTaskGetCurrentTaskHandle();envelope(data,length,tx.kind,tx.seq);
    tx.spiCalls=tx.spiErrors=tx.lastCmd=tx.lastCtrl=tx.lastRet=tx.crCleared=tx.timerReads=tx.startUs=tx.checkUs=tx.injectTicks=tx.phyReads=tx.irReads=0;tx.phy=tx.phyRet=tx.ir=0xffffffff;
    uint32_t at=__real_esp_timer_get_time();__atomic_store_n(&tx.active,1,__ATOMIC_RELEASE);
    esp_err_t result=realTransmit(mac,data,length);
    __atomic_store_n(&tx.active,0,__ATOMIC_RELEASE);
    if(result!=ESP_OK||tx.injectTicks){
        if(result!=ESP_OK)++txErrors;
        record(4,tx.seq,tx.kind,uint32_t(result),uint32_t(__real_esp_timer_get_time())-at,tx.checkUs-tx.startUs,tx.phy,tx.ir,tx.spiErrors,tx.timerReads,tx.injectTicks,tx.phyRet,tx.phyReads,tx.irReads);
        record(8,tx.seq,tx.lastCmd,tx.lastCtrl,tx.lastRet,tx.startUs,tx.checkUs,tx.spiCalls,tx.crCleared);
    }
    __atomic_store_n(&tx.busy,0,__ATOMIC_RELEASE);return result;
}
static esp_err_t getLink(esp_eth_phy_t* phy){
    esp_err_t result=realGetLink(phy);if(result!=ESP_OK)record(9,uint32_t(result),lastPhy,lastPhyUs);return result;
}
static esp_err_t readByte(spi_device_handle_t handle,uint32_t command,uint32_t control,uint8_t& value){
    spi_transaction_t t={};t.cmd=command;t.addr=control;t.length=8;t.flags=SPI_TRANS_USE_RXDATA;
    esp_err_t ret=__real_spi_device_polling_transmit(handle,&t);value=t.rx_data[0];return ret;
}
void observeSpi(spi_device_handle_t handle,spi_transaction_t* transaction,esp_err_t ret){
    bool own=inTx();uint32_t cmd=transaction->cmd,ctrl=transaction->addr;
    bool read=!(ctrl&4),small=transaction->length==8;
    uint32_t val=0xffffffff;
    if(read&&small&&ret==ESP_OK){if(transaction->flags&SPI_TRANS_USE_RXDATA)val=transaction->rx_data[0];else if(transaction->rx_buffer)val=*static_cast<uint8_t*>(transaction->rx_buffer);}
    if(own){++tx.spiCalls;tx.lastCmd=cmd;tx.lastCtrl=ctrl;tx.lastRet=ret;if(ret!=ESP_OK)++tx.spiErrors;
        if(read&&cmd==1&&ctrl==8&&val==0)tx.crCleared=1;
        if(read&&cmd==0x2e&&ctrl==0){tx.phy=val;tx.phyRet=ret;++tx.phyReads;}
        if(read&&cmd==2&&ctrl==8){tx.ir=val;++tx.irReads;}
    }
    if(ret!=ESP_OK){++spiErrors;record(5,cmd,ctrl,uint32_t(ret),own?tx.seq:0);}
    if(read&&cmd==0x2e&&ctrl==0&&small&&ret==ESP_OK){
        bool bad=(val&0x81)!=0x81;
        if(val!=lastPhy||bad){
            uint32_t previous=lastPhy;lastPhy=val;lastPhyUs=__real_esp_timer_get_time();++phyChanges;
            uint8_t one=0,two=0,three=0,version=0,socketState=0;uint32_t results=0;
            if(bad){++phyBad;results|=readByte(handle,0x2e,0,one)!=ESP_OK?1:0;results|=readByte(handle,0x2e,0,two)!=ESP_OK?2:0;results|=readByte(handle,0x2e,0,three)!=ESP_OK?4:0;results|=readByte(handle,0x39,0,version)!=ESP_OK?8:0;results|=readByte(handle,3,8,socketState)!=ESP_OK?16:0;}
            record(3,val,previous,own?1:0,one,two,three,version,socketState,results);
        }else lastPhyUs=__real_esp_timer_get_time();
    }
}
void begin(){
    Network.onEvent([](arduino_event_id_t id,arduino_event_info_t info){
        (void)info;
        if(id==ARDUINO_EVENT_ETH_START||id==ARDUINO_EVENT_ETH_STOP||id==ARDUINO_EVENT_ETH_CONNECTED||id==ARDUINO_EVENT_ETH_DISCONNECTED||id==ARDUINO_EVENT_ETH_GOT_IP||id==ARDUINO_EVENT_ETH_LOST_IP)
            record(1,id,ETH.linkUp(),ETH.hasIP(),ETH.getStatusBits(),lastPhy,uint32_t(__real_esp_timer_get_time())-lastPhyUs);
    });
}
void transition(bool ready,bool link,bool ip,uint32_t oldBoot){record(2,ready,link,ip,oldBoot,ETH.getStatusBits(),lastPhy,uint32_t(__real_esp_timer_get_time())-lastPhyUs);}
bool armDelay(unsigned ticks){if(ticks>2||!rangeValid)return false;__atomic_store_n(&armedTicks,ticks,__ATOMIC_RELEASE);return true;}
void status(JsonObject out){
    out["active"]=true;out["timer_pc_filter_valid"]=rangeValid;out["tx_begin"]=txBegin;out["tx_end"]=txEnd;out["tx_calls"]=txCalls;out["tx_errors"]=txErrors;out["overlapping_tx"]=overlaps;out["spi_errors"]=spiErrors;out["phy_bad_samples"]=phyBad;out["phy_changes"]=phyChanges;out["last_phy"]=lastPhy;out["events"]=total;out["capacity"]=128;out["armed_delay_ticks"]=__atomic_load_n(&armedTicks,__ATOMIC_ACQUIRE);out["tick_us"]=portTICK_PERIOD_MS*1000u;
}
void trace(JsonObject out,uint32_t first,unsigned count){
    Event copy[8];unsigned n=0;uint32_t seen;
    if(count>8)count=8;portENTER_CRITICAL(&mux);seen=total;uint32_t oldest=seen>128?seen-127:1;if(!first||first<oldest)first=oldest;
    for(unsigned i=0;i<count&&first+i<=seen;i++)copy[n++]=events[(first+i-1)%128];portEXIT_CRITICAL(&mux);
    out["first"]=first;out["total"]=seen;auto rows=out.createNestedArray("rows");
    for(unsigned i=0;i<n;i++){auto a=rows.createNestedArray();a.add(copy[i].id);a.add(copy[i].us);a.add(copy[i].kind);for(auto x:copy[i].data)a.add(x);}
}
}
extern "C" esp_err_t __wrap_esp_eth_driver_install(const esp_eth_config_t* cfg,esp_eth_handle_t* output){
    using namespace probe108;
    realTransmit=cfg->mac->transmit;realGetLink=cfg->phy->get_link;
    txBegin=reinterpret_cast<uintptr_t>(realTransmit);txEnd=reinterpret_cast<uintptr_t>(cfg->mac->start);
    rangeValid=txEnd>txBegin&&txEnd-txBegin<4096;
    cfg->mac->transmit=transmit;cfg->phy->get_link=getLink;
    record(7,txBegin,txEnd,rangeValid);return __real_esp_eth_driver_install(cfg,output);
}
extern "C" esp_err_t __wrap_spi_device_polling_transmit(spi_device_handle_t handle,spi_transaction_t* transaction){
    esp_err_t ret=__real_spi_device_polling_transmit(handle,transaction);probe108::observeSpi(handle,transaction,ret);return ret;
}
extern "C" int64_t IRAM_ATTR __wrap_esp_timer_get_time(){
    int64_t now=__real_esp_timer_get_time();
    using namespace probe108;
    if(__atomic_load_n(&tx.active,__ATOMIC_ACQUIRE)&&!xPortInIsrContext()){
        uintptr_t pc=(reinterpret_cast<uintptr_t>(__builtin_return_address(0))&0x3fffffffU)|0x40000000U;
        if(tx.crCleared&&pc>=txBegin&&pc<txEnd&&tx.task==xTaskGetCurrentTaskHandle()){
            uint32_t n=tx.timerReads++;
            if(!n)tx.startUs=uint32_t(now);
            else{
                if(n==1&&tx.kind==5){uint32_t ticks=__atomic_exchange_n(&armedTicks,0,__ATOMIC_ACQ_REL);if(ticks){tx.injectTicks=ticks;vTaskDelay(ticks);now=__real_esp_timer_get_time();}}
                tx.checkUs=uint32_t(now);
            }
        }
    }
    return now;
}
#endif
