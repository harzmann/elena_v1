// Copyright (c) 2026 Joerg Harzmann. Deterministic PCMA64 producer and discard receiver, without peripheral access.
#include "synthetic104.h"
#include "lab_core.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <atomic>
#include <cstdio>
namespace {
std::atomic<bool> initialized{false},voice{false};
std::atomic<uint32_t> calls{0},generated{0},received{0},invalid{0},missedSlots{0},maxLateUs{0},maxRxGapUs{0};
uint64_t nextDue=0,lastRx=0;uint32_t phase=0;
uint32_t txEpoch=UINT32_MAX,rxEpoch=UINT32_MAX;
void maximum(std::atomic<uint32_t>& target,uint32_t value){uint32_t old=target.load();while(value>old&&!target.compare_exchange_weak(old,value)){} }
}
extern "C" void elena_synthetic104_init(){if(!initialized.exchange(true))elena_synthetic104_wifi_init();}
extern "C" int elena_synthetic104_ready(){return initialized;}
extern "C" void elena_synthetic104_call_begin(){calls++;}
extern "C" int elena_synthetic104_fill(uint8_t*data,int capacity){
 if(!initialized||!data||capacity<160){invalid++;return 0;}
 uint32_t epoch=calls.load();if(epoch!=txEpoch){txEpoch=epoch;nextDue=0;phase=0;}
 uint64_t now=esp_timer_get_time();if(!nextDue)nextDue=now;
 // The producer uses an absolute20ms clock. Never hold the call-policy mutex while waiting.
 while(now<nextDue){vTaskDelay(1);now=esp_timer_get_time();}
 uint64_t late=now-nextDue;maximum(maxLateUs,uint32_t(late));
 if(late>=40000){missedSlots+=uint32_t(late/20000);nextDue=now;}
 nextDue+=20000;
 static constexpr int16_t tone[10]={0,4702,7608,7608,4702,0,-4702,-7608,-7608,-4702};
 // 800Hz with a deterministic100ms pause each second; bytes remain valid G.711 A-law.
 const bool sounding=(phase%50)<45;
 for(unsigned i=0;i<160;i++)data[i]=lab::alaw(sounding?tone[i%10]:0);
 phase++;generated++;return 160;
}
extern "C" void elena_synthetic104_receive(const uint8_t*data,size_t bytes){
 if(!data||bytes!=160){invalid++;return;}uint64_t now=esp_timer_get_time();
 uint32_t epoch=calls.load();if(epoch!=rxEpoch){rxEpoch=epoch;lastRx=0;}
 if(lastRx)maximum(maxRxGapUs,uint32_t(now-lastRx));lastRx=now;received++;
}
extern "C" void elena_synthetic104_report(){
 printf("SYNTH104 {\"test_only\":true,\"audio_hardware\":false,\"aec_enabled\":false,\"touch_enabled\":false,\"psram_used\":true,\"ready\":%d,\"voice\":%d,\"calls\":%lu,\"generated_frames\":%lu,\"received_frames\":%lu,\"invalid_frames\":%lu,\"missed_source_slots\":%lu,\"source_max_late_us\":%lu,\"receive_max_gap_us\":%lu,\"frame_ms\":20,\"payload_bytes\":160}\n",int(initialized.load()),int(voice.load()),(unsigned long)calls.load(),(unsigned long)generated.load(),(unsigned long)received.load(),(unsigned long)invalid.load(),(unsigned long)missedSlots.load(),(unsigned long)maxLateUs.load(),(unsigned long)maxRxGapUs.load());
 elena_synthetic104_udp_report();
}
extern "C" void elena_native103_observer_init(){elena_synthetic104_init();}
extern "C" void elena_native103_observer_active(int enabled){voice=enabled!=0;}
