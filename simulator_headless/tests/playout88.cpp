// Copyright (c) 2026 Joerg Harzmann. Deterministic burst replay and buffer residence checks.
#include "lab_core.h"
#include "playback_reserve88.h"
#include <deque>
#include <vector>
#include <algorithm>
#include <iostream>
#include <cstdlib>
#define CHECK(x) do {if(!(x)){std::cerr<<__LINE__<<": "<<#x<<"\n";std::abort();}}while(false)
struct Result {unsigned empty=0,late=0,overflow=0,wait=0;std::vector<unsigned> played;};
Result rtpReplay(unsigned target,unsigned delay,unsigned base,unsigned phase=0){
    lab::JitterBuffer<32,24> j(target,true);std::vector<std::pair<unsigned,unsigned>> arrivals;
    unsigned held=(delay+19)/20;
    for(unsigned n=0;n<100;n++)arrivals.push_back({n>=20&&n<20+held?400+delay:n*20,n});
    std::stable_sort(arrivals.begin(),arrivals.end());size_t at=0;Result r;uint8_t payload[160]={};int16_t out[160];
    for(unsigned now=0;now<3000;now++){
        while(at<arrivals.size()&&arrivals[at].first<=now){auto n=arrivals[at++].second;lab::RtpView v;v.seq=uint16_t(base+n);v.timestamp=n*160;v.ssrc=42;v.pt=8;v.size=160;v.data=payload;j.push(v,now*1000);}
        if(now%20==phase&&r.played.size()<100&&uint16_t(j.nextSequence()-base)<100){unsigned seq=uint16_t(j.nextSequence()-base);if(j.pop(out,now*1000))r.played.push_back(seq);}
    }
    r.empty=j.lost;r.late=j.late;r.overflow=j.overflow;r.wait=j.waitMaxUs;
    return r;
}
Result speakerReplay(unsigned target,unsigned delay,unsigned phase){
    playback88::Reserve p;std::deque<unsigned> q;std::vector<std::pair<unsigned,unsigned>> arrivals;
    for(unsigned n=0;n<100;n++)arrivals.push_back({n>=20&&n<20+(delay+19)/20?400+delay:n*20,n});
    std::stable_sort(arrivals.begin(),arrivals.end());size_t at=0;Result r;
    for(unsigned now=0;now<3000;now++){
        while(at<arrivals.size()&&arrivals[at].first<=now){CHECK(q.size()<32);q.push_back(arrivals[at++].second);}
        if(now%20==phase&&!(at==100&&q.empty())&&p.consume(true,7,q.size(),target,now*1000)){
            if(q.empty())r.empty++;else{r.played.push_back(q.front());q.pop_front();}
        }
    }return r;
}
int main(){
    CHECK(lab::Jitter(99).prefillFrames()==9); // Legacy signaling/embedded profile remains bounded.
    for(unsigned base:{0u,65520u}){
        auto old=rtpReplay(9,250,base),fresh=rtpReplay(14,250,base);
        CHECK(old.empty>0&&fresh.empty==0&&fresh.late==0&&fresh.overflow==0&&fresh.played.size()==100);
        for(unsigned n=0;n<100;n++)CHECK(fresh.played[n]==n);
        CHECK(fresh.wait<=300000);
    }
    for(unsigned phase=0;phase<20;phase++){
        auto old=speakerReplay(9,280,phase),fresh=speakerReplay(16,280,phase);
        CHECK(old.empty>0&&fresh.empty==0&&fresh.played.size()==100);
        for(unsigned n=0;n<100;n++)CHECK(fresh.played[n]==n);
    }
    for(unsigned phase=0;phase<20;phase++){
        auto small=rtpReplay(20,400,65520,phase),minimum=rtpReplay(21,400,65520,phase);
        CHECK(small.empty>0&&minimum.empty==0&&minimum.late==0&&minimum.overflow==0&&minimum.played.size()==100);
        for(unsigned n=0;n<100;n++)CHECK(minimum.played[n]==n);
        CHECK(minimum.wait<=440000);
    }
    CHECK((lab::JitterBuffer<32,24>(99).prefillFrames()==24));
    playback88::Reserve r;unsigned first=0xfffffff0u;
    CHECK(!r.consume(true,1,1,255,first));CHECK(!r.consume(true,1,1,255,first+339999u));
    CHECK(r.consume(true,1,1,255,first+340000u)&&r.delayUs==340000u);
    std::cout<<"Playout88: RTP 250ms/14 frames and speaker 280ms/16 frames lossless; first frames, phase, sequence/time wrap and bounded wait verified\n";
}
