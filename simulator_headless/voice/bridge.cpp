// Copyright (c) 2026 Joerg Harzmann. Linux test transport, unchanged shared protocol core.
#include "core/sip_lite.h"
#include "native_identity.h"
extern "C" {
const char* voice_identity(){return ELENA_NATIVE_IDENTITY;}
struct VoiceCore {lab::SipClient sip;lab::P100Sender p100;lab::Dtmf dtmf;lab::Jitter jitter{5};};
void* voice_new(const char* ip,const char* peer,unsigned sip,unsigned rtp,unsigned seed){
 auto* c=new VoiceCore;c->sip.configure(ip,peer,sip,5060,rtp,seed);c->sip.standardProfile=true;c->sip.allowIncoming=true;c->sip.sourceStation=1;return c;
}
void voice_delete(void* p){delete static_cast<VoiceCore*>(p);}
void voice_tick(void* p,unsigned now){auto& c=*static_cast<VoiceCore*>(p);c.sip.tick(now);c.p100.tick(now);}
int voice_sip_pop(void* p,char* out,unsigned cap){auto s=static_cast<VoiceCore*>(p)->sip.pop();if(s.size()>=cap)return -1;memcpy(out,s.data(),s.size());return s.size();}
void voice_sip_rx(void* p,const char* data,unsigned n,unsigned now){static_cast<VoiceCore*>(p)->sip.receive(std::string(data,n),now);}
int voice_state(void* p){return int(static_cast<VoiceCore*>(p)->sip.state);}
int voice_callback(void* p){auto& s=static_cast<VoiceCore*>(p)->sip;bool v=s.incomingReady;s.incomingReady=false;return v;}
int voice_dial_check(void* p,unsigned now){return static_cast<VoiceCore*>(p)->sip.dial(now);}
int voice_p100_check(void* p,const char* data,unsigned now){return static_cast<VoiceCore*>(p)->p100.begin(3,data,now,false,100,100,false);}
int voice_p100_state(void* p){return int(static_cast<VoiceCore*>(p)->p100.state);}
int voice_p100_attempts(void* p){return static_cast<VoiceCore*>(p)->p100.attempts();}
unsigned voice_remote_port(void* p){return static_cast<VoiceCore*>(p)->sip.remoteRtp;}
void voice_hangup(void* p,unsigned now){static_cast<VoiceCore*>(p)->sip.hangup(now);}
int voice_rtp_rx(void* p,const unsigned char* data,unsigned n){auto& c=*static_cast<VoiceCore*>(p);lab::RtpView v;if(!lab::parseRtp(data,n,v))return 0;return c.jitter.push(v);}
void voice_reset_playout(void* p){static_cast<VoiceCore*>(p)->jitter.reset();}
int voice_playout(void* p,unsigned now){auto& c=*static_cast<VoiceCore*>(p);int16_t pcm[160];bool okay=c.jitter.pop(pcm);if(okay)for(auto sample:pcm){char ch=c.dtmf.sample(sample);if(ch)c.p100.digit(ch,now);}return okay;}
int voice_rtp_tx(void* p,unsigned char* out,unsigned seq,unsigned stamp,unsigned ssrc){int16_t pcm[160];static_cast<VoiceCore*>(p)->p100.render(pcm);return lab::rtp(out,pcm,seq,stamp,ssrc);}
unsigned voice_metric(void* p,unsigned field){auto& j=static_cast<VoiceCore*>(p)->jitter;unsigned a[]={j.lost,j.late,j.overflow,j.resyncs,j.queued()};return field<5?a[field]:0;}
}
