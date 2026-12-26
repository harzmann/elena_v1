// Copyright (c) 2026 Joerg Harzmann. Validate publication and invalid-selection preservation.
#include "../firmware/include/cloud_priority36.h"
#include <cassert>
#include <thread>

int main(){
    priority36::Selection s;
    assert(s.value()==160&&s.generation()==0);
    for(int value:{-1,1,159,161,191,193,256}){
        assert(!s.select(value));assert(s.value()==160&&s.generation()==0);
    }
    assert(s.select(160)&&s.generation()==0);
    assert(s.select(0)&&s.value()==0&&s.generation()==1);
    assert(s.select(160)&&s.value()==160&&s.generation()==2);
    assert(s.select(160)&&s.generation()==2);
    assert(!s.select(255)&&s.value()==160&&s.generation()==2);
    assert(s.select(192)&&s.value()==192&&s.generation()==3);
    // Once an owner observes the published generation, it must also observe
    // its selection. The producer waits for the owner before the next change.
    priority36::Selection shared;std::atomic<unsigned> observed{0};
    std::thread owner([&]{for(unsigned i=1;i<=2000;i++){
        while(shared.generation()<i)std::this_thread::yield();
        assert(shared.value()==(i%2?0:192));observed=i;
    }});
    for(unsigned i=1;i<=2000;i++){
        assert(shared.select(i%2?0:192));
        while(observed.load()<i)std::this_thread::yield();
    }
    owner.join();
}
