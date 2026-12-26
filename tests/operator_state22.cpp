// Copyright (c) 2026 Jörg Harzmann. Real firmware state policy rejects unaccepted and stale call indications.
#include "operator_state22.h"
#include "touch_core.h"
#include <cassert>
int main(){
 operator22::State s;
 assert(!s.connected);
 assert(s.receive("first","first",1,"waiting")&&!s.connected);
 assert(s.receive("first","first",2,"connecting")&&!s.connected);
 assert(!s.receive("first","old",99,"connected")&&!s.connected);
 assert(s.receive("first","first",3,"connected")&&s.connected);
 assert(!s.receive("first","first",2,"waiting")&&s.connected);
 assert(s.receive("first","first",4,"waiting")&&!s.connected);
 assert(s.receive("first","first",5,"connected")&&s.connected);
 assert(s.receive("first","first",6,"ended")&&!s.connected);
 assert(!s.receive("first","first",7,"connected")&&!s.connected);
 s.reset();assert(!s.connected);
 assert(!s.receive("second","first",100,"connected"));
 assert(s.receive("second","second",7,"waiting")&&!s.connected);
 assert(s.receive("second","second",8,"connected")&&s.connected);
 assert(!s.receive("second","second",9,"invented")&&s.connected);
 assert(s.receive("second","second",10,"interrupted")&&!s.connected);
 assert(touch08::callIndicator(1,1,false,false,false,false,false)==touch08::View::Call::Connecting);
 assert(touch08::callIndicator(1,1,false,true,false,false,false)==touch08::View::Call::Emergency);
 return 0;
}
