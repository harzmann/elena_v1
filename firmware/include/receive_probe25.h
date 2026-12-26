#pragma once
// Copyright (c) 2026 Joerg Harzmann. Socket-head readiness versus consumer delay;
// Single receive owner; fixed-size PSRAM handoff, no audio logging or allocation in the task.
#include <lwip/sockets.h>
#include <esp_heap_caps.h>
#include <atomic>
namespace probe25 {
struct Packet{uint32_t atUs,ip,generation;uint16_t size,port;uint8_t bytes[1501];};
inline std::atomic<int> fd{-1};
inline std::atomic<uint32_t> generation{0},ackGeneration{0};
inline TaskHandle_t taskHandle=nullptr;
inline std::atomic<int> runningCore{-1};
inline constexpr unsigned Capacity=32;
inline std::atomic<uint32_t> maxPollUs{0},dropped{0};
inline uint32_t maxWaitUs=0,matched=0,currentUs=0;
inline StaticQueue_t control;inline QueueHandle_t queue=nullptr;
inline Packet incoming,consumed;
inline void reset(){maxPollUs=0;dropped=0;maxWaitUs=matched=0;}
inline void consume(const lab::RtpView&,uint32_t now){
    int32_t wait=int32_t(now-currentUs);if(wait>=0)maxWaitUs=std::max(maxWaitUs,uint32_t(wait));matched++;
}
inline void task(void*){
    runningCore=xPortGetCoreID();
    uint32_t last=micros();
    for(;;){uint32_t epoch=generation.load();int socket=fd.load();uint32_t now=micros();maxPollUs=std::max(maxPollUs.load(),uint32_t(now-last));last=now;
        ackGeneration=epoch;
        if(socket>=0){
            fd_set reads;FD_ZERO(&reads);FD_SET(socket,&reads);timeval timeout={0,20000};
            int ready=select(socket+1,&reads,nullptr,nullptr,&timeout);
            if(ready<0){vTaskDelay(1);continue;}
            if(!ready||epoch!=generation.load()||socket!=fd.load())continue;
            unsigned budget=0;
            for(;budget<16;budget++){
            if(epoch!=generation.load()||socket!=fd.load())break;
            sockaddr_in source={};socklen_t n=sizeof(source);
            int count=recvfrom(socket,incoming.bytes,sizeof(incoming.bytes),MSG_DONTWAIT,reinterpret_cast<sockaddr*>(&source),&n);
            if(count<=0)break;
            if(epoch!=generation.load()||socket!=fd.load())break;
            if(count>1500){dropped++;continue;}
            incoming.generation=epoch;
            incoming.atUs=micros();incoming.ip=source.sin_addr.s_addr;incoming.port=ntohs(source.sin_port);incoming.size=count;
            if(xQueueSend(queue,&incoming,0)!=pdTRUE)dropped++;
            }
            if(budget==16)vTaskDelay(1);
        }else vTaskDelay(1);
    }
}
inline bool take(uint8_t* bytes,unsigned& size,uint32_t& ip,uint16_t& port){
    if(!queue)return false;
    do{if(xQueueReceive(queue,&consumed,0)!=pdTRUE)return false;}while(consumed.generation!=generation.load());
    currentUs=consumed.atUs;size=consumed.size;ip=consumed.ip;port=consumed.port;
    memcpy(bytes,consumed.bytes,size);return true;
}
inline void begin(){
    auto* storage=static_cast<uint8_t*>(heap_caps_malloc(Capacity*sizeof(Packet),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    if(!storage)return;
    queue=xQueueCreateStatic(Capacity,sizeof(Packet),storage,&control);
    if(!queue||xTaskCreatePinnedToCore(task,"rtpRx",4096,nullptr,19,&taskHandle,0)!=pdPASS){queue=nullptr;heap_caps_free(storage);}
}
inline void unbind(){
    fd=-1;uint32_t epoch=++generation,at=millis();
    while(taskHandle&&ackGeneration.load()!=epoch&&uint32_t(millis()-at)<40)vTaskDelay(1);
}
inline bool bind(uint16_t port){
    unbind();reset();if(!port||!queue)return false;
    while(xQueueReceive(queue,&consumed,0)==pdTRUE){}
    for(int s=LWIP_SOCKET_OFFSET;s<LWIP_SOCKET_OFFSET+CONFIG_LWIP_MAX_SOCKETS;s++){
        int type=0;socklen_t n=sizeof(type);sockaddr_in address={};
        if(getsockopt(s,SOL_SOCKET,SO_TYPE,&type,&n)||type!=SOCK_DGRAM)continue;
        n=sizeof(address);if(!getsockname(s,reinterpret_cast<sockaddr*>(&address),&n)&&address.sin_family==AF_INET&&ntohs(address.sin_port)==port){fd=s;return true;}
    }return false;
}
inline void status(JsonObject o){o["max_poll_gap_us"]=maxPollUs.load();o["max_socket_wait_us"]=maxWaitUs;o["matched"]=matched;o["queue_drops"]=dropped.load();o["active"]=fd.load()>=0;o["capacity_datagrams"]=Capacity;o["select_driven"]=true;o["task_core"]=runningCore.load();o["task_priority"]=taskHandle?uxTaskPriorityGet(taskHandle):0;}
}
