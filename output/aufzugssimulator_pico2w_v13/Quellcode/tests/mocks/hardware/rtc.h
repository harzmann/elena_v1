#pragma once
#include <stdint.h>
struct datetime_t {int16_t year;int8_t month,day,dotw,hour,min,sec;};
inline void rtc_init(){}
inline bool rtc_set_datetime(const datetime_t*){return true;}
