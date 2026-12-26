#pragma once
#include <Arduino.h>
#include <esp_heap_caps.h>
#include <atomic>
namespace voice11 {
struct Packet {uint32_t at;uint16_t size,port;uint8_t kind;char host[192];uint8_t data[1];};
inline Packet* packet(uint8_t kind,uint16_t port,const void* bytes,size_t size){
    if(size>8192)return nullptr;
    auto* p=(Packet*)heap_caps_malloc(sizeof(Packet)+size,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(!p)return nullptr;p->host[0]=0;p->kind=kind;p->port=port;p->size=size;p->at=millis();if(size)memcpy(p->data,bytes,size);return p;
}
struct Queues {
    QueueHandle_t txSip=nullptr,txRtp=nullptr,rxSip=nullptr,rxRtp=nullptr;
    std::atomic<bool> ready{false};std::atomic<uint32_t> generation{0},drops{0};
#ifdef ELENA_DIRECT_CABIN98
    std::atomic<uint32_t> txMediaSent{0},txMediaExpired{0},writeErrors{0};
#endif
    void begin(){txSip=xQueueCreate(12,sizeof(Packet*));rxSip=xQueueCreate(12,sizeof(Packet*));txRtp=xQueueCreate(8,sizeof(Packet*));rxRtp=xQueueCreate(8,sizeof(Packet*));}
    bool push(QueueHandle_t q,Packet* p,bool media){
        if(!p||!q){if(p)free(p);drops++;return false;}
        if(xQueueSend(q,&p,0)==pdTRUE)return true;
        if(media){Packet* old=nullptr;if(xQueueReceive(q,&old,0)==pdTRUE)free(old);if(xQueueSend(q,&p,0)==pdTRUE){drops++;return true;}}
        free(p);drops++;if(!media)ready=false;return false;
    }
    bool send(uint8_t kind,uint16_t port,const void* bytes,size_t size){if(!ready)return false;return push(kind==1?txSip:txRtp,packet(kind,port,bytes,size),kind==2);}
    Packet* take(QueueHandle_t q){Packet* p=nullptr;if(q)xQueueReceive(q,&p,0);return p;}
    void clear(){for(auto q:{txSip,txRtp,rxSip,rxRtp}){Packet* p;while((p=take(q)))free(p);}}
};
}
