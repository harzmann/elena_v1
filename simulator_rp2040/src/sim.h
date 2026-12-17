#pragma once
#include <stdint.h>
#include <math.h>
#include <algorithm>
#include "people_types.h"

namespace lift {
enum class State:uint8_t { Boot,Idle,Closing,Locking,Accelerating,Cruising,Braking,Leveling,Opening,Open,Obstruction,Overload,Emergency,PowerFail,Rescue,Fire,Inspection,Maintenance,DoorFault,SafetyStop };
enum class Fault:uint8_t { None,Obstruction,Overload,Emergency,Power,Fire,Inspection,Maintenance,Door,Safety };
enum class Mode:uint8_t { Normal,Demo,Manual,People };
inline const char* mode_name(Mode m){return m==Mode::People?"PERSONEN":m==Mode::Demo?"DEMO":m==Mode::Manual?"MANUELL":"NORMAL";}
inline const char* name(State s) {
 static const char* n[]={"START","BEREIT","TUER ZU","VERRIEGELN","ANFAHREN","FAHRT","BREMSEN","BUENDIG","TUER AUF","OFFEN","LICHTSCHRANKE","UEBERLAST","NOTHALT","NETZAUSFALL","BEFREIUNG","BRANDFAHRT","INSPEKTION","WARTUNG","TUERFEHLER","SICHERHEIT"};
 return n[(unsigned)s];
}
struct Snapshot {
 State state=State::Boot; Fault fault=Fault::None; Mode mode=Mode::Normal;
 float pos=0,vel=0,door=0; int8_t floor=0,target=0,dir=0; uint8_t load=0,calls=0;
 bool locked=false,power=true,safety=true,alarm=false,paused=false,running=true;
 uint32_t trips=0,seq=0; uint64_t sim_ms=0;
 TrafficView traffic;
};
}
#include "people.h"
namespace lift {
// Monotonic, deterministic 20 ms plant model. No peripheral access here.
class Simulator {
public:
 Snapshot s; uint32_t initial_seed=0x20405,rng=0x20405;
 float age=0,remain=0,origin=0,distance=0,ta=0,tc=0,peak=0;
 uint64_t next_call=8000,next_demo=90000; unsigned demo_index=0;
 bool auto_clear=false; uint64_t clear_at=0;
 bool inspection_journey=false;
 People people;uint64_t generation=0;
 void reset_run(bool run){uint32_t seq=s.seq+1;Mode m=s.mode;uint64_t now=s.sim_ms;
  if(run)++generation;people.reset(generation,initial_seed,now,run&&m==Mode::People);
  s=Snapshot{};s.mode=m;s.seq=seq;s.running=run;rng=initial_seed;
  age=remain=origin=distance=ta=tc=peak=0;next_call=8000;next_demo=90000;demo_index=0;auto_clear=false;clear_at=0;inspection_journey=false;
  if(m==Mode::People)people.publish(*this);
 }
 void begin_run(){if(!s.running)reset_run(true);}
 void end_run(){if(s.running)reset_run(false);}
 void state(State n) {if(s.state!=n){s.state=n;age=0;++s.seq;}}
 bool at_floor()const{return fabsf(s.pos-roundf(s.pos/3.f)*3.f)<.015f;}
 void locate(){s.floor=at_floor()?int8_t(lroundf(s.pos/3.f)):-1;}
 uint32_t random(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
 void call(unsigned f){if(s.mode!=Mode::People&&s.running&&f<5){s.calls|=1u<<f;++s.seq;}}
 bool mode(Mode m){if(unsigned(m)>3||(s.running&&(m==Mode::People||s.mode==Mode::People)))return false;s.mode=m;if(m==Mode::People)people.publish(*this);++s.seq;return true;}
 bool traffic(TrafficSettings v){if(s.running||unsigned(v.profile)>2||unsigned(v.clock)>1||unsigned(v.intensity)>2)return false;people.settings=v;people.publish(*this);++s.seq;return true;}
 void traffic_clock(uint32_t epoch){people.clock(epoch,s.sim_ms);}
 bool moving()const{return fabsf(s.vel)>.0001f;}
 void inject(Fault f,bool timed=false){
  if(!s.running)return;
  if(f==Fault::None){clear();return;}
  if(s.fault!=Fault::None)return;
  const bool needs_landing=f==Fault::Obstruction||f==Fault::Overload||f==Fault::Door||f==Fault::Inspection||f==Fault::Maintenance;
  if(needs_landing&&(moving()||!at_floor()))return;
  s.fault=f; auto_clear=timed;clear_at=s.sim_ms+15000;
  if(f==Fault::Obstruction || f==Fault::Overload || f==Fault::Door){
   // Passenger/door conditions are injected at a landing, never open a moving car.
   if(moving() || !at_floor()){s.fault=Fault::None;auto_clear=false;return;}
   if(f==Fault::Overload){if(s.mode!=Mode::People)s.load=115;s.locked=false;state(State::Overload);}
   if(f==Fault::Obstruction){s.locked=false;state(State::Obstruction);}
   if(f==Fault::Door){s.locked=false;state(State::DoorFault);}
  } else if(f==Fault::Fire){s.calls=1;state(moving()?s.state:State::Fire);}
  else if(f==Fault::Inspection || f==Fault::Maintenance){
   if(moving() || !at_floor()){s.fault=Fault::None;auto_clear=false;return;}
   s.calls=0;state(f==Fault::Inspection?State::Inspection:State::Maintenance);
  } else {
   if(f==Fault::Power)s.power=false;
   if(f==Fault::Safety)s.safety=false;
   if(f==Fault::Emergency)s.alarm=true;
   state(f==Fault::Power?State::PowerFail:f==Fault::Safety?State::SafetyStop:State::Emergency);
  }
  ++s.seq;
 }
 void clear(){
  if(moving())return;
  auto_clear=false;inspection_journey=false;
  s.fault=Fault::None;s.power=true;s.safety=true;s.alarm=false;
  if(s.mode!=Mode::People){if(s.load>100)s.load=45;s.calls=0;}
  if(!at_floor()){s.target=std::max(0,std::min(4,int(lroundf(s.pos/3.f))));s.locked=true;state(State::Rescue);}
  else {s.target=s.floor;s.locked=false;state(State::Opening);}
  ++s.seq;
 }
 void start(){
  origin=s.pos;distance=fabsf(s.target*3.f-origin);s.dir=(s.target*3.f>origin)?1:-1;
  const float a=.65f,v=1.f;
  peak=std::min(v,sqrtf(std::max(0.f,distance-.05f)*a));ta=peak/a;
  tc=peak>0?std::max(0.f,(distance-.05f-peak*peak/a)/peak):0;
  remain=0;state(State::Accelerating);
 }
 void tick(unsigned dt_ms=20){
  if(!s.running||s.paused)return;
  const float dt=dt_ms*.001f; s.sim_ms+=dt_ms;age+=dt;
  if(auto_clear && s.sim_ms>=clear_at && !moving())clear();
  if(s.mode==Mode::People){people.tick(*this,dt);return;}
  if(s.mode!=Mode::Manual && s.fault==Fault::None && s.sim_ms>=next_call){call(random()%5);next_call=s.sim_ms+8000+random()%17001;}
  if(s.mode==Mode::Demo && s.fault==Fault::None && s.sim_ms>=next_demo){
   Fault f=Fault(1+demo_index%9);
   bool landing=(f==Fault::Obstruction||f==Fault::Overload||f==Fault::Door||f==Fault::Inspection||f==Fault::Maintenance);
   if(!landing || ((s.state==State::Open||s.state==State::Idle)&&at_floor())) {inject(f,true);++demo_index;next_demo=s.sim_ms+90000;}
  }
  switch(s.state){
  case State::Boot: if(age>=2)state(State::Idle);break;
  case State::Idle:case State::Fire:
   if(s.state==State::Fire && age<1.f)break;
   if(s.fault==Fault::Fire && s.floor==0){s.locked=false;state(State::Opening);break;}
   if(s.calls){int best=-1;float d=99;for(int f=0;f<5;f++)if(s.calls&(1u<<f)){float x=fabsf(f*3.f-s.pos);if(x<d){best=f;d=x;}}
    s.target=best;if(best==s.floor){s.calls&=~(1u<<best);state(State::Opening);}else state(State::Closing);}
   break;
  case State::Closing:
   s.door=std::max(0.f,s.door-dt*50);if(s.door==0){s.locked=false;state(State::Locking);}break;
  case State::Locking:
   if(age>=.6f){s.locked=true;start();}break;
  case State::Accelerating:case State::Cruising:case State::Braking:{
   remain+=dt;float t=remain,x,v;
   if(t<ta){x=.5f*.65f*t*t;v=.65f*t;state(State::Accelerating);}
   else if(t<ta+tc){x=.5f*peak*ta+peak*(t-ta);v=peak;state(State::Cruising);}
   else if(t<2*ta+tc){float u=t-ta-tc;x=.5f*peak*ta+peak*tc+peak*u-.5f*.65f*u*u;v=peak-.65f*u;state(State::Braking);}
   else {x=distance-.05f;v=0;state(State::Leveling);}
   s.pos=origin+s.dir*x;s.vel=s.dir*v;locate();break;}
  case State::Leveling:case State::Rescue:{
   float delta=s.target*3.f-s.pos;float step=(s.state==State::Rescue?.15f:.08f)*dt;
   s.dir=delta>=0?1:-1;
   if(fabsf(delta)<=step){s.pos=s.target*3.f;s.vel=0;s.dir=0;locate();++s.trips;s.calls&=~(1u<<s.target);s.locked=false;
    if(s.fault==Fault::Fire && s.floor!=0){s.calls=1;state(State::Fire);}else state(State::Opening);
   }else{s.vel=s.dir*(s.state==State::Rescue?.15f:.08f);s.pos+=s.dir*step;locate();}break;}
  case State::Opening:case State::Obstruction:case State::Overload:
   s.door=std::min(100.f,s.door+dt*50);
   if(s.door==100 && s.state==State::Opening){s.load=15+random()%71;state(State::Open);}break;
  case State::Open:
   if(s.fault==Fault::Fire)break;
   if(age>=4.5f){if(s.calls)state(State::Idle);else {s.target=s.floor;state(State::Closing);}}break;
  case State::Inspection:
   if(s.calls){
    for(int f=0;f<5;f++)if(s.calls&(1u<<f)){s.target=f;break;}
    if(s.door>0){s.door=std::max(0.f,s.door-dt*50);age=0;break;}
    if(age<.6f)break;
    s.locked=true;float delta=s.target*3.f-s.pos;
    if(fabsf(delta)<.3f*dt){s.pos=s.target*3.f;s.vel=0;s.dir=0;locate();s.calls&=~(1u<<s.target);if(inspection_journey)++s.trips;inspection_journey=false;++s.seq;}
    else {inspection_journey=true;s.dir=delta>0?1:-1;s.vel=s.dir*.3f;s.pos+=s.vel*dt;locate();}
   }break;
  case State::DoorFault:case State::Maintenance:break;
  case State::Emergency:case State::PowerFail:case State::SafetyStop:
   if(moving()){float v=fabsf(s.vel),nv=std::max(0.f,v-1.6f*dt);s.pos+=s.dir*(v+nv)*.5f*dt;s.pos=std::max(0.f,std::min(12.f,s.pos));s.vel=s.dir*nv;locate();if(nv==0)s.dir=0;}break;
  }
  // Closing an idle car does not create a zero-distance journey.
  if(s.state==State::Locking && fabsf(s.target*3.f-s.pos)<.001f){s.locked=true;s.dir=0;state(State::Idle);}
 }
};
inline bool overloaded(const Snapshot&s){return s.load>100||(s.mode==Mode::People&&s.traffic.kg>630)||s.fault==Fault::Overload;}
inline uint16_t flags(const Snapshot&s){return (s.door>=99?1:0)|(s.locked?2:0)|(fabsf(s.vel)>.0001f?4:0)|(s.dir>0?8:0)|(s.dir<0?16:0)|(s.safety?32:0)|(s.power?64:0)|(s.alarm?128:0)|(overloaded(s)?256:0)|(s.fault==Fault::Inspection?512:0)|(s.fault==Fault::Fire?1024:0)|(s.fault==Fault::Maintenance?2048:0)|(s.state==State::Leveling?4096:0)|(s.floor>=0?8192:0);}
inline uint8_t crc8(const uint8_t*p,unsigned n){uint8_t c=0;while(n--){c^=*p++;for(int i=0;i<8;i++)c=(c&128)?uint8_t((c<<1)^7):uint8_t(c<<1);}return c;}
inline void packet(const Snapshot&s,uint32_t uptime,uint32_t epoch,uint8_t health,uint8_t*b){
 auto w16=[&](int i,uint16_t v){b[i]=v;b[i+1]=v>>8;};auto w32=[&](int i,uint32_t v){w16(i,v);w16(i+2,v>>16);};
 b[0]=0xa5;b[1]=1;b[2]=32;b[3]=uint8_t(s.state);w16(4,s.seq);w32(6,uptime);w32(10,epoch);
 b[14]=uint8_t(s.floor);b[15]=s.target;b[16]=uint8_t(s.dir);b[17]=uint8_t(s.door);b[18]=s.load;b[19]=uint8_t(s.fault);
 w16(20,uint16_t(lroundf(s.pos*1000)));w16(22,uint16_t(int16_t(lroundf(s.vel*1000))));w16(24,flags(s));b[26]=s.calls;b[27]=uint8_t(s.mode);w16(28,s.trips);b[30]=health|(s.paused?4:0)|(!s.running?64:0);b[31]=crc8(b,31);
}
}
