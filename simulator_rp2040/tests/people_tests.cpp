#include "sim.h"
#include <stdio.h>
#include <stdlib.h>
#include <string>
#include <vector>
using namespace lift;
unsigned checks=0;
void check(bool value,const char*why){++checks;if(!value){fprintf(stderr,"FAIL %u: %s\n",checks,why);abort();}}
void invariant(const Simulator&s){check(s.s.pos>=-.001f&&s.s.pos<=12.001f,"shaft limits");check(s.s.door>=0&&s.s.door<=100,"door limits");check(s.s.traffic.onboard<=8,"8-person limit");
 if(s.moving())check(s.s.door==0&&s.s.locked&&!s.people.crossing_active(),"moving car interlocks and clear doorway");if(s.s.door>0)check(s.s.floor>=0,"door at landing only");check(s.s.calls==(s.people.calls.up|s.people.calls.down|s.people.calls.car),"call union");
}
void drain(Simulator&s,std::vector<PersonEvent>*events=nullptr){PersonEvent e;while(s.people.pop(e))if(events)events->push_back(e);}
void ticks(Simulator&s,unsigned n,std::vector<PersonEvent>*events=nullptr){for(unsigned i=0;i<n;i++){s.tick();invariant(s);drain(s,events);}}
void start(Simulator&s){s.end_run();check(s.mode(Mode::People),"set people mode");s.people.settings.clock=TrafficClock::Continuous;s.people.generate=false;s.begin_run();ticks(s,101);}
void finish(Simulator&s,std::vector<PersonEvent>*events=nullptr){for(unsigned n=0;n<360000&&(s.people.active()||s.people.calls.all()||s.moving());n++)ticks(s,1,events);if(s.people.active())fprintf(stderr,"UNDRAINED active=%u state=%s floor=%d target=%d pos=%.3f vel=%.3f door=%.1f kg=%u onboard=%u up=%u down=%u car=%u at=%llu\n",s.people.active(),name(s.s.state),s.s.floor,s.s.target,s.s.pos,s.s.vel,s.s.door,s.s.traffic.kg,s.s.traffic.onboard,s.people.calls.up,s.people.calls.down,s.people.calls.car,(unsigned long long)s.s.sim_ms);check(s.people.active()==0&&!s.people.calls.all()&&!s.moving(),"all waiting/onboard people and actual button calls eventually complete");}
int main(int argc,char**argv){
 std::string out=argc>1?argv[1]:".";
 {Simulator s;start(s);ticks(s,3000);check(s.s.trips==0&&s.s.pos==0&&s.s.calls==0,"no spontaneous trips");}
 {Simulator s;start(s);std::vector<PersonEvent>events;check(s.people.add(3,0,75,s.s.sim_ms),"create passenger");finish(s,&events);check(s.s.floor==0&&s.s.trips==2&&s.s.load==0,"pickup then requested destination");
  uint64_t board=0,press=0,exit=0;bool down_service=false;for(auto&e:events){if(e.kind==PersonEventKind::Arrival||e.kind==PersonEventKind::HallPress)check(e.target==-1,"private target not published before button");if(e.kind==PersonEventKind::Service&&e.floor==3)down_service=e.direction==-1;if(e.kind==PersonEventKind::Boarded)board=e.sim_ms;if(e.kind==PersonEventKind::CarPress)press=e.sim_ms;if(e.kind==PersonEventKind::Exited)exit=e.sim_ms;}
  check(down_service&&board&&press>=board+500&&press<=board+2000&&exit>press,"announced down and delayed cabin selection");
  FILE*f=fopen((out+"/Personen_Beispiel.csv").c_str(),"wb");check(f!=nullptr,"event fixture");fprintf(f,"run,sequence,sim_ms,event,person,origin,target,floor,direction,weight_kg,onboard,load_kg,wait_ms,ride_ms\n");for(auto&e:events)fprintf(f,"%llu,%u,%llu,%s,%u,%d,%d,%d,%d,%u,%u,%u,%u,%u\n",(unsigned long long)e.run,e.sequence,(unsigned long long)e.sim_ms,event_name(e.kind),e.person,e.origin,e.target,e.floor,e.direction,e.weight,e.onboard,e.kg,e.wait_ms,e.ride_ms);fclose(f);
 }
 {Simulator a,b;start(a);start(b);a.people.add(3,0,75,a.s.sim_ms);b.people.add(3,1,75,b.s.sim_ms);bool selected=false;
  for(unsigned n=0;n<6000;n++){a.tick();b.tick();PersonEvent e;while(a.people.pop(e))selected|=e.kind==PersonEventKind::CarPress;drain(b);if(selected)break;check(a.s.pos==b.s.pos&&a.s.target==b.s.target&&a.s.state==b.s.state&&a.s.calls==b.s.calls,"hidden wish cannot affect dispatcher before cabin button");}
  check(selected,"hidden-target test reached selection");finish(a);finish(b);check(a.s.floor==0&&b.s.floor==1,"different selected destinations served");
 }
 {Simulator s;start(s);std::vector<PersonEvent>events;s.people.add(0,4,75,s.s.sim_ms);s.people.add(2,3,75,s.s.sim_ms);s.people.add(2,0,75,s.s.sim_ms);finish(s,&events);
  std::vector<int>stops;for(auto&e:events)if(e.kind==PersonEventKind::Service)stops.push_back(e.floor*10+(e.direction>0?1:2));
  check(stops.size()>=6&&stops[0]==1&&stops[1]==21&&stops[2]==31&&stops[3]/10==4,"collect in ascending order");
  bool up=false,down=false;for(auto&e:events)if(e.kind==PersonEventKind::Service&&e.floor==2){up|=e.direction>0;down|=e.direction<0;}check(up&&down,"both landing directions served separately");
 }
 {Simulator s;start(s);for(int i=0;i<12;i++)s.people.add(0,4,75,s.s.sim_ms);std::vector<PersonEvent>events;finish(s,&events);unsigned boarded=0,exited=0,left=0;for(auto&e:events){boarded+=e.kind==PersonEventKind::Boarded;exited+=e.kind==PersonEventKind::Exited;left+=e.kind==PersonEventKind::LeftBehind;}check(boarded==12&&exited==12&&left>0,"capacity preserves remaining queue");}
 {Simulator s;start(s);s.people.add(0,4,75,s.s.sim_ms);for(int n=0;n<2000&&s.s.door<100;n++)ticks(s,1);s.people.add(0,4,75,s.s.sim_ms);finish(s);check(s.s.trips==1,"passenger arriving during opening does not leave a phantom pickup call");}
 for(bool late:{false,true}){Simulator s;start(s);s.people.add(0,4,75,s.s.sim_ms);
  for(unsigned n=0;n<10000&&(!s.moving()||s.s.pos<(late?2.7f:.8f));n++)ticks(s,1);
  check(s.moving(),"intermediate call scenario started");s.people.add(1,3,75,s.s.sim_ms);std::vector<PersonEvent>events;
  float position=s.s.pos,velocity=s.s.vel;s.tick();check(fabsf(s.s.pos-position)<.021f&&fabsf(s.s.vel-velocity)<.014f,"retarget maintains continuous position/velocity");drain(s,&events);finish(s,&events);
  int first=-1;for(auto&e:events)if(e.kind==PersonEventKind::Service){first=e.floor;break;}
  check(first==(late?4:1),late?"late call waits until return":"early call becomes intermediate stop");
 }
 {CallBook b;b.hall(2,1,1);b.hall(2,-1,2);b.car=4;b.served(2,1);check(!b.up&&b.down==4&&!b.car,"directional acknowledgement leaves opposite call");
  b=CallBook{};b.hall(1,1,1);b.car=16;int d=1;check(b.next(0,d,true)==4,"full car bypasses hall call while retaining cabin target");check(b.up==2,"bypassed hall remains registered");}
 {Simulator s;start(s);for(int i=0;i<8;i++)s.people.add(0,4,95,s.s.sim_ms);std::vector<PersonEvent>events;finish(s,&events);bool over=false,back=false;for(auto&e:events){over|=e.kind==PersonEventKind::Overload;back|=e.kind==PersonEventKind::StepBack;}check(over&&back,"natural overload and step-back");}
 {Simulator s;start(s);for(int i=0;i<128;i++)check(s.people.add(i%5,(i%5+1)%5,55,s.s.sim_ms),"fill static pool");check(!s.people.add(0,1,55,s.s.sim_ms),"pool bounded");drain(s);ticks(s,1);check(s.s.traffic.suppressed==1,"suppressed arrivals counted");finish(s);}
 {Simulator s;start(s);s.people.add(4,0,80,s.s.sim_ms);ticks(s,80);auto pos=s.s.pos;auto now=s.s.sim_ms;s.s.paused=true;ticks(s,1000);check(s.s.pos==pos&&s.s.sim_ms==now,"pause freezes world");s.s.paused=false;s.end_run();check(s.people.active()==0&&s.s.calls==0&&s.s.traffic.onboard==0,"stop clears people/calls/load");s.begin_run();ticks(s,1000);check(s.people.active()==0&&s.s.trips==0,"restart has no orphan calls");}
 {TrafficSettings p;p.clock=TrafficClock::Continuous;check(traffic_period(p,0).per_hour==120,"continuous without RTC");p.clock=TrafficClock::Daily;check(traffic_period(p,0).per_hour==0,"daily requires RTC");
  auto epoch=[](int y,int mo,int d,int h,int mi=0){return to_epoch({y,mo,d,h,mi,0});};
  check(berlin_epoch(epoch(2026,3,29,0,59))==epoch(2026,3,29,1,59),"before summer transition");check(berlin_epoch(epoch(2026,3,29,1))==epoch(2026,3,29,3),"summer transition");
  check(berlin_epoch(epoch(2026,10,25,0,59))==epoch(2026,10,25,2,59),"before winter transition");check(berlin_epoch(epoch(2026,10,25,1))==epoch(2026,10,25,2),"winter transition");
  p.profile=TrafficProfile::Office;auto office=traffic_period(p,epoch(2026,12,15,7));check(office.incoming==80&&office.per_hour==240,"office morning");auto weekend=traffic_period(p,epoch(2026,12,19,7));check(weekend.per_hour==24,"office weekend");p.profile=TrafficProfile::Residential;check(traffic_period(p,epoch(2026,12,15,7)).outgoing==80,"residential morning");
 }
 {Simulator s;start(s);s.people.generate=true;s.people.settings.clock=TrafficClock::Daily;ticks(s,10000);check(s.s.traffic.clock_wait&&s.people.active()==0&&s.s.trips==0,"invalid RTC blocks daily arrivals");
  s.traffic_clock(to_epoch({2026,12,15,12,0,0}));ticks(s,1);check(!s.s.traffic.clock_wait&&s.people.active()==0,"valid RTC schedules rather than catching up missing time");
  s.traffic_clock(to_epoch({2026,12,19,12,0,0}));ticks(s,1);check(s.people.active()<=1,"clock jump cannot create an arrival wave");}
 {Simulator s;start(s);s.people.add(0,4,75,s.s.sim_ms);for(unsigned n=0;n<5000&&!s.moving();n++)ticks(s,1);auto active=s.people.active();auto weight=s.s.traffic.kg;s.inject(Fault::Power);ticks(s,100);check(s.people.active()==active&&s.s.traffic.kg==weight&&!s.moving(),"fault preserves passengers and physical weight");s.clear();finish(s);}
 {Simulator s;start(s);s.people.add(0,4,75,s.s.sim_ms);for(unsigned n=0;n<5000&&!s.people.crossing_active();n++)ticks(s,1);check(s.people.crossing_active(),"fire test reaches doorway");s.inject(Fault::Fire);ticks(s,1000);check(!s.moving()&&s.s.floor==0&&s.people.active()==1,"fire recall finishes crossing without losing passenger");s.clear();finish(s);}
 {Snapshot s;s.mode=Mode::People;s.traffic.kg=631;s.load=100;check(overloaded(s)&&(flags(s)&256),"exact kg overload flag survives rounded percentage");}
 for(auto profile:{TrafficProfile::Mixed,TrafficProfile::Residential,TrafficProfile::Office}){
  Simulator s;start(s);s.people.settings.profile=profile;s.people.settings.clock=TrafficClock::Daily;s.people.generate=true;s.traffic_clock(to_epoch({2026,12,15,0,0,0}));ticks(s,24*60*60*50);s.people.generate=false;finish(s);check(s.s.traffic.arrived==s.s.traffic.completed&&s.s.traffic.event_lost==0,"24h passenger conservation and event delivery");printf("PASS 24h profile %u: %u completed, %u suppressed\n",unsigned(profile),s.s.traffic.completed,s.s.traffic.suppressed);
 }
 printf("SUCCESS people model: %u assertions\n",checks);
}
