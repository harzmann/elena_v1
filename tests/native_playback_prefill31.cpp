// Copyright (c) 2026 Joerg Harzmann. Startup reserve and continued loss visibility.
#include "playback_prefill31.h"
#include "playback_timing27.h"
#include <cassert>
#include <iostream>
int main(){
    playback31::Reserve r;
    assert(!r.consume(false,1,0,4,0));
    assert(!r.consume(true,1,0,4,100));
    assert(!r.consume(true,1,1,4,1000));
    assert(!r.consume(true,1,3,4,41000));
    assert(r.consume(true,1,4,4,61000)&&r.started&&r.delayUs==60000);
    assert(r.consume(true,1,0,4,81000)&&!r.started); // No ongoing loss concealed by rebuffering.
    assert(!r.consume(true,2,1,4,100000)); // New media epoch cannot reuse the old reserve.
    assert(r.consume(true,2,0,4,160000)&&r.started&&r.delayUs==60000);
    assert(!r.consume(false,2,0,4,180000));
    assert(r.consume(true,2,4,4,200000)&&r.started&&r.delayUs==0);
    assert(r.consume(true,3,0,0,220000)&&!r.started); // Target0 is the old immediate-consume path.
    assert(r.consume(true,3,1,0,240000));
    uint32_t first=0xfffffff0u;
    assert(!r.consume(true,4,1,4,first));
    assert(!r.consume(true,4,1,4,uint32_t(first+59999u)));
    assert(r.consume(true,4,1,4,uint32_t(first+60000u))&&r.delayUs==60000);
    playback27::Timing t;t.context(4);
    for(unsigned i=0;i<3;i++)t.codec(i*20000,1,true,false,false,true);
    assert(t.s.prefillWaitFrames==3&&t.s.empty==0&&t.s.played==0);
    t.prefillStart(60000,4,60000);t.codec(60000,4,true,true,true);
    t.codec(80000,0,true,false,false);
    assert(t.s.prefillStarts==1&&t.s.maxPrefillUs==60000&&t.s.played==1&&t.s.empty==1);
    assert(t.event(0).flags==playback27::PrefillStart&&t.event(0).arrivalGapUs==4);
    assert(t.event(1).flags==playback27::Empty);
    std::cout<<"Playback reserve: epochs, bypass, bounded starvation, clock wrap and visible post-start loss passed\n";
}
