#pragma once
// Copyright (c) 2026 Jörg Harzmann. Validate queued operator messages without modifying their wire buffer.
#include <ArduinoJson.h>
#include <cstring>
namespace operator22 {
inline bool validMessage(const void* bytes,size_t size){
    if(size>512)return false;
    StaticJsonDocument<512> document;
    return !deserializeJson(document,bytes,size)&&
        std::strcmp(document["event"]|"","operator_state")==0&&
        document["sequence"].is<uint32_t>()&&
        document["sip_call_id"].is<const char*>()&&
        std::strlen(document["sip_call_id"].as<const char*>())<=160;
}
}
