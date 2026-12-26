#pragma once
#include <Arduino.h>
#include <driver/i2s_std.h>
#include <freertos/idf_additions.h>
#include <esp_heap_caps.h>
#include "station_link.h"
#include "device_config.h"
#include "touch_board.h"
#include "es8311.h"
#include "aec_backend09.h"
#include "aec_reference09.h"
#include "playback_timing27.h"
#include "playback_reserve88.h"
#include <atomic>
#ifdef ELENA_STATION_TIMELINE106
#include "audio_timeline106.h"
#endif
namespace audio07 {
#ifdef ELENA_STATION_TIMELINE106
inline timeline106::Buffer* timeline=nullptr;
inline portMUX_TYPE timelineMux=portMUX_INITIALIZER_UNLOCKED;
inline uint32_t sourceFrame=0,maxPlcUs=0;

#endif
inline portMUX_TYPE timingMux=portMUX_INITIALIZER_UNLOCKED;
inline playback27::Timing playbackTiming;
inline std::atomic<uint8_t> playbackReserveFrames{17};
inline void loopTiming(){uint32_t at=micros();portENTER_CRITICAL(&timingMux);playbackTiming.loop(at);portEXIT_CRITICAL(&timingMux);}
inline void workTiming(playback27::Work kind,uint32_t started){uint32_t at=micros();portENTER_CRITICAL(&timingMux);playbackTiming.work(at,kind,at-started);portEXIT_CRITICAL(&timingMux);}
// Copyright (c) 2026 Joerg Harzmann. Absorb measured <=179-ms WLAN bursts without discarding delivered speech.
// The extended playout profile adds external burst headroom; DMA/reference storage stays internal.
inline constexpr unsigned PlaybackCapacity=32;
struct PlaybackItem {link07::AudioFrame frame;uint32_t queuedUs=0;};
inline StaticQueue_t playbackControl={};inline uint8_t* playbackStorage=nullptr;
inline unsigned playbackCapacity=PlaybackCapacity;inline bool playbackExternal=false;
inline QueueHandle_t micQueue=nullptr,playQueue=nullptr;
inline volatile bool speakerEnabled=false;
inline volatile uint32_t micRms=0,rxErrors=0,txErrors=0,micDrops=0,playDrops=0,aecFrames=0;
inline volatile bool ready=false;inline device::Config cfg;inline es8311_handle_t codec=nullptr;
inline i2s_chan_handle_t tx=nullptr,rx=nullptr;
inline aec09::Backend aec;inline volatile bool aecHealthy=false;
inline volatile uint8_t aecFault=0; // 1 init, 2 RX, 3 TX, 4 reference, 5 DMA
inline volatile uint16_t contextEpoch=0;inline volatile bool fullContext=false;
inline volatile uint32_t muteUntil=0;
inline portMUX_TYPE refMux=portMUX_INITIALIZER_UNLOCKED;
inline DRAM_ATTR aec09::Reference references;
inline void fault(uint8_t reason){aecHealthy=false;aecFault=reason;}
inline bool aecReady(){return cfg.aec_enabled&&aecHealthy&&aecFrames>=20;}
inline bool contextReady(){return int32_t(millis()-muteUntil)>=0;}
#ifdef ELENA_STATION_TIMELINE106
inline void pushEncoded(const uint8_t* b){
    if(!timeline||!contextReady())return;
    uint32_t frame=lab::get32(b+2),stamp=lab::get32(b+6),at=micros();
    portENTER_CRITICAL(&timelineMux);bool ok=timeline->push(frame,stamp,b+10,at);unsigned queued=timeline->queued();portEXIT_CRITICAL(&timelineMux);
    portENTER_CRITICAL(&timingMux);playbackTiming.arrival(at,queued,!ok);portEXIT_CRITICAL(&timingMux);
}
#endif
inline void setContext(bool full,uint16_t epoch){
    if(contextEpoch==epoch&&fullContext==full)return;
    contextEpoch=epoch;fullContext=full;speakerEnabled=false;digitalWrite(46,LOW);
    #ifdef ELENA_STATION_TIMELINE106
    portENTER_CRITICAL(&timelineMux);if(timeline)timeline->reset();portEXIT_CRITICAL(&timelineMux);
#endif
    muteUntil=millis()+160; // Drain 6 x 20ms TX descriptors before acknowledging.
    if(micQueue)xQueueReset(micQueue);if(playQueue)xQueueReset(playQueue);
    portENTER_CRITICAL(&timingMux);playbackTiming.context(epoch);portEXIT_CRITICAL(&timingMux);
}
bool IRAM_ATTR sent(i2s_chan_handle_t,i2s_event_data_t* e,void*){
    auto p=(const int32_t*)e->dma_buf;size_t n=e->size/8;
    bool audible=speakerEnabled;
    portENTER_CRITICAL_ISR(&refMux);
    references.append(p,n,audible);portEXIT_CRITICAL_ISR(&refMux);return false;
}
bool IRAM_ATTR overflow(i2s_chan_handle_t,i2s_event_data_t*,void*){aecHealthy=false;aecFault=5;return false;}
inline bool reference(uint32_t first,int16_t* out){
    uint32_t deadline=millis()+130;
    while(true){
        portENTER_CRITICAL(&refMux);int result=references.read(first,out,320);
        portEXIT_CRITICAL(&refMux);
        if(result<0)return false;if(result>0)return true;
        if(int32_t(millis()-deadline)>=0)return false;vTaskDelay(1);
    }
}
inline void enqueue(link07::AudioFrame& f){
#ifdef ELENA_STATION_TIMELINE106
    f.audioFrame=sourceFrame++;f.audioStamp=f.audioFrame*160u;
#endif
    if(xQueueSend(micQueue,&f,0)!=pdTRUE){link07::AudioFrame old;xQueueReceive(micQueue,&old,0);xQueueSend(micQueue,&f,0);micDrops++;}
}
inline void receiveTask(void*){
    int32_t raw[640];int16_t mic[320],ref[320];link07::AudioFrame f={};
    uint32_t cursor=0;unsigned chunk=0,packed=0;uint16_t processingEpoch=0;
    for(;;){
        size_t bytes=0;uint16_t epoch=contextEpoch;
        auto e=i2s_channel_read(rx,raw,sizeof(raw),&bytes,200);
        if(e!=ESP_OK||bytes!=sizeof(raw)){rxErrors++;fault(2);vTaskDelay(1);continue;}
        // Keep the RX sample timeline while clocks run during codec setup.
        if(!ready){cursor+=320;continue;}
        double energy=0;for(int i=0;i<320;i++){mic[i]=raw[2*i+cfg.mic_slot]>>16;energy+=double(mic[i])*mic[i];}micRms=sqrt(energy/320);
        bool use=cfg.aec_enabled&&aecHealthy;
        if(use&&!reference(cursor+16*cfg.aec_ref_lead_ms,ref)){fault(4);use=false;}
        cursor+=320;
        if(processingEpoch!=epoch){processingEpoch=epoch;chunk=packed=0;}
        if(fullContext&&!use)continue; // Never advertise/send an unprocessed full-duplex mic.
        if(!use){for(int i=0;i<320;i++)f.data[i]=lab::clip(mic[i]*cfg.mic_gain);f.epoch=epoch;enqueue(f);continue;}
        for(int i=0;i<320;i++){
            aec.mic[chunk]=mic[i];aec.ref[chunk]=ref[i];
            if(++chunk==unsigned(aec.size)){
                uint32_t workAt=micros();aec.process();workTiming(playback27::Aec,workAt);aecFrames++;chunk=0;
                for(int j=0;j<aec.size;j++){
                    f.data[packed++]=lab::clip(aec.out[j]*cfg.mic_gain);
                    if(packed==320){double energy=0;for(auto v:f.data)energy+=double(v)*v;micRms=sqrt(energy/320);f.epoch=epoch;enqueue(f);packed=0;}
                }
            }
        }
    }
}
inline void transmitTask(void*){
    int32_t raw[640];link07::AudioFrame f={};
    playback88::Reserve reserve;PlaybackItem item={};
#ifdef ELENA_STATION_TIMELINE106
    lab::Resampler timelineUp;uint16_t lastTimelineEpoch=0;
#endif
    for(;;){
        bool enabled=speakerEnabled&&contextReady();
#ifdef ELENA_STATION_TIMELINE106
        uint32_t at=micros();uint8_t target=fullContext?playbackReserveFrames.load(std::memory_order_relaxed):0;
        int16_t narrow[160]={};portENTER_CRITICAL(&timelineMux);uint8_t queued=timeline->queued();
        bool take=reserve.consume(enabled,contextEpoch,queued,target,at),prefilling=enabled&&!take;
        bool received=false;if(enabled&&take)received=timeline->take(narrow,at);portEXIT_CRITICAL(&timelineMux);
        uint32_t work=micros()-at;if(work>maxPlcUs)maxPlcUs=work;
        if(lastTimelineEpoch!=contextEpoch){timelineUp.reset();lastTimelineEpoch=contextEpoch;}
        bool epochOK=enabled&&take;if(epochOK)timelineUp.up(narrow,f.data);
        portENTER_CRITICAL(&timingMux);if(reserve.started)playbackTiming.prefillStart(at,target,reserve.delayUs);playbackTiming.codec(at,queued,enabled,received,true,prefilling);if(received)playbackTiming.residence(timeline->lastResidenceUs);portEXIT_CRITICAL(&timingMux);
#else
        uint8_t queued=uxQueueMessagesWaiting(playQueue);
        uint32_t at=micros();uint8_t target=fullContext?playbackReserveFrames.load(std::memory_order_relaxed):0;
        bool take=reserve.consume(enabled,contextEpoch,queued,target,at),prefilling=enabled&&!take;
        bool received=enabled&&take&&xQueueReceive(playQueue,&item,0)==pdTRUE;
        uint32_t consumedAt=micros();if(received)f=item.frame;
        bool epochOK=received&&f.epoch==contextEpoch;
        portENTER_CRITICAL(&timingMux);if(reserve.started)playbackTiming.prefillStart(at,target,reserve.delayUs);playbackTiming.codec(at,queued,enabled,received,epochOK,prefilling);if(epochOK)playbackTiming.residence(consumedAt-item.queuedUs);portEXIT_CRITICAL(&timingMux);
#endif
        if(!epochOK)memset(&f,0,sizeof(f));
        for(int i=0;i<320;i++){int32_t v=int32_t(lab::clip(f.data[i]*cfg.speaker_gain))*65536;raw[2*i]=raw[2*i+1]=v;}
        uint32_t writeAt=micros();size_t bytes=0;auto e=i2s_channel_write(tx,raw,sizeof(raw),&bytes,100);
        uint32_t done=micros();portENTER_CRITICAL(&timingMux);playbackTiming.write(done,done-writeAt);portEXIT_CRITICAL(&timingMux);
        if(e!=ESP_OK||bytes!=sizeof(raw)){txErrors++;fault(3);vTaskDelay(1);}
    }
}
inline bool begin(const device::Config& c){
#ifdef ELENA_STATION_TIMELINE106
    void* memory=heap_caps_malloc(sizeof(timeline106::Buffer),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(!memory)return false;timeline=new(memory) timeline106::Buffer;timeline->reset();
#endif
    cfg=c;pinMode(16,OUTPUT);digitalWrite(16,HIGH);pinMode(46,OUTPUT);digitalWrite(46,LOW);
    micQueue=xQueueCreate(5,sizeof(link07::AudioFrame));
    playbackStorage=static_cast<uint8_t*>(heap_caps_malloc(PlaybackCapacity*sizeof(PlaybackItem),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));playbackExternal=playbackStorage!=nullptr;
    if(!playbackStorage){playbackCapacity=16;playbackReserveFrames=9;playbackStorage=static_cast<uint8_t*>(heap_caps_malloc(playbackCapacity*sizeof(PlaybackItem),MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));}
    if(playbackStorage)playQueue=xQueueCreateStatic(playbackCapacity,sizeof(PlaybackItem),playbackStorage,&playbackControl);
    if(!micQueue||!playQueue)return false;
    if(cfg.aec_enabled){aecHealthy=aec.begin();if(!aecHealthy)aecFault=1;}
    i2s_chan_config_t channel=I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0,I2S_ROLE_MASTER);
    channel.dma_desc_num=6;channel.dma_frame_num=320;channel.auto_clear_after_cb=true;
    if(i2s_new_channel(&channel,&tx,&rx)!=ESP_OK)return false;
    i2s_std_config_t stdc={};stdc.clk_cfg=I2S_STD_CLK_DEFAULT_CONFIG(16000);
    stdc.clk_cfg.mclk_multiple=I2S_MCLK_MULTIPLE_256;
    stdc.slot_cfg=I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT,I2S_SLOT_MODE_STEREO);
    stdc.gpio_cfg.mclk=GPIO_NUM_38;stdc.gpio_cfg.bclk=GPIO_NUM_39;stdc.gpio_cfg.ws=GPIO_NUM_41;stdc.gpio_cfg.dout=GPIO_NUM_42;stdc.gpio_cfg.din=GPIO_NUM_40;
    if(i2s_channel_init_std_mode(tx,&stdc)!=ESP_OK||i2s_channel_init_std_mode(rx,&stdc)!=ESP_OK)return false;
    i2s_event_callbacks_t tc={};tc.on_sent=sent;i2s_channel_register_event_callback(tx,&tc,nullptr);
    i2s_event_callbacks_t rc={};rc.on_recv_q_ovf=overflow;i2s_channel_register_event_callback(rx,&rc,nullptr);
    // ES8311 reset/configuration requires its MCLK. Start both paired channels
    // and drain RX immediately; ADC data is discarded until codec setup ends.
    if(i2s_channel_enable(tx)!=ESP_OK||i2s_channel_enable(rx)!=ESP_OK)return false;
    if(xTaskCreatePinnedToCore(receiveTask,"aec_rx",12288,nullptr,4,nullptr,1)!=pdPASS||xTaskCreatePinnedToCore(transmitTask,"codec_tx",6144,nullptr,5,nullptr,1)!=pdPASS)return false;
    {board08::Lock lock;if(!lock.ok)return false;codec=es8311_create(I2C_NUM_0,0x18);if(!codec)return false;
        es8311_clock_config_t clk={};clk.mclk_from_mclk_pin=true;clk.mclk_frequency=4096000;clk.sample_frequency=16000;
        if(es8311_init(codec,&clk,ES8311_RESOLUTION_32,ES8311_RESOLUTION_32)!=ESP_OK||es8311_microphone_config(codec,false)!=ESP_OK||es8311_microphone_gain_set(codec,ES8311_MIC_GAIN_6DB)!=ESP_OK||es8311_voice_volume_set(codec,75,nullptr)!=ESP_OK)return false;
    }
    ready=true;return true;
}
inline void push(const link07::AudioFrame& f){if(!playQueue||!contextReady()||f.epoch!=contextEpoch)return;PlaybackItem item{f,micros()};bool dropped=false;if(xQueueSend(playQueue,&item,0)!=pdTRUE){PlaybackItem old;xQueueReceive(playQueue,&old,0);xQueueSend(playQueue,&item,0);playDrops++;dropped=true;}uint8_t queued=uxQueueMessagesWaiting(playQueue);uint32_t at=micros();portENTER_CRITICAL(&timingMux);playbackTiming.arrival(at,queued,dropped);portEXIT_CRITICAL(&timingMux);}
inline void timingJson(JsonObject o){
#ifdef ELENA_STATION_TIMELINE106
    portENTER_CRITICAL(&timelineMux);auto missing=timeline->missing,late=timeline->late,duplicate=timeline->duplicate,overflow=timeline->overflow,invalid=timeline->invalid,concealed=timeline->plc.concealed,muted=timeline->plc.muted;portEXIT_CRITICAL(&timelineMux);
    o["timeline_resyncs"]=timeline->resync;o["timeline_late_resyncs"]=timeline->lateResyncs;o["timeline_max_late_shift_frames"]=timeline->maxLateShiftFrames;o["timeline_stale_rejected"]=timeline->staleRejected;o["timeline_late_shift_frames"]=timeline->currentLateShiftFrames;o["timeline_max_total_late_shift_frames"]=timeline->maxTotalLateShiftFrames;
    o["timeline_missing"]=missing;o["timeline_late"]=late;o["timeline_duplicate"]=duplicate;o["timeline_overflow"]=overflow;o["timeline_invalid"]=invalid;o["plc_frames"]=concealed;o["plc_muted_frames"]=muted;o["plc_max_work_us"]=maxPlcUs;
#endif
    portENTER_CRITICAL(&timingMux);auto s=playbackTiming.s;portEXIT_CRITICAL(&timingMux);
    o["queued"]=playQueue?uxQueueMessagesWaiting(playQueue):0;o["capacity_frames"]=playbackCapacity;o["payload_external"]=playbackExternal;o["payload_bytes"]=playbackCapacity*sizeof(PlaybackItem);o["speaker_enabled"]=speakerEnabled;o["context_ready"]=contextReady();o["aec_chunk_samples"]=aec.size;
    o["wait_count"]=s.waitCount;o["wait_avg_us"]=s.waitCount?uint32_t(s.waitTotalUs/s.waitCount):0;o["wait_max_us"]=s.waitMaxUs;o["wait_min_us"]=s.waitCount?s.waitMinUs:0;
    o["received"]=s.received;o["played"]=s.played;o["empty"]=s.empty;o["epoch_discarded"]=s.discardedEpoch;o["writes"]=s.writes;
    o["max_arrival_gap_us"]=s.maxArrivalGapUs;o["max_codec_gap_us"]=s.maxCodecGapUs;o["max_write_us"]=s.maxWriteUs;o["max_loop_gap_us"]=s.maxLoopGapUs;o["max_queued"]=s.maxQueued;o["events"]=s.events;
    auto work=o.createNestedObject("work_max_us");const char* names[]={"aec","usb","touch","receive","transmit"};
    for(unsigned i=0;i<playback27::WorkCount;i++)work[names[i]]=s.maxWorkUs[i];
    o["prefill_frames"]=playbackReserveFrames.load(std::memory_order_relaxed);o["prefill_full_duplex_only"]=true;o["prefill_wait_frames"]=s.prefillWaitFrames;o["prefill_starts"]=s.prefillStarts;o["max_prefill_us"]=s.maxPrefillUs;
}
inline void timingEvents(JsonObject o,unsigned offset,unsigned limit){
    playback27::Event events[16];unsigned total,count,generation;limit=std::min(limit,16u);
    portENTER_CRITICAL(&timingMux);total=playbackTiming.size();generation=playbackTiming.s.events;offset=std::min(offset,total);count=std::min(limit,total-offset);
    for(unsigned i=0;i<count;i++)events[i]=playbackTiming.event(offset+i);portEXIT_CRITICAL(&timingMux);
    o["total"]=total;o["generation"]=generation;o["overwritten"]=generation-total;o["next_offset"]=offset+count;
    auto a=o.createNestedArray("events");for(unsigned i=0;i<count;i++){const auto& e=events[i];auto r=a.createNestedArray();r.add(e.us);r.add(e.arrivalGapUs);r.add(e.codecGapUs);r.add(e.epoch);r.add(e.flags);r.add(e.queued);}
}
inline void enable(bool v){speakerEnabled=v&&ready&&contextReady();digitalWrite(46,speakerEnabled?HIGH:LOW);}
}
