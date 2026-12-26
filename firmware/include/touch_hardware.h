#include <Arduino.h>
#include <Wire.h>
#pragma once
#include <SD_MMC.h>
#include "touch_display.h"
#include <SPI.h>
#include <time.h>
#include <mbedtls/base64.h>
#include "device_config.h"

namespace hardware {
struct Status{bool lcd=false,rtc=false,mcp=false,sd=false;uint8_t inputs=255,outputs=0;uint32_t epoch=0,epochAt=0,logDropped=0;
#if NODE_ROLE == 0
    uint32_t rtcNtpTicket=0,rtcNtpWrites=0,rtcNtpErrors=0,rtcManualGeneration=0,rtcManualEpoch=0,rtcManualAt=0;bool rtcNtpOK=false;
#endif
};
inline portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
inline Status status;
inline Status snapshot(){portENTER_CRITICAL(&mux);auto s=status;portEXIT_CRITICAL(&mux);return s;}
inline QueueHandle_t replies=nullptr;
inline void reply(String s){auto p=new String(std::move(s));if(xQueueSend(replies,&p,0)!=pdTRUE)delete p;}
inline void errorReply(uint32_t id,const char* e){DynamicJsonDocument d(512);d["id"]=id;d["ok"]=false;d["error"]=e;String s;serializeJson(d,s);reply(s);}
struct UI{char first[17],second[17];};
struct Request{uint32_t id,value;uint16_t limit;uint8_t type;}; // 1=time, 2=scan, 3=log read
struct Record{uint32_t ms,epoch,boot;char event[40],detail[100];};
inline QueueHandle_t uiQueue,peripheralQueue,logRequests,records;
inline volatile bool mirrorIO=true;
inline volatile uint8_t wantedOutputs=0;
inline std::atomic<bool> inputPolling{true};
inline uint32_t bootId=0;
inline device::Config cfg;
inline uint8_t bcd(uint8_t v){return ((v>>4)*10)+(v&15);}
inline uint8_t toBcd(unsigned v){return (v/10)*16+v%10;}
inline bool writeReg(uint8_t dev,uint8_t reg,uint8_t v){Wire.beginTransmission(dev);Wire.write(reg);Wire.write(v);return Wire.endTransmission()==0;}
inline bool readRegs(uint8_t dev,uint8_t reg,uint8_t* out,size_t n){Wire.beginTransmission(dev);Wire.write(reg);if(Wire.endTransmission(false)!=0)return false;if(Wire.requestFrom(dev,(uint8_t)n)!=(int)n)return false;for(size_t i=0;i<n;i++)out[i]=Wire.read();return true;}
inline bool probe(TwoWire& w,uint8_t addr){w.beginTransmission(addr);return w.endTransmission()==0;}
inline void setLCD(const char* a,const char* b){UI u={};snprintf(u.first,17,"%-16.16s",a);snprintf(u.second,17,"%-16.16s",b);xQueueOverwrite(uiQueue,&u);}
inline void event(const char* name,const String& detail=""){
    if(!records)return;auto s=snapshot();Record r={};r.ms=millis();r.epoch=s.rtc?s.epoch+(r.ms-s.epochAt)/1000:0;r.boot=bootId;
    strlcpy(r.event,name,sizeof(r.event));strlcpy(r.detail,detail.c_str(),sizeof(r.detail));for(auto& c:r.detail)if(c=='\n'||c=='\r'||c=='"'||c==';')c=' ';
    if(xQueueSend(records,&r,0)!=pdTRUE){portENTER_CRITICAL(&mux);status.logDropped++;portEXIT_CRITICAL(&mux);}
}
inline bool rtcRead(uint32_t& epoch){
    board08::Lock lock;if(!lock.ok)return false;uint8_t r[7],ctl;
    if(!readRegs(0x51,0,&ctl,1)||(ctl&0x22)||!readRegs(0x51,4,r,7)||(r[0]&0x80))return false;
    const uint8_t masks[]={0x7f,0x7f,0x3f,0x3f,0x07,0x1f,0xff};
    for(int i=0;i<7;i++){uint8_t v=r[i]&masks[i];if((v&15)>9||(v>>4)>9)return false;}
    touch08::Calendar t={2000+bcd(r[6]),bcd(r[5]&0x1f),bcd(r[3]&0x3f),bcd(r[2]&0x3f),bcd(r[1]&0x7f),bcd(r[0]&0x7f),0};
    epoch=touch08::epoch(t);return epoch!=0;
}
inline bool rtcWrite(uint32_t epoch){
    if(epoch<1577836800u||epoch>=4102444800u)return false;
    board08::Lock lock;if(!lock.ok)return false;auto t=touch08::calendar(epoch);
    if(!writeReg(0x51,0,0x20))return false;
    Wire.beginTransmission(0x51);Wire.write(4);uint8_t r[]={toBcd(t.second),toBcd(t.minute),toBcd(t.hour),toBcd(t.day),toBcd(t.weekday),toBcd(t.month),toBcd(t.year-2000)};Wire.write(r,7);
    bool ok=Wire.endTransmission()==0;return writeReg(0x51,0,0)&&ok;
}
#if NODE_ROLE == 0
inline bool queueNetworkRTC(uint32_t epoch,uint32_t queuedAt){
    Request r={};r.id=queuedAt;r.value=epoch;r.type=4;
    return xQueueSend(peripheralQueue,&r,0)==pdTRUE;
}
#endif
inline void loggerTask(void*);
inline void peripheralTask(void*){
    bool busOK=board08::initialized;bool lcdOK=display08::begin(cfg);uint32_t epoch=0,lastRtc=0,lastChange=0;uint8_t candidate=255,stable=255,lastOut=255;bool rtcOK=false;
#if NODE_ROLE == 0
    xTaskCreatePinnedToCore(loggerTask,"sd_logger",6144,nullptr,1,nullptr,0);
#endif
    for(;;){uint32_t now=millis();Request req;
        if(xQueueReceive(peripheralQueue,&req,0)==pdTRUE){
#if NODE_ROLE == 0
            if(req.type==4){
                uint32_t age=millis()-req.id,expected=req.value+age/1000,actual=0;
                bool ok=age<60000&&rtcWrite(expected)&&rtcRead(actual)&&actual>=expected&&actual-expected<=2;
                portENTER_CRITICAL(&mux);status.rtcNtpTicket=req.id;status.rtcNtpOK=ok;if(ok)status.rtcNtpWrites++;else status.rtcNtpErrors++;portEXIT_CRITICAL(&mux);
                lastRtc=now-1000;
            }else
#endif
            {
            DynamicJsonDocument d(2048);d["id"]=req.id;d["ok"]=true;
            if(req.type==1){bool ok=rtcWrite(req.value);d["ok"]=ok;if(!ok)d["error"]="PCF85063 write failed / invalid epoch";lastRtc=now-1000;
#if NODE_ROLE == 0
                if(ok){portENTER_CRITICAL(&mux);status.rtcManualEpoch=req.value;status.rtcManualAt=millis();status.rtcManualGeneration++;portEXIT_CRITICAL(&mux);}
#endif
            }
            else if(req.type==2){board08::Lock lock;auto a=d.createNestedArray("i2c0");auto b=d.createNestedArray("i2c1");if(lock.ok)for(uint8_t n=8;n<120;n++){if(probe(Wire,n))a.add(n);
#if NODE_ROLE != 0
                // Touch and codec share I2C0.
#endif
            }}String s;serializeJson(d,s);reply(s);
            }
        }
#if NODE_ROLE == 0
        uint8_t input=255;
        if(inputPolling.load()){
            busOK=board08::inputs(input);
            if(busOK){if(input!=candidate){candidate=input;lastChange=now;}else if(now-lastChange>=35)stable=candidate;}
        }
        uint8_t out=mirrorIO?touch08::mirrorOutputs(stable):(wantedOutputs&3);
        if(out!=lastOut){busOK=board08::outputs(out)&&busOK;if(busOK)lastOut=out;}
        if(now-lastRtc>=1000){lastRtc=now;rtcOK=rtcRead(epoch);}
#endif
#if defined(ELENA_DIRECT_CABIN98) && NODE_ROLE != 0
        if(now-lastRtc>=1000){lastRtc=now;rtcOK=rtcRead(epoch);}
#endif
        display08::tick();
        portENTER_CRITICAL(&mux);status.lcd=lcdOK;status.mcp=busOK;status.rtc=rtcOK;status.inputs=stable;status.outputs=busOK?(lastOut&3):0;if(rtcOK){status.epoch=epoch;status.epochAt=lastRtc;}portEXIT_CRITICAL(&mux);
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}
inline void loggerTask(void*){
    SD_MMC.setPins(12,11,13);auto& SD=SD_MMC;File file;bool ok=false;uint32_t retry=0,flushed=0;
    for(;;){
        uint32_t now=millis();
        if(!ok&&int32_t(now-retry)>=0){
            SD.end();ok=SD_MMC.begin("/sdcard",true,false,SDMMC_FREQ_DEFAULT,5);retry=now+10000;
            if(ok){bool fresh=!SD.exists("/events.csv");file=SD.open("/events.csv",FILE_APPEND);ok=bool(file);if(ok&&fresh)file.println("epoch_utc;boot_id;uptime_ms;event;detail");}
        }
        Request req;
        if(xQueueReceive(logRequests,&req,0)==pdTRUE){
            if(!ok)errorReply(req.id,"SD unavailable");
            else{
                file.flush();auto read=SD.open("/events.csv",FILE_READ);
                if(!read)errorReply(req.id,"log read failed");else{
                    DynamicJsonDocument d(2500);d["id"]=req.id;d["ok"]=true;uint32_t total=read.size();uint32_t off=std::min(req.value,total);read.seek(off);
                    uint8_t buf[1024],base[1370];int count=read.read(buf,std::min(int(req.limit),1024));if(count<0)count=0;size_t out=0;mbedtls_base64_encode(base,sizeof(base),&out,buf,count);base[out]=0;
                    d["data_b64"]=(const char*)base;d["total"]=total;d["next_offset"]=off+count;d["eof"]=off+count>=total;String s;serializeJson(d,s);reply(s);read.close();
                }
            }
        }
        Record r;
        if(xQueueReceive(records,&r,pdMS_TO_TICKS(20))==pdTRUE){
            if(ok){
                if(file.size()>8*1024*1024){file.close();SD.remove("/events.1.csv");ok=SD.rename("/events.csv","/events.1.csv");file=SD.open("/events.csv",FILE_APPEND);ok=ok&&bool(file);if(ok)file.println("epoch_utc;boot_id;uptime_ms;event;detail");}
                if(ok&&file.printf("%lu;%08lx;%lu;%s;%s\r\n",(unsigned long)r.epoch,(unsigned long)r.boot,(unsigned long)r.ms,r.event,r.detail)==0)ok=false;
            }
            if(!ok){portENTER_CRITICAL(&mux);status.logDropped++;portEXIT_CRITICAL(&mux);}
        }
        if(ok&&now-flushed>=1000){file.flush();flushed=now;}
        portENTER_CRITICAL(&mux);status.sd=ok;portEXIT_CRITICAL(&mux);
        if(!ok&&file)file.close();
    }
}
inline void begin(const device::Config& c){
    cfg=c;board08::begin();bootId=esp_random();replies=xQueueCreate(8,sizeof(String*));records=xQueueCreate(32,sizeof(Record));uiQueue=xQueueCreate(1,sizeof(UI));peripheralQueue=xQueueCreate(4,sizeof(Request));logRequests=xQueueCreate(4,sizeof(Request));mirrorIO=c.mirror_io;
    setLCD("TOUCH LABOR V08","USB KONFIG");xTaskCreatePinnedToCore(peripheralTask,"display_io",10240,nullptr,1,nullptr,0);event("boot",device::boardName());
}
} // namespace hardware

