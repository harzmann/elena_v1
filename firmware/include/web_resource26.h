#pragma once
// Copyright (c) 2026 Joerg Harzmann. Cooperative idle web/TLS memory ownership.
// Voice state remains authoritative; only the telemetry task closes its socket.
#include <atomic>
#include <stdint.h>
namespace webresource26 {
struct Budget {
    std::atomic<unsigned> users{0};std::atomic<uint32_t> last{0};std::atomic<bool> recent{false},telemetryHeld{false};
    void begin(uint32_t now){users.fetch_add(1);last=now;recent=true;}
    void end(uint32_t now){last=now;recent=true;users.fetch_sub(1);}
    bool requested(uint32_t now)const{return users.load()!=0||(recent.load()&&uint32_t(now-last.load())<2000);}
};
inline Budget budget;
}
