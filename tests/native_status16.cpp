#include "touch_core.h"
#include <cassert>
#include <cstring>
#include <cstdio>
int main(){
    using T=touch08::View::Telemetry;using C=touch08::View::Call;int checks=0;
    auto verify=[&](bool ok){assert(ok);checks++;};
    auto state=[](bool enabled=true,bool wifi=true,bool storageFault=false,bool checking=false,bool sending=false,bool paused=false,bool fault=false,bool identity=true,bool ack=true,uint32_t age=100,uint32_t interval=10000){return touch08::telemetryIndicator(enabled,wifi,storageFault,checking,sending,paused,fault,identity,ack,age,interval);};
    verify(state(false)==T::Off);verify(state(true,false)==T::Waiting);
    verify(state(true,true,true)==T::Fault);
    verify(state(true,true,false,true)==T::Checking);
    verify(state(true,true,false,false,true)==T::Sending);
    verify(state(true,true,false,false,false,true)==T::Paused);
    verify(state(true,true,false,false,false,false,true)==T::Fault);
    verify(state()==T::Confirmed);
    // An identity GET returning 200 is not a telemetry acknowledgement.
    verify(state(true,true,false,false,false,false,false,true,false)==T::Waiting);
    verify(state(true,true,false,false,false,false,false,false,true)==T::Waiting);
    verify(state(true,true,false,false,false,false,false,true,true,30001)==T::Stale);
    verify(state(true,true,false,false,false,false,false,true,true,180000,60000)==T::Confirmed);
    verify(state(true,true,false,false,false,false,false,true,true,180001,60000)==T::Stale);
    uint32_t now=20,ack=UINT32_MAX-20;
    verify(state(true,true,false,false,false,false,false,true,true,now-ack)==T::Confirmed);
    verify(touch08::callIndicator(-1,1,false,false,false,false,false)==C::Idle);
    verify(touch08::callIndicator(-1,1,true,false,false,true,false)==C::Connecting);
    verify(touch08::callIndicator(1,1,false,false,false,false,false)==C::Connecting);
    verify(touch08::callIndicator(1,1,false,true,false,false,false)==C::Emergency);
    verify(touch08::callIndicator(1,1,false,true,true,false,false)==C::Service);
    verify(touch08::callIndicator(-1,1,false,false,false,true,false)==C::Service);
    verify(touch08::callIndicator(0,3,false,true,false,false,false)==C::Test);
    verify(touch08::callIndicator(0,2,false,true,false,false,false)==C::Test);
    verify(touch08::callIndicator(-1,1,false,false,false,false,true)==C::Test);
    touch08::View v;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: AUS"));v.simulator=true;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: GESTOPPT"));v.simRunning=true;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: LAEUFT"));v.simPaused=true;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: PAUSE"));v.simFault=2;v.simEmergency=v.simBlocked=true;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: RUFHALT"));v.simBlocked=false;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: HALT / FORTSETZEN"));v.simEmergency=v.simPaused=false;
    verify(!strcmp(touch08::simulatorLabel(v),"SIM: FEHLER"));
    printf("{\"checks\":%d,\"success\":true}\n",checks);
}
