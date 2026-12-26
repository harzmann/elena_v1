// Copyright (c) 2026 Joerg Harzmann. Espressif AEC backend with synchronous microphone/DAC reference sampling.
#include "aec_source103.h"
#include "aec_backend103.h"
#include "esp_codec_dev.h"
#include "esp_timer.h"
#include <atomic>
#include <new>
#include <cstring>
#include <cstdio>
#include <cmath>
#include <algorithm>
namespace {
struct Source {
    esp_capture_audio_src_if_t base{};
    esp_codec_dev_handle_t codec=nullptr;
    aec103::Backend aec;
    std::atomic<bool> running{false},aborted{false},fault{false};
    std::atomic<uint32_t> chunks{0},errors{0},maxWork{0},micRms{0},refRms{0};
    int16_t *raw=nullptr; unsigned used=0;uint64_t samples=0;bool initialized=false;
};
Source *instance=nullptr;
Source *self(esp_capture_audio_src_if_t *h){return reinterpret_cast<Source*>(h);}
esp_capture_err_t open(esp_capture_audio_src_if_t *h){return self(h)->codec?ESP_CAPTURE_ERR_OK:ESP_CAPTURE_ERR_INVALID_ARG;}
esp_capture_err_t codecs(esp_capture_audio_src_if_t*,const esp_capture_format_id_t **out,uint8_t *count){static const esp_capture_format_id_t formats[]={ESP_CAPTURE_FMT_ID_PCM};*out=formats;*count=1;return ESP_CAPTURE_ERR_OK;}
esp_capture_err_t fixed(esp_capture_audio_src_if_t *h,const esp_capture_audio_info_t *caps){
    if(self(h)->running||!caps||caps->format_id!=ESP_CAPTURE_FMT_ID_PCM||caps->sample_rate!=16000)return ESP_CAPTURE_ERR_NOT_SUPPORTED;
    return ESP_CAPTURE_ERR_OK;
}
esp_capture_err_t negotiate(esp_capture_audio_src_if_t*,esp_capture_audio_info_t *in,esp_capture_audio_info_t *out){
    if(in->format_id!=ESP_CAPTURE_FMT_ID_PCM)return ESP_CAPTURE_ERR_NOT_SUPPORTED;
    *out=*in;out->sample_rate=16000;out->channel=1;out->bits_per_sample=16;return ESP_CAPTURE_ERR_OK;
}
esp_capture_err_t start(esp_capture_audio_src_if_t *h){
    auto *s=self(h);if(s->running)return ESP_CAPTURE_ERR_INVALID_STATE;
    if(!s->initialized){
        if(!s->aec.begin()){s->fault=true;return ESP_CAPTURE_ERR_NO_MEM;}
        s->raw=static_cast<int16_t*>(heap_caps_aligned_alloc(16,s->aec.size*4,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));
        if(!s->raw){s->fault=true;return ESP_CAPTURE_ERR_NO_MEM;}s->initialized=true;
        printf("AEC103_ALLOC {\"state_internal_delta\":%d,\"state_psram_delta\":%d,\"explicit_internal_pcm_bytes\":%d}\n",s->aec.internalStateBytes,s->aec.externalStateBytes,s->aec.size*10);
    }
    esp_codec_dev_sample_info_t fmt={};fmt.sample_rate=16000;fmt.bits_per_sample=16;fmt.channel=2;fmt.channel_mask=3;
    if(esp_codec_dev_open(s->codec,&fmt)!=ESP_CODEC_DEV_OK){s->fault=true;s->errors++;return ESP_CAPTURE_ERR_INTERNAL;}
    s->used=s->aec.size;s->samples=0;s->aborted=false;s->fault=false;s->chunks=0;s->running=true;return ESP_CAPTURE_ERR_OK;
}
esp_capture_err_t read(esp_capture_audio_src_if_t *h,esp_capture_stream_frame_t *frame){
    auto *s=self(h);if(!s->running||s->aborted||!frame||frame->size%2)return ESP_CAPTURE_ERR_INVALID_STATE;
    frame->pts=s->samples*1000u/16000u;size_t left=frame->size;uint8_t *dest=frame->data;
    while(left&&!s->aborted){
        if(s->used==unsigned(s->aec.size)){
            if(esp_codec_dev_read(s->codec,s->raw,s->aec.size*4)!=ESP_CODEC_DEV_OK){s->errors++;s->fault=true;return ESP_CAPTURE_ERR_INTERNAL;}
            uint64_t me=0,re=0;
            for(int i=0;i<s->aec.size;i++){s->aec.mic[i]=s->raw[2*i];s->aec.ref[i]=s->raw[2*i+1];me+=int64_t(s->aec.mic[i])*s->aec.mic[i];re+=int64_t(s->aec.ref[i])*s->aec.ref[i];}
            s->micRms=uint32_t(sqrt(double(me)/s->aec.size));s->refRms=uint32_t(sqrt(double(re)/s->aec.size));
            uint32_t at=esp_timer_get_time();s->aec.process();uint32_t work=uint32_t(esp_timer_get_time())-at;
            if(work>s->maxWork.load())s->maxWork=work;s->chunks++;s->used=0;
        }
        size_t count=std::min(left/2,size_t(s->aec.size-s->used));memcpy(dest,s->aec.out+s->used,count*2);
        s->used+=count;s->samples+=count;dest+=count*2;left-=count*2;
    }
    return left?ESP_CAPTURE_ERR_NOT_SUPPORTED:ESP_CAPTURE_ERR_OK;
}
esp_capture_err_t abort(esp_capture_audio_src_if_t *h){self(h)->aborted=true;return ESP_CAPTURE_ERR_OK;}
esp_capture_err_t stop(esp_capture_audio_src_if_t *h){auto*s=self(h);s->aborted=true;s->running=false;return esp_codec_dev_close(s->codec)==ESP_CODEC_DEV_OK?ESP_CAPTURE_ERR_OK:ESP_CAPTURE_ERR_INTERNAL;}
esp_capture_err_t close(esp_capture_audio_src_if_t*){return ESP_CAPTURE_ERR_OK;}
}
extern "C" esp_capture_audio_src_if_t *elena_aec103_create(void *codec){
    if(instance||!codec)return nullptr;
    void *memory=heap_caps_calloc(1,sizeof(Source),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(!memory)return nullptr;
    auto*s=new(memory) Source;s->codec=codec;s->base.open=open;s->base.get_support_codecs=codecs;s->base.set_fixed_caps=fixed;
    s->base.negotiate_caps=negotiate;s->base.start=start;s->base.read_frame=read;s->base.abort=abort;s->base.stop=stop;s->base.close=close;
    instance=s;return &s->base;
}
extern "C" void elena_aec103_destroy(esp_capture_audio_src_if_t *src){if(!src)return;auto*s=self(src);if(s->running)stop(src);heap_caps_free(s->raw);instance=nullptr;s->~Source();heap_caps_free(s);}
extern "C" int elena_aec103_ready(){auto*s=instance;return s&&s->running&&!s->fault&&s->chunks>=1;}
extern "C" void elena_aec103_report(){auto*s=instance;printf("AEC103 {\"ready\":%d,\"chunks\":%lu,\"errors\":%lu,\"max_work_us\":%lu,\"mic_rms\":%lu,\"reference_rms\":%lu,\"rate\":16000,\"layout\":\"MR\"}\n",elena_aec103_ready(),s?(unsigned long)s->chunks.load():0,s?(unsigned long)s->errors.load():0,s?(unsigned long)s->maxWork.load():0,s?(unsigned long)s->micRms.load():0,s?(unsigned long)s->refRms.load():0);}
