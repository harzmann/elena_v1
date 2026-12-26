#pragma once
// Copyright (c) 2026 Joerg Harzmann. Deadline-bounded retry after a refused local UDP submission.
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>

namespace egress94 {
// Public-envelope observer; default compiles away and does not change retry policy.
enum class Outcome:uint8_t {Accepted=1, Permanent=2, Expired=3, Full=4, Cancelled=5, Invalid=6};
struct Ignore {void operator()(const uint8_t*,size_t,Outcome)const{}};
struct Result {bool ok;int error;unsigned stage;};
inline bool transient(int error){return error==ENOMEM||error==ENOBUFS||error==EAGAIN||error==EWOULDBLOCK;}
template<size_t Maximum,unsigned Capacity=8> class Retry {
public:
    static constexpr uint32_t DeadlineUs=120000,RetryUs=2000;
    struct Item {uint32_t ip,at,attemptAt;uint16_t size;uint8_t kind;bool retried;uint8_t bytes[Maximum];};
    struct Stats {uint32_t attemptErrors=0,recovered=0,expired=0,full=0,cancelled=0,maxWaitUs=0;unsigned highWater=0;} stats;
private:
    Item* items_=nullptr;unsigned head_=0,count_=0;
    void pop(){head_=(head_+1)%Capacity;--count_;}
public:
    void attach(Item* storage){items_=storage;head_=count_=0;}
    bool ready()const{return items_!=nullptr;}
    unsigned queued()const{return count_;}
    template<class Finish,class Observe=Ignore>void cancel(Finish finish,Observe observe={}){while(count_){stats.cancelled++;observe(items_[head_].bytes,items_[head_].size,Outcome::Cancelled);finish(items_[head_].kind,false);pop();}}
    template<class Send,class Finish,class Observe=Ignore>void poll(uint32_t now,Send send,Finish finish,Observe observe={}){
        // All calls belong to the main loop. No sleeps, background ownership or unbounded drain.
        for(unsigned work=0;count_&&work<2;work++){
            Item& p=items_[head_];uint32_t age=now-p.at;
            if(age>=DeadlineUs){stats.expired++;observe(p.bytes,p.size,Outcome::Expired);finish(p.kind,false);pop();continue;}
            if(p.retried&&uint32_t(now-p.attemptAt)<RetryUs)return;
            Result result=send(p.ip,p.bytes,p.size);p.attemptAt=now;
            if(result.ok){if(p.retried)stats.recovered++;if(age>stats.maxWaitUs)stats.maxWaitUs=age;observe(p.bytes,p.size,Outcome::Accepted);finish(p.kind,true);pop();continue;}
            stats.attemptErrors++;
            if(!transient(result.error)){observe(p.bytes,p.size,Outcome::Permanent);finish(p.kind,false);pop();continue;}
            p.retried=true;return;
        }
    }
    template<class Send,class Finish,class Observe=Ignore>void submit(uint32_t ip,uint8_t kind,const uint8_t* bytes,size_t size,uint32_t now,Send send,Finish finish,Observe observe={}){
        if(!items_||size>Maximum){observe(bytes,size,Outcome::Invalid);finish(kind,false);return;}
        poll(now,send,finish,observe);
        bool retried=false;
        if(!count_){
            Result result=send(ip,bytes,size);
            if(result.ok){observe(bytes,size,Outcome::Accepted);finish(kind,true);return;}
            stats.attemptErrors++;
            if(!transient(result.error)){observe(bytes,size,Outcome::Permanent);finish(kind,false);return;}
            retried=true;
        }
        if(count_==Capacity){stats.full++;observe(bytes,size,Outcome::Full);finish(kind,false);return;}
        Item& p=items_[(head_+count_)%Capacity];p.ip=ip;p.kind=kind;p.size=size;p.at=p.attemptAt=now;p.retried=retried;memcpy(p.bytes,bytes,size);
        ++count_;if(count_>stats.highWater)stats.highWater=count_;
    }
};
}
