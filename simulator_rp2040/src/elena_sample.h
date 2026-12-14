#pragma once
#include "elena_journal.h"
#include "sim.h"
#include "calendar.h"
#include <stdio.h>

namespace lift::net {
inline bool changed(const Snapshot&a,const Snapshot&b){
 return a.state!=b.state||a.floor!=b.floor||a.target!=b.target||a.fault!=b.fault||a.load!=b.load||a.calls!=b.calls||a.mode!=b.mode||a.running!=b.running||a.paused!=b.paused||a.alarm!=b.alarm;
}
inline bool sample(Message&m,const Snapshot&s,const char*event,const char*boot,uint32_t sequence,uint32_t epoch,uint32_t lost){
 m=Message{};if(strlen(event)!=36||strlen(boot)!=36)return false;strcpy(m.event,event);
 char stamp[30]="null";
 if(epoch){auto c=calendar(epoch);snprintf(stamp,sizeof stamp,"\"%04d-%02d-%02dT%02d:%02d:%02dZ\"",c.y,c.m,c.d,c.h,c.mi,c.se);}
 int n=snprintf(m.json,sizeof m.json,
  "{\"schema_version\":1,\"event_id\":\"%s\",\"boot_id\":\"%s\",\"sequence\":%lu,\"measured_at\":%s,\"source\":\"simulator\",\"quality\":\"simulated\",\"metrics\":{\"state\":\"%s\",\"floor\":%d,\"target\":%d,\"position_mm\":%d,\"speed_mm_s\":%d,\"door_pct\":%d,\"load_pct\":%u,\"trips\":%lu,\"counter_bits\":32,\"fault\":%u,\"log_dropped\":%lu,\"firmware\":\"Pico2W-1.5.0\"}}",
  event,boot,(unsigned long)sequence,stamp,!s.running?"GESTOPPT":s.paused?"PAUSE":name(s.state),int(s.floor),int(s.target),int(lroundf(s.pos*1000)),s.paused?0:int(lroundf(s.vel*1000)),int(s.door),unsigned(s.load),(unsigned long)s.trips,unsigned(s.fault),(unsigned long)lost);
 if(n<=0||n>=int(sizeof m.json))return false;m.length=uint16_t(n);m.seal();return true;
}
}
