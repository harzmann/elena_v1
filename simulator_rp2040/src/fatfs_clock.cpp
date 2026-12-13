#include <atomic>
#include "ff.h"
#include "clock.h"
// Core 0 publishes UTC; Core 1 reads it without peripheral or calendar-RTC calls.
extern std::atomic<uint32_t> fat_epoch;
extern "C" DWORD get_fattime(void){
 uint32_t t=fat_epoch.load();Calendar c=calendar(t?t:946684800u);
 return DWORD(c.y-1980)<<25|DWORD(c.m)<<21|DWORD(c.d)<<16|DWORD(c.h)<<11|DWORD(c.mi)<<5|DWORD(c.se/2);
}
