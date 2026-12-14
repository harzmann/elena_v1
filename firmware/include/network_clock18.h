#pragma once
#include <esp_sntp.h>
#include <atomic>
#include <time.h>
#include "touch_core.h"
// lwIP callback publishes atomics; the existing I2C worker writes the RTC.
namespace clock18 {
inline std::atomic<uint32_t> receivedEpoch{0},receivedAt{0},generation{0};
inline bool connected=false,rtcSeeded=false,hasNtp=false,rtcApplied=false,rtcPending=false;
inline uint32_t seenGeneration=0,seenManualGeneration=0,lastSyncUTC=0,lastSyncAt=0,lastStart=0,starts=0,syncs=0,ticket=0,retryAt=0;
inline uint32_t sampleAge(uint32_t now,uint32_t at){int32_t age=int32_t(now-at);return age>0?uint32_t(age):0;}
inline void begin(){
    esp_sntp_set_time_sync_notification_cb([](timeval* tv){
        if(tv&&tv->tv_sec>=1577836800LL&&tv->tv_sec<4102444800LL){receivedEpoch.store(uint32_t(tv->tv_sec));receivedAt.store(millis());generation.fetch_add(1);}
    });
    esp_sntp_set_sync_interval(3600000);
}
inline uint32_t utc(){time_t t=time(nullptr);return (hasNtp||rtcSeeded)&&t>=1577836800LL&&t<4102444800LL?uint32_t(t):0;}
inline void tick(const hardware::Status& h,bool wifi,uint32_t now){
    if(h.rtcManualGeneration!=seenManualGeneration){
        seenManualGeneration=h.rtcManualGeneration;
        if(touch08::Clock::valid(h.rtcManualEpoch)){
            timeval tv={time_t(h.rtcManualEpoch+sampleAge(now,h.rtcManualAt)/1000),0};settimeofday(&tv,nullptr);
            rtcSeeded=true;hasNtp=false;rtcApplied=false;rtcPending=false;ticket=0;connected=false;
            hardware::event("rtc_usb_set",String(h.rtcManualEpoch));
        }
    }
    uint32_t gen=generation.load();
    if(gen!=seenGeneration){
        seenGeneration=gen;lastSyncUTC=receivedEpoch.load();lastSyncAt=receivedAt.load();hasNtp=true;syncs++;rtcPending=true;rtcApplied=false;retryAt=0;
        hardware::event("ntp_received",String(lastSyncUTC));
    }
    // Seed only once. Never replace a fresh NTP clock with older RTC samples.
    if(!rtcSeeded&&!hasNtp&&h.rtc&&touch08::Clock::valid(h.epoch)){
        timeval tv={time_t(h.epoch+sampleAge(now,h.epochAt)/1000),0};settimeofday(&tv,nullptr);rtcSeeded=true;
    }
    if(wifi&&!connected){configTime(0,0,"time.cloudflare.com","pool.ntp.org","time.google.com");lastStart=now;starts++;}
    connected=wifi;
    if(ticket&&h.rtcNtpTicket==ticket){
        ticket=0;rtcApplied=h.rtcNtpOK;rtcPending=!rtcApplied;
        if(rtcApplied)hardware::event("rtc_ntp_synced",String(lastSyncUTC));else{retryAt=now+10000;hardware::event("rtc_ntp_write_failed");}
    }
    if(rtcPending&&!ticket&&int32_t(now-retryAt)>=0){
        uint32_t id=now?now:1,epoch=utc();
        if(touch08::Clock::valid(epoch)&&hardware::queueNetworkRTC(epoch,id))ticket=id;else retryAt=now+1000;
    }
}
inline const char* phase(const hardware::Status& h,uint32_t now){
    if(!connected)return h.rtc?"RTC / OFFLINE":"NETZ FEHLT";
    if(!hasNtp)return now-lastStart>30000?"NTP OHNE ANTWORT":"NTP WARTET";
    if(ticket)return "RTC WIRD GESETZT";
    if(!rtcApplied)return "RTC SCHREIBFEHLER";
    if(now-lastSyncAt>7200000)return "RTC / NTP VERALTET";
    return "NTP / RTC SYNCHRON";
}
inline void json(JsonObject o,const hardware::Status& h,uint32_t now){
    o["enabled"]=true;o["phase"]=phase(h,now);o["wifi_available"]=connected;o["ntp_received"]=hasNtp;o["ntp_syncs"]=syncs;o["requests_started"]=starts;o["interval_s"]=3600;
    o["rtc_write_pending"]=bool(ticket);o["rtc_synced"]=rtcApplied;o["rtc_writes"]=h.rtcNtpWrites;o["rtc_write_errors"]=h.rtcNtpErrors;
    o["time_valid"]=utc()!=0;o["system_utc"]=utc();o["rtc_seeded"]=rtcSeeded;
    if(hasNtp){o["last_sync_utc"]=lastSyncUTC;o["last_sync_age_ms"]=uint32_t(now-lastSyncAt);}else{o["last_sync_utc"]=nullptr;o["last_sync_age_ms"]=nullptr;}
    auto a=o.createNestedArray("servers");a.add("time.cloudflare.com");a.add("pool.ntp.org");a.add("time.google.com");
}
}
