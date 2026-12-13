#pragma once
#include <Arduino.h>
#include <WiFiUdp.h>
#include <mbedtls/md.h>
#include "lab_core.h"
#ifdef LAB_DUPLEX_V09
#include "station_protocol.h"
#endif

namespace link07 {
constexpr size_t HEADER=24,TAG=16,
#ifdef LAB_DUPLEX_V09
PAYLOAD=642,
#else
PAYLOAD=640,
#endif
MAX=HEADER+PAYLOAD+TAG;
enum Type:uint8_t{HELLO=1,WELCOME=2,HEARTBEAT=3,CONTROL=4,AUDIO=5};
enum Flags:uint8_t{ACTIVE=1,PC_TALK=2,PENDING=4,FAILED=8};
struct Packet{Type type;uint8_t role;uint32_t boot,session,seq;uint16_t size;uint8_t data[PAYLOAD];};
inline bool digest(const uint8_t* key,const uint8_t* data,size_t n,uint8_t* out){return mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256),key,32,data,n,out)==0;}
class Socket {
    WiFiUDP udp_;uint8_t key_[32]={};uint32_t boot_,seq_=0;bool enabled_=false;uint16_t port_=42000;
public:
    uint32_t authErrors=0,badPackets=0;
    uint32_t boot()const{return boot_;}
    void begin(const char* hex,uint16_t port){
        boot_=esp_random();if(!boot_)boot_=1;port_=port;enabled_=strlen(hex)==64;
        for(int i=0;i<32&&enabled_;i++){char s[3]={hex[i*2],hex[i*2+1],0};key_[i]=strtoul(s,nullptr,16);}udp_.begin(port);
    }
    void send(Type type,uint8_t role,IPAddress ip,uint32_t session,const void* ptr=nullptr,uint16_t n=0){
        if(!enabled_||n>PAYLOAD||WiFi.status()!=WL_CONNECTED)return;
#ifdef LAB_DUPLEX_V09
        wire09::Packet p;p.type=type;p.role=role;p.boot=boot_;p.session=session;p.seq=++seq_;p.size=n;if(n)memcpy(p.data,ptr,n);
        uint8_t b[MAX];size_t size=wire09::encode(p,b,sizeof(b),[&](const uint8_t* data,size_t bytes,uint8_t* mac){return digest(key_,data,bytes,mac);});if(!size)return;
        udp_.beginPacket(ip,port_);udp_.write(b,size);udp_.endPacket();
#else
        uint8_t b[MAX],mac[32];memcpy(b,"N7A1",4);b[4]=1;b[5]=type;b[6]=role;b[7]=0;lab::put32(b+8,boot_);lab::put32(b+12,session);lab::put32(b+16,++seq_);lab::put16(b+20,n);lab::put16(b+22,0);
        if(n)memcpy(b+HEADER,ptr,n);if(!digest(key_,b,HEADER+n,mac))return;memcpy(b+HEADER+n,mac,TAG);
        udp_.beginPacket(ip,port_);udp_.write(b,HEADER+n+TAG);udp_.endPacket();
#endif
    }
    bool receive(Packet& p,IPAddress& ip){
        int n=udp_.parsePacket();if(n<=0)return false;ip=udp_.remoteIP();
        if(n<int(HEADER+TAG)||n>int(MAX)){while(udp_.available())udp_.read();badPackets++;return false;}
#ifdef LAB_DUPLEX_V09
        uint8_t b[MAX];if(udp_.read(b,n)!=n)return false;wire09::Packet decoded;
        if(!enabled_)return false;
        auto e=wire09::decode(b,n,decoded,[&](const uint8_t* data,size_t bytes,uint8_t* mac){return digest(key_,data,bytes,mac);});
        if(e!=wire09::Error::None){if(e==wire09::Error::Authentication)authErrors++;else badPackets++;return false;}
        p.type=Type(decoded.type);p.role=decoded.role;p.boot=decoded.boot;p.session=decoded.session;p.seq=decoded.seq;p.size=decoded.size;if(p.size)memcpy(p.data,decoded.data,p.size);return true;
#else
        uint8_t b[MAX],mac[32];if(udp_.read(b,n)!=n)return false;uint16_t len=lab::get16(b+20);
        if(!enabled_||memcmp(b,"N7A1",4)||b[4]!=1||b[7]||lab::get16(b+22)||len>640||n!=int(HEADER+len+TAG)){badPackets++;return false;}
        if(!digest(key_,b,HEADER+len,mac))return false;uint8_t diff=0;for(int i=0;i<16;i++)diff|=mac[i]^b[HEADER+len+i];if(diff){authErrors++;return false;}
        if(b[5]<HELLO||b[5]>AUDIO||b[6]>2){badPackets++;return false;}
        p.type=Type(b[5]);p.role=b[6];p.boot=lab::get32(b+8);p.session=lab::get32(b+12);p.seq=lab::get32(b+16);p.size=len;if(len)memcpy(p.data,b+HEADER,len);return true;
#endif
    }
};
struct AudioFrame{int16_t data[lab::INTERNAL_FRAME];
#ifdef LAB_DUPLEX_V09
uint16_t epoch=0;
#endif
};
inline void encodeAudio(const AudioFrame& f,uint8_t* b){for(int i=0;i<320;i++)lab::put16(b+2*i,uint16_t(f.data[i]));}
inline void decodeAudio(const uint8_t* b,AudioFrame& f){for(int i=0;i<320;i++)f.data[i]=int16_t(lab::get16(b+2*i));}
} // namespace link07
