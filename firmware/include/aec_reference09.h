#pragma once
#include <stdint.h>
#include <stddef.h>
namespace aec09 {
// External locking is supplied by the IDF ISR/task caller. Sample positions
// follow the completed DAC DMA descriptors, including actual digital silence.
struct Reference {
    int16_t samples[8192]={};uint32_t count=0;
    __attribute__((always_inline)) inline void append(const int32_t* stereo,size_t n,bool audible){
        for(size_t i=0;i<n;i++)samples[(count+i)&8191]=audible?int16_t(stereo[2*i]>>16):0;
        count+=n;
    }
    // 0 wait for actual playback, -1 overwritten, 1 complete reference.
    int read(uint32_t first,int16_t* out,size_t n)const{
        if(n>8192)return -1;
        if(int32_t(count-(first+uint32_t(n)))<0)return 0;
        if(uint32_t(count-first)>8192)return -1;
        for(size_t i=0;i<n;i++)out[i]=samples[(first+i)&8191];return 1;
    }
};
}
