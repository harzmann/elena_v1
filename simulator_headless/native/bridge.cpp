// Copyright (c) 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
// ELENA Linux bridge: independent, bounded lift instances; no network in the plant.
#include "sim.h"
#include "native_identity.h"
#include <stdio.h>
#include <string.h>

namespace {
lift::Simulator cars[16];
bool valid(unsigned i) { return i < 16; }
}
extern "C" {
const char* hs_identity() { return ELENA_NATIVE_IDENTITY; }
unsigned hs_instance_bytes() { return sizeof(lift::Simulator); }
int hs_init(unsigned i, unsigned seed, unsigned mode, unsigned profile, unsigned clock, unsigned intensity) {
 if (!valid(i) || mode > 3 || profile > 2 || clock > 1 || intensity > 2) return 0;
 auto& c=cars[i]; c=lift::Simulator{}; c.end_run();
 c.initial_seed=seed?seed:1; c.rng=c.initial_seed;
 c.mode(lift::Mode(mode));
 c.people.settings={lift::TrafficProfile(profile),lift::TrafficClock(clock),lift::TrafficIntensity(intensity)};
 if(mode==3)c.people.publish(c);
 return 1;
}
unsigned hs_step(unsigned ticks, unsigned epoch) {
 unsigned changed=0;
 for(unsigned i=0;i<16;i++) {
  auto&c=cars[i]; auto before=c.s.seq;
  c.traffic_clock(epoch);
  for(unsigned n=0;n<ticks;n++)c.tick();
  if(c.s.seq!=before)changed|=1u<<i;
 }
 return changed;
}
int hs_command(unsigned i, unsigned command, unsigned argument) {
 if(!valid(i))return 0;auto&c=cars[i];
 switch(command) {
 case 0:c.begin_run();break;
 case 1:c.s.paused=true;break;
 case 2:c.s.paused=false;break;
 case 3:c.end_run();c.s.paused=false;break;
 case 4:if(argument>4||c.s.mode!=lift::Mode::Manual)return 0;c.call(argument);break;
 case 5:if(argument>9)return 0;c.inject(lift::Fault(argument));break;
 case 6:c.clear();break;
 case 7:c.people.generate=argument!=0;break;
 default:return 0;
 }return 1;
}
int hs_snapshot(unsigned i,char*out,unsigned cap) {
 if(!valid(i))return -1;auto&c=cars[i];auto&s=c.s;auto&t=s.traffic;
 return snprintf(out,cap,
 "{\"state\":\"%s\",\"state_id\":%u,\"fault\":%u,\"mode\":%u,\"floor\":%d,\"target\":%d,"
 "\"position_mm\":%d,\"speed_mm_s\":%d,\"direction\":%d,\"door_pct\":%.2f,\"load_pct\":%u,"
 "\"trips\":%u,\"sim_ms\":%llu,\"running\":%s,\"paused\":%s,\"locked\":%s,\"calls\":%u,"
 "\"up\":%u,\"down\":%u,\"car\":%u,\"onboard\":%u,\"kg\":%u,\"waiting\":[%u,%u,%u,%u,%u],"
 "\"service_direction\":%d,\"clock_wait\":%s,\"arrived\":%u,\"completed\":%u,\"suppressed\":%u,"
 "\"event_lost\":%u,\"active\":%u,\"passage\":%s}",
 lift::name(s.state),unsigned(s.state),unsigned(s.fault),unsigned(s.mode),int(s.floor),int(s.target),
 int(lroundf(s.pos*1000)),int(lroundf(s.vel*1000)),int(s.dir),double(s.door),unsigned(s.load),
 s.trips,(unsigned long long)s.sim_ms,s.running?"true":"false",s.paused?"true":"false",s.locked?"true":"false",unsigned(s.calls),
 unsigned(t.up),unsigned(t.down),unsigned(t.car),unsigned(t.onboard),unsigned(t.kg),
 unsigned(t.waiting[0]),unsigned(t.waiting[1]),unsigned(t.waiting[2]),unsigned(t.waiting[3]),unsigned(t.waiting[4]),
 int(t.service_direction),t.clock_wait?"true":"false",t.arrived,t.completed,t.suppressed,t.event_lost,c.people.active(),c.people.crossing_active()?"true":"false");
}
int hs_event(unsigned i,char*out,unsigned cap) {
 if(!valid(i))return -1;lift::PersonEvent e;if(!cars[i].people.pop(e))return 0;
 return snprintf(out,cap,"{\"run\":%llu,\"sequence\":%u,\"sim_ms\":%llu,\"event\":\"%s\",\"person\":%u,"
 "\"origin\":%d,\"target\":%d,\"floor\":%d,\"direction\":%d,\"weight_kg\":%u,\"onboard\":%u,\"load_kg\":%u,\"wait_ms\":%u,\"ride_ms\":%u}",
 (unsigned long long)e.run,e.sequence,(unsigned long long)e.sim_ms,lift::event_name(e.kind),e.person,
 int(e.origin),int(e.target),int(e.floor),int(e.direction),unsigned(e.weight),unsigned(e.onboard),unsigned(e.kg),e.wait_ms,e.ride_ms);
}
}
