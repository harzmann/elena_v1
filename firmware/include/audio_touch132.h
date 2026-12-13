#pragma once
#include <Arduino.h>
#include <driver/i2s.h>
#include "station_link.h"
#include "device_config.h"
#include "touch_board.h"
#include "es8311.h"
namespace audio07 {
inline QueueHandle_t micQueue=nullptr,playQueue=nullptr;
inline volatile bool speakerEnabled=false;
inline volatile uint32_t micRms=0,rxErrors=0,txErrors=0,micDrops=0,playDrops=0;
inline bool ready=false;inline device::Config cfg;inline es8311_handle_t codec=nullptr;
inline void receiveTask(void*){
    int32_t raw[640];link07::AudioFrame f;size_t bytes;
    for(;;){
        auto e=i2s_read(I2S_NUM_0,raw,sizeof(raw),&bytes,pdMS_TO_TICKS(200));
        if(e!=ESP_OK||bytes!=sizeof(raw)){rxErrors++;vTaskDelay(1);continue;}
        double energy=0;for(int i=0;i<320;i++){float v=float(raw[2*i+cfg.mic_slot]>>16)*cfg.mic_gain;f.data[i]=lab::clip(v);energy+=double(f.data[i])*f.data[i];}micRms=sqrt(energy/320);
        if(xQueueSend(micQueue,&f,0)!=pdTRUE){link07::AudioFrame discard;xQueueReceive(micQueue,&discard,0);xQueueSend(micQueue,&f,0);micDrops++;}
    }
}
inline void transmitTask(void*){
    int32_t raw[640];link07::AudioFrame f;size_t bytes;bool warm=false;unsigned fill=0;
    for(;;){
        if(!speakerEnabled){while(xQueueReceive(playQueue,&f,0)==pdTRUE){};memset(&f,0,sizeof(f));warm=false;fill=0;}
        else{if(!warm&&uxQueueMessagesWaiting(playQueue)>=2)warm=true;if(!warm||xQueueReceive(playQueue,&f,0)!=pdTRUE){memset(&f,0,sizeof(f));if(++fill>5)warm=false;}else fill=0;}
        for(int i=0;i<320;i++){int32_t v=int32_t(lab::clip(f.data[i]*cfg.speaker_gain))*65536;raw[2*i]=raw[2*i+1]=v;}
        auto e=i2s_write(I2S_NUM_0,raw,sizeof(raw),&bytes,pdMS_TO_TICKS(100));if(e!=ESP_OK||bytes!=sizeof(raw)){txErrors++;vTaskDelay(1);}
    }
}
inline bool begin(const device::Config& c){
    cfg=c;pinMode(16,OUTPUT);digitalWrite(16,HIGH);pinMode(46,OUTPUT);digitalWrite(46,LOW);
    micQueue=xQueueCreate(5,sizeof(link07::AudioFrame));playQueue=xQueueCreate(5,sizeof(link07::AudioFrame));if(!micQueue||!playQueue)return false;
    i2s_config_t conf={};conf.mode=i2s_mode_t(I2S_MODE_MASTER|I2S_MODE_TX|I2S_MODE_RX);conf.sample_rate=16000;conf.bits_per_sample=I2S_BITS_PER_SAMPLE_32BIT;conf.channel_format=I2S_CHANNEL_FMT_RIGHT_LEFT;conf.communication_format=I2S_COMM_FORMAT_STAND_I2S;conf.intr_alloc_flags=ESP_INTR_FLAG_LEVEL1;conf.dma_buf_count=6;conf.dma_buf_len=320;conf.use_apll=true;conf.fixed_mclk=4096000;conf.mclk_multiple=I2S_MCLK_MULTIPLE_256;conf.tx_desc_auto_clear=true;
    if(i2s_driver_install(I2S_NUM_0,&conf,0,nullptr)!=ESP_OK)return false;
    i2s_pin_config_t p={};p.mck_io_num=38;p.bck_io_num=39;p.ws_io_num=41;p.data_out_num=42;p.data_in_num=40;
    if(i2s_set_pin(I2S_NUM_0,&p)!=ESP_OK)return false;i2s_zero_dma_buffer(I2S_NUM_0);
    {board08::Lock lock;if(!lock.ok)return false;codec=es8311_create(I2C_NUM_0,0x18);if(!codec)return false;
        es8311_clock_config_t clk={};clk.mclk_from_mclk_pin=true;clk.mclk_frequency=4096000;clk.sample_frequency=16000;
        if(es8311_init(codec,&clk,ES8311_RESOLUTION_32,ES8311_RESOLUTION_32)!=ESP_OK||es8311_microphone_config(codec,false)!=ESP_OK||es8311_microphone_gain_set(codec,ES8311_MIC_GAIN_6DB)!=ESP_OK||es8311_voice_volume_set(codec,75,nullptr)!=ESP_OK)return false;
    }
    ready=true;xTaskCreatePinnedToCore(receiveTask,"codec_rx",6144,nullptr,3,nullptr,1);xTaskCreatePinnedToCore(transmitTask,"codec_tx",6144,nullptr,4,nullptr,1);return true;
}
inline void push(const link07::AudioFrame& f){if(!playQueue)return;if(xQueueSend(playQueue,&f,0)!=pdTRUE){link07::AudioFrame old;xQueueReceive(playQueue,&old,0);xQueueSend(playQueue,&f,0);playDrops++;}}
inline void enable(bool v){speakerEnabled=v&&ready;digitalWrite(46,speakerEnabled?HIGH:LOW);}
}
