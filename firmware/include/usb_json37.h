#pragma once
// Copyright (c) 2026 Joerg Harzmann. Keep bounded USB diagnostics out of internal WiFi memory.
#include <ArduinoJson.h>
#include <esp_heap_caps.h>

namespace usb37 {
struct PsramAllocator {
    void* allocate(size_t size){return heap_caps_malloc(size,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);}
    void deallocate(void* pointer){heap_caps_free(pointer);}
    void* reallocate(void* pointer,size_t size){return heap_caps_realloc(pointer,size,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);}
};
using Document=BasicJsonDocument<PsramAllocator>;
}
