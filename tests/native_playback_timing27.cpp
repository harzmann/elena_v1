// Copyright (c) 2026 Joerg Harzmann. Playback diagnosis: wrap, context and bounded history.
#include "playback_timing27.h"
#include <cassert>
#include <iostream>
int main(){
    playback27::Timing t;t.context(7);
    t.arrival(0xfffffff0u,1,false);t.arrival(0x00004e10u,2,false);
    assert(t.s.maxArrivalGapUs==20000&&t.s.events==0);
    t.arrival(0x0001d4b0u,5,true);
    assert(t.s.received==3&&t.s.maxQueued==5&&t.size()==1);
    auto e=t.event(0);assert(e.flags==(playback27::ArrivalGap|playback27::QueueDrop)&&e.epoch==7&&e.arrivalGapUs==100000);
    t.context(8);t.arrival(3000000,1,false);assert(t.size()==1);
    t.codec(100,0,false,false,false);t.codec(20100,0,true,false,false);
    t.codec(40100,1,true,true,false);t.codec(100100,2,true,true,true);
    assert(t.s.empty==1&&t.s.discardedEpoch==1&&t.s.played==1&&t.s.maxCodecGapUs==60000);
    t.write(120000,19900);t.write(180000,60000);
    assert(t.s.writes==2&&t.s.maxWriteUs==60000);
    t.loop(0);t.loop(2000);t.loop(82000);assert(t.s.maxLoopGapUs==80000&&t.event(t.size()-1).flags==playback27::LoopGap);
    unsigned before=t.s.events;
    for(unsigned i=0;i<100;i++)t.arrival(4000000+i*20000,5,true);
    assert(t.size()==64&&t.s.events==before+100);
    assert(t.event(0).us==4000000+36*20000&&t.event(63).us==4000000+99*20000);
    t.work(7000000,playback27::Aec,42000);t.work(7020000,playback27::Aec,2000);
    assert(t.s.maxWorkUs[playback27::Aec]==42000);
    e=t.event(63);assert(e.flags==playback27::SlowWork&&e.arrivalGapUs==playback27::Aec&&e.codecGapUs==42000);
    std::cout<<"Playback timing: clock wrap, context, codec/arrival distinction and 64-event history passed\n";
}
