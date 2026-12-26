#pragma once
// Copyright (c) 2026 Joerg Harzmann. Bounded failure evidence without allocator, logging or I/O in the hook.
#include <ArduinoJson.h>
#include <esp_attr.h>
#include <esp_heap_caps.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <esp_debug_helpers.h>
#include <esp_cpu_utils.h>
#include <esp_timer.h>
#include <esp_private/cache_utils.h>

namespace heap38 {
struct Counts {uint32_t total=0,internal=0,dma=0,lastBytes=0,lastCaps=0;};
inline DRAM_ATTR Counts counts;
inline DRAM_ATTR portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
inline bool registered=false;
// Copyright (c) 2026 Joerg Harzmann. Fixed call-site groups; no allocation, heap scan, logging or I/O in failure context.
constexpr unsigned SiteCapacity=16,Depth=14;
struct Site {uint32_t bytes=0,caps=0,task=0,core=0,firstUs=0,lastUs=0,count=0,depth=0,pc[Depth]{};bool isr=false,cache=false;char taskName[16]{},allocator[28]{};};
inline DRAM_ATTR Site sites[SiteCapacity];
inline DRAM_ATTR unsigned siteCount=0,unrecorded=0;
static void IRAM_ATTR __attribute__((noinline)) failed(size_t bytes,uint32_t caps,const char* function){
    Site event;event.bytes=uint32_t(bytes);event.caps=caps;event.core=xPortGetCoreID();event.isr=xPortInIsrContext();event.cache=spi_flash_cache_enabled();event.firstUs=event.lastUs=uint32_t(esp_timer_get_time());
    if(event.cache&&!event.isr){
        event.task=uint32_t(xTaskGetCurrentTaskHandle());const char* name=pcTaskGetName(nullptr);
        for(unsigned i=0;name&&i+1<sizeof(event.taskName)&&name[i];++i)event.taskName[i]=name[i];
        for(unsigned i=0;function&&i+1<sizeof(event.allocator)&&function[i];++i)event.allocator[i]=function[i];
        esp_backtrace_frame_t frame={};esp_backtrace_get_start(&frame.pc,&frame.sp,&frame.next_pc);
        for(unsigned i=0;i<Depth;++i){event.pc[event.depth++]=esp_cpu_process_stack_pc(frame.pc);if(!frame.next_pc||!esp_backtrace_get_next_frame(&frame))break;}
    }
    portENTER_CRITICAL_SAFE(&mux);
    counts.total++;
    if(caps&MALLOC_CAP_INTERNAL)counts.internal++;
    if(caps&MALLOC_CAP_DMA)counts.dma++;
    counts.lastBytes=uint32_t(bytes);counts.lastCaps=caps;
    unsigned slot=0;
    for(;slot<siteCount;++slot){const auto& s=sites[slot];bool same=s.bytes==event.bytes&&s.caps==event.caps&&s.task==event.task&&s.core==event.core&&s.depth==event.depth&&s.isr==event.isr&&s.cache==event.cache;for(unsigned i=0;same&&i<s.depth;++i)same=s.pc[i]==event.pc[i];if(same)break;}
    if(slot<siteCount){sites[slot].count++;sites[slot].lastUs=event.lastUs;}
    else if(siteCount<SiteCapacity){event.count=1;sites[siteCount++]=event;}
    else unrecorded++;
    portEXIT_CRITICAL_SAFE(&mux);
}
inline void begin(){registered=heap_caps_register_failed_alloc_callback(failed)==ESP_OK;}
inline void json(JsonObject out){
    portENTER_CRITICAL(&mux);Counts snapshot=counts;portEXIT_CRITICAL(&mux);
    out["registered"]=registered;out["total"]=snapshot.total;out["internal"]=snapshot.internal;out["dma"]=snapshot.dma;
    out["last_bytes"]=snapshot.lastBytes;out["last_caps"]=snapshot.lastCaps;
}
inline void details(JsonObject o,unsigned offset,unsigned limit){
    Counts c;unsigned count,lost;portENTER_CRITICAL(&mux);c=counts;count=siteCount;lost=unrecorded;portEXIT_CRITICAL(&mux);
    o["total"]=c.total;o["sites"]=count;o["unrecorded_failures"]=lost;o["internal_evidence_bytes"]=sizeof(sites)+sizeof(siteCount)+sizeof(unrecorded);o["stack_depth_limit"]=Depth;
    auto rows=o.createNestedArray("records");unsigned end=std::min(count,offset+std::min(limit,4u));
    for(unsigned i=offset;i<end;++i){Site s;portENTER_CRITICAL(&mux);s=sites[i];portEXIT_CRITICAL(&mux);auto r=rows.createNestedObject();r["index"]=i;r["bytes"]=s.bytes;r["caps"]=s.caps;r["task_handle"]=s.task;r["task"]=s.taskName;r["allocator"]=s.allocator;r["core"]=s.core;r["isr"]=s.isr;r["cache_enabled"]=s.cache;r["first_us32"]=s.firstUs;r["last_us32"]=s.lastUs;r["count"]=s.count;auto pc=r.createNestedArray("pc");for(unsigned j=0;j<s.depth;++j)pc.add(s.pc[j]);}
    o["next_offset"]=end;
}
}
