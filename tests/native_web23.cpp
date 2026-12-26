// Copyright (c) 2026 Joerg Harzmann. Actual service admission and timeout policy.
#include "web_policy23.h"
#include <thread>
#define API extern "C" __declspec(dllexport)
API uint32_t web_address(uint32_t ip,uint32_t mask){return web23::serviceAddress(ip,mask);}
API int web_printable(const char* s,int min,int max){return web23::printable(s,min,max);}
API int web_cancelled_never_runs(){web23::Mailbox m;m.phase=web23::Phase::Pending;return m.cancel()&&!m.claim()&&m.phase.load()==web23::Phase::Cancelled;}
API int web_running_cannot_cancel(){web23::Mailbox m;m.phase=web23::Phase::Pending;return m.claim()&&!m.cancel()&&!m.claim();}
API int web_status_budget(){
    web23::StatusBudget b;
    if(!b.allow(0,true)||!b.allow(0,true)||b.allow(0,true)||b.allow(499,true)||!b.allow(500,true)||b.allow(501,true)||!b.allow(1000,true))return 0;
    if(!b.allow(1100,false)||!b.allow(1100,true)||!b.allow(1100,true)||b.allow(1100,true))return 0;
    web23::StatusBudget wrap;
    return wrap.allow(0xffffff00u,true)&&wrap.allow(0xffffff00u,true)&&!wrap.allow(0xffffff00u,true)&&wrap.allow(0x000000f4u,true);
}
API int web_claim_cancel_race(){
    for(int i=0;i<1000;i++){
        web23::Mailbox m;m.phase=web23::Phase::Pending;bool claimed=false,cancelled=false;
        std::thread a([&]{claimed=m.claim();}),b([&]{cancelled=m.cancel();});a.join();b.join();
        if(claimed==cancelled)return 0;
        if(claimed&&m.phase.load()!=web23::Phase::Running)return 0;
        if(cancelled&&m.phase.load()!=web23::Phase::Cancelled)return 0;
    }return 1;
}
