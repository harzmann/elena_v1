#include <ctime>
#include <string>
#include <vector>
#include <cstdint>
#include <cassert>
#include <cstdio>
#include "esp_sntp.h"
inline uint32_t ms=100;inline time_t wall=0;inline unsigned mockStarts=0;
inline uint32_t millis(){return ms;}
inline time_t fake_time(time_t*){return wall;}
inline int fake_settimeofday(const ClockTestTimeval* v,void*){wall=v->tv_sec;return 0;}
inline void configTime(int,int,const char*,const char*,const char*){mockStarts++;}
struct String:std::string {using std::string::string;String(uint32_t n):std::string(std::to_string(n)){};};
struct JsonObject {struct Value{template<class T>void operator=(const T&){};};Value operator[](const char*){return {};};JsonObject createNestedArray(const char*){return {};};void add(const char*){};};
namespace hardware {
struct Status{bool rtc=false,rtcNtpOK=false;uint32_t epoch=0,epochAt=0,rtcNtpTicket=0,rtcNtpWrites=0,rtcNtpErrors=0,rtcManualGeneration=0,rtcManualEpoch=0,rtcManualAt=0;};
inline uint32_t queuedEpoch=0,queuedTicket=0;inline bool acceptQueue=true;inline std::vector<std::string> events;
inline bool queueNetworkRTC(uint32_t epoch,uint32_t ticket){if(!acceptQueue)return false;queuedEpoch=epoch;queuedTicket=ticket;return true;}
inline void event(const char* name,const String& detail=""){events.push_back(name);}
}
#define timeval ClockTestTimeval
#define time fake_time
#define settimeofday fake_settimeofday
#include "network_clock18.h"
#undef time
#undef settimeofday
int main(){
    int n=0;auto check=[&](bool ok){assert(ok);++n;};using namespace clock18;
    begin();check(syncCallback&&syncInterval==3600000);
    hardware::Status h;tick(h,false,ms);check(utc()==0&&!hasNtp);
    check(sampleAge(100,101)==0);check(sampleAge(20,UINT32_MAX-9)==30);
    h.rtc=true;h.epoch=1797260000;h.epochAt=101;tick(h,false,ms);
    check(wall==1797260000&&rtcSeeded&&!hasNtp);check(utc()==1797260000);
    tick(h,true,ms);check(mockStarts==1&&clock18::starts==1);
    tick(h,true,ms);check(mockStarts==1);
    // The SNTP callback may arrive after loop's captured 'now'. The RTC write
    // must use current system UTC, never an underflowed callback age.
    ms=105;wall=1797261000;timeval tv={wall,0};syncCallback(&tv);
    tick(h,true,100);check(hasNtp&&syncs==1);check(hardware::queuedEpoch==1797261000);
    h.rtcNtpTicket=ticket;h.rtcNtpOK=true;tick(h,true,ms);
    check(rtcApplied&&!rtcPending&&!ticket);
    h.rtcManualGeneration=1;h.rtcManualEpoch=1797262000;h.rtcManualAt=106;
    tick(h,true,105);check(wall==1797262000&&rtcSeeded&&!hasNtp&&!rtcApplied);
    check(mockStarts==2);check(hardware::events.back()=="rtc_usb_set");
    ms=120;wall=1797262100;tv.tv_sec=wall;syncCallback(&tv);tick(h,true,ms);
    check(hasNtp&&hardware::queuedEpoch==1797262100);
    h.rtcNtpTicket=ticket;h.rtcNtpOK=false;tick(h,true,ms);
    check(!rtcApplied&&rtcPending&&!ticket&&retryAt==ms+10000);
    tick(h,true,ms+9999);check(!ticket);tick(h,true,ms+10000);check(ticket!=0);
    auto generationBefore=generation.load();tv.tv_sec=1;syncCallback(&tv);check(generation.load()==generationBefore);
    check(utc()==1797262100);
    printf("{\"success\":true,\"checks\":%d}\n",n);
}
