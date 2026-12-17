#pragma once
#include "calendar.h"
#include <string.h>

namespace lift {
// ELENA passenger model. Dispatch sees button registers, never Person::target.
struct TrafficPeriod { double per_hour=0;uint8_t incoming=40,outgoing=40; };
inline uint32_t berlin_epoch(uint32_t utc){
 if(!utc)return 0;auto c=calendar(utc);
 auto transition=[&](int month){Calendar last{c.y,month,31,1,0,0};uint32_t t=to_epoch(last);return t-((t/86400+4)%7)*86400;};
 return utc+((utc>=transition(3)&&utc<transition(10))?7200:3600);
}
inline TrafficPeriod traffic_period(const TrafficSettings&s,uint32_t utc){
 TrafficPeriod p;const double rate[]={30,120,360};p.per_hour=rate[unsigned(s.intensity)];
 if(s.clock==TrafficClock::Continuous)return p;
 if(!utc){p.per_hour=0;return p;}
 uint32_t local=berlin_epoch(utc);auto c=calendar(local);unsigned wd=(local/86400+4)%7;
 bool morning=c.h>=6&&c.h<10,evening=c.h>=16&&c.h<22,night=c.h>=22||c.h<6;
 p.per_hour*=night?.05:(morning||evening?2.:1.);
 if(s.profile==TrafficProfile::Office&&(wd==0||wd==6))p.per_hour*=.1;
 if(s.profile!=TrafficProfile::Mixed&&(morning||evening)){
  bool incoming=(s.profile==TrafficProfile::Office)?morning:evening;p.incoming=incoming?80:10;p.outgoing=incoming?10:80;
 }return p;
}
struct CallBook {
 uint8_t up=0,down=0,car=0;uint64_t since[2][5]{};
 uint8_t all()const{return up|down|car;}
 bool hall(int f,int d,uint64_t now){if(f<0||f>4||!d||(f==0&&d<0)||(f==4&&d>0))return false;
  auto&m=d>0?up:down;uint8_t bit=uint8_t(1u<<f);if(m&bit)return false;m|=bit;since[d>0?0:1][f]=now;return true;
 }
 bool ahead(float pos,int d)const{for(int f=0;f<5;f++)if((all()&(1<<f))&&(f*3.f-pos)*d>.02f)return true;return false;}
 int oldest_floor(int&direction,int skip=-1)const{
  uint64_t best=~uint64_t(0);int floor=-1;
  for(int f=0;f<5;f++)for(int k=0;k<2;k++)if(f!=skip&&((k?down:up)&(1<<f))&&since[k][f]<best){best=since[k][f];floor=f;direction=k?-1:1;}
  return floor;
 }
 // LOOK/selective collective: nearest compatible stop, or outer turnaround call.
 int next(float pos,int&preference,bool full,int skip=-1)const{
  uint8_t halls=full?0:uint8_t(up|down);if(skip>=0)halls&=uint8_t(~(1u<<skip));if(!(car|halls))return -1;
  int floor=int(lroundf(pos/3.f));bool landed=fabsf(pos-floor*3.f)<.015f;
  if(!preference){int announced=0,old=oldest_floor(announced,skip);if(old>=0)preference=old*3.f>pos+.02f?1:old*3.f<pos-.02f?-1:announced;
   else for(int f=0;f<5;f++)if(car&(1<<f)){preference=f*3.f>=pos?1:-1;break;}}
  for(int pass=0;pass<2;pass++){
   uint8_t compatible=car|(halls&(preference>0?up:down));
   if(landed&&(compatible&(1<<floor)))return floor;
   int near=-1,outer=-1;float nd=99,od=-1;
   for(int f=0;f<5;f++){float d=(f*3.f-pos)*preference;if(d<=.02f)continue;
    if((compatible&(1<<f))&&d<nd){near=f;nd=d;}
    if((halls&(1<<f))&&d>od){outer=f;od=d;}}
   if(near>=0)return near;if(outer>=0)return outer;
   preference=-preference;
  }return -1;
 }
 int announce(int f,int preference)const{
  if(!preference)preference=(up&(1<<f))?1:-1;
  if(!ahead(f*3.f,preference)&&((preference>0?down:up)&(1<<f)))preference=-preference;
  return preference;
 }
 void served(int floor,int direction){car&=uint8_t(~(1u<<floor));(direction>0?up:down)&=uint8_t(~(1u<<floor));}
};
enum class PersonStage:uint8_t { Free,Waiting,Boarding,Onboard,Alighting,SteppingBack };
class People {
 struct Person {
  uint64_t arrived=0,boarded=0,due=0;uint32_t id=0;
  uint8_t origin=0,target=0,weight=0;PersonStage stage=PersonStage::Free;bool selected=false;
 }persons[128];
 PersonEvent events[128];unsigned head=0,count=0;uint32_t event_seq=0,next_id=0;uint64_t run_id=0;
 uint64_t next_arrival=0,opened=0,activity=0,overload_at=0;
 int passage=-1,last_boarder=-1,preference=0,announced=0,departure_floor=-1;
 bool service=false,scheduled=false,boarding_cutoff=false;
 uint16_t kg=0;uint8_t onboard=0;
 uint32_t arrived_count=0,completed=0,suppressed=0,lost=0;
 uint32_t utc=0;uint64_t utc_anchor=0;
 uint32_t rng=0x20405;
 double last_rate=0;
 uint32_t random(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
 uint64_t interval(double rate){double u=(double(random())+1.)/4294967297.;return uint64_t(-log(u)*3600000./rate)+20;}
 uint64_t crossing(){return 800+random()%801;}
 int desired(const Person&p)const{return p.target>p.origin?1:-1;}
 void emit(PersonEventKind kind,uint64_t now,const Person*p=nullptr,int floor=-1,int direction=0){
  if(count==128){++lost;return;}auto&e=events[(head+count++)%128];e=PersonEvent{};
  e.kind=kind;e.run=run_id;e.sequence=++event_seq;e.sim_ms=now;e.floor=int8_t(floor);e.direction=int8_t(direction);e.kg=kg;e.onboard=onboard;
  if(p){e.person=p->id;e.origin=p->origin;e.weight=p->weight;
   // Private destination is not exposed until a real cabin button was pressed.
   if(p->selected)e.target=p->target;
   if(p->boarded)e.wait_ms=uint32_t(p->boarded-p->arrived);
   if(kind==PersonEventKind::Exited)e.ride_ms=uint32_t(now-p->boarded);
  }
 }
 void press(Person&p,uint64_t now){if(calls.hall(p.origin,desired(p),now))emit(PersonEventKind::HallPress,now,&p,p.origin,desired(p));}
 template<class Car>void update_view(Car&c){
  auto&v=c.s.traffic;if(v.up!=calls.up||v.down!=calls.down||v.car!=calls.car||v.kg!=kg||v.arrived!=arrived_count||v.completed!=completed||v.clock_wait!=(settings.clock==TrafficClock::Daily&&!utc))++c.s.seq;
  v=TrafficView{};v.settings=settings;v.up=calls.up;v.down=calls.down;v.car=calls.car;v.kg=kg;v.onboard=onboard;v.service_direction=int8_t(announced);
  v.arrived=arrived_count;v.completed=completed;v.suppressed=suppressed;v.event_lost=lost;v.clock_wait=settings.clock==TrafficClock::Daily&&!utc;
  for(const auto&p:persons)if(p.stage==PersonStage::Waiting)++v.waiting[p.origin];
  c.s.calls=calls.all();c.s.load=uint8_t(std::min(200u,unsigned(kg)*100/630));
 }
 template<class Car>void begin_service(Car&c){
  announced=calls.announce(c.s.floor,preference);preference=announced;calls.served(c.s.floor,announced);
  opened=activity=c.s.sim_ms;service=true;boarding_cutoff=false;emit(PersonEventKind::Service,c.s.sim_ms,nullptr,c.s.floor,announced);
 }
 template<class Car>void exchange(Car&c,bool allow_board=true){
  uint64_t now=c.s.sim_ms;int f=c.s.floor;
  for(auto&p:persons)if(p.stage==PersonStage::Onboard&&!p.selected&&now>=p.due){p.selected=true;calls.car|=uint8_t(1u<<p.target);activity=now;emit(PersonEventKind::CarPress,now,&p,f);++c.s.seq;}
  if(passage>=0){auto&p=persons[passage];if(now<p.due)return;
   if(p.stage==PersonStage::Boarding){p.stage=PersonStage::Onboard;p.boarded=now;p.due=now+500+random()%1501;kg+=p.weight;++onboard;last_boarder=passage;emit(PersonEventKind::Boarded,now,&p,f);
    if(kg>630){overload_at=now+2000;c.state(State::Overload);emit(PersonEventKind::Overload,now,&p,f);}}
   else if(p.stage==PersonStage::Alighting){kg-=p.weight;--onboard;++completed;emit(PersonEventKind::Exited,now,&p,f);p.stage=PersonStage::Free;}
   else if(p.stage==PersonStage::SteppingBack){kg-=p.weight;--onboard;p.stage=PersonStage::Waiting;p.selected=false;p.boarded=0;emit(PersonEventKind::StepBack,now,&p,f);press(p,now);overload_at=0;c.state(State::Open);}
   passage=-1;activity=now;++c.s.seq;return;
  }
  if(kg>630){if(now>=overload_at&&last_boarder>=0){auto&p=persons[last_boarder];p.stage=PersonStage::SteppingBack;p.due=now+crossing();passage=last_boarder;}return;}
  if(!allow_board)return;
  for(int i=0;i<128;i++){auto&p=persons[i];if(p.stage==PersonStage::Onboard&&p.selected&&p.target==f){p.stage=PersonStage::Alighting;p.due=now+crossing();passage=i;emit(PersonEventKind::ExitStart,now,&p,f);return;}}
  // No boarding before all alighting passengers have finished their crossing.
  int waiting=-1;uint64_t oldest=~uint64_t(0);
  if(now-opened<10000&&onboard<8)for(int i=0;i<128;i++){auto&p=persons[i];if(p.stage==PersonStage::Waiting&&p.origin==f&&desired(p)==announced&&p.arrived<oldest){waiting=i;oldest=p.arrived;}}
  if(waiting>=0){auto&p=persons[waiting];p.stage=PersonStage::Boarding;p.due=now+crossing();passage=waiting;emit(PersonEventKind::BoardStart,now,&p,f);return;}
  bool unselected=false;for(auto&p:persons)if(p.stage==PersonStage::Onboard&&!p.selected)unselected=true;
  if(now-opened>=4500&&now-activity>=1500&&!unselected){
   bool remaining=false;for(auto&p:persons)if(p.stage==PersonStage::Waiting&&p.origin==f&&desired(p)==announced)remaining=true;
   if(!remaining)(announced>0?calls.up:calls.down)&=uint8_t(~(1u<<f));
   if(!boarding_cutoff){for(auto&p:persons)if(p.stage==PersonStage::Waiting&&p.origin==f){emit(PersonEventKind::LeftBehind,now,&p,f,desired(p));press(p,now);}boarding_cutoff=true;}
   departure_floor=onboard?f:-1;service=false;c.s.target=f;c.state(State::Closing);
  }
 }
 template<class Car>void arrive(Car&c){c.s.pos=c.s.target*3.f;c.s.vel=0;c.s.dir=0;c.locate();if(c.s.floor!=departure_floor)departure_floor=-1;++c.s.trips;c.s.locked=false;service=false;c.state(c.s.fault==Fault::Fire&&c.s.floor!=0?State::Fire:State::Opening);}
 template<class Car>void motion(Car&c,float dt){
  int d=c.s.dir;float remaining=(c.s.target*3.f-c.s.pos)*d;
  if(c.s.fault==Fault::None&&c.s.state!=State::Braking){
   uint8_t eligible=calls.car|(full()?0:(d>0?calls.up:calls.down));
   float brake=c.s.vel*c.s.vel/(2*.65f)+.05f+fabsf(c.s.vel)*dt+.025f;
   for(int f=0;f<5;f++){float distance=(f*3.f-c.s.pos)*d;if((eligible&(1<<f))&&distance>=brake&&distance<remaining-.02f){c.s.target=f;remaining=distance;++c.s.seq;}}
  }
  float v=fabsf(c.s.vel),room=std::max(0.f,remaining-.05f);
  float safe=std::max(0.f,sqrtf(2*.65f*room+.25f*.65f*.65f*dt*dt)-.5f*.65f*dt);
  float nv=std::min(1.f,std::min(v+.65f*dt,safe));float step=(v+nv)*.5f*dt;
  if(room<=step+.00001f){c.s.pos=c.s.target*3.f-d*.05f;c.s.vel=0;c.locate();c.state(State::Leveling);return;}
  c.s.pos+=d*step;c.s.vel=d*nv;c.locate();c.state(nv<v-.00001f?State::Braking:nv>=.999f?State::Cruising:State::Accelerating);
 }
public:
 TrafficSettings settings;CallBook calls;bool generate=true;
 void clock(uint32_t epoch,uint64_t sim_ms){utc=epoch;utc_anchor=sim_ms;}
 void reset(uint64_t run,uint32_t seed,uint64_t now,bool start){
  if(run_id)emit(PersonEventKind::RunEnd,now);for(auto&p:persons)p=Person{};calls=CallBook{};
  next_arrival=opened=activity=overload_at=0;passage=last_boarder=departure_floor=-1;preference=announced=0;service=scheduled=boarding_cutoff=false;
  kg=0;onboard=0;arrived_count=completed=suppressed=0;next_id=0;run_id=start?run:0;rng=seed;utc_anchor=0;last_rate=0;
  if(start)emit(PersonEventKind::RunStart,0);
 }
 bool pop(PersonEvent&e){if(!count)return false;e=events[head];head=(head+1)%128;--count;return true;}
 bool peek(PersonEvent&e)const{if(!count)return false;e=events[head];return true;}
 uint32_t lost_events()const{return lost;}
 unsigned active()const{unsigned n=0;for(const auto&p:persons)n+=p.stage!=PersonStage::Free;return n;}
 bool full()const{return onboard>=8||kg>=630;}
 bool crossing_active()const{return passage>=0;}
 bool add(unsigned origin,unsigned target,unsigned weight,uint64_t now){
  if(origin>4||target>4||origin==target||weight<55||weight>95)return false;
  for(auto&p:persons)if(p.stage==PersonStage::Free){p=Person{};p.id=++next_id;p.origin=uint8_t(origin);p.target=uint8_t(target);p.weight=uint8_t(weight);p.arrived=now;p.stage=PersonStage::Waiting;++arrived_count;emit(PersonEventKind::Arrival,now,&p,origin,desired(p));press(p,now);return true;}
  ++suppressed;emit(PersonEventKind::Suppressed,now);return false;
 }
 template<class Car>void tick(Car&c,float dt){
  uint64_t now=c.s.sim_ms;uint32_t epoch=utc?utc+uint32_t((now-utc_anchor)/1000):0;
  auto period=traffic_period(settings,epoch);
  if(period.per_hour!=last_rate){scheduled=false;last_rate=period.per_hour;}
  if(!generate||!period.per_hour||c.s.fault!=Fault::None)scheduled=false;
  else {if(!scheduled){next_arrival=now+interval(period.per_hour);scheduled=true;}
   if(now>=next_arrival){unsigned r=random()%100,o,t;if(r<period.incoming){o=0;t=1+random()%4;}else if(r<unsigned(period.incoming+period.outgoing)){o=1+random()%4;t=0;}else{o=1+random()%4;do{t=1+random()%4;}while(t==o);}
    add(o,t,55+random()%41,now);next_arrival=now+interval(period.per_hour);}}
  bool blocked=c.s.fault!=Fault::None;
  // A fire recall may supersede normal calls, never an occupied doorway or
  // the measured overload interlock. Finish only the existing safe crossing.
  if(c.s.fault==Fault::Fire&&(passage>=0||kg>630)&&c.s.floor>=0&&c.s.door==100){exchange(c,false);update_view(c);return;}
  switch(c.s.state){
  case State::Boot:if(c.age>=2)c.state(State::Idle);break;
  case State::Idle:case State::Fire:{
   if(blocked&&c.s.fault!=Fault::Fire)break;
   int next=c.s.fault==Fault::Fire?0:calls.next(c.s.pos,preference,full(),departure_floor);
   if(next>=0){c.s.target=next;if(next==c.s.floor){c.s.locked=false;service=false;c.state(State::Opening);}else c.state(State::Closing);}break;}
  case State::Closing:
   if(blocked&&c.s.fault!=Fault::Fire)break;
   c.s.door=std::max(0.f,c.s.door-dt*50);if(c.s.door==0){c.s.locked=false;c.state(State::Locking);}break;
  case State::Locking:
   if(blocked&&c.s.fault!=Fault::Fire)break;
   if(c.age>=.6f){int next=c.s.fault==Fault::Fire?0:calls.next(c.s.pos,preference,full(),departure_floor);
    c.s.locked=true;if(next<0||next==c.s.floor){if(next==c.s.floor){c.s.locked=false;service=false;c.state(State::Opening);}else c.state(State::Idle);}
    else{c.s.target=next;c.s.dir=next*3.f>c.s.pos?1:-1;c.state(State::Accelerating);}}break;
  case State::Accelerating:case State::Cruising:case State::Braking:motion(c,dt);break;
  case State::Leveling:case State::Rescue:{float delta=c.s.target*3.f-c.s.pos;float speed=c.s.state==State::Rescue?.15f:.08f;
   if(fabsf(delta)<=speed*dt)arrive(c);else{c.s.dir=delta>0?1:-1;c.s.vel=c.s.dir*speed;c.s.pos+=c.s.vel*dt;c.locate();}break;}
  case State::Opening:case State::Open:case State::Overload:case State::Obstruction:
   c.s.door=std::min(100.f,c.s.door+dt*50);
   if(c.s.door==100&&c.s.state==State::Opening){c.state(State::Open);if(!blocked)begin_service(c);}
   if(c.s.door==100&&!blocked){if(!service)begin_service(c);exchange(c);}
   if(c.s.fault==Fault::Fire&&c.s.floor!=0){c.s.target=0;c.state(State::Closing);}break;
  case State::Emergency:case State::PowerFail:case State::SafetyStop:
   if(c.moving()){float v=fabsf(c.s.vel),nv=std::max(0.f,v-1.6f*dt);c.s.pos+=c.s.dir*(v+nv)*.5f*dt;c.s.pos=std::max(0.f,std::min(12.f,c.s.pos));c.s.vel=c.s.dir*nv;c.locate();if(nv==0)c.s.dir=0;}break;
  default:break;
  }
  update_view(c);
 }
 template<class Car>void publish(Car&c){update_view(c);}
};
}
