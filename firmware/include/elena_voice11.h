#pragma once
// Outbound WSS on 443. TLS name/CA verification, strict upgrade, masked frames,
// bounded queues and fail-closed reconnect. Runs outside the station/audio loop.
#include <NetworkClientSecure.h>
#include <mbedtls/sha1.h>
#include <mbedtls/base64.h>
#include "voice_queue11.h"
#include "device_config.h"
#include "lift/elena_ca.h"
#include "operator_message22.h"
#include "media_qos24.h"
#include "loop_timing26.h"
#include "cloud_priority36.h"
namespace cloud11 {
inline device::Config config;
inline voice11::Queues io;
inline uint16_t localSip=0,localRtp=0;
inline std::atomic<int> phase{0}; // off, connecting, ready, auth/TLS/protocol error
inline std::atomic<int> voicePriority{-1};
inline priority36::Selection prioritySelection;
// Caller owns the control loop and must reject pending/active calls first.
inline bool requestPriority(int value){
    if(!priority36::valid(value))return false;
    if(prioritySelection.value()!=value){io.ready=false;return prioritySelection.select(value);}
    return true;
}
inline bool readExact(NetworkClientSecure& tls,uint8_t* out,size_t n,uint32_t timeout=2000){
    uint32_t started=millis();while(n){int count=tls.read(out,n);if(count>0){n-=count;out+=count;started=millis();}
        else if(!tls.connected()||millis()-started>timeout)return false;else vTaskDelay(1);}return true;
}
inline bool frame(NetworkClientSecure& tls,uint8_t opcode,const uint8_t* bytes,size_t size){
    if(size>8195)return false;uint8_t header[8]={uint8_t(0x80|opcode),uint8_t(0x80|(size<126?size:126))};size_t n=2;
    if(size>=126){header[n++]=size>>8;header[n++]=size;}
    uint8_t mask[4];esp_fill_random(mask,4);memcpy(header+n,mask,4);n+=4;
    // Send short audio frames in one TLS write, including the WS header.
    uint8_t chunk[520];memcpy(chunk,header,n);size_t at=0,prefix=n;
    do{size_t count=std::min(size_t(512),size-at);for(size_t i=0;i<count;i++)chunk[prefix+i]=bytes[at+i]^mask[(at+i)&3];if(tls.write(chunk,prefix+count)!=prefix+count)return false;at+=count;prefix=0;}while(at<size);return true;
}
inline bool upgrade(NetworkClientSecure& tls){
    uint8_t nonce[16];esp_fill_random(nonce,sizeof(nonce));unsigned char key[32];size_t length=0;
    if(mbedtls_base64_encode(key,sizeof(key)-1,&length,nonce,sizeof(nonce)))return false;key[length]=0;
    String request=String("GET /api/v1/ingest/voice HTTP/1.1\r\nHost: ")+config.elena_host+"\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: "+(char*)key+"\r\nSec-WebSocket-Protocol: elena-voice-v1\r\nAuthorization: Bearer "+config.elena_token+"\r\nX-ELENA-Device-Id: "+config.elena_device_id+"\r\n\r\n";
    request.replace("X-ELENA-Device-Id: ","X-ELENA-Voice-Features: operator-state-v1\r\nX-ELENA-Device-Id: ");
    if(tls.print(request)!=request.length())return false;
    String response;uint32_t started=millis();while(!response.endsWith("\r\n\r\n")){
        if(response.length()>=4096||millis()-started>8000||!tls.connected())return false;
        if(tls.available())response+=(char)tls.read();else vTaskDelay(1);
    }
    String lower=response;lower.toLowerCase();if(!response.startsWith("HTTP/1.1 101 ")||lower.indexOf("\r\nupgrade: websocket\r\n")<0||lower.indexOf("\r\nsec-websocket-protocol: elena-voice-v1\r\n")<0)return false;
    String magic=String((char*)key)+"258EAFA5-E914-47DA-95CA-C5AB0DC85B11";uint8_t hash[20];mbedtls_sha1((uint8_t*)magic.c_str(),magic.length(),hash);
    unsigned char accept[32];mbedtls_base64_encode(accept,sizeof(accept)-1,&length,hash,sizeof(hash));accept[length]=0;
    return response.indexOf(String("\r\nSec-WebSocket-Accept: ")+(char*)accept+"\r\n")>=0||response.indexOf(String("\r\nsec-websocket-accept: ")+(char*)accept+"\r\n")>=0;
}
inline bool receive(NetworkClientSecure& tls,bool& hello,uint32_t& lastRx){
    uint8_t h[2];if(!readExact(tls,h,2))return false;
    if(!(h[0]&0x80)||(h[0]&0x70)||(h[1]&0x80))return false;uint8_t opcode=h[0]&15;size_t n=h[1]&127;
    if(n==126){uint8_t wide[2];if(!readExact(tls,wide,2))return false;n=(unsigned(wide[0])<<8)|wide[1];}
    else if(n==127)return false;
    if(n>8195||(opcode>=8&&n>125))return false;
    auto* bytes=(uint8_t*)heap_caps_malloc(n+1,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(!bytes)return false;
    bool ok=readExact(tls,bytes,n);bytes[n]=0;
    if(ok){lastRx=millis();
        if(opcode==8)ok=false;
        else if(opcode==9)ok=frame(tls,10,bytes,n);
        else if(opcode==10){}
        else if(opcode==1&&!hello){
            DynamicJsonDocument d(1600);
            ok=!deserializeJson(d,bytes,n)&&String(d["protocol"]|"")=="elena-voice-v1"&&String(d["device_id"]|"")==config.elena_device_id&&String(d["p100_id"]|"")==config.p100_id&&String(d["local_ip"]|"")=="172.30.88.20"&&String(d["peer_ip"]|"")=="172.30.88.10";
            int sip=d["sip_port"]|0,rtp=d["rtp_port"]|0;
            ok=ok&&sip>=24002&&sip<=24050&&!(sip&1)&&rtp==sip+1;
            if(ok){localSip=sip;localRtp=rtp;hello=true;io.generation++;io.ready=true;phase=2;}
        }else if(opcode==1&&hello&&n<=512){
            ok=operator22::validMessage(bytes,n);
            if(ok)ok=io.push(io.rxSip,voice11::packet(3,0,bytes,n),false);
        }else if(opcode==2&&hello&&n>=3){
            uint8_t kind=bytes[0];uint16_t port=(unsigned(bytes[1])<<8)|bytes[2];
            if(kind==0)ok=n==3&&port==0;
            else if((kind==1&&port==5060&&n<=8195)||(kind==2&&port>=10000&&port<=10039&&n<=1503))ok=io.push(kind==1?io.rxSip:io.rxRtp,voice11::packet(kind,port,bytes+3,n-3),kind==2);
            else ok=false;
        }else ok=false;
    }free(bytes);return ok;
}
inline void task(void*){
    unsigned backoff=1;
    for(;;){
        io.ready=false;io.clear();phase=1;
        while(WiFi.status()!=WL_CONNECTED||uint32_t(WiFi.localIP())==0||time(nullptr)<1700000000)vTaskDelay(pdMS_TO_TICKS(250));
        const uint32_t selectedGeneration=prioritySelection.generation();
        const int requestedPriority=prioritySelection.value();voicePriority=-1;
        NetworkClientSecure tls;tls.setCACert(elena_ca);tls.setHandshakeTimeout(5);tls.setTimeout(2000);
        bool connected=tls.connect(config.elena_host,443,5000),hello=false;
        if(connected&&prioritySelection.generation()!=selectedGeneration)connected=false;
        if(connected){voicePriority=media24::prioritizeSocket(tls.fd(),requestedPriority);tls.setNoDelay(true);connected=upgrade(tls);}
        if(connected){uint32_t lastRx=millis(),heartbeat=0,started=millis(),lastLoop=0;
            while(tls.connected()&&prioritySelection.generation()==selectedGeneration){
                uint32_t at=micros();if(lastLoop)timing26::maximum(timing26::cloudLoopUs,uint32_t(at-lastLoop));lastLoop=at;
                bool receiveOK=!tls.available()||receive(tls,hello,lastRx);timing26::maximum(timing26::cloudRxUs,uint32_t(micros()-at));if(!receiveOK)break;
                if(!hello&&millis()-started>8000)break;
                if(hello&&!io.ready)break;
                if(hello){
                    backoff=1;voice11::Packet* p=io.take(io.txSip);if(!p)p=io.take(io.txRtp);
                    if(p){uint32_t writeAt=micros();bool ok=true;
#ifdef ELENA_DIRECT_CABIN98
                        bool expired=p->kind==2&&millis()-p->at>=160;
                        if(!expired){
#else
                        if(p->kind!=2||millis()-p->at<160){
#endif
                        uint8_t* b=(uint8_t*)heap_caps_malloc(p->size+3,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
                        if(b){b[0]=p->kind;b[1]=p->port>>8;b[2]=p->port;memcpy(b+3,p->data,p->size);ok=frame(tls,2,b,p->size+3);free(b);}else ok=false;
                    }
#ifdef ELENA_DIRECT_CABIN98
                    if(p->kind==2){if(expired)io.txMediaExpired++;else if(ok)io.txMediaSent++;}
                    if(!ok)io.writeErrors++;
#endif
                    free(p);timing26::maximum(timing26::cloudTxUs,uint32_t(micros()-writeAt));if(!ok)break;}
                    if(millis()-heartbeat>10000){const uint8_t ping[3]={};if(!frame(tls,2,ping,3))break;heartbeat=millis();}
                }
                if(millis()-lastRx>25000)break;vTaskDelay(1);
            }
        }
        tls.stop();io.ready=false;phase=3;io.clear();vTaskDelay(pdMS_TO_TICKS(backoff*1000+(esp_random()%500)));backoff=std::min(60u,backoff*2);
    }
}
inline void begin(const device::Config& c){config=c;if(c.sip_profile==2){io.begin();xTaskCreatePinnedToCore(task,"elena_voice",16384,nullptr,3,nullptr,0);}}
}
