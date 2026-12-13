#pragma once
#include <esp_aec.h>
#include <esp_heap_caps.h>
namespace aec09 {
// This exact backend is also built into the UART/QEMU numeric self-test.
class Backend {
    aec_handle_t* h_=nullptr;
public:
    int size=0;int16_t *mic=nullptr,*ref=nullptr,*out=nullptr;
    bool begin(){
        // The vendor create routine uses PSRAM internally. Reject unavailable
        // memory before entering it (also covers a wrong PSRAM board profile).
        if(heap_caps_get_largest_free_block(MALLOC_CAP_SPIRAM)<1024*1024||heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT)<32768)return false;
        h_=aec_create(16000,4,1,AEC_MODE_FD_LOW_COST);
        if(!h_)return false;size=aec_get_chunksize(h_);
        if(size<=0||size>2048)return false;
        mic=(int16_t*)heap_caps_aligned_alloc(16,size*2,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
        ref=(int16_t*)heap_caps_aligned_alloc(16,size*2,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
        out=(int16_t*)heap_caps_aligned_alloc(16,size*2,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
        return mic&&ref&&out;
    }
    void process(){aec_process(h_,mic,ref,out);}
    ~Backend(){if(h_)aec_destroy(h_);heap_caps_free(mic);heap_caps_free(ref);heap_caps_free(out);}
};
}
