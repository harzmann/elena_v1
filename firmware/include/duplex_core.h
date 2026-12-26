#pragma once
// Portable media policy and mix-minus. Used on the ESP32 and in native tests.
#include <stdint.h>
#include <stddef.h>
#include <string.h>
namespace duplex09 {
constexpr uint8_t F=1,M=2,PC=4;
enum class Mode:uint8_t {Half=0,Full=1};
enum Reason:uint8_t {None=0,FahrkorbAEC=1,MaschinenraumAEC=2,PCUnsupported=4,Negotiation=8};
enum Feature:uint8_t {Full=1,Conference=2,AECRequired=4,JoinReady=8,Fallback=16,MediaReady=32};
constexpr uint8_t CentralSpeaking=2; // CONTROL byte 12; bit 0 retains duplex preference.
class SpeechActivity {
    bool active_=false;uint32_t until_=0;
public:
    bool active()const{return active_;}
    bool update(const int16_t* samples,size_t n,uint32_t now,bool enabled){
        bool before=active_;int64_t energy=0;
        if(enabled&&samples)for(size_t i=0;i<n;i++)energy+=int32_t(samples[i])*int32_t(samples[i]);
        if(!enabled)active_=false;
        else if(n&&energy>=int64_t(n)*250*250){active_=true;until_=now+400;}
        else if(active_&&int32_t(now-until_)>=0)active_=false;
        return before!=active_;
    }
};
struct Peer {bool online=false,audio=false,aec=false;uint16_t ack=0;};
struct Context {
    uint32_t now=0;Mode requested=Mode::Half;
    bool service=false,voice=false,conference=false,techTalk=false,pcTalk=false,pcCapable=false,pcManaged=false;
    uint16_t pcAck=0;Peer f,m;
};
class Controller {
    uint8_t members_=0,owner_=0;bool full_=false,ready_=false,forcedHalf_=false;
    uint16_t epoch_=1;uint32_t changed_=0;uint8_t reason_=0;
public:
    uint16_t epoch()const{return epoch_;}uint8_t members()const{return members_;}
    uint8_t owner()const{return owner_;}bool full()const{return full_;}
    bool ready()const{return ready_;}uint8_t reason()const{return reason_;}
    bool conference()const{return members_==7;}
    bool transitionFailed(uint32_t now)const{return members_&&!ready_&&uint32_t(now-changed_)>=4000;}
    bool update(const Context& c){
        uint8_t members=c.service?F|M:c.voice?F|PC|(c.conference?M:0):0;
        if(!members||!members_)forcedHalf_=false;
        uint8_t reason=0;
        if(members&&c.requested==Mode::Full){
            if(!c.f.online||!c.f.audio||!c.f.aec)reason|=FahrkorbAEC;
            if((members&M)&&(!c.m.online||!c.m.audio||!c.m.aec))reason|=MaschinenraumAEC;
            if((members&PC)&&!c.pcCapable)reason|=PCUnsupported;
            if(forcedHalf_)reason|=Negotiation;
        }
        bool full=members&&c.requested==Mode::Full&&!reason;
        uint8_t owner=members?(full?0:((members&PC)&&c.pcTalk)?PC:((members&M)&&c.techTalk)?M:F):0;
        bool changed=members!=members_||full!=full_||owner!=owner_;
        if(changed){members_=members;full_=full;owner_=owner;changed_=c.now;if(++epoch_==0)++epoch_;}
        reason_=reason;
        ready_=members&&(c.f.online&&c.f.audio&&c.f.ack==epoch_)&&(!(members&M)||(c.m.online&&c.m.audio&&c.m.ack==epoch_))&&(!(members&PC)||!c.pcManaged||c.pcAck==epoch_);
        if(full_&&!ready_&&uint32_t(c.now-changed_)>=1500){
            forcedHalf_=true;full_=false;owner_=((members&PC)&&c.pcTalk)?PC:((members&M)&&c.techTalk)?M:F;
            reason_|=Negotiation;changed_=c.now;if(++epoch_==0)++epoch_;ready_=false;changed=true;
        }
        return changed;
    }
    bool tx(uint8_t party)const{return ready_&&(members_&party)&&(full_||owner_==party);}
    bool rx(uint8_t party)const{return ready_&&(members_&party)&&(full_||owner_!=party);}
    bool receiveIntent(uint8_t party)const{return (members_&party)&&(full_||owner_!=party);}
    uint8_t features(bool joinReady)const{return (full_?Full|AECRequired:0)|(conference()?Conference:0)|(joinReady?JoinReady:0)|(reason_?Fallback:0)|(ready_?MediaReady:0);}
    // Missing source frames are silence; gain is fixed by topology, never by
    // activity, so one missing packet does not produce a gain jump.
    void mix(uint8_t destination,const int16_t* f,const int16_t* m,const int16_t* pc,int16_t* out,size_t n)const{
        if(!rx(destination)){memset(out,0,n*sizeof(int16_t));return;}
        unsigned contributors=0;
        for(uint8_t p=1;p<=4;p<<=1)if(p!=destination&&(members_&p)&&(full_||owner_==p))contributors++;
        for(size_t i=0;i<n;i++){
            int32_t sum=0;
            if(destination!=F&&(members_&F)&&(full_||owner_==F)&&f)sum+=f[i];
            if(destination!=M&&(members_&M)&&(full_||owner_==M)&&m)sum+=m[i];
            if(destination!=PC&&(members_&PC)&&(full_||owner_==PC)&&pc)sum+=pc[i];
            out[i]=contributors?int16_t(sum/int32_t(contributors)):0;
        }
    }
};
}
