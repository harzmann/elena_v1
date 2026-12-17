#pragma once
#include "sim.h"
struct Record {lift::Snapshot s;uint64_t uptime_ms;uint32_t epoch,dropped,lag;uint8_t health;
#ifdef SIM_PICO2W_LCD
 bool person_event=false;lift::PersonEvent event;
#endif
};
