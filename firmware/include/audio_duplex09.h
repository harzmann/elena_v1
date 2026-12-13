#pragma once
#include <Arduino.h>
#include <driver/i2s_std.h>
#include "station_link.h"
#include "device_config.h"
#include "touch_board.h"
#include "es8311.h"
#include "aec_backend09.h"
#include "aec_reference09.h"
namespace audio07 {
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
inline void setContext(bool full,uint16_t epoch){
    if(contextEpoch==epoch&&fullContext==full)return;
    contextEpoch=epoch;fullContext=full;speakerEnabled=false;digitalWrite(46,LOW);
    muteUntil=millis()+160; // Drain 6 x 20ms TX descriptors before acknowledging.
    if(micQueue)xQueueReset(micQueue);if(playQueue)xQueueReset(playQueue);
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
                aec.process();aecFrames++;chunk=0;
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
    for(;;){
        bool enabled=speakerEnabled&&contextReady();
        if(!enabled||xQueueReceive(playQueue,&f,0)!=pdTRUE||f.epoch!=contextEpoch)memset(&f,0,sizeof(f));
        for(int i=0;i<320;i++){int32_t v=int32_t(lab::clip(f.data[i]*cfg.speaker_gain))*65536;raw[2*i]=raw[2*i+1]=v;}
        size_t bytes=0;auto e=i2s_channel_write(tx,raw,sizeof(raw),&bytes,100);
        if(e!=ESP_OK||bytes!=sizeof(raw)){txErrors++;fault(3);vTaskDelay(1);}
    }
}
inline bool begin(const device::Config& c){
    cfg=c;pinMode(16,OUTPUT);digitalWrite(16,HIGH);pinMode(46,OUTPUT);digitalWrite(46,LOW);
    micQueue=xQueueCreate(5,sizeof(link07::AudioFrame));playQueue=xQueueCreate(5,sizeof(link07::AudioFrame));if(!micQueue||!playQueue)return false;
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
inline void push(const link07::AudioFrame& f){if(!playQueue||!contextReady()||f.epoch!=contextEpoch)return;if(xQueueSend(playQueue,&f,0)!=pdTRUE){link07::AudioFrame old;xQueueReceive(playQueue,&old,0);xQueueSend(playQueue,&f,0);playDrops++;}}
inline void enable(bool v){speakerEnabled=v&&ready&&contextReady();digitalWrite(46,speakerEnabled?HIGH:LOW);}
}
