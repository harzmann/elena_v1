// Copyright (c) 2026 Joerg Harzmann. Detect microphone loss hidden by continuous RTP numbering.
#include "station_playout58.h"
#include <algorithm>
#include <deque>
#include <vector>
#include <cstdlib>
#include <iostream>
#define CHECK(x) do { if(!(x)){std::cerr<<__LINE__<<": "<<#x<<"\n";std::abort();} } while(false)
static station58::Playout replay(bool expanded,unsigned delay){
    station58::Playout state;std::deque<unsigned> queue;
    unsigned capacity=expanded?16:5,held=(delay+19)/20;size_t at=0;
    std::vector<std::pair<unsigned,unsigned>> arrivals;
    for(unsigned n=0;n<1000;n++)arrivals.push_back({n>=100&&n<100+held?2000+delay:n*20,n});
    std::stable_sort(arrivals.begin(),arrivals.end());
    for(unsigned now=0;now<20400;now++){
        while(at<arrivals.size()&&arrivals[at].first<=now){
            bool full=queue.size()==capacity;if(full)queue.pop_front();
            queue.push_back(arrivals[at++].second);state.arrival(1,now*1000,queue.size(),full);
        }
        if(now%20==0&&!(at==1000&&queue.empty())){
            if(state.take(true,true,expanded,1,queue.size(),now*1000)){
                bool got=!queue.empty();if(got)queue.pop_front();state.result(got,got);
            }
        }
    }
    return state;
}
int main(){
    for(unsigned delay:{100u,140u}){
        auto old=replay(false,delay),fresh=replay(true,delay);
        CHECK(old.empty>0&&old.dropped>0);
        CHECK(fresh.received==1000&&fresh.played==1000&&!fresh.empty&&!fresh.dropped);
        CHECK(fresh.maxPrefillUs<=160000&&fresh.prefillStarts==1);
    }
    auto large=replay(true,400);CHECK(large.empty>0&&large.dropped>0);
    CHECK(large.received==large.played+large.dropped);
    station58::Playout state;CHECK(!state.take(false,true,true,1,0,0));CHECK(!state.empty);
    CHECK(state.take(true,false,true,1,0,0));state.result(false,false);CHECK(state.empty==1&&!state.prefillWait);
    CHECK(!state.take(true,true,true,2,1,0));
    CHECK(state.take(true,true,true,2,1,160000));state.result(true,false);CHECK(state.discarded==1);
    CHECK(state.take(true,true,true,2,0,180000));state.result(false,false);CHECK(state.empty==2); // No re-prime hides loss.
    std::cout<<"Station58: hidden FIFO loss reproduced; 100/140ms lossless1000 frames;400ms bounded/countable; half duplex/epochs/counters OK\n";
}
