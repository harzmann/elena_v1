// Copyright (c) 2026 Joerg Harzmann. Native SIP application policy; no transport or hardware dependencies.
#pragma once
#include "lab_core.h"
#include "operator_state22.h"
namespace native103 {
class Policy {
    lab::P100Sender p100_; lab::Dtmf dtmf_; operator22::State oper_;
    std::string nonce_, id_; bool answered_=false, secure_=false, failed_=false, ended_=false;
    unsigned type_=0; uint32_t started_=0, voiceAt_=0, operatorAt_=0, lastMedia_=0, limit_=180000;
public:
    static bool validId(const std::string& id) {return id.size()==8&&id.find_first_not_of("0123456789")==std::string::npos;}
    static bool validNonce(const std::string& id) {return id.size()==32&&id.find_first_not_of("0123456789abcdef")==std::string::npos;}
    bool begin(unsigned type,const std::string& id,const std::string& nonce,uint32_t now,unsigned limitSeconds=180) {
        if(busy()||(type!=1&&type!=3)||!validId(id)||!validNonce(nonce)||limitSeconds<30||limitSeconds>600)return false;
        reset();type_=type;nonce_=nonce;started_=lastMedia_=now;limit_=limitSeconds*1000u;
        id_=id; return true;
    }
    void reset(){p100_.reset();dtmf_.reset();oper_.reset();nonce_.clear();answered_=secure_=failed_=ended_=false;type_=0;voiceAt_=0;}
    void answer(bool secure,uint32_t now){if(!busy())return;answered_=true;secure_=secure;lastMedia_=now;if(!secure)fail();else p100_.begin(type_,id_,now);}
    void fail(){failed_=ended_=true;secure_=false;oper_.connected=false;}
    void end(){ended_=true;secure_=false;oper_.connected=false;}
    bool busy()const{return type_&&!ended_;}
    bool finished()const{return type_&&ended_;}
    bool failed()const{return failed_;}
    unsigned type()const{return type_;}
    unsigned phase()const{return unsigned(p100_.state);}
    unsigned attempts()const{return p100_.attempts();}
    bool voice()const{return busy()&&answered_&&secure_&&p100_.state==lab::PState::Voice&&oper_.connected;}
    bool state(const std::string& nonce,uint32_t seq,const std::string& value,uint32_t at){
        if(!busy()||!answered_||!secure_||!oper_.receive(nonce_,nonce,seq,value))return false;
        operatorAt_=at;if(value=="interrupted")fail();else if(oper_.ended)end();return true;
    }
    void tick(uint32_t now){
        if(!busy())return;
        if(!answered_){if(uint32_t(now-started_)>=30000)fail();return;}
        p100_.tick(now);
        if(p100_.state==lab::PState::Failed)fail();
        if(p100_.state==lab::PState::Done)end();
        if(voice()&&!voiceAt_)voiceAt_=now;
        if((voiceAt_&&uint32_t(now-voiceAt_)>=limit_)||uint32_t(now-started_)>=limit_+30000u)end();
        if(uint32_t(now-lastMedia_)>6000)fail();
    }
    bool operatorConnected()const{return oper_.connected;}
    const char* session()const{return nonce_.c_str();}
    uint32_t operatorSequence()const{return oper_.sequence;}
    bool needsDigits()const{return busy()&&answered_&&secure_&&p100_.state!=lab::PState::Voice;}
    void receiveDigits(const char* digits,size_t n,uint32_t now){
        if(!busy()||!answered_||!secure_)return;lastMedia_=now;
        if(p100_.state!=lab::PState::Voice)for(size_t i=0;i<n;i++)p100_.digit(digits[i],now);
    }
    void receive(const uint8_t* pcmA,size_t n,uint32_t now){
        if(!busy()||!answered_||!secure_)return;lastMedia_=now;
        if(p100_.state!=lab::PState::Voice)for(size_t i=0;i<n;i++){char d=dtmf_.sample(lab::unalaw(pcmA[i]));if(d)p100_.digit(d,now);}
    }
    void transmit(uint8_t* pcmA,size_t n,uint32_t now){
        tick(now);if(n!=160){memset(pcmA,0xd5,n);return;}
        if(!busy()||!answered_||!secure_){memset(pcmA,0xd5,n);return;}
        if(p100_.state!=lab::PState::Voice){int16_t tone[160]={};p100_.render(tone);for(unsigned i=0;i<160;i++)pcmA[i]=lab::alaw(tone[i]);}
        else if(!voice())memset(pcmA,0xd5,n);
    }
};
}
