// Copyright (c) 2026 Joerg Harzmann. Functional PCMA media and format tests.
#include "station_pcma83.h"
#include "station_protocol.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cstdlib>
// Keep runtime checks active with NDEBUG, including state-changing expressions.
static void require83(bool okay,const char* expression,int line){if(!okay){std::fprintf(stderr,"CHECK failed line %d: %s\n",line,expression);std::exit(1);}}
#undef assert
#define assert(expression) require83(bool(expression),#expression,__LINE__)
int main(){
    static_assert(station83::AudioBytes==160 && wire09::Payload==162 && wire09::Maximum==202);
    station83::Codec codec,fresh;int16_t in[320],decoded[320],first[320],epochFirst[320];uint8_t payload[160],initial[160],reset[160];
    for(int i=0;i<320;i++)in[i]=int16_t(8000*std::sin(2*3.141592653589793*1000*i/16000));
    codec.encode(in,7,initial);codec.decode(initial,7,first);
    double energy=0,sourceEnergy=0;
    for(int frame=0;frame<9000;frame++){
        codec.encode(in,7,payload);codec.decode(payload,7,decoded);
        for(int i=0;i<320;i++){energy+=double(decoded[i])*decoded[i];sourceEnergy+=double(in[i])*in[i];}
    }
    double ratio=std::sqrt(energy/sourceEnergy);assert(ratio>.8 && ratio<1.2);
    codec.encode(in,8,reset);assert(!std::memcmp(reset,initial,160));codec.decode(initial,8,epochFirst);assert(!std::memcmp(first,epochFirst,sizeof(first)));
    codec.encode(in,8,payload);codec.reset();codec.encode(in,8,reset);assert(!std::memcmp(reset,initial,160));
    codec.decode(initial,8,decoded);assert(!std::memcmp(first,decoded,sizeof(first)));
    // Envelope round trip is a functional framing fixture, independent of production HMAC.
    auto sign=[](const uint8_t*,size_t,uint8_t* out){std::memset(out,0,32);return true;};
    wire09::Packet tx,rx;tx.type=5;tx.role=1;tx.boot=10;tx.session=20;tx.seq=30;tx.size=162;
    lab::put16(tx.data,8);std::memcpy(tx.data+2,initial,160);uint8_t wire[wire09::Maximum];
    assert(wire09::encode(tx,wire,sizeof(wire),sign)==202 && wire[4]==3);
    assert(wire09::decode(wire,sizeof(wire),rx,sign)==wire09::Error::None && rx.size==162 && !std::memcmp(tx.data,rx.data,162));
    wire[4]=2;assert(wire09::decode(wire,sizeof(wire),rx,sign)==wire09::Error::Format);
    tx.size=642;assert(wire09::encode(tx,wire,sizeof(wire),sign)==0);
    unsigned previous=0;assert(wire09::accept(10,20,30,10,20,previous));assert(!wire09::accept(10,20,30,10,20,previous));
    std::printf("PCMA83 PASS: 9000 frames, 64kbit/s, 202-byte authenticated-envelope layout, RMS ratio %.4f, epoch/session resets, legacy-format rejection\n",ratio);
}
