#pragma once
// Copyright (c) 2026 Joerg Harzmann. Bounded receive-before-playout and timing evidence.
#include "lab_core.h"

namespace media24 {
constexpr int VoiceTos=6<<5; // ESP32-S3 IP precedence 6 selects AC_VO (no AMPDU).
constexpr int StationTos=5<<5; // Central downlink: measured AC_VI delivery improves on CS6; legacy SIP defaults stay separate.
constexpr unsigned VoicePrefill=9; // 160-ms reserve covers measured 85-140-ms WLAN bursts; bounded to 16 slots.
inline bool ownedDatagram(bool datagram,uint16_t bound,uint16_t owned){return datagram&&owned&&bound==owned;}
inline bool expired(uint32_t now,uint32_t last,uint32_t limit){return int32_t(now-last)>int32_t(limit);}
template<class Receive> bool prepare(lab::Jitter& jitter,Receive receive){
    bool missing=jitter.primed()&&!jitter.nextBuffered();
    receive();
    return missing&&jitter.nextBuffered();
}
struct Event {
    uint32_t us=0,timestamp=0;
    uint16_t sequence=0;int16_t lead=0;
    uint16_t flags=0,queued=0;
};
struct Timing {
    enum:uint16_t {Gap=1,Late=2,Overflow=4,Resync=8,Underflow=16,Rescued=32};
    static constexpr unsigned Capacity=256;
    Event events[Capacity];unsigned stored=0,dropped=0;
    uint32_t packets=0,lastUs=0,baseUs=0,baseTimestamp=0,maxGapUs=0;
    int32_t minTransitUs=0,maxTransitUs=0;
    uint32_t rescued=0,underflows=0,maxDrainUs=0;
    void reset(){stored=dropped=packets=lastUs=baseUs=baseTimestamp=maxGapUs=0;minTransitUs=maxTransitUs=0;rescued=underflows=maxDrainUs=0;}
    void note(uint32_t us,uint32_t timestamp,uint16_t seq,int16_t lead,uint16_t flags,unsigned queued){
        if(!flags)return;
        if(stored==Capacity){dropped++;return;}
        events[stored++]={us,timestamp,seq,lead,flags,uint16_t(queued)};
    }
    uint16_t arrival(uint32_t us,const lab::RtpView& v){
        uint16_t flags=0;
        if(!packets){baseUs=us;baseTimestamp=v.timestamp;}
        else{uint32_t gap=us-lastUs;if(gap>maxGapUs)maxGapUs=gap;if(gap>40000)flags|=Gap;}
        // Relative transit variation: RTP clock is 8 kHz; no wall-clock synchronization.
        int32_t transit=int32_t(uint32_t(us-baseUs)-uint32_t(v.timestamp-baseTimestamp)*125u);
        minTransitUs=std::min(minTransitUs,transit);maxTransitUs=std::max(maxTransitUs,transit);
        packets++;lastUs=us;return flags;
    }
};
}
