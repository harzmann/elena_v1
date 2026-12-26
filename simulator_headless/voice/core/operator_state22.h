#pragma once
// Copyright (c) 2026 Jörg Harzmann. Operator acceptance is distinct from a persisted P100 acknowledgement.
#include <string>
#include <stdint.h>
namespace operator22 {
struct State {
    std::string dialog;uint32_t sequence=0;bool connected=false,ended=false;
    void reset(){dialog.clear();sequence=0;connected=false;ended=false;}
    bool receive(const std::string& active,const std::string& incoming,uint32_t serial,const std::string& phase){
        if(active.empty()||active!=incoming||!serial)return false;
        if(dialog!=active){reset();dialog=active;}
        if(serial<=sequence)return false;
        if(phase!="identifying"&&phase!="waiting"&&phase!="connecting"&&phase!="connected"&&phase!="ended"&&phase!="interrupted")return false;
        if(ended&&phase!="ended"&&phase!="interrupted")return false;
        sequence=serial;connected=phase=="connected";ended=phase=="ended"||phase=="interrupted";return true;
    }
};
}
