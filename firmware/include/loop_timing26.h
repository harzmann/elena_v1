#pragma once
// Copyright (c) 2026 Joerg Harzmann. Bounded voice-priority timing evidence.
// No allocation, logging, flash access or scheduling changes in the media path.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <atomic>
#include <algorithm>
namespace timing26 {
enum Stage {Usb,Touch,Clock,StationRx,VoiceRx,Control,Media,Tail,Stages};
inline uint32_t stages[Stages]{},lastLoop=0,maxLoopGap=0,queueWaitMs=0,expired=0;
inline std::atomic<uint32_t> cloudRxUs{0},cloudTxUs{0},cloudLoopUs{0};
inline void maximum(std::atomic<uint32_t>& v,uint32_t n){auto old=v.load();while(old<n&&!v.compare_exchange_weak(old,n)){};}
inline void reset(){for(auto& n:stages)n=0;lastLoop=maxLoopGap=queueWaitMs=expired=0;cloudRxUs=0;cloudTxUs=0;cloudLoopUs=0;}
inline void note(Stage s,uint32_t started){stages[s]=std::max(stages[s],uint32_t(micros()-started));}
inline void loop(){uint32_t now=micros();if(lastLoop)maxLoopGap=std::max(maxLoopGap,uint32_t(now-lastLoop));lastLoop=now;}
inline void queue(uint32_t age){queueWaitMs=std::max(queueWaitMs,age);if(age>=160)expired++;}
inline void status(JsonObject o){
    static const char* names[]={"usb","touch","clock","station_rx","voice_rx","control","media","tail"};
    auto a=o.createNestedArray("stages_us");for(unsigned i=0;i<Stages;i++){auto r=a.createNestedArray();r.add(names[i]);r.add(stages[i]);}
    o["loop_gap_us"]=maxLoopGap;o["transport_queue_ms"]=queueWaitMs;o["transport_expired"]=expired;
    o["cloud_rx_us"]=cloudRxUs.load();o["cloud_tx_us"]=cloudTxUs.load();o["cloud_loop_us"]=cloudLoopUs.load();
}
}
