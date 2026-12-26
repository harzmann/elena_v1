#pragma once
#include <stdint.h>
#include <stddef.h>

// Copyright (c) 2026 Joerg Harzmann. Bounded observations, never a media clock.
namespace playback27 {
enum Flag : uint8_t { ArrivalGap=1, QueueDrop=2, CodecGap=4, Empty=8, SlowWrite=16, LoopGap=32, SlowWork=64, PrefillStart=128 };
enum Work : uint8_t { Aec, Usb, Touch, Receive, Transmit, WorkCount };
struct Event { uint32_t us,arrivalGapUs,codecGapUs;uint16_t epoch;uint8_t flags,queued; };
struct Stats {
    uint32_t received=0,played=0,empty=0,discardedEpoch=0,writes=0;
    uint32_t maxArrivalGapUs=0,maxCodecGapUs=0,maxWriteUs=0,maxLoopGapUs=0,events=0;
    uint8_t maxQueued=0;
    uint32_t maxWorkUs[WorkCount]={};
    uint32_t prefillWaitFrames=0,prefillStarts=0,maxPrefillUs=0;
    uint32_t waitCount=0,waitMaxUs=0,waitMinUs=UINT32_MAX;uint64_t waitTotalUs=0;
};
class Timing {
    static constexpr unsigned Capacity=64;
    Event ring_[Capacity]={};uint32_t lastArrival_=0,lastCodec_=0,lastLoop_=0;
    bool haveArrival_=false,haveCodec_=false,haveLoop_=false;uint16_t epoch_=0;
    void note(uint32_t now,uint8_t flags,uint8_t queued,uint32_t arrival,uint32_t codec){
        ring_[s.events%Capacity]={now,arrival,codec,epoch_,flags,queued};++s.events;
    }
public:
    Stats s;
    // Elapsed wall time includes preemption. The work id occupies arrivalGapUs
    // only for SlowWork events; codecGapUs holds the measured duration.
    void work(uint32_t now,Work kind,uint32_t elapsed){
        if(kind>=WorkCount)return;
        if(elapsed>s.maxWorkUs[kind])s.maxWorkUs[kind]=elapsed;
        if(elapsed>40000)note(now,SlowWork,0,uint32_t(kind),elapsed);
    }
    void loop(uint32_t now){
        uint32_t gap=haveLoop_?now-lastLoop_:0;lastLoop_=now;haveLoop_=true;
        if(gap>s.maxLoopGapUs)s.maxLoopGapUs=gap;
        if(gap>40000)note(now,LoopGap,0,gap,0);
    }
    void context(uint16_t epoch){epoch_=epoch;haveArrival_=false;}
    void arrival(uint32_t now,uint8_t queued,bool dropped){
        uint32_t gap=haveArrival_?now-lastArrival_:0;lastArrival_=now;haveArrival_=true;
        ++s.received;if(gap>s.maxArrivalGapUs)s.maxArrivalGapUs=gap;
        if(queued>s.maxQueued)s.maxQueued=queued;
        uint8_t flags=(gap>40000?ArrivalGap:0)|(dropped?QueueDrop:0);
        if(flags)note(now,flags,queued,gap,0);
    }
    void prefillStart(uint32_t now,uint8_t target,uint32_t delay){
        ++s.prefillStarts;if(delay>s.maxPrefillUs)s.maxPrefillUs=delay;
        note(now,PrefillStart,0,target,delay);
    }
    void codec(uint32_t now,uint8_t queued,bool enabled,bool received,bool epochOK,bool prefilling=false){
        uint32_t gap=haveCodec_?now-lastCodec_:0;lastCodec_=now;haveCodec_=true;
        if(gap>s.maxCodecGapUs)s.maxCodecGapUs=gap;
        uint8_t flags=enabled&&gap>40000?CodecGap:0;
        if(enabled){if(prefilling)++s.prefillWaitFrames;else if(!received){++s.empty;flags|=Empty;}else if(!epochOK)++s.discardedEpoch;else ++s.played;}
        if(flags)note(now,flags,queued,0,gap);
    }
    void residence(uint32_t us){s.waitCount++;s.waitTotalUs+=us;if(us>s.waitMaxUs)s.waitMaxUs=us;if(us<s.waitMinUs)s.waitMinUs=us;}
    void write(uint32_t now,uint32_t elapsed){
        ++s.writes;if(elapsed>s.maxWriteUs)s.maxWriteUs=elapsed;
        if(elapsed>40000)note(now,SlowWrite,0,0,elapsed);
    }
    unsigned size()const{return s.events<Capacity?s.events:Capacity;}
    Event event(unsigned offset)const{return ring_[(s.events-size()+offset)%Capacity];}
};
}
