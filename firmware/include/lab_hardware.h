#pragma once
#ifdef LAB_TOUCH_V08
#include "touch_hardware.h"
#else
#include <Arduino.h>
#include <Wire.h>
#include <SD.h>
#include <SPI.h>
#include <time.h>
#include <mbedtls/base64.h>
#include "device_config.h"

namespace hardware {
struct Status{bool lcd=false,rtc=false,mcp=false,sd=false;uint8_t inputs=255,outputs=0;uint32_t epoch=0,epochAt=0,logDropped=0;};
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
inline uint32_t bootId=0;
inline device::Config cfg;
inline uint8_t bcd(uint8_t v){return ((v>>4)*10)+(v&15);}
inline uint8_t toBcd(unsigned v){return (v/10)*16+v%10;}
inline bool writeReg(uint8_t dev,uint8_t reg,uint8_t v){Wire.beginTransmission(dev);Wire.write(reg);Wire.write(v);return Wire.endTransmission()==0;}
inline bool readRegs(uint8_t dev,uint8_t reg,uint8_t* out,size_t n){Wire.beginTransmission(dev);Wire.write(reg);if(Wire.endTransmission(false)!=0)return false;if(Wire.requestFrom(dev,(uint8_t)n)!=(int)n)return false;for(size_t i=0;i<n;i++)out[i]=Wire.read();return true;}
inline bool probe(TwoWire& w,uint8_t addr){w.beginTransmission(addr);return w.endTransmission()==0;}
inline bool pcf(uint8_t v){Wire1.beginTransmission(cfg.lcd_addr);Wire1.write(v);return Wire1.endTransmission()==0;}
inline bool nibble(uint8_t v){bool ok=pcf(v|8);ok=pcf(v|12)&&ok;delayMicroseconds(2);return pcf((v&~4)|8)&&ok;}
inline bool lcdByte(uint8_t v,bool rs=false){return nibble((v&0xf0)|(rs?1:0))&&nibble((v<<4)|(rs?1:0));}
inline bool initLcd(){
    if(!probe(Wire1,cfg.lcd_addr))return false;vTaskDelay(pdMS_TO_TICKS(50));
    nibble(0x30);vTaskDelay(pdMS_TO_TICKS(5));nibble(0x30);delayMicroseconds(150);nibble(0x30);nibble(0x20);
    bool ok=lcdByte(0x28)&&lcdByte(0x0c)&&lcdByte(0x06)&&lcdByte(0x01);vTaskDelay(pdMS_TO_TICKS(3));return ok;
}
inline void setLCD(const char* a,const char* b){UI u={};snprintf(u.first,17,"%-16.16s",a);snprintf(u.second,17,"%-16.16s",b);xQueueOverwrite(uiQueue,&u);}
inline void event(const char* name,const String& detail=""){
    if(!records)return;auto s=snapshot();Record r={};r.ms=millis();r.epoch=s.rtc?s.epoch+(r.ms-s.epochAt)/1000:0;r.boot=bootId;
    strlcpy(r.event,name,sizeof(r.event));strlcpy(r.detail,detail.c_str(),sizeof(r.detail));for(auto& c:r.detail)if(c=='\n'||c=='\r'||c=='"'||c==';')c=' ';
    if(xQueueSend(records,&r,0)!=pdTRUE){portENTER_CRITICAL(&mux);status.logDropped++;portEXIT_CRITICAL(&mux);}
}
inline bool rtcRead(uint32_t& epoch){
    uint8_t r[7],flags;if(!readRegs(0x68,0,r,7)||!readRegs(0x68,0x0f,&flags,1)||(flags&0x80)||(r[2]&0x40))return false;
    tm t={};t.tm_sec=bcd(r[0]&0x7f);t.tm_min=bcd(r[1]&0x7f);t.tm_hour=bcd(r[2]&0x3f);t.tm_mday=bcd(r[4]&0x3f);t.tm_mon=bcd(r[5]&0x1f)-1;t.tm_year=bcd(r[6])+100;
    if(t.tm_sec>59||t.tm_min>59||t.tm_hour>23||t.tm_mday<1||t.tm_mday>31||t.tm_mon<0||t.tm_mon>11||t.tm_year<120||t.tm_year>199)return false;
    time_t ts=mktime(&t);if(ts<1577836800)return false;epoch=ts;return true;
}
inline bool rtcWrite(uint32_t epoch){
    if(epoch<1577836800u||epoch>=4102444800u)return false;
    time_t ts=epoch;tm t;gmtime_r(&ts,&t);Wire.beginTransmission(0x68);Wire.write(0);
    uint8_t r[]={toBcd(t.tm_sec),toBcd(t.tm_min),toBcd(t.tm_hour),toBcd(t.tm_wday+1),toBcd(t.tm_mday),toBcd(t.tm_mon+1),toBcd(t.tm_year-100)};Wire.write(r,7);if(Wire.endTransmission()!=0)return false;
    uint8_t flags;if(!readRegs(0x68,0xf,&flags,1))return false;return writeReg(0x68,0xf,flags&~0x80);
}
inline void peripheralTask(void*){
    Wire.begin(7,8,100000);Wire.setTimeOut(10);Wire1.begin(9,10,100000);Wire1.setTimeOut(10);
    bool lcdOK=initLcd(),mcpOK=false,rtcOK=false;uint32_t epoch=0,lastRtc=0,lastProbe=0,lastChange=0;uint8_t candidate=255,stable=255,lastOut=255;UI shown={},wanted={};
    for(;;){
        uint32_t now=millis();Request req;
        if(xQueueReceive(peripheralQueue,&req,0)==pdTRUE){
            DynamicJsonDocument d(2048);d["id"]=req.id;d["ok"]=true;
            if(req.type==1){bool ok=rtcWrite(req.value);d["ok"]=ok;if(!ok)d["error"]="RTC write failed / invalid epoch";lastRtc=now-1000;}
            else if(req.type==2){auto a=d.createNestedArray("i2c0");auto b=d.createNestedArray("i2c1");for(uint8_t n=8;n<120;n++){if(probe(Wire,n))a.add(n);if(probe(Wire1,n))b.add(n);}}
            String s;serializeJson(d,s);reply(s);
        }
        if(now-lastProbe>=2000||lastProbe==0){
            lastProbe=now;
            if(!mcpOK&&probe(Wire,0x20)){
                mcpOK=writeReg(0x20,0x05,0)&&writeReg(0x20,0x0a,0)&&writeReg(0x20,0x14,0)&&writeReg(0x20,0x15,0)&&writeReg(0x20,0,0x7f)&&writeReg(0x20,1,1);lastOut=255;
            }
            if(!lcdOK){lcdOK=initLcd();memset(&shown,0,sizeof(shown));}
        }
        if(mcpOK){
            uint8_t p[2];if(!readRegs(0x20,0x12,p,2))mcpOK=false;
            else{
                uint8_t input=(p[0]&0x7f)|((p[1]&1)<<7);
                if(input!=candidate){candidate=input;lastChange=now;}else if(now-lastChange>=35)stable=candidate;
                uint8_t out=mirrorIO?uint8_t(~stable):wantedOutputs;
                if(out!=lastOut){mcpOK=writeReg(0x20,0x14,(out&1)<<7)&&writeReg(0x20,0x15,out&0xfe);if(mcpOK)lastOut=out;}
            }
        }
        if(now-lastRtc>=1000){lastRtc=now;rtcOK=rtcRead(epoch);}
        xQueuePeek(uiQueue,&wanted,0);
        if(lcdOK&&(memcmp(&shown,&wanted,sizeof(shown))!=0)){
            lcdOK=lcdByte(0x80);for(int i=0;i<16&&lcdOK;i++)lcdOK=lcdByte(wanted.first[i]?wanted.first[i]:' ',true);
            lcdOK=lcdOK&&lcdByte(0xc0);for(int i=0;i<16&&lcdOK;i++)lcdOK=lcdByte(wanted.second[i]?wanted.second[i]:' ',true);
            if(lcdOK)shown=wanted;
        }
        portENTER_CRITICAL(&mux);status.lcd=lcdOK;status.mcp=mcpOK;status.rtc=rtcOK;status.inputs=stable;status.outputs=mcpOK?lastOut:0;if(rtcOK){status.epoch=epoch;status.epochAt=lastRtc;}portEXIT_CRITICAL(&mux);
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}
inline void loggerTask(void*){
    SPIClass spi(HSPI);spi.begin(14,16,15,17);File file;bool ok=false;uint32_t retry=0,flushed=0;
    for(;;){
        uint32_t now=millis();
        if(!ok&&int32_t(now-retry)>=0){
            SD.end();ok=SD.begin(17,spi,1000000);retry=now+10000;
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
    cfg=c;bootId=esp_random();replies=xQueueCreate(8,sizeof(String*));records=xQueueCreate(32,sizeof(Record));uiQueue=xQueueCreate(1,sizeof(UI));peripheralQueue=xQueueCreate(4,sizeof(Request));logRequests=xQueueCreate(4,sizeof(Request));mirrorIO=c.mirror_io;
    if(NODE_ROLE==0){setLCD("ZENTRALE START","RTC SD IO TEST");xTaskCreatePinnedToCore(peripheralTask,"peripherals",6144,nullptr,1,nullptr,0);xTaskCreatePinnedToCore(loggerTask,"sd_logger",6144,nullptr,1,nullptr,0);event("boot",device::roleName());}
}
} // namespace hardware

#endif // LAB_TOUCH_V08
