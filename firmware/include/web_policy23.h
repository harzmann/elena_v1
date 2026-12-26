#pragma once
#include <atomic>
#include <stdint.h>
#include "network_policy10.h"
// Copyright (c) 2026 Joerg Harzmann. ELENA bounded local service policy.
namespace web23 {
constexpr size_t BodyLimit=7168;
constexpr uint32_t MinInternalHeap=24576;
// HTTP-task-owned token bucket: two full status replies per second in a call,
// with room for two browsers to request their first frame together.
struct StatusBudget {
    uint32_t last=0,credit=1000;
    bool allow(uint32_t now,bool voice){
        uint32_t elapsed=now-last;last=now;
        if(!voice){credit=1000;return true;}
        uint32_t room=1000-credit;credit+=elapsed>room?room:elapsed;
        if(credit<500)return false;credit-=500;return true;
    }
};
enum class Phase:uint8_t {Idle,Pending,Running,Done,Cancelled};
// One owned mailbox. A timed-out pending request must never execute later.
struct Mailbox {
    std::atomic<Phase> phase{Phase::Idle};
    bool claim(){Phase p=Phase::Pending;return phase.compare_exchange_strong(p,Phase::Running);}
    bool cancel(){Phase p=Phase::Pending;return phase.compare_exchange_strong(p,Phase::Cancelled);}
};
inline bool overlap(uint32_t ap,uint32_t station,uint32_t mask){return station&&mask&&(ap&mask)==(station&mask);}
inline uint32_t serviceAddress(uint32_t station,uint32_t mask){
    const uint32_t choices[]={0xc0a85801u,0xc0a85901u,0xac1f4d01u,0x0aef4d01u};
    for(auto ip:choices)if(!overlap(ip,station,mask))return ip;
    return 0; // No routable candidate: fail closed rather than overlap the call network.
}
inline bool printable(const char* s,size_t min,size_t max){size_t n=0;if(!s)return false;for(;s[n];n++)if(n>=max||(unsigned char)s[n]<32||(unsigned char)s[n]>126)return false;return n>=min;}
inline bool secretEqual(const unsigned char* a,const unsigned char* b,size_t n){unsigned diff=0;for(size_t i=0;i<n;i++)diff|=a[i]^b[i];return diff==0;}
}
