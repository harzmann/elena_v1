// Copyright (c) 2026 Joerg Harzmann. Concurrent leases and wrap-safe quiet period.
#include "web_resource26.h"
#include <iostream>
#define CHECK(x) do{if(!(x)){std::cerr<<"CHECK failed "<<__LINE__<<"\n";return 1;}}while(0)
int main(){
    webresource26::Budget b;CHECK(!b.requested(0));CHECK(!b.telemetryHeld.load());
    b.telemetryHeld=true;b.begin(100);CHECK(b.requested(100));CHECK(b.telemetryHeld.load());
    b.begin(120);b.end(140);CHECK(b.requested(5000));
    b.telemetryHeld=false;b.end(5010);CHECK(b.requested(7009));CHECK(!b.requested(7010));
    CHECK(!b.requested(0x80000000u));
    b.begin(0xfffffff0u);b.end(0xfffffff8u);CHECK(b.requested(1000));CHECK(!b.requested(3000));
    std::cout<<"Web leases, telemetry ownership and timer wrap passed\n";
}
