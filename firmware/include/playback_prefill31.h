#pragma once
#include <stdint.h>

// Copyright (c) 2026 Joerg Harzmann. Bounded startup reserve, never a media clock.
namespace playback31 {
class Reserve {
    bool active_=false,waiting_=false,haveFirst_=false;
    uint16_t epoch_=0;uint8_t target_=0;uint32_t firstUs_=0;
public:
    static constexpr uint32_t LimitUs=160000;
    bool started=false;uint32_t delayUs=0;
    bool consume(bool enabled,uint16_t epoch,uint8_t queued,uint8_t target,uint32_t now){
        started=false;if(target>9)target=9;
        if(!enabled){active_=false;return false;}
        if(!active_||epoch!=epoch_||target!=target_){
            active_=true;epoch_=epoch;target_=target;waiting_=target!=0;haveFirst_=false;delayUs=0;
        }
        if(!waiting_)return true;
        if(!haveFirst_&&queued){haveFirst_=true;firstUs_=now;}
        if(queued>=target_||(haveFirst_&&uint32_t(now-firstUs_)>=uint32_t(target_-1)*20000u)){
            delayUs=haveFirst_?uint32_t(now-firstUs_):0;waiting_=false;started=true;return true;
        }
        return false;
    }
};
}
