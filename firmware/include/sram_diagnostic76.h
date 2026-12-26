#pragma once
// Copyright (c) 2026 Joerg Harzmann. Idle-only bounded heap-owner and task-stack accounting.
#include <ArduinoJson.h>
#include <esp_heap_caps.h>
#include <esp_heap_task_info.h>
#include <esp_timer.h>
#include <esp_memory_utils.h>
#include <cstring>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
namespace sram76 {
constexpr unsigned Tasks=48,Owners=64,Blocks=4096;
struct Snapshot {
    TaskStatus_t tasks[Tasks]{};char names[Tasks][configMAX_TASK_NAME_LEN]{};
    heap_task_totals_t owners[Owners]{};heap_task_block_t blocks[Blocks]{};
    size_t taskCount=0,ownerCount=0,blockCount=0;
    uint32_t generation=0,at=0,captureUs=0,internalTotal=0,internalFree=0,internalMin=0,internalLargest=0,dmaFree=0,dmaLargest=0,psramFree=0;
};
inline Snapshot* saved=nullptr;
inline bool begin(){if(!saved){void* p=heap_caps_calloc(1,sizeof(Snapshot),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(p)saved=new(p) Snapshot;}return saved;}
inline bool capture(){
#if CONFIG_HEAP_TASK_TRACKING && configUSE_TRACE_FACILITY && configGENERATE_RUN_TIME_STATS
    if(!begin())return false;auto& s=*saved;uint64_t started=esp_timer_get_time();
    configRUN_TIME_COUNTER_TYPE total=0;s.taskCount=uxTaskGetSystemState(s.tasks,Tasks,&total);if(!s.taskCount)return false;
    for(unsigned i=0;i<s.taskCount;++i)strlcpy(s.names[i],s.tasks[i].pcTaskName,sizeof(s.names[i]));
    s.ownerCount=0;memset(s.owners,0,sizeof(s.owners));heap_task_info_params_t p={};
    p.caps[0]=MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT|MALLOC_CAP_DMA;p.mask[0]=p.caps[0];
    p.caps[1]=MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT;p.mask[1]=p.caps[1];
    p.caps[2]=MALLOC_CAP_SPIRAM;p.mask[2]=MALLOC_CAP_SPIRAM;p.caps[3]=p.mask[3]=0;
    p.totals=s.owners;p.num_totals=&s.ownerCount;p.max_totals=Owners;p.blocks=s.blocks;p.max_blocks=Blocks;
    s.blockCount=heap_caps_get_per_task_info(&p);
    constexpr uint32_t c=MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT;
    s.internalTotal=heap_caps_get_total_size(c);s.internalFree=heap_caps_get_free_size(c);s.internalMin=heap_caps_get_minimum_free_size(c);s.internalLargest=heap_caps_get_largest_free_block(c);
    s.dmaFree=heap_caps_get_free_size(c|MALLOC_CAP_DMA);s.dmaLargest=heap_caps_get_largest_free_block(c|MALLOC_CAP_DMA);s.psramFree=heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
    s.at=millis();s.captureUs=uint32_t(esp_timer_get_time()-started);s.generation++;return true;
#else
    return false;
#endif
}
inline const char* name(TaskHandle_t handle){if(!handle)return "boot_or_untracked";for(unsigned i=0;i<saved->taskCount;++i)if(saved->tasks[i].xHandle==handle)return saved->names[i];return "unmapped_or_deleted";}
inline void json(JsonObject o,unsigned offset,unsigned limit){
    if(!saved||!saved->generation){o["available"]=false;return;}auto& s=*saved;
    o["available"]=true;o["generation"]=s.generation;o["at_ms"]=s.at;o["capture_us"]=s.captureUs;o["sdk_task_tracking"]=bool(CONFIG_HEAP_TASK_TRACKING);o["diagnostic_psram_bytes"]=sizeof(Snapshot);
    o["owner_only_tracking"]=true;o["owner_header_bytes_per_block"]=sizeof(TaskHandle_t);
    o["stack_type_bytes"]=sizeof(StackType_t);o["malloc_always_internal_limit"]=CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL;
    o["owners_total"]=s.ownerCount;o["tasks_total"]=s.taskCount;o["owners_maybe_truncated"]=s.ownerCount==Owners;o["blocks_truncated"]=s.blockCount==Blocks;
    auto m=o.createNestedObject("memory");m["internal_total"]=s.internalTotal;m["internal_free"]=s.internalFree;m["internal_min"]=s.internalMin;m["internal_largest"]=s.internalLargest;m["internal_dma_free"]=s.dmaFree;m["internal_dma_largest"]=s.dmaLargest;m["psram_free"]=s.psramFree;
    auto rows=o.createNestedArray("owners");unsigned end=std::min(unsigned(s.ownerCount),offset+std::min(limit,8u));
    for(unsigned i=offset;i<end;++i){const auto& t=s.owners[i];auto r=rows.createNestedObject();r["handle"]=uint32_t(t.task);r["task"]=name(t.task);r["internal_dma_eligible"]=t.size[0]-t.count[0]*sizeof(TaskHandle_t);r["internal_other8"]=t.size[1]-t.count[1]*sizeof(TaskHandle_t);r["internal8_total"]=t.size[0]+t.size[1]-(t.count[0]+t.count[1])*sizeof(TaskHandle_t);r["psram"]=t.size[2]-t.count[2]*sizeof(TaskHandle_t);r["other_heap"]=t.size[3]-t.count[3]*sizeof(TaskHandle_t);auto n=r.createNestedArray("blocks");for(unsigned j=0;j<4;++j)n.add(t.count[j]);}
    o["next_offset"]=end;
    if(offset==0){auto tasks=o.createNestedArray("task_stacks");for(unsigned i=0;i<s.taskCount;++i){const auto& t=s.tasks[i];auto r=tasks.createNestedObject();r["handle"]=uint32_t(t.xHandle);r["task"]=s.names[i];r["priority"]=t.uxCurrentPriority;r["stack_min_free_bytes"]=t.usStackHighWaterMark*sizeof(StackType_t);r["stack_internal"]=esp_ptr_internal(t.pxStackBase);r["stack_psram"]=esp_ptr_external_ram(t.pxStackBase);bool found=false;for(unsigned b=0;b<s.blockCount;++b)if(static_cast<uint8_t*>(s.blocks[b].address)+sizeof(TaskHandle_t)==reinterpret_cast<uint8_t*>(t.pxStackBase)){r["stack_reserved_bytes"]=s.blocks[b].size-sizeof(TaskHandle_t);r["stack_allocator_handle"]=uint32_t(s.blocks[b].task);r["stack_allocator"]=name(s.blocks[b].task);found=true;break;}r["stack_heap_block_found"]=found;}}
}
inline void __attribute__((noinline)) selfTest(){void* p=heap_caps_malloc(1024*1024,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT|MALLOC_CAP_DMA);if(p)heap_caps_free(p);}
}
