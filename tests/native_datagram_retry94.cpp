// Copyright (c) 2026 Joerg Harzmann. Inject local UDP refusal, expiry and recovery without a radio.
#include "datagram_retry94.h"
#include "playback_gate94.h"
#include <cassert>
#include <vector>
#include <utility>
#include <iostream>
using Queue=egress94::Retry<4>;
struct Fixture {
    Queue q;Queue::Item storage[8];uint32_t now=0,unblock=0;int error=ENOMEM;unsigned attempts=0;
    std::vector<unsigned> delivered;std::vector<std::pair<unsigned,bool>> finished;
    Fixture(){q.attach(storage);}
    auto send(){return [this](uint32_t ip,const uint8_t* b,size_t n){assert(ip==42&&n==1);++attempts;if(now<unblock)return egress94::Result{false,error,3};delivered.push_back(*b);return egress94::Result{true,0,3};};}
    auto finish(){return [this](uint8_t kind,bool ok){finished.emplace_back(kind,ok);};}
    void submit(uint8_t n){q.submit(42,5,&n,1,now,send(),finish());}
    void poll(){q.poll(now,send(),finish());}
};
int main(){
    // Keep draining the full-duplex reserve beyond the old 300-ms freshness gate.
    assert(playback94::demanded(true,true,true,100,340));
    assert(!playback94::demanded(true,true,false,100,340));
    assert(playback94::demanded(true,true,false,100,299));
    assert(!playback94::demanded(false,true,true,100,0));
    assert(!playback94::demanded(true,false,true,100,0));
    assert(!playback94::demanded(true,true,true,2500,0));
    {Fixture f;f.submit(1);f.poll();assert(f.attempts==1&&f.delivered==std::vector<unsigned>{1}&&f.q.queued()==0);}
    // Retry an unaccepted packet exactly once successfully, in order with later frames.
    {Fixture f;f.unblock=6000;f.submit(1);f.now=1000;f.poll();assert(f.attempts==1);f.submit(2);f.now=6000;f.poll();assert((f.delivered==std::vector<unsigned>{1,2}));assert(f.q.stats.recovered==1&&f.finished.size()==2);f.poll();assert(f.delivered.size()==2);}
    // Bound a persistent outage; never replay expired audio after connectivity returns.
    {Fixture f;f.unblock=200000;f.submit(1);f.now=120000;f.poll();assert(f.q.stats.expired==1&&f.finished.size()==1&&!f.finished[0].second);f.now=220000;f.poll();assert(f.delivered.empty());}
    {Fixture f;f.error=EINVAL;f.unblock=200000;f.submit(1);assert(f.q.queued()==0&&f.attempts==1&&!f.finished[0].second);}
    {Fixture f;f.unblock=200000;for(int n=0;n<9;n++)f.submit(n);assert(f.q.queued()==8&&f.q.stats.full==1);f.q.cancel(f.finish());assert(f.q.queued()==0&&f.q.stats.cancelled==8&&f.finished.size()==9);}
    // Timer wrap is unsigned elapsed time, not an absolute deadline comparison.
    {Fixture f;f.now=0xffff0000u;f.unblock=0xffffffffu;f.submit(1);f.now=static_cast<uint32_t>(0xffff0000u+120000u);f.poll();assert(f.q.stats.expired==1&&f.delivered.empty());}
    // Pauses leave one retry interval before the deadline, with a continuous 50-fps source.
    for(unsigned pause=1000;pause<=118000;pause+=1000){
        Fixture f;f.unblock=pause;
        for(f.now=0;f.now<300000;f.now+=1000){if(f.now%20000==0)f.submit(f.now/20000);f.poll();}
        assert(f.finished.size()==15&&f.delivered.size()==15&&f.q.stats.expired==0&&f.q.stats.full==0);
        for(unsigned n=0;n<15;n++)assert(f.delivered[n]==n&&f.finished[n].second);
    }
    std::cout<<"retry94: immediate, FIFO, refused-only retry, fatal error, deadline, capacity, cancellation, wrap and 118 pauses passed\n";
}
