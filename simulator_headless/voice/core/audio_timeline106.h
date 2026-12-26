#pragma once
// Copyright (c) 2026 Joerg Harzmann. Bounded PCMA sample timeline and speech-only PLC.
#include "lab_core.h"
#include "vendor/plc106/portable.h"
namespace timeline106 {
struct Plc {
    spandsp106::plc_state_t state={};uint32_t good=0,concealed=0,muted=0,consecutive=0,maxConsecutive=0;
    bool history=false;
    void reset(){spandsp106::plc_init(&state);history=false;consecutive=0;}
    void process(int16_t* out,bool received){
        if(received){spandsp106::plc_rx(&state,out,160);history=true;consecutive=0;++good;}
        else{++concealed;if(++consecutive>maxConsecutive)maxConsecutive=consecutive;
            if(history&&consecutive<=4)spandsp106::plc_fillin(&state,out,160);else memset(out,0,320);
            bool nonzero=false;for(unsigned n=0;n<160;n++)nonzero|=out[n]!=0;if(!nonzero)++muted;
        }
    }
};
class Buffer {
    struct Slot {bool used=false;uint32_t frame=0,receivedUs=0;uint8_t data[160];};
    Slot slots_[32]={};bool anchored_=false,started_=false;uint32_t expected_=0,newest_=0;
public:
    static constexpr unsigned MaximumLateResyncFrames=16;
    uint32_t lateResyncs=0,maxLateShiftFrames=0,staleRejected=0,currentLateShiftFrames=0,maxTotalLateShiftFrames=0;
    uint32_t lastResidenceUs=0,waitCount=0,waitMaxUs=0;uint64_t waitTotalUs=0;
    Plc plc;uint32_t received=0,missing=0,late=0,duplicate=0,overflow=0,invalid=0,resync=0;
    void reset(bool newContext=true){for(auto& s:slots_)s.used=false;anchored_=started_=false;plc.reset();if(newContext)currentLateShiftFrames=0;}
    unsigned queued()const{unsigned n=0;for(auto& s:slots_)n+=s.used;return n;}
    bool push(uint32_t frame,uint32_t stamp,const uint8_t* data,uint32_t nowUs=0){
        if(stamp!=frame*160u){++invalid;return false;}
        if(!anchored_){anchored_=true;expected_=newest_=frame;}
        int32_t delta=int32_t(frame-expected_);
        if(started_&&delta<0){
            if(plc.consecutive>=8&&int32_t(frame-newest_)>0&&delta>=-int32_t(MaximumLateResyncFrames)&&currentLateShiftFrames+unsigned(-delta)<=MaximumLateResyncFrames){
                unsigned shift=unsigned(-delta);currentLateShiftFrames+=shift;if(currentLateShiftFrames>maxTotalLateShiftFrames)maxTotalLateShiftFrames=currentLateShiftFrames;++lateResyncs;if(shift>maxLateShiftFrames)maxLateShiftFrames=shift;
                reset(false);anchored_=true;expected_=newest_=frame;++resync;delta=0;
            }
            else{++late;if(delta< -int32_t(MaximumLateResyncFrames)||currentLateShiftFrames+unsigned(-delta)>MaximumLateResyncFrames)++staleRejected;return false;}
        }
        if(!started_&&delta<0&&delta>=-31)expected_=frame;
        for(auto& s:slots_)if(s.used&&s.frame==frame){++duplicate;return false;}
        if(delta>31&&plc.consecutive>=8){currentLateShiftFrames=0;reset(false);anchored_=true;expected_=frame;++resync;delta=0;}
        if(delta>31||delta< -31){++overflow;return false;}
        for(auto& s:slots_)if(!s.used){s.used=true;s.frame=frame;s.receivedUs=nowUs;if(int32_t(frame-newest_)>0)newest_=frame;memcpy(s.data,data,160);++received;return true;}
        ++overflow;return false;
    }
    bool take(int16_t* out,uint32_t nowUs=0){
        memset(out,0,320);if(!anchored_)return false;started_=true;bool got=false;
        for(auto& s:slots_)if(s.used&&s.frame==expected_){for(unsigned n=0;n<160;n++)out[n]=lab::unalaw(s.data[n]);s.used=false;got=true;lastResidenceUs=nowUs-s.receivedUs;++waitCount;waitTotalUs+=lastResidenceUs;if(lastResidenceUs>waitMaxUs)waitMaxUs=lastResidenceUs;break;}
        if(!got)++missing;++expected_;plc.process(out,got);return got;
    }
};
}
