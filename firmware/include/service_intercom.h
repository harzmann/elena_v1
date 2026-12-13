#pragma once
#include <stdint.h>
#include <stddef.h>
// Local, centrally arbitrated half-duplex service channel. No SIP/P100 involved.
namespace service08 {
constexpr uint8_t ACTIVE=1,RX_AUDIO=2,SERVICE=16,TECH_TALK=32,READY=64,BUSY=128;
constexpr uint8_t BUTTON=1,PTT=2,END=4,CAPABLE=128;
enum class Stop:uint8_t {None,LinkLost,Emergency,Timeout,ControlLost};
class Intercom {
    bool active_=false,talk_=false;uint32_t started_=0,technicianAt_=0;
public:
    bool active()const{return active_;}bool talking()const{return active_&&talk_;}
    bool start(uint32_t now,bool available,bool busy){
        if(!available||busy)return false;
        if(!active_){active_=true;talk_=false;started_=technicianAt_=now;}return true;
    }
    void stop(){active_=talk_=false;}
    void technician(uint32_t now,bool pressed){if(active_){technicianAt_=now;talk_=pressed;}}
    Stop tick(uint32_t now,bool available,bool emergency,uint32_t maxMs){
        if(!active_)return Stop::None;Stop why=Stop::None;
        if(emergency)why=Stop::Emergency;
        else if(!available)why=Stop::LinkLost;
        else if(uint32_t(now-technicianAt_)>=1500)why=Stop::ControlLost;
        else if(uint32_t(now-started_)>=maxMs)why=Stop::Timeout;
        if(why!=Stop::None)stop();return why;
    }
    int destination(int source)const{return active_&&source==(talk_?2:1)?3-source:0;}
    template<class Send> bool relay(int source,const uint8_t* data,size_t n,Send send)const{
        int target=destination(source);if(!target||!data||n!=640)return false;send(target,data,n);return true;
    }
    uint8_t flags(int role,bool ready,bool busy)const{
        if(role<1||role>2)return 0;
        if(!active_)return (ready?READY:0)|(busy?BUSY:0);
        bool receives=role==(talk_?1:2);
        return ACTIVE|SERVICE|(receives?RX_AUDIO:0)|(talk_?TECH_TALK:0);
    }
};
}
