#pragma once
#include <Arduino.h>
#include <WiFiUdp.h>
#include <mbedtls/md.h>
#include <errno.h>
#include <esp_heap_caps.h>
#include "lab_core.h"
#ifdef LAB_DUPLEX_V09
#include "station_protocol.h"
#include "station_ingress63.h"
#endif
#include "datagram_retry94.h"
#ifdef ELENA_SEQUENCE_AUDIT99
#include "sequence_audit99.h"
#endif

#ifdef ELENA_STATION_ETH107D
// Copyright (c) 2026 Joerg Harzmann. Native Ethernet readiness for isolated Pi107d.
bool elena_station_ethernet_ready107d();
#endif
namespace link07 {
inline bool transportReady(){
#ifdef ELENA_STATION_ETH107D
    return elena_station_ethernet_ready107d();
#else
    return WiFi.status()==WL_CONNECTED;
#endif
}
constexpr size_t HEADER=24,TAG=16,
#ifdef LAB_DUPLEX_V09
PAYLOAD=wire09::Payload,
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
#ifdef LAB_DUPLEX_V09
    ingress63::Receiver<MAX> ingress_;
#endif
#if defined(LAB_DUPLEX_V09) && NODE_ROLE != 0
    egress94::Retry<MAX> egress_;
#endif
#ifdef ELENA_SEQUENCE_AUDIT99
    seq99::Audit<> audit_;
    struct Observer {Socket* socket;void operator()(const uint8_t* bytes,size_t size,egress94::Outcome outcome)const{if(size>=HEADER)socket->audit_.finish(lab::get32(bytes+8),lab::get32(bytes+16),micros(),uint8_t(outcome));}};
    Observer observer(){return {this};}
#endif
public:
    // Copyright (c) 2026 Joerg Harzmann. Submission counters do not assert radio delivery.
    struct TxStats {uint32_t requested=0,submitted=0,unavailable=0,encodeErrors=0,submitErrors=0,audioRequested=0,audioSubmitted=0,audioRejected=0;int32_t lastSubmitErrno=0;uint32_t lastSubmitStage=0,lastSubmitUs=0,lastSubmitInternalFree=0,lastSubmitInternalLargest=0;} tx;
    uint32_t authErrors=0,badPackets=0;
    uint32_t boot()const{return boot_;}
    void begin(const char* hex,uint16_t port){
#ifdef ELENA_SEQUENCE_AUDIT99
        if(!audit_.ready())audit_.attach(static_cast<seq99::Row*>(heap_caps_calloc(8192,sizeof(seq99::Row),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT)));
#endif
#if defined(LAB_DUPLEX_V09) && NODE_ROLE != 0
        egress_.cancel([&](uint8_t kind,bool ok){finishSubmission(kind,ok);}
#ifdef ELENA_SEQUENCE_AUDIT99
        ,observer()
#endif
        );
        if(!egress_.ready())egress_.attach(static_cast<egress94::Retry<MAX>::Item*>(heap_caps_malloc(8*sizeof(egress94::Retry<MAX>::Item),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT)));
#endif
#ifdef LAB_DUPLEX_V09
        ingress_.prepare();ingress_.unbind();
#endif
        boot_=esp_random();if(!boot_)boot_=1;port_=port;enabled_=strlen(hex)==64;
        for(int i=0;i<32&&enabled_;i++){char s[3]={hex[i*2],hex[i*2+1],0};key_[i]=strtoul(s,nullptr,16);}udp_.begin(port);
#ifdef LAB_DUPLEX_V09
        ingress_.bind(port);
#endif
    }
    void send(Type type,uint8_t role,IPAddress ip,uint32_t session,const void* ptr=nullptr,uint16_t n=0){
        tx.requested++;if(type==AUDIO)tx.audioRequested++;
        if(!enabled_||n>PAYLOAD||!transportReady()){tx.unavailable++;if(type==AUDIO)tx.audioRejected++;return;}
#ifdef LAB_DUPLEX_V09
        wire09::Packet p;p.type=type;p.role=role;p.boot=boot_;p.session=session;p.seq=++seq_;p.size=n;if(n)memcpy(p.data,ptr,n);
#ifdef ELENA_SEQUENCE_AUDIT99
        audit_.create(p.boot,p.session,p.seq,type,micros());
#endif
        uint8_t b[MAX];size_t size=wire09::encode(p,b,sizeof(b),[&](const uint8_t* data,size_t bytes,uint8_t* mac){return digest(key_,data,bytes,mac);});if(!size){
#ifdef ELENA_SEQUENCE_AUDIT99
        audit_.finish(p.boot,p.seq,micros(),7);
#endif
        tx.encodeErrors++;if(type==AUDIO)tx.audioRejected++;return;}
        submit(type,ip,b,size);
#else
        uint8_t b[MAX],mac[32];memcpy(b,"N7A1",4);b[4]=1;b[5]=type;b[6]=role;b[7]=0;lab::put32(b+8,boot_);lab::put32(b+12,session);lab::put32(b+16,++seq_);lab::put16(b+20,n);lab::put16(b+22,0);
        if(n)memcpy(b+HEADER,ptr,n);if(!digest(key_,b,HEADER+n,mac)){tx.encodeErrors++;if(type==AUDIO)tx.audioRejected++;return;}memcpy(b+HEADER+n,mac,TAG);
        submit(type,ip,b,HEADER+n+TAG);
#endif
    }
private:
    void finishSubmission(uint8_t kind,bool ok){if(ok){tx.submitted++;if(kind==AUDIO)tx.audioSubmitted++;}else{tx.submitErrors++;if(kind==AUDIO)tx.audioRejected++;}}
    egress94::Result attempt(uint32_t ip,const uint8_t* bytes,size_t size){
        errno=0;int begun=udp_.beginPacket(IPAddress(ip),port_);int error=errno;unsigned stage=1;
        bool ok=false;
        if(begun){errno=0;size_t written=udp_.write(bytes,size);error=errno;stage=2;
            if(written==size){errno=0;ok=udp_.endPacket()!=0;error=errno;stage=3;}}
        if(!ok){tx.lastSubmitStage=stage;tx.lastSubmitErrno=error;tx.lastSubmitUs=micros();tx.lastSubmitInternalFree=heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);tx.lastSubmitInternalLargest=heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);}
        #ifdef ELENA_SEQUENCE_AUDIT99
        if(size>=HEADER)audit_.attempt(lab::get32(bytes+8),lab::get32(bytes+16),micros(),error,stage);
#endif
        return {ok,error,stage};
    }
    void submit(Type kind,IPAddress ip,const uint8_t* bytes,size_t size){
#if defined(LAB_DUPLEX_V09) && NODE_ROLE != 0
        if(egress_.ready()){egress_.submit(uint32_t(ip),kind,bytes,size,micros(),[&](uint32_t dst,const uint8_t* data,size_t n){return attempt(dst,data,n);},[&](uint8_t type,bool ok){finishSubmission(type,ok);}
#ifdef ELENA_SEQUENCE_AUDIT99
        ,observer()
#endif
        );return;}
#endif
        auto result=attempt(uint32_t(ip),bytes,size);
#ifdef ELENA_SEQUENCE_AUDIT99
        observer()(bytes,size,result.ok?egress94::Outcome::Accepted:egress94::Outcome::Permanent);
#endif
        finishSubmission(kind,result.ok);
    }
public:
    void cancelPending(){
#if defined(LAB_DUPLEX_V09) && NODE_ROLE != 0
        egress_.cancel([&](uint8_t type,bool ok){finishSubmission(type,ok);}
#ifdef ELENA_SEQUENCE_AUDIT99
        ,observer()
#endif
        );
#endif
    }
    void poll(){
#if defined(LAB_DUPLEX_V09) && NODE_ROLE != 0
        auto finish=[&](uint8_t type,bool ok){finishSubmission(type,ok);};
        if(!transportReady()){egress_.cancel(finish
#ifdef ELENA_SEQUENCE_AUDIT99
        ,observer()
#endif
        );return;}
        egress_.poll(micros(),[&](uint32_t dst,const uint8_t* data,size_t n){return attempt(dst,data,n);},finish
#ifdef ELENA_SEQUENCE_AUDIT99
        ,observer()
#endif
        );
#endif
    }
#ifdef ELENA_SEQUENCE_AUDIT99
    template<class Object>void sequenceAudit(Object o,uint32_t first,unsigned count){
        o["active"]=audit_.ready();o["capacity"]=8192;o["row_bytes"]=sizeof(seq99::Row);o["boot"]=boot_;o["latest"]=audit_.latest();o["allocated"]=audit_.allocated();
        auto rows=o.createNestedArray("rows");if(count>16)count=16;
        for(unsigned i=0;i<count;i++){auto r=audit_.find(first+i,boot_);auto a=rows.createNestedObject();a["seq"]=first+i;a["found"]=r!=nullptr;if(!r)continue;
            a["boot"]=r->boot;a["session"]=r->session;a["type"]=r->kind;a["created_us"]=r->createdUs;a["attempt_us"]=r->attemptUs;a["final_us"]=r->finalUs;a["attempts"]=r->attempts;a["errno"]=r->error;a["stage"]=r->stage;a["outcome"]=r->outcome;
        }
    }
#endif
    template<class Object>void egressStatus(Object o){
#if defined(LAB_DUPLEX_V09) && NODE_ROLE != 0
        const auto& s=egress_.stats;o["active"]=egress_.ready();o["queued"]=egress_.queued();o["capacity_datagrams"]=8;o["payload_external"]=egress_.ready();o["deadline_us"]=egress94::Retry<MAX>::DeadlineUs;
        o["attempt_errors"]=s.attemptErrors;o["recovered"]=s.recovered;o["expired"]=s.expired;o["queue_full"]=s.full;o["cancelled"]=s.cancelled;o["max_wait_us"]=s.maxWaitUs;o["high_water"]=s.highWater;
#else
        o["active"]=false;
#endif
    }
#ifdef LAB_DUPLEX_V09
    template<class Object>void ingressStatus(Object o){ingress_.status(o);}
#endif
    bool receive(Packet& p,IPAddress& ip){
        uint8_t b[MAX];int n=0;
#ifdef LAB_DUPLEX_V09
        if(ingress_.active()){uint32_t source=0;n=ingress_.take(b,source);ip=IPAddress(source);}
        else
#endif
        {
            n=udp_.parsePacket();if(n<=0)return false;ip=udp_.remoteIP();
            if(n<int(HEADER+TAG)||n>int(MAX)){while(udp_.available())udp_.read();badPackets++;return false;}
            if(udp_.read(b,n)!=n)return false;
        }
        if(n<=0)return false;
        if(n<int(HEADER+TAG)||n>int(MAX)){badPackets++;return false;}
#ifdef LAB_DUPLEX_V09
        wire09::Packet decoded;if(!enabled_)return false;
        auto e=wire09::decode(b,n,decoded,[&](const uint8_t* data,size_t bytes,uint8_t* mac){return digest(key_,data,bytes,mac);});
        if(e!=wire09::Error::None){if(e==wire09::Error::Authentication)authErrors++;else badPackets++;return false;}
        p.type=Type(decoded.type);p.role=decoded.role;p.boot=decoded.boot;p.session=decoded.session;p.seq=decoded.seq;p.size=decoded.size;if(p.size)memcpy(p.data,decoded.data,p.size);return true;
#else
        uint8_t mac[32];uint16_t len=lab::get16(b+20);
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
#ifdef ELENA_STATION_TIMELINE106
uint32_t audioFrame=0,audioStamp=0;
#endif
#endif
};
inline void encodeAudio(const AudioFrame& f,uint8_t* b){for(int i=0;i<320;i++)lab::put16(b+2*i,uint16_t(f.data[i]));}
inline void decodeAudio(const uint8_t* b,AudioFrame& f){for(int i=0;i<320;i++)f.data[i]=int16_t(lab::get16(b+2*i));}
} // namespace link07
