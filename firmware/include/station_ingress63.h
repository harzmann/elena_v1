#pragma once
// Copyright (c) 2026 Joerg Harzmann. Single UDP receive owner before authenticated station decoding.
#include <Arduino.h>
#include <lwip/sockets.h>
#include <esp_heap_caps.h>
#include <freertos/queue.h>
#include <atomic>
#include <algorithm>

namespace ingress63 {
template<size_t Maximum,unsigned Capacity=32> class Receiver {
    struct Packet {uint32_t at=0,ip=0,generation=0;uint16_t size=0;uint8_t bytes[Maximum+1];};
    StaticQueue_t control_={};QueueHandle_t queue_=nullptr;TaskHandle_t task_=nullptr;
    Packet incoming_,consumed_;
    std::atomic<int> fd_{-1};std::atomic<uint32_t> generation_{0},ack_{0};
    std::atomic<int> runningCore_{-1};
    std::atomic<uint32_t> received_{0},dropped_{0},oversize_{0},maxWorkUs_{0};
    uint32_t taken_=0,stale_=0,maxWaitUs_=0;bool attempted_=false;
    static void entry(void* self){static_cast<Receiver*>(self)->run();}
    void run(){
        runningCore_=xPortGetCoreID();
        for(;;){
            uint32_t epoch=generation_.load();int socket=fd_.load();ack_=epoch;
            if(socket<0){vTaskDelay(1);continue;}
            fd_set reads;FD_ZERO(&reads);FD_SET(socket,&reads);timeval timeout={0,20000};
            int ready=select(socket+1,&reads,nullptr,nullptr,&timeout);
            if(ready<0){vTaskDelay(1);continue;}
            if(!ready||epoch!=generation_.load()||socket!=fd_.load())continue;
            uint32_t started=micros();unsigned budget=0;
            for(;budget<16;budget++){
                if(epoch!=generation_.load()||socket!=fd_.load())break;
                sockaddr_in source={};socklen_t n=sizeof(source);
                int count=recvfrom(socket,incoming_.bytes,sizeof(incoming_.bytes),MSG_DONTWAIT,reinterpret_cast<sockaddr*>(&source),&n);
                if(count<=0)break;
                if(epoch!=generation_.load()||socket!=fd_.load())break;
                received_++;if(count>int(Maximum)){oversize_++;continue;}
                incoming_.at=micros();incoming_.ip=source.sin_addr.s_addr;incoming_.size=count;incoming_.generation=epoch;
                if(xQueueSend(queue_,&incoming_,0)!=pdTRUE)dropped_++;
            }
            maxWorkUs_=std::max(maxWorkUs_.load(),uint32_t(micros()-started));
            if(budget==16)vTaskDelay(1); // Bound flood work; ordinary arrivals wake select immediately.
        }
    }
public:
    void prepare(){
        if(attempted_)return;attempted_=true;
        auto* storage=static_cast<uint8_t*>(heap_caps_malloc(Capacity*sizeof(Packet),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        if(!storage)return;
        queue_=xQueueCreateStatic(Capacity,sizeof(Packet),storage,&control_);
        if(!queue_||xTaskCreatePinnedToCore(entry,"stationRx",4096,this,19,&task_,0)!=pdPASS){queue_=nullptr;heap_caps_free(storage);}
    }
    void unbind(){
        fd_=-1;uint32_t epoch=++generation_,at=millis();
        // Quiesce the sole reader before Arduino closes/reuses its descriptor.
        while(task_&&ack_.load()!=epoch&&uint32_t(millis()-at)<40)vTaskDelay(1);
    }
    bool bind(uint16_t port){
        unbind();if(!queue_||!port)return false;
        while(xQueueReceive(queue_,&consumed_,0)==pdTRUE){}
        for(int s=LWIP_SOCKET_OFFSET;s<LWIP_SOCKET_OFFSET+CONFIG_LWIP_MAX_SOCKETS;s++){
            int type=0;socklen_t n=sizeof(type);sockaddr_in address={};
            if(getsockopt(s,SOL_SOCKET,SO_TYPE,&type,&n)||type!=SOCK_DGRAM)continue;
            n=sizeof(address);
            if(!getsockname(s,reinterpret_cast<sockaddr*>(&address),&n)&&address.sin_family==AF_INET&&ntohs(address.sin_port)==port){fd_=s;return true;}
        }
        return false;
    }
    bool active()const{return fd_.load()>=0;}
    int take(uint8_t* bytes,uint32_t& ip){
        if(!queue_)return 0;
        for(;;){
            if(xQueueReceive(queue_,&consumed_,0)!=pdTRUE)return 0;
            if(consumed_.generation!=generation_.load()){stale_++;continue;}
            taken_++;maxWaitUs_=std::max(maxWaitUs_,uint32_t(micros()-consumed_.at));
            ip=consumed_.ip;memcpy(bytes,consumed_.bytes,consumed_.size);return consumed_.size;
        }
    }
    template<class Object>void status(Object o){
        o["active"]=active();o["capacity_datagrams"]=Capacity;o["payload_external"]=queue_!=nullptr;
        o["task_core"]=runningCore_.load();o["task_priority"]=task_?uxTaskPriorityGet(task_):0;
        o["received"]=received_.load();o["taken"]=taken_;o["queue_drops"]=dropped_.load();o["oversize_drops"]=oversize_.load();
        o["stale_generation_drops"]=stale_;o["max_handoff_wait_us"]=maxWaitUs_;o["max_drain_work_us"]=maxWorkUs_.load();
    }
};
}
