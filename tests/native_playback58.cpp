// Copyright (c) 2026 Joerg Harzmann. Replay measured ordered WLAN bursts.
#include "playback_prefill31.h"
#include <algorithm>
#include <deque>
#include <vector>
#include <cstdlib>
#include <iostream>
#define CHECK(x) do { if(!(x)){std::cerr<<__LINE__<<": "<<#x<<"\n";std::abort();} } while(false)
struct Result {unsigned empty=0,dropped=0;std::vector<unsigned> played;};
static Result replay(unsigned reserve,unsigned capacity,unsigned delay){
    std::vector<std::pair<unsigned,unsigned>> arrivals;
    unsigned held=(delay+19)/20;
    for(unsigned n=0;n<100;n++)arrivals.push_back({n>=20&&n<20+held?400+delay:n*20,n});
    std::stable_sort(arrivals.begin(),arrivals.end());
    playback31::Reserve policy;std::deque<unsigned> queue;size_t at=0;Result result;
    for(unsigned now=0;now<3000;now++){
        while(at<arrivals.size()&&arrivals[at].first<=now){
            if(queue.size()==capacity){queue.pop_front();result.dropped++;}
            queue.push_back(arrivals[at++].second);
        }
        if(now%20==0&&!(at==100&&queue.empty())){
            if(policy.consume(true,1,queue.size(),reserve,now*1000)){
                if(queue.empty())result.empty++;
                else{result.played.push_back(queue.front());queue.pop_front();}
            }
        }
    }
    return result;
}
int main(){
    for(unsigned delay:{100u,140u}){
        auto old=replay(4,5,delay),fresh=replay(9,16,delay);
        CHECK(old.empty>0);CHECK(!fresh.empty&&!fresh.dropped);
        CHECK(fresh.played.size()==100);
        for(unsigned n=0;n<100;n++)CHECK(fresh.played[n]==n); // Includes sentence onset.
    }
    for(unsigned delay:{200u,230u,400u}){
        auto fresh=replay(9,16,delay);CHECK(fresh.empty>0); // Beyond the advertised reserve remains visible.
        CHECK(!fresh.played.empty()&&fresh.played.back()==99);
        for(size_t n=1;n<fresh.played.size();n++)CHECK(fresh.played[n]>fresh.played[n-1]);
    }
    playback31::Reserve reserve;uint32_t first=0xfffffff0u;
    CHECK(!reserve.consume(true,1,1,9,first));
    CHECK(!reserve.consume(true,1,1,9,first+159999u));
    CHECK(reserve.consume(true,1,1,9,first+160000u)&&reserve.started&&reserve.delayUs==160000u);
    CHECK(reserve.consume(true,1,0,9,first+180000u)&&!reserve.started); // No ongoing concealment/re-prime.
    CHECK(!reserve.consume(true,2,1,255,first));
    CHECK(reserve.consume(true,2,1,255,first+160000u)); // Invalid large target cannot make waiting unbounded.
    std::cout<<"Playback58: ordered100/140ms lossless incl onset; 200/230/400ms visible bounded recovery; epochs/wrap/max160ms OK\n";
}
