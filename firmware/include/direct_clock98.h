#pragma once
// Copyright (c) 2026 Joerg Harzmann. Cabin RTC bootstrap and standard SNTP; no Pi time dependency for TLS.
#include <esp_sntp.h>
#include <atomic>
#include <time.h>
namespace clock18 {
inline std::atomic<bool> hasNtp{false};
inline bool seeded=false,connected=false;
inline void begin(){esp_sntp_set_time_sync_notification_cb([](timeval*){hasNtp=true;});esp_sntp_set_sync_interval(3600000);}
inline uint32_t utc(){time_t t=time(nullptr);return (seeded||hasNtp.load())&&t>=1577836800LL&&t<4102444800LL?uint32_t(t):0;}
inline void tick(const hardware::Status& h,bool wifi,uint32_t now){
    if(!seeded&&!hasNtp.load()&&h.rtc&&h.epoch>=1577836800u){timeval tv={time_t(h.epoch+(now-h.epochAt)/1000),0};settimeofday(&tv,nullptr);seeded=true;}
    if(wifi&&!connected)configTime(0,0,"time.cloudflare.com","pool.ntp.org","time.google.com");
    connected=wifi;
}
}
