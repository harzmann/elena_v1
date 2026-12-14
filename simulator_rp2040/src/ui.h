#pragma once
#include "sim.h"
namespace lift {
enum class UiAction { None,SdStop };
struct Menu {
 bool open=true;unsigned selected=0,page=0;
 static const char* label(const Snapshot&s,unsigned i){
  switch(i){case 0:return s.running?"BEENDEN":"STARTEN";case 1:return s.paused?"WEITER":"PAUSE";case 2:return "MODUS";case 3:return "ANZEIGE";case 4:return "SD FREI";default:return "ZURUECK";}
 }
 void key0(bool held=false){if(held){open=!open;selected=0;}else if(open)selected=(selected+1)%6;else{open=true;selected=0;}}
 UiAction key1(Simulator&sim,bool held=false){
  if(held){open=false;page=2;return UiAction::SdStop;}
  if(!open){if(sim.s.running){sim.s.paused=!sim.s.paused;++sim.s.seq;}return UiAction::None;}
  switch(selected){
   case 0:if(sim.s.running){sim.end_run();open=true;}else{sim.begin_run();open=false;}page=0;selected=0;break;
   case 1:if(sim.s.running){sim.s.paused=!sim.s.paused;++sim.s.seq;open=false;}break;
   case 2:sim.mode(Mode((unsigned(sim.s.mode)+1)%3));sim.next_demo=sim.s.sim_ms+90000;if(sim.s.mode==Mode::Manual)sim.s.calls=0;break;
   case 3:
#ifdef SIM_PICO2W_LCD
    page=(page+1)%4;
#else
    page=(page+1)%3;
#endif
    open=false;break;
   case 4:page=2;open=false;return UiAction::SdStop;
   default:open=false;break;
  }
  return UiAction::None;
 }
};
}
