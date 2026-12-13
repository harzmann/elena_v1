#pragma once
#include <Arduino.h>
#include <Wire.h>
#include "touch_core.h"
namespace board08 {
inline SemaphoreHandle_t busMutex=nullptr;
struct Lock {bool ok;Lock():ok(busMutex&&xSemaphoreTake(busMutex,pdMS_TO_TICKS(40))==pdTRUE){}~Lock(){if(ok)xSemaphoreGive(busMutex);}};
inline bool byte(uint8_t addr,uint8_t data){Wire.beginTransmission(addr);Wire.write(data);return Wire.endTransmission()==0;}
inline bool reg(TwoWire& w,uint8_t addr,uint8_t index,uint8_t data){w.beginTransmission(addr);w.write(index);w.write(data);return w.endTransmission()==0;}
inline bool read(TwoWire& w,uint8_t addr,uint16_t index,uint8_t* data,uint8_t n,bool wide=false){
    w.beginTransmission(addr);if(wide)w.write(index>>8);w.write(index&255);if(w.endTransmission(false))return false;
    if(w.requestFrom(addr,n)!=n)return false;for(int i=0;i<n;i++)data[i]=w.read();return true;
}
inline bool probe(TwoWire& w,uint8_t addr){w.beginTransmission(addr);return w.endTransmission()==0;}
inline uint8_t ioShadow=0xff;inline bool initialized=false;inline uint8_t touchAddress=NODE_ROLE==0?0x5d:0x15;
inline bool setIO(uint8_t value){ioShadow=value;return byte(0x38,value);}
inline bool begin(){
    busMutex=xSemaphoreCreateMutex();
    Wire.begin(NODE_ROLE==0?8:47,NODE_ROLE==0?9:48,100000);Wire.setTimeOut(15);
#if NODE_ROLE == 0
    Lock lock;if(!lock.ok)return false;
    // CH422G: mode/OC/IO are different I2C addresses, not register indices.
    if(!byte(0x23,touch08::outputRegister(0))||!setIO(0xff)||!byte(0x24,1))return false;
    pinMode(4,OUTPUT);digitalWrite(4,LOW); // Select GT911 address 0x5d on reset.
    setIO(0xf1);delay(20);setIO(0xfb);delay(120);setIO(0xff);delay(50);pinMode(4,INPUT);
    if(!probe(Wire,touchAddress)){touchAddress=0x14;if(!probe(Wire,touchAddress))return false;}
    initialized=true;
#else
    pinMode(18,OUTPUT);digitalWrite(18,HIGH);
    pinMode(46,OUTPUT);digitalWrite(46,LOW);
    pinMode(16,OUTPUT);digitalWrite(16,HIGH);
    pinMode(7,OUTPUT);digitalWrite(7,HIGH);delay(10);digitalWrite(7,LOW);delay(20);digitalWrite(7,HIGH);delay(100);
    Lock lock;if(!lock.ok||!probe(Wire,0x15))return false;
    reg(Wire,0x15,0xfe,1);
    initialized=true;
#endif
    return true;
}
inline bool inputs(uint8_t& value){
    Lock lock;if(!lock.ok)return false;
    // CH422 IO0..7 have ONE direction bit. Temporarily release all, sample, and
    // restore mode on every path; retain reset/backlight/SD shadow and OC latch.
    if(!byte(0x24,0)){byte(0x24,1);return false;}delay(2);
    bool ok=Wire.requestFrom(uint8_t(0x26),uint8_t(1))==1;
    if(ok)value=touch08::inputByte(Wire.read());
    bool restored=byte(0x24,1);return ok&&restored;
}
inline bool outputs(uint8_t mask){Lock lock;return lock.ok&&byte(0x23,touch08::outputRegister(mask));}
inline touch08::Point cachedPoint;inline uint32_t cachedAt=0;
inline bool point(touch08::Point& p){
    p={};Lock lock;if(!lock.ok)return false;
#if NODE_ROLE == 0
    uint8_t status=0;if(!read(Wire,touchAddress,0x814e,&status,1,true))return false;
    if(!(status&0x80)){p=cachedPoint;if(millis()-cachedAt>200)p.down=false;return true;}
    bool ok=true;if((status&15)>0&&(status&15)<=5){uint8_t b[8];ok=read(Wire,touchAddress,0x814f,b,8,true);if(ok){p.down=true;p.x=b[1]|(b[2]<<8);p.y=b[3]|(b[4]<<8);}}
    Wire.beginTransmission(touchAddress);Wire.write(0x81);Wire.write(0x4e);Wire.write(0);ok=Wire.endTransmission()==0&&ok;cachedPoint=p;cachedAt=millis();return ok;
#else
    uint8_t b[5];if(!read(Wire,0x15,2,b,5))return false;
    p.down=(b[0]&15)==1&&((b[1]>>6)!=1);p.x=((b[1]&15)<<8)|b[2];p.y=((b[3]&15)<<8)|b[4];return true;
#endif
}
}
