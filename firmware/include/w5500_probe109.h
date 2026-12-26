#pragma once
// Copyright (c) 2026 Joerg Harzmann. Isolated bounded network-driver observations; no audio or authentication material.
#include <ArduinoJson.h>
namespace probe109 {
void begin();
void transition(bool ready,bool link,bool ip,uint32_t oldBoot,bool initialized,bool configured);
void status(JsonObject out);
void trace(JsonObject out,uint32_t first,unsigned count);
void firstFault(JsonObject out,uint32_t first,unsigned count);
bool armDelay(unsigned ticks);
}
