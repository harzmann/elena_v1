#pragma once
#include <ctime>
struct ClockTestTimeval {time_t tv_sec;long tv_usec;};
inline void(*syncCallback)(ClockTestTimeval*)=nullptr;
inline unsigned syncInterval=0;
inline void esp_sntp_set_time_sync_notification_cb(void(*f)(ClockTestTimeval*)){syncCallback=f;}
inline void esp_sntp_set_sync_interval(unsigned n){syncInterval=n;}
