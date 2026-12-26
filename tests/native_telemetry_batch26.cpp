// Copyright (c) 2026 Joerg Harzmann. Durable batch, wrap and torn-ack regression.
#include "telemetry_batch26.h"
#include <vector>
#include <string>
#include <iostream>
#define CHECK(x) do {if(!(x)){std::cerr<<"CHECK failed line "<<__LINE__<<": " #x "\n";return 1;}}while(0)
struct Memory {
    std::vector<uint8_t> bytes,durable;bool fail=false;
    bool read(uint32_t off,void* p,size_t n){if(off+n>bytes.size())return false;memcpy(p,bytes.data()+off,n);return true;}
    bool write(uint32_t off,const void* p,size_t n){if(off+n>bytes.size())bytes.resize(off+n);memcpy(bytes.data()+off,p,n);return true;}
    bool sync(){if(fail){fail=false;return false;}durable=bytes;return true;}
    uint64_t size(){return bytes.size();}
    void crash(){bytes=durable;}
};
const char* owner="12345678-1234-4234-8234-123456789abc";
lift::net::Message message(unsigned n,bool dated=true){
    lift::net::Message m;
    snprintf(m.event,sizeof(m.event),"12345678-1234-4234-8234-%012u",n);
    snprintf(m.json,sizeof(m.json),"{\"event_id\":\"%s\",\"measured_at\":\"%s\"}",m.event,dated?"2026-12-17T22:00:00Z":"invalid");
    m.length=strlen(m.json);m.seal();return m;
}
std::string receipt(const batch26::Batch& b,const char* device=owner){
    std::string r="{\"accepted\":true,\"device_id\":\"";r+=device;r+="\",\"event_ids\":[";
    for(unsigned i=0;i<b.count;i++){if(i)r+=',';r+='"';r+=b.events[i];r+='"';}
    return r+"]}";
}
int main(){
    Memory io;lift::net::Journal<Memory> q(io,4,owner);CHECK(q.open(true));
    for(unsigned i=0;i<4;i++)CHECK(q.append(message(i)));
    CHECK(!q.append(message(4)));CHECK(q.count()==4);
    for(unsigned i=0;i<2;i++)CHECK(q.acknowledge(message(i).event));
    CHECK(q.append(message(4)));CHECK(q.append(message(5)));
    lift::net::Message m;for(unsigned i=0;i<4;i++){CHECK(q.peekAt(i,m));CHECK(!strcmp(m.event,message(i+2).event));}CHECK(!q.peekAt(4,m));
    batch26::Batch b;auto dated=[](const char* s){return strstr(s,"invalid")==nullptr;};auto idle=[](){return false;};
    CHECK(b.prepare(q,64,idle,dated)==batch26::Result::Ready);CHECK(b.count==4);
    ArduinoJson::DynamicJsonDocument body(8192);CHECK(!deserializeJson(body,b.body));CHECK(body["samples"].size()==4);
    const auto good=receipt(b);CHECK(b.accepted(good.data(),good.size(),owner));CHECK(q.count()==4);
    CHECK(!b.accepted(good.data(),good.size(),"other-device"));
    auto wrong=good;wrong.replace(wrong.find(b.events[0]),36,message(99).event);CHECK(!b.accepted(wrong.data(),wrong.size(),owner));
    wrong=good;wrong.insert(1,"\"accepted\":true,");CHECK(!b.accepted(wrong.data(),wrong.size(),owner));
    CHECK(!b.accepted(good.data(),good.size()-1,owner));
    wrong="{\"accepted\":true,\"device_id\":\""+std::string(owner)+"\",\"event_ids\":[]}";CHECK(!b.accepted(wrong.data(),wrong.size(),owner));
    CHECK(!q.acknowledge(message(99).event));CHECK(q.count()==4);
    unsigned calls=0;CHECK(b.prepare(q,16,[&](){return ++calls==2;},dated)==batch26::Result::Interrupted);CHECK(b.count==0);CHECK(q.count()==4);
    CHECK(b.prepare(q,16,idle,dated)==batch26::Result::Ready);
    // Server already committed every event. One local ack is durable, the next
    // loses power before sync. Restart must retain all still-unacknowledged IDs.
    CHECK(q.acknowledge(b.events[0]));io.fail=true;CHECK(!q.acknowledge(b.events[1]));io.crash();
    lift::net::Journal<Memory> recovered(io,4,owner);CHECK(recovered.open(false));CHECK(recovered.count()==3);
    CHECK(b.prepare(recovered,16,idle,dated)==batch26::Result::Ready);CHECK(!strcmp(b.events[0],message(3).event));
    auto retry=receipt(b);CHECK(b.accepted(retry.data(),retry.size(),owner));
    for(unsigned i=0;i<b.count;i++)CHECK(recovered.acknowledge(b.events[i]));CHECK(recovered.count()==0);
    CHECK(recovered.append(message(6,false)));CHECK(b.prepare(recovered,16,idle,dated)==batch26::Result::Undated);CHECK(recovered.count()==1);
    Memory big;lift::net::Journal<Memory> many(big,32,owner);CHECK(many.open(true));for(unsigned i=0;i<32;i++)CHECK(many.append(message(i)));
    CHECK(b.prepare(many,64,idle,dated)==batch26::Result::Ready);CHECK(b.count==16);CHECK(many.count()==32);
    std::cout<<"Batch receipts, journal wrap, interrupt, torn acknowledgement, replay and bounds passed\n";
}
