#pragma once
#include "playback_prefill31.h"

// Copyright (c) 2026 Joerg Harzmann. Count station microphone loss before RTP encoding.
namespace station58 {
struct Playout {
    static constexpr unsigned Capacity=16, Prefill=9;
    playback31::Reserve reserve;
    uint32_t received=0,played=0,empty=0,dropped=0,discarded=0;
    uint32_t prefillWait=0,prefillStarts=0,maxPrefillUs=0,lastUs=0,maxGapUs=0;
    uint16_t epoch=0;unsigned maxQueued=0;
    void context(uint16_t current){if(epoch!=current){epoch=current;lastUs=0;}}
    void arrival(uint16_t current,uint32_t now,unsigned queued,bool overflow){
        context(current);received++;if(overflow)dropped++;
        if(lastUs&&uint32_t(now-lastUs)>maxGapUs)maxGapUs=now-lastUs;
        lastUs=now;if(queued>maxQueued)maxQueued=queued;
    }
    bool take(bool enabled,bool full,bool expanded,uint16_t current,unsigned queued,uint32_t now){
        context(current);
        bool result=reserve.consume(enabled,current,queued,full&&expanded?Prefill:0,now);
        if(reserve.started){prefillStarts++;if(reserve.delayUs>maxPrefillUs)maxPrefillUs=reserve.delayUs;}
        if(enabled&&!result)prefillWait++;
        return enabled&&result;
    }
    void result(bool got,bool matching){if(!got)empty++;else if(!matching)discarded++;else played++;}
};
}
