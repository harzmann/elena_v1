// Copyright (c) 2026 Joerg Harzmann. Native SDK adapter derived from the preserved aec_backend09.h API.
#pragma once
#include "esp_aec.h"
#include "esp_heap_caps.h"
namespace aec103 {
class Backend {
    aec_handle_t *handle_=nullptr;
public:
    int size=0;int16_t *mic=nullptr,*ref=nullptr,*out=nullptr;
    int internalStateBytes=0,externalStateBytes=0;
    bool begin(){
        if(heap_caps_get_largest_free_block(MALLOC_CAP_SPIRAM)<1024*1024||heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT)<32768)return false;
        aec_config_t config={};config.sample_rate=16000;config.filter_length=4;
        config.mic_num=config.ref_num=config.out_num=1;config.mode=AEC_MODE_FD_LOW_COST;
        config.nlp_level=AEC_NLP_LEVEL_AGGR;config.caps=MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT;
        unsigned beforeI=heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT),beforeP=heap_caps_get_free_size(MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
        handle_=aec_create_from_config(&config);
        internalStateBytes=int(beforeI)-int(heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));
        externalStateBytes=int(beforeP)-int(heap_caps_get_free_size(MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        if(!handle_)return false;size=aec_get_chunksize(handle_);if(size<=0||size>2048)return false;
        mic=static_cast<int16_t*>(heap_caps_aligned_alloc(16,size*2,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));
        ref=static_cast<int16_t*>(heap_caps_aligned_alloc(16,size*2,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));
        out=static_cast<int16_t*>(heap_caps_aligned_alloc(16,size*2,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));
        return mic&&ref&&out;
    }
    void process(){aec_process(handle_,mic,ref,out);}
    ~Backend(){if(handle_)aec_destroy(handle_);heap_caps_free(mic);heap_caps_free(ref);heap_caps_free(out);}
};
}
