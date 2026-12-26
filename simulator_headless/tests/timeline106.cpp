// Copyright (c) 2026 Joerg Harzmann. Sample placement, loss concealment and fresh-call isolation.
#include "../voice/core/audio_timeline106.h"
#include <cassert>
#include <cmath>
#include <iostream>
int main(){
 timeline106::Buffer b;b.reset();uint8_t payload[160];int16_t out[160];
 for(unsigned n=0;n<160;n++)payload[n]=lab::alaw(int16_t(7000*sin(n*6.283185307/40)));
 for(unsigned n=0;n<8;n++){assert(b.push(n,n*160,payload));assert(b.take(out));}
 assert(b.push(10,1600,payload));assert(b.push(9,1440,payload));
 assert(!b.take(out));assert(b.missing==1&&b.plc.concealed==1&&b.queued()==2);
 bool energy=false;for(auto v:out)energy|=v!=0;assert(energy);
 assert(b.take(out));assert(b.take(out));assert(!b.push(9,1440,payload));assert(b.late==1);
 assert(!b.push(11,1700,payload)&&b.invalid==1);
 for(unsigned n=0;n<6;n++)b.take(out);for(auto v:out)assert(v==0);
 b.reset();b.take(out);for(auto v:out)assert(v==0); // No previous call's speech.
 assert(b.push(0xfffffffeu,0xfffffffeu*160u,payload));assert(b.take(out));
 assert(b.push(0xffffffffu,0xffffffffu*160u,payload));assert(b.take(out));
 assert(b.push(0,0,payload));assert(b.take(out));
 assert(b.push(1,160,payload));assert(!b.push(1,160,payload));assert(b.duplicate==1);
 b.reset();for(unsigned n=0;n<32;n++)assert(b.push(n,n*160,payload));assert(!b.push(32,5120,payload));
 for(unsigned n=0;n<32;n++)assert(b.take(out));
 b.reset();assert(b.push(100,16000,payload));assert(b.take(out));
 for(unsigned n=0;n<40;n++)b.take(out);
 assert(!b.push(101,16160,payload));assert(b.staleRejected==1); // No 800-ms backlog replay.
 assert(b.push(141,22560,payload));assert(b.take(out));
 b.reset();assert(b.push(100,16000,payload));assert(b.take(out));
 for(unsigned n=0;n<12;n++)b.take(out);
 assert(b.push(101,16160,payload));assert(b.lateResyncs==1&&b.maxLateShiftFrames==12);assert(b.take(out));
 b.reset();assert(b.push(100,16000,payload));assert(b.take(out));
 for(unsigned n=0;n<100;n++)b.take(out);
 assert(!b.push(101,16160,payload));assert(b.push(201,32160,payload));assert(b.take(out));
 b.reset();assert(b.push(0,0,payload));assert(b.take(out));
 for(unsigned n=0;n<12;n++)b.take(out);
 assert(b.push(1,160,payload));assert(b.currentLateShiftFrames==12);assert(b.take(out));
 for(unsigned n=0;n<8;n++)b.take(out);
 assert(!b.push(2,320,payload));assert(b.currentLateShiftFrames==12&&b.maxTotalLateShiftFrames<=16);
 b.reset();assert(b.currentLateShiftFrames==0);
 std::cout<<"timeline106: exact loss placement, reordered payload slots, PLC energy/fade, duplicates, bounds, wrap and epoch isolation passed\n";
}
