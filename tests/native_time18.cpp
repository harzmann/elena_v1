#include "lift_integration.h"
#include "time_policy18.h"
#include <cassert>
#include <cstdio>
#include <cstring>
int main(){
    int n=0;auto check=[&](bool ok){assert(ok);++n;};
    lift10::Controller c;c.begin(true,0,true,0,false);
    check(!c.model.s.running&&c.pendingAutostart&&!c.timeReady);
    check(!c.command(lift10::Start));check(!c.command(lift10::Resume));
    c.tick(5000);check(!c.model.s.running&&c.model.s.trips==0);
    c.setTimeReady(true,5000);check(c.model.s.running&&!c.pendingAutostart);
    c.command(lift10::Floor4);for(unsigned t=5020;t<20000;t+=20)c.tick(t);
    check(c.model.s.pos>0);
    c.setTimeReady(false,20000);auto p=c.model.s.pos;
    check(c.model.s.paused&&c.timeHold);c.tick(40000);check(c.model.s.pos==p);
    check(!c.command(lift10::Floor0));
    c.setTimeReady(true,40000);c.tick(41000);check(c.model.s.paused&&c.model.s.pos==p);
    check(c.command(lift10::Resume)&&!c.timeHold&&!c.model.s.paused);
    c.emergency(true,41000);p=c.model.s.pos;c.tick(42000);
    check(c.model.s.pos==p&&!c.command(lift10::Resume));
    c.emergency(false,42000);check(c.emergencyHold);check(c.command(lift10::Resume));
    c.begin(true,0,true,0,false);check(c.command(lift10::Stop));
    c.setTimeReady(true,1000);check(!c.model.s.running&&!c.pendingAutostart);
    c.begin(true,0,true,0,false);c.emergency(true,100);
    c.setTimeReady(true,1000);check(!c.model.s.running&&c.pendingAutostart);
    c.emergency(false,2000);check(!c.model.s.running);
    check(c.command(lift10::Stop));check(!c.pendingAutostart);
    c.begin(true,0,true,0);check(c.model.s.running); // legacy default remains valid
    for(auto s:{"2026-12-14T16:30:00Z","2024-02-29T23:59:59Z","2020-01-01T00:00:00Z","2099-12-31T23:59:59Z"})check(time18::datedStamp(s));
    check(!time18::datedStamp(nullptr));
    for(auto s:{"","null","2026-02-29T00:00:00Z","2024-02-30T00:00:00Z","2026-13-01T00:00:00Z","2026-12-14T24:00:00Z","2026-12-14T12:60:00Z","2019-12-31T23:59:59Z","2100-01-01T00:00:00Z","2026-12-14T12:30:60Z","2026-12-14 12:30:00Z","2026-12-14T12:30:00+01:00","2026-12-14T12:30:0xZ"})check(!time18::datedStamp(s));
    touch08::View v;v.simulator=true;v.simClockBlocked=true;
    check(!strcmp(touch08::simulatorLabel(v),"SIM: ZEIT FEHLT"));
    v.simClockBlocked=false;v.simTimeHold=true;
    check(!strcmp(touch08::simulatorLabel(v),"SIM: ZEITPAUSE / FORTSETZEN"));
    v.simEmergency=v.simBlocked=true;
    check(!strcmp(touch08::simulatorLabel(v),"SIM: RUFHALT"));
    printf("{\"success\":true,\"checks\":%d}\n",n);
}
