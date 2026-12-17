// Copyright (c) 2026 Jörg Harzmann. Deterministic 16-lift endurance acceptance.
#include "sim.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc,char**argv){
 unsigned hours=argc>1?unsigned(atoi(argv[1])):24;
 lift::Simulator cars[16];unsigned long long events=0;
 for(unsigned i=0;i<16;i++){auto&c=cars[i];c.end_run();c.mode(lift::Mode::People);c.initial_seed=132101+i*104729;
  c.people.settings={lift::TrafficProfile(i%3),lift::TrafficClock::Continuous,lift::TrafficIntensity::Busy};c.begin_run();c.traffic_clock(1797346800);}
 for(unsigned n=0;n<hours*180000u;n++)for(auto&c:cars){
  c.tick();auto&s=c.s;
  assert(s.pos>=0&&s.pos<=12.001f&&s.door>=0&&s.door<=100&&s.traffic.onboard<=8);
  if(c.moving())assert(s.door==0&&s.locked&&!c.people.crossing_active());
  if(s.traffic.kg>630)assert(!c.moving());
  assert(s.calls==c.people.calls.all());
  lift::PersonEvent e;while(c.people.pop(e))++events;
 }
 for(auto&c:cars)c.people.generate=false;
 for(unsigned n=0;n<180000;n++){bool active=false;for(auto&c:cars){c.tick();lift::PersonEvent e;while(c.people.pop(e))++events;active|=c.people.active()||c.people.calls.all()||c.moving();}if(!active)break;}
 unsigned completed=0;for(auto&c:cars){assert(!c.people.active()&&!c.people.calls.all()&&!c.moving());assert(c.people.lost_events()==0);completed+=c.s.traffic.completed;}
 printf("PASS lifts=16 hours=%u completed=%u events=%llu instance_bytes=%zu\n",hours,completed,events,sizeof(lift::Simulator));
}
