#pragma once
#include <esp_attr.h>
#include <esp_system.h>
#include <esp_task_wdt.h>
// Capture task names in RTC RAM only: no flash, allocation or I/O in the ISR.
// These are the running tasks at timeout, not a proven fault attribution.
namespace watchdog15 {
constexpr uint32_t Magic=0x57443135;
struct Record {uint32_t magic;char tasks[2][24];};
RTC_NOINIT_ATTR Record record;
inline void begin(){if(esp_reset_reason()!=ESP_RST_TASK_WDT)record.magic=0;}
inline void json(JsonObject o){
    bool valid=record.magic==Magic&&esp_reset_reason()==ESP_RST_TASK_WDT;
    o["captured"]=valid;
    if(valid){o["cpu0_task"]=record.tasks[0];o["cpu1_task"]=record.tasks[1];}
}
}
extern "C" void IRAM_ATTR esp_task_wdt_isr_user_handler(void){
    watchdog15::record.magic=0;
    for(int core=0;core<2;core++){
        // Same FreeRTOS accessors used by the SDK's own task-WDT ISR.
        const char* name=pcTaskGetName(xTaskGetCurrentTaskHandleForCore(core));
        unsigned i=0;if(name)for(;i<23&&name[i];i++)watchdog15::record.tasks[core][i]=name[i];
        watchdog15::record.tasks[core][i]=0;
    }
    watchdog15::record.magic=watchdog15::Magic;
}
