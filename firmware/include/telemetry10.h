#pragma once
#include "lift_integration.h"
#include "lift/elena_journal.h"
#include "touch_core.h"
#include <stdio.h>
namespace elena10 {
struct Input {lift::Snapshot lift;uint32_t epoch=0,run=0;uint8_t inputs=255,outputs=0;bool simulated=false,emergencyHold=false,f=false,m=false;};
// Matches the existing ELENA V1 Metrics contract. Unknown physical values are omitted.
inline bool encode(lift::net::Message& out,const Input& in,const char* event,const char* boot,uint32_t seq,uint32_t dropped){
    out={};if(strlen(event)!=36||strlen(boot)!=36)return false;strcpy(out.event,event);
    char stamp[30]="null";
    if(in.epoch){auto t=touch08::calendar(in.epoch);snprintf(stamp,sizeof(stamp),"\"%04d-%02d-%02dT%02d:%02d:%02dZ\"",t.year,t.month,t.day,t.hour,t.minute,t.second);}
    // Unknown physical measurements leave no invented zero in the telemetry ledger.
    auto& s=in.lift;char extra[360]="";
    if(in.simulated)snprintf(extra,sizeof(extra),",\"floor\":%d,\"target\":%d,\"position_mm\":%d,\"speed_mm_s\":%d,\"door_pct\":%d,\"load_pct\":%u,\"trips\":%lu,\"counter_bits\":32,\"fault\":%u",int(s.floor),int(s.target),int(lroundf(s.pos*1000)),s.paused||in.emergencyHold?0:int(lroundf(s.vel*1000)),int(s.door),unsigned(s.load),(unsigned long)s.trips,unsigned(s.fault));
    int n=snprintf(out.json,sizeof(out.json),"{\"schema_version\":1,\"event_id\":\"%s\",\"boot_id\":\"%s\",\"sequence\":%lu,\"measured_at\":%s,\"source\":\"%s\",\"quality\":\"%s\",\"metrics\":{\"firmware\":\"ELENA-Zentrale-0.10.0\",\"log_dropped\":%lu,\"inputs\":%u,\"state\":\"%s\"%s}}",event,boot,(unsigned long)seq,stamp,in.simulated?"simulator":"elena",in.simulated?"simulated":"measured",(unsigned long)dropped,unsigned(in.inputs),!in.simulated?"ZENTRALE":in.emergencyHold?"NOTRUFHALT":!s.running?"GESTOPPT":s.paused?"PAUSE":lift::name(s.state),extra);
    if(n<=0||n>=int(sizeof(out.json)))return false;out.length=n;out.seal();return out.valid();
}
}
