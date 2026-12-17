#pragma once
#include "sim.h"
namespace lift {
enum class UiAction { None,SdStop };
struct Menu {
 bool open=true,people_menu=false,blocked=false;unsigned selected=0,page=0;
 unsigned count()const{
#ifdef SIM_PICO2W_LCD
  return people_menu?4:7;
#else
  return 6;
#endif
 }
 void previous(){if(!open){open=true;selected=0;}else selected=(selected+count()-1)%count();blocked=false;}
 static const char* label(const Snapshot&s,unsigned i){
  switch(i){case 0:return s.running?"BEENDEN":"STARTEN";case 1:return s.paused?"WEITER":"PAUSE";case 2:return "MODUS";case 3:return "ANZEIGE";case 4:return "SD FREI";
#ifdef SIM_PICO2W_LCD
   case 5:return "PERSONEN SETUP";
#endif
   default:return "ZURUECK";}
 }
 void key0(bool held=false){blocked=false;if(held){open=!open;people_menu=false;selected=0;}else if(open)selected=(selected+1)%count();else{open=true;people_menu=false;selected=0;}}
 UiAction key1(Simulator&sim,bool held=false){
  if(held){open=false;page=2;return UiAction::SdStop;}
  if(!open){if(sim.s.running){sim.s.paused=!sim.s.paused;++sim.s.seq;}return UiAction::None;}
  blocked=false;
  if(people_menu){
   if(selected==3){people_menu=false;selected=5;return UiAction::None;}
   if(sim.s.running){blocked=true;return UiAction::None;}auto v=sim.people.settings;
   if(selected==0)v.profile=TrafficProfile((unsigned(v.profile)+1)%3);
   if(selected==1)v.clock=TrafficClock((unsigned(v.clock)+1)%2);
   if(selected==2)v.intensity=TrafficIntensity((unsigned(v.intensity)+1)%3);
   sim.traffic(v);return UiAction::None;
  }
  switch(selected){
   case 0:if(sim.s.running){sim.end_run();open=true;}else{sim.begin_run();open=false;}page=0;selected=0;break;
   case 1:if(sim.s.running){sim.s.paused=!sim.s.paused;++sim.s.seq;open=false;}break;
   case 2:{
#ifdef SIM_PICO2W_LCD
    unsigned modes=4;
#else
    unsigned modes=3;
#endif
    if(!sim.mode(Mode((unsigned(sim.s.mode)+1)%modes))){blocked=true;break;}sim.next_demo=sim.s.sim_ms+90000;if(sim.s.mode==Mode::Manual)sim.s.calls=0;break;}
   case 3:
#ifdef SIM_PICO2W_LCD
    page=(page+1)%4;
#else
    page=(page+1)%3;
#endif
    open=false;break;
   case 4:page=2;open=false;return UiAction::SdStop;
#ifdef SIM_PICO2W_LCD
   case 5:people_menu=true;selected=0;break;
#endif
   default:open=false;break;
  }
  return UiAction::None;
 }
};
}
