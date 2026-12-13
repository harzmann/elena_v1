#pragma once
#ifdef LAB_DUPLEX_V09
#if NODE_ROLE != 0
#include "audio_duplex09.h"
#endif
#elif defined(LAB_TOUCH_V08)
#include "audio_touch132.h"
#else
#include <Arduino.h>
#include <driver/i2s.h>
#include <driver/gpio.h>
#include "station_link.h"
#include "device_config.h"

namespace audio07 {
inline QueueHandle_t micQueue=nullptr,playQueue=nullptr;
inline volatile bool speakerEnabled=false;
inline volatile uint32_t micRms=0,rxErrors=0,txErrors=0,micDrops=0,playDrops=0;
inline bool ready=false;inline device::Config cfg;
inline void receiveTask(void*){
    int32_t raw[640];link07::AudioFrame f;size_t bytes;
    for(;;){
        auto e=i2s_read(I2S_NUM_1,raw,sizeof(raw),&bytes,pdMS_TO_TICKS(200));
        if(e!=ESP_OK||bytes!=sizeof(raw)){rxErrors++;vTaskDelay(1);continue;}
        double energy=0;for(int i=0;i<320;i++){float v=float(raw[2*i+cfg.mic_slot]>>16)*cfg.mic_gain;f.data[i]=lab::clip(v);energy+=double(f.data[i])*f.data[i];}micRms=sqrt(energy/320);
        if(xQueueSend(micQueue,&f,0)!=pdTRUE){link07::AudioFrame discard;xQueueReceive(micQueue,&discard,0);xQueueSend(micQueue,&f,0);micDrops++;}
    }
}
inline void transmitTask(void*){
    int32_t raw[640];link07::AudioFrame f;size_t bytes;bool warm=false;unsigned fill=0;
    for(;;){
        if(!speakerEnabled){while(xQueueReceive(playQueue,&f,0)==pdTRUE){};memset(&f,0,sizeof(f));warm=false;fill=0;}
        else{
            if(!warm&&uxQueueMessagesWaiting(playQueue)>=2)warm=true;
            if(!warm||xQueueReceive(playQueue,&f,0)!=pdTRUE){memset(&f,0,sizeof(f));if(++fill>5)warm=false;}
            else fill=0;
        }
        for(int i=0;i<320;i++){int32_t v=int32_t(lab::clip(f.data[i]*cfg.speaker_gain))*65536;raw[2*i]=raw[2*i+1]=v;}
        auto e=i2s_write(I2S_NUM_0,raw,sizeof(raw),&bytes,pdMS_TO_TICKS(100));if(e!=ESP_OK||bytes!=sizeof(raw)){txErrors++;vTaskDelay(1);}
    }
}
inline bool begin(const device::Config& c){
    cfg=c;
#ifndef LAB_TOUCH_V08
    pinMode(15,OUTPUT);digitalWrite(15,LOW);
#endif
    micQueue=xQueueCreate(5,sizeof(link07::AudioFrame));playQueue=xQueueCreate(5,sizeof(link07::AudioFrame));
    // I2S0 master TX supplies shared clocks; I2S1 slave RX observes the same pins.
    i2s_config_t rx={};
#ifdef LAB_TOUCH_V08
    rx.mode=i2s_mode_t(I2S_MODE_MASTER|I2S_MODE_RX);
#else
    rx.mode=i2s_mode_t(I2S_MODE_SLAVE|I2S_MODE_RX);
#endif
    rx.sample_rate=16000;rx.bits_per_sample=I2S_BITS_PER_SAMPLE_32BIT;rx.channel_format=I2S_CHANNEL_FMT_RIGHT_LEFT;rx.communication_format=I2S_COMM_FORMAT_STAND_I2S;rx.intr_alloc_flags=ESP_INTR_FLAG_LEVEL1;rx.dma_buf_count=6;rx.dma_buf_len=320;
    if(i2s_driver_install(I2S_NUM_1,&rx,0,nullptr)!=ESP_OK)return false;
    i2s_pin_config_t rp={};rp.mck_io_num=I2S_PIN_NO_CHANGE;rp.bck_io_num=4;rp.ws_io_num=5;rp.data_out_num=I2S_PIN_NO_CHANGE;rp.data_in_num=18;
#ifdef LAB_TOUCH_V08
    rp.bck_io_num=15;rp.ws_io_num=2;rp.data_in_num=39;
#endif
    if(i2s_set_pin(I2S_NUM_1,&rp)!=ESP_OK)return false;
    i2s_config_t tx=rx;tx.mode=i2s_mode_t(I2S_MODE_MASTER|I2S_MODE_TX);tx.tx_desc_auto_clear=true;
    if(i2s_driver_install(I2S_NUM_0,&tx,0,nullptr)!=ESP_OK)return false;
    i2s_pin_config_t tp=rp;tp.data_out_num=6;tp.data_in_num=I2S_PIN_NO_CHANGE;
#ifdef LAB_TOUCH_V08
    tp.bck_io_num=48;tp.ws_io_num=38;tp.data_out_num=47;
#endif
    if(i2s_set_pin(I2S_NUM_0,&tp)!=ESP_OK)return false;
    // Preserve the TX output matrix while explicitly enabling GPIO input for RX.
    #ifndef LAB_TOUCH_V08
    gpio_set_direction(GPIO_NUM_4,GPIO_MODE_INPUT_OUTPUT);gpio_set_direction(GPIO_NUM_5,GPIO_MODE_INPUT_OUTPUT);
#endif
    i2s_zero_dma_buffer(I2S_NUM_0);
    ready=true;xTaskCreatePinnedToCore(receiveTask,"i2s_rx",6144,nullptr,3,nullptr,1);xTaskCreatePinnedToCore(transmitTask,"i2s_tx",6144,nullptr,4,nullptr,1);return true;
}
inline void push(const link07::AudioFrame& f){if(!playQueue)return;if(xQueueSend(playQueue,&f,0)!=pdTRUE){link07::AudioFrame old;xQueueReceive(playQueue,&old,0);xQueueSend(playQueue,&f,0);playDrops++;}}
inline void enable(bool v){speakerEnabled=v&&ready;
#ifndef LAB_TOUCH_V08
    digitalWrite(15,speakerEnabled?HIGH:LOW);
#endif
}
} // namespace audio07
#endif
