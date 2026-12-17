#pragma once
#include <stdint.h>

namespace lift {
// ELENA Pico simulator: bounded passenger traffic, separate from lift dispatch.
enum class TrafficProfile:uint8_t { Mixed,Residential,Office };
enum class TrafficClock:uint8_t { Daily,Continuous };
enum class TrafficIntensity:uint8_t { Quiet,Normal,Busy };
struct TrafficSettings {
 TrafficProfile profile=TrafficProfile::Mixed;
 TrafficClock clock=TrafficClock::Daily;
 TrafficIntensity intensity=TrafficIntensity::Normal;
};
inline const char* profile_name(TrafficProfile p){return p==TrafficProfile::Residential?"WOHNHAUS":p==TrafficProfile::Office?"BUERO":"GEMISCHT";}
inline const char* intensity_name(TrafficIntensity p){return p==TrafficIntensity::Quiet?"RUHIG":p==TrafficIntensity::Busy?"STARK":"NORMAL";}
struct TrafficView {
 uint8_t up=0,down=0,car=0,onboard=0,waiting[5]{};
 int8_t service_direction=0;
 uint16_t kg=0;
 bool clock_wait=false;
 TrafficSettings settings;
 uint32_t arrived=0,completed=0,suppressed=0,event_lost=0;
};
enum class PersonEventKind:uint8_t { RunStart,RunEnd,Arrival,HallPress,BoardStart,Boarded,CarPress,ExitStart,Exited,LeftBehind,Overload,StepBack,Service,Suppressed };
inline const char* event_name(PersonEventKind e){
 static const char*names[]={"RUN_START","RUN_END","ARRIVAL","HALL_PRESS","BOARD_START","BOARDED","CAR_PRESS","EXIT_START","EXITED","LEFT_BEHIND","OVERLOAD","STEP_BACK","SERVICE","SUPPRESSED"};return names[unsigned(e)];
}
struct PersonEvent {
 uint64_t sim_ms=0,run=0;
 uint32_t sequence=0,person=0,wait_ms=0,ride_ms=0;
 PersonEventKind kind=PersonEventKind::RunStart;
 int8_t origin=-1,target=-1,floor=-1,direction=0;
 uint8_t weight=0,onboard=0;
 uint16_t kg=0;
};
}
