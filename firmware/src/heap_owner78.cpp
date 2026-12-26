// Copyright (c) 2026 Joerg Harzmann. Bounded owner-only heap diagnostics.
// IDF still tags each allocation with its creator. Its additional dynamic
// task/heap/allocation lists use a blocking mutex, including in free() calls
// from Wi-Fi critical sections. Those lists are not used by our idle-only
// heap_caps_get_per_task_info() walk. Link wrapping omits that metadata path;
// normal allocation, freeing, owner tags and heap locks remain in the SDK.
#include <sdkconfig.h>
#include <esp_attr.h>
#include <stddef.h>
#include <stdint.h>
#if defined(ELENA_OWNER_ONLY_HEAP78) && CONFIG_HEAP_TASK_TRACKING
extern "C" {
void IRAM_ATTR __wrap_heap_caps_update_per_task_info_alloc(void*, void*, size_t, uint32_t) {}
void IRAM_ATTR __wrap_heap_caps_update_per_task_info_realloc(void*, void*, void*, size_t, void*, size_t, uint32_t) {}
void IRAM_ATTR __wrap_heap_caps_update_per_task_info_free(void*, void*) {}
}
#endif
