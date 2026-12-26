#pragma once
// Copyright (c) 2026 Joerg Harzmann. Immutable bounded telemetry batches.
// Journal layout/event IDs stay unchanged; an exact durable receipt is mandatory.
#include <ArduinoJson.h>
#include <cstdlib>
#include <algorithm>
#include "lift/elena_journal.h"
#include "lift/elena_http.h"
namespace batch26 {
constexpr unsigned Limit=16,BodyCapacity=Limit*976+32;
struct HeapAllocator {
    void* allocate(size_t n){return std::malloc(n);}
    void deallocate(void* p){std::free(p);}
    void* reallocate(void* p,size_t n){return std::realloc(p,n);}
};
enum class Result {Ready,Interrupted,Invalid,Undated};
struct Batch {
    char body[BodyCapacity]{},events[Limit][37]{};unsigned count=0,cursor=0;size_t used=0;
    template<class Journal,class Interrupted,class Dated>
    Result prepare(Journal& journal,unsigned limit,Interrupted interrupted,Dated dated){
        count=cursor=0;used=0;const char* prefix="{\"samples\":[";
        memcpy(body,prefix,strlen(prefix));used=strlen(prefix);
        const unsigned n=std::min(Limit,std::min(limit,unsigned(journal.count())));
        for(unsigned i=0;i<n;i++){
            if(interrupted()){count=0;return Result::Interrupted;}
            lift::net::Message message;
            if(!journal.peekAt(i,message)){if(count)break;return Result::Invalid;}
            if(!dated(message.json)){if(count)break;return Result::Undated;}
            if(used+message.length+4>=sizeof(body))return Result::Invalid;
            if(count)body[used++]=',';
            memcpy(body+used,message.json,message.length);used+=message.length;
            memcpy(events[count++],message.event,37);
        }
        body[used++]=']';body[used++]='}';body[used]=0;
        return count?Result::Ready:Result::Invalid;
    }
    template<class Allocator=HeapAllocator>
    bool accepted(const char* response,size_t size,const char* device)const{
        if(!count||!lift::net::JsonReceipt(response,size).accepted())return false;
        ArduinoJson::BasicJsonDocument<Allocator> doc(3072);
        if(deserializeJson(doc,response,size)||!doc["device_id"].template is<const char*>())return false;
        if(strcmp(doc["device_id"].template as<const char*>(),device))return false;
        auto ids=doc["event_ids"].template as<ArduinoJson::JsonArrayConst>();
        if(ids.isNull()||ids.size()!=count)return false;
        for(unsigned i=0;i<count;i++){
            if(!ids[i].template is<const char*>()||strcmp(ids[i].template as<const char*>(),events[i]))return false;
        }
        return true;
    }
};
}
