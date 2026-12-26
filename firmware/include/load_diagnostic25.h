#pragma once
// Copyright (c) 2026 Joerg Harzmann. On-demand, bounded bench runtime evidence.
// No background task, flash write, network action or change to call scheduling.
#include <ArduinoJson.h>
#include <esp_heap_caps.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

namespace load25 {
inline bool snapshot(JsonObject o){
#if configUSE_TRACE_FACILITY && configGENERATE_RUN_TIME_STATS
    constexpr unsigned Capacity=48,ExportLimit=32;
    auto* tasks=static_cast<TaskStatus_t*>(heap_caps_calloc(Capacity,sizeof(TaskStatus_t),MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT));
    if(!tasks)return false;
    configRUN_TIME_COUNTER_TYPE total=0;
    uint64_t before=esp_timer_get_time();
    UBaseType_t count=uxTaskGetSystemState(tasks,Capacity,&total);
    uint64_t after=esp_timer_get_time();
    o["timer_us"]=before+(after-before)/2;o["snapshot_us"]=after-before;
    o["runtime_total"]=uint64_t(total);o["counter_bits"]=sizeof(total)*8;
    o["runtime_clock_us"]=bool(CONFIG_FREERTOS_RUN_TIME_STATS_USING_ESP_TIMER);
    o["tasks_total"]=count;o["truncated"]=count>ExportLimit;
    o["scratch_bytes"]=Capacity*sizeof(TaskStatus_t);
    auto rows=o.createNestedArray("tasks");
    for(unsigned i=0;i<count&&i<ExportLimit;i++){
        const auto& t=tasks[i];auto r=rows.createNestedArray();
        r.add(t.xTaskNumber);r.add(String(t.pcTaskName));r.add(uint64_t(t.ulRunTimeCounter));
        r.add(t.uxCurrentPriority);r.add(t.usStackHighWaterMark);
#if CONFIG_FREERTOS_VTASKLIST_INCLUDE_COREID
        r.add(t.xCoreID);
#else
        r.add(-1);
#endif
        r.add(int(t.eCurrentState));
    }
    heap_caps_free(tasks);
    const uint32_t caps=MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT;
    auto m=o.createNestedObject("memory");m["internal_free"]=heap_caps_get_free_size(caps);
    m["internal_min"]=heap_caps_get_minimum_free_size(caps);
    m["internal_largest"]=heap_caps_get_largest_free_block(caps);
    m["psram_free"]=heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
    return count!=0;
#else
    o["runtime_available"]=false;return false;
#endif
}
}
