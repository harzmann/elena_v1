#pragma once
#include "sim.h"
struct Record {lift::Snapshot s;uint64_t uptime_ms;uint32_t epoch,dropped,lag;uint8_t health;};
