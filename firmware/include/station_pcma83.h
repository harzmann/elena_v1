#pragma once
// Copyright (c) 2026 Joerg Harzmann. Bounded PCMA station media, 20 ms per frame.
#include "lab_core.h"
namespace station83 {
#ifdef ELENA_STATION_PCM256
constexpr unsigned AudioBytes=lab::INTERNAL_FRAME*2,PayloadBytes=AudioBytes+2;
constexpr const char* CodecName="PCM16";
class Codec {
public:
    void reset(){}
    void encode(const int16_t* pcm,uint16_t,uint8_t* out){for(unsigned n=0;n<lab::INTERNAL_FRAME;n++)lab::put16(out+2*n,uint16_t(pcm[n]));}
    void decode(const uint8_t* in,uint16_t,int16_t* pcm){for(unsigned n=0;n<lab::INTERNAL_FRAME;n++)pcm[n]=int16_t(lab::get16(in+2*n));}
};
static_assert(AudioBytes*8*50==256000,"PCM station payload must be 256 kbit/s");
#else
constexpr const char* CodecName="PCMA";
constexpr unsigned AudioBytes=lab::FRAME;
#ifdef ELENA_STATION_TIMELINE106
constexpr unsigned MetadataBytes=10;
#else
constexpr unsigned MetadataBytes=2;
#endif
constexpr unsigned PayloadBytes=AudioBytes+MetadataBytes;
// I2S and echo cancellation remain at 16 kHz. Each direction has its own
// persistent rate converter; an epoch change discards the previous call history.
class Codec {
    lab::Resampler down_,up_;
    uint16_t txEpoch_=0,rxEpoch_=0;bool txValid_=false,rxValid_=false;
public:
    void reset(){down_.reset();up_.reset();txValid_=rxValid_=false;}
    void encode(const int16_t* pcm,uint16_t epoch,uint8_t* out){
        if(!txValid_||txEpoch_!=epoch){down_.reset();txEpoch_=epoch;txValid_=true;}
        int16_t narrow[lab::FRAME];down_.down(pcm,narrow);
        for(unsigned i=0;i<AudioBytes;i++)out[i]=lab::alaw(narrow[i]);
    }
    void decode(const uint8_t* in,uint16_t epoch,int16_t* pcm){
        if(!rxValid_||rxEpoch_!=epoch){up_.reset();rxEpoch_=epoch;rxValid_=true;}
        int16_t narrow[lab::FRAME];for(unsigned i=0;i<AudioBytes;i++)narrow[i]=lab::unalaw(in[i]);
        up_.up(narrow,pcm);
    }
};
static_assert(AudioBytes*8*50==64000,"Station voice payload must be 64 kbit/s");
#endif
}
