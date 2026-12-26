#pragma once
#include "lift/sim.h"
namespace lift10 {
// Reuses the Pico plant model; this namespace has no connection to real outputs.
enum Command:uint8_t {Start=0,Stop,Pause,Resume,Clear,Floor0,Floor1,Floor2,Floor3,Floor4,Fault1,Fault2,Fault3,Fault4,Fault5,Fault6,Fault7,Fault8,Fault9};
class Controller {
    uint32_t last=0;
public:
    lift::Simulator model;bool enabled=false,emergencyActive=false,emergencyHold=false;uint32_t overruns=0,generation=0;
    bool timeReady=true,timeHold=false,pendingAutostart=false;
    void begin(bool on,uint8_t mode,bool autostart,uint32_t now,bool clockReady=true){enabled=on;timeReady=clockReady;timeHold=false;pendingAutostart=on&&autostart&&!clockReady;model=lift::Simulator{};model.mode(lift::Mode(mode));model.end_run();if(on&&autostart&&clockReady)model.begin_run();last=now;}
    void setTimeReady(bool ready,uint32_t now){
        if(!ready){if(model.s.running&&!model.s.paused){model.s.paused=true;timeHold=true;}last=now;}
        timeReady=ready;
        if(ready&&pendingAutostart&&!emergencyActive&&!emergencyHold){pendingAutostart=false;command(Start);last=now;}
    }
    bool command(unsigned c){
        if(!enabled||c>Fault9)return false;
        if(!timeReady&&c!=Stop)return false;
        if(emergencyActive||(emergencyHold&&c!=Resume&&c!=Stop))return false;
        if(c==Resume||c==Stop)emergencyHold=false;
        if(c==Start||c==Resume||c==Stop){timeHold=false;pendingAutostart=false;}
        bool running=model.s.running;if((c==Start&&!running)||(c==Stop&&running))generation++;
        if(c==Start)model.begin_run();else if(c==Stop)model.end_run();else if(c==Pause)model.s.paused=true;else if(c==Resume)model.s.paused=false;
        else if(c==Clear)model.clear();else if(c>=Floor0&&c<=Floor4)model.call(c-Floor0);else model.inject(lift::Fault(c-Fault1+1));return true;
    }
    void emergency(bool active,uint32_t now){if(active&&!emergencyActive&&enabled)emergencyHold=true;emergencyActive=active;if(emergencyHold)last=now;}
    void tick(uint32_t now,bool callBusy=false){
        if(callBusy||!enabled||emergencyHold||!timeReady){last=now;return;}
        uint32_t elapsed=now-last;if(elapsed>100){overruns++;last=now-100;elapsed=100;}
        while(elapsed>=20){model.tick(20);last+=20;elapsed-=20;}
    }
};
}
