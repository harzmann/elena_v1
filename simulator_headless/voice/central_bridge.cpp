// Copyright (c) 2026 Joerg Harzmann. Headless central, shared ELENA media and call policy.
#include "core/sip_lite.h"
#include "core/duplex_core.h"
#include "core/operator_state22.h"
#include "core/media_priority24.h"
#include "core/station_playout58.h"
#include "core/station_pcma83.h"
#include "native_identity.h"
#include "core/audio_timeline106.h"
static_assert(station83::AudioBytes==160,"Pi station transport must be PCMA64");

namespace {
struct Central {
    lab::SipClient sip;
    lab::P100Sender p100;
    lab::Dtmf dtmf;
    lab::JitterBuffer<32,24> jitter{media24::VoicePrefill,true};
    station58::Playout microphone;
    timeline106::Buffer cabinTimeline;timeline106::Plc remotePlc;uint16_t plcEpoch=0;
    lab::Resampler down,up;
    station83::Codec stationCodec;
    duplex09::Controller media;
    duplex09::SpeechActivity speech;
    operator22::State oper;
    std::string id;
    bool full=true,started=false,closing=false,failed=false,success=false,incoming=false;
    bool talk=false;uint32_t talkAt=0,capableAt=0,mediaAt=0,voiceAt=0,probeAt=0,now=0;
    unsigned voicePrefill=21,type=1,limit=600,completed=0;uint16_t seq=0;uint32_t stamp=0,ssrc=1;
    bool online=false,audio=false,aec=false;uint16_t ack=0;
    bool active()const{return started&&!closing&&sip.state==lab::SipState::Connected&&p100.state==lab::PState::Voice&&oper.connected&&oper.dialog==sip.dialogId();}
    void resetMedia(){cabinTimeline.reset();remotePlc.reset();plcEpoch=0;jitter.configure(media24::VoicePrefill);down.reset();up.reset();stationCodec.reset();dtmf.reset();seq=0;stamp=0;}
    void end(bool okay){if(closing)return;success=okay;closing=true;sip.hangup(now);}
    void tick(uint32_t t){
        now=t;
        sip.allowIncoming=online&&audio&&aec&&!started&&sip.state==lab::SipState::Idle;
        sip.tick(now);
        if(sip.incomingReady){
            sip.incomingReady=false;
            if(online&&audio&&aec&&!started){incoming=true;started=true;closing=false;failed=false;success=true;type=1;voiceAt=now;mediaAt=now;p100.directVoice();resetMedia();}
            else sip.hangup(now);
        }
        if(sip.state==lab::SipState::Connected&&!started&&!closing&&!incoming){started=true;mediaAt=now;p100.begin(type,id,now,false,100,100,false);}
        p100.tick(now);
        if(started&&!closing){
            if(p100.state==lab::PState::Failed)end(false);
            if(p100.state==lab::PState::Done)end(true);
            if(p100.state==lab::PState::Voice)success=true;
            if(active()&&!voiceAt)voiceAt=now;
            if(voiceAt&&uint32_t(now-voiceAt)>=limit*1000u)end(true);
            if(uint32_t(now-mediaAt)>6000u||(type==1&&(!online||!audio)))end(false);
        }
        if(talk&&uint32_t(now-talkAt)>2500)talk=false;
        if((started||closing)&&(sip.state==lab::SipState::Idle||sip.state==lab::SipState::Failed)){
            failed=!success;completed++;started=closing=false;incoming=false;voiceAt=0;p100.reset();oper.reset();sip.reset();
        }else if(!started&&sip.state==lab::SipState::Failed){failed=true;incoming=false;completed++;sip.reset();}
        duplex09::Context c;c.now=now;c.requested=full?duplex09::Mode::Full:duplex09::Mode::Half;
        c.voice=active();c.pcTalk=talk;c.pcManaged=sip.peerDuplex;
        c.pcCapable=sip.peerFull&&((capableAt&&uint32_t(now-capableAt)<3000)||(voiceAt&&uint32_t(now-voiceAt)<3000));
        c.pcAck=sip.mediaAckEpoch;c.f={online,audio,aec,ack};
        if(!sip.peerDuplex){c.pcManaged=false;c.pcCapable=true;c.pcTalk=c.voice;c.requested=duplex09::Mode::Full;}
        if(c.voice&&!sip.peerDuplex&&!aec){end(false);c.voice=false;}
        if(media.update(c)){down.reset();up.reset();stationCodec.reset();jitter.configure(active()?voicePrefill:media24::VoicePrefill);}
        if(!c.voice)speech.update(nullptr,0,now,false);
        if(c.voice&&sip.peerDuplex)sip.mediaConfig(now,media.epoch(),media.full(),false);
        if(media.transitionFailed(now))end(false);
        if(uint32_t(now-probeAt)>=5000){probeAt=now;sip.options(now);}
    }
};
}
extern "C" {
const char* central_identity(){return ELENA_NATIVE_IDENTITY;}
void* central_new(const char* ip,const char* peer,unsigned sip,unsigned rtp,unsigned seed,const char* id,unsigned full,unsigned limit){
    auto* c=new Central;c->id=id;c->full=full;c->limit=limit;c->ssrc=seed?seed:1;
    c->sip.configure(ip,peer,sip,5060,rtp,seed);c->sip.extendedMedia=true;c->sip.standardProfile=true;c->sip.sourceStation=1;return c;
}
void central_delete(void* p){delete static_cast<Central*>(p);}
int central_configure(void* p,unsigned full,unsigned limit){auto& c=*static_cast<Central*>(p);if(c.sip.state!=lab::SipState::Idle||c.started||c.closing)return 0;c.full=full;c.limit=limit;return 1;}
int central_playout_configure(void* p,unsigned prefill){auto& c=*static_cast<Central*>(p);if(c.sip.state!=lab::SipState::Idle||c.started||c.closing||prefill<9||prefill>24)return 0;c.voicePrefill=prefill;c.jitter.configure(media24::VoicePrefill);return 1;}
void central_peer(void* p,unsigned online,unsigned audio,unsigned aec,unsigned ack){auto& c=*static_cast<Central*>(p);c.online=online;c.audio=audio;c.aec=aec;c.ack=ack;}
void central_tick(void* p,unsigned now){static_cast<Central*>(p)->tick(now);}
int central_request(void* p,unsigned type,unsigned now){
    auto& c=*static_cast<Central*>(p);if(type!=1&&type!=3)return 0;
    if(c.started||c.closing||c.sip.state!=lab::SipState::Idle)return 0;
    c.now=now;c.type=type;c.failed=false;c.success=false;c.incoming=false;c.oper.reset();c.p100.reset();c.resetMedia();c.voiceAt=0;
    c.sip.sourceStation=type==1?1:0;return c.sip.dial(now);
}
void central_hangup(void* p,unsigned now){auto& c=*static_cast<Central*>(p);c.now=now;c.end(true);}
void central_sip_rx(void* p,const char* data,unsigned n,unsigned now){
    auto& c=*static_cast<Central*>(p);auto before=c.sip.state;
    c.sip.receive(std::string(data,n),now);
    // An accepted INVITE becomes Connected before its ACK arrives. Preserve
    // this incoming context so a clock tick cannot start outgoing P100.
    if(before==lab::SipState::Idle&&c.sip.state==lab::SipState::Connected&&!c.started)c.incoming=true;
}
int central_sip_pop(void* p,char* out,unsigned cap){auto s=static_cast<Central*>(p)->sip.pop();if(s.size()>=cap)return -1;memcpy(out,s.data(),s.size());return s.size();}
int central_info_pop(void* p,char* out,unsigned cap){auto& s=static_cast<Central*>(p)->sip;if(!s.gotInfo)return 0;s.gotInfo=false;if(s.infoBody.size()>=cap)return -1;memcpy(out,s.infoBody.data(),s.infoBody.size());return s.infoBody.size();}
void central_remote_control(void* p,int talk,int full,unsigned ack,unsigned now){auto& c=*static_cast<Central*>(p);if(talk>=0){c.talk=talk;c.talkAt=now;}if(full>=0){c.sip.peerFull=c.sip.peerDuplex&&full;c.capableAt=now;}if(ack==c.media.epoch())c.sip.mediaAckEpoch=ack;}
int central_operator(void* p,const char* dialog,unsigned seq,const char* state){auto& c=*static_cast<Central*>(p);return c.oper.receive(c.sip.dialogId(),dialog,seq,state);}
int central_rtp_rx(void* p,const unsigned char* data,unsigned n,unsigned now){auto& c=*static_cast<Central*>(p);lab::RtpView v;if(!lab::parseRtp(data,n,v))return 0;bool ok=c.jitter.push(v,now*1000u);if(ok)c.mediaAt=now;return ok;}
int central_mic_take(void* p,unsigned queued,unsigned us){auto& c=*static_cast<Central*>(p);return c.microphone.take(c.media.tx(duplex09::F),c.media.full(),true,c.media.epoch(),queued,us);}
int central_timeline_rx(void* p,unsigned frame,unsigned stamp,const unsigned char* data){auto& c=*static_cast<Central*>(p);return c.cabinTimeline.push(frame,stamp,data,c.now*1000u);}
unsigned central_timeline_queued(void* p){return static_cast<Central*>(p)->cabinTimeline.queued();}
int central_timeline_take(void* p,unsigned char* output){auto& c=*static_cast<Central*>(p);int16_t pcm[160];bool got=c.cabinTimeline.take(pcm,c.now*1000u);c.microphone.result(got,got);for(unsigned n=0;n<160;n++)output[n]=lab::alaw(pcm[n]);return got;}
void central_timeline_reset(void* p){auto& c=*static_cast<Central*>(p);c.cabinTimeline.reset();c.remotePlc.reset();}
void central_mic_result(void* p,unsigned got){static_cast<Central*>(p)->microphone.result(got,got);}
int central_media(void* p,unsigned char* packet,const int16_t* mic,int16_t* speaker,unsigned now){
    auto& c=*static_cast<Central*>(p);memset(speaker,0,640);
    if(c.sip.state!=lab::SipState::Connected||!c.started||c.closing)return 0;
    int16_t in[160]={},out[160]={},f[320]={},pc[320]={},mixed[320]={};bool remoteGot=c.jitter.pop(in,now*1000u);
    if(c.p100.state!=lab::PState::Voice){for(auto sample:in){char digit=c.dtmf.sample(sample);if(digit)c.p100.digit(digit,now);}c.p100.render(out);}
    else if(c.active()){
        if(c.plcEpoch!=c.media.epoch()){c.remotePlc.reset();c.plcEpoch=c.media.epoch();}
        if(c.jitter.primed())c.remotePlc.process(in,remoteGot);
        c.speech.update(in,160,now,true);c.up.up(in,pc);
        if(mic&&c.media.tx(duplex09::F))memcpy(f,mic,640);
        c.media.mix(duplex09::F,f,nullptr,pc,speaker,320);
        c.media.mix(duplex09::PC,f,nullptr,pc,mixed,320);c.down.down(mixed,out);
    }
    lab::rtp(packet,out,c.seq++,c.stamp,c.ssrc);c.stamp+=160;
    return 1|(c.active()&&c.media.rx(duplex09::F)?2:0);
}
// Copyright (c) 2026 Joerg Harzmann. Station codec boundary preserves the existing 16-kHz media/call policy.
int central_station_media(void* p,unsigned char* packet,const unsigned char* mic,unsigned char* speaker,unsigned now){
    auto& c=*static_cast<Central*>(p);int16_t input[320]={},output[320]={};memset(speaker,0xd5,station83::AudioBytes);
    if(mic)c.stationCodec.decode(mic,c.media.epoch(),input);
    int flags=central_media(p,packet,mic?input:nullptr,output,now);
    if(flags&2)c.stationCodec.encode(output,c.media.epoch(),speaker);
    return flags;
}
unsigned central_control(void* p,unsigned char* out,unsigned request,unsigned pending,unsigned epoch){
    auto& c=*static_cast<Central*>(p);bool active=c.active();
    out[0]=(active?1:0)|(active&&c.media.receiveIntent(duplex09::F)?2:0)|(pending||(c.type==1&&!c.incoming&&!active&&(c.started||c.sip.state==lab::SipState::Calling))?4:0)|(c.failed?8:0);
    lab::put32(out+1,request);lab::put32(out+5,epoch);out[9]=c.media.features(false);lab::put16(out+10,c.media.epoch());
    out[12]=(c.full?1:0)|(c.speech.active()?2:0)|(c.p100.state==lab::PState::Voice?4:0)|(c.closing?8:0);return 13;
}
unsigned central_metric(void* p,unsigned key){auto& c=*static_cast<Central*>(p);unsigned values[]={unsigned(c.sip.state),unsigned(c.p100.state),c.active(),c.media.epoch(),c.media.ready(),c.media.full(),c.media.reason(),c.jitter.lost,c.jitter.late,c.jitter.overflow,c.jitter.resyncs,c.jitter.queued(),c.sip.remoteRtp,c.completed,c.failed,c.success,c.sip.lastOptionsOk,(c.oper.connected&&c.oper.dialog==c.sip.dialogId()&&c.sip.state==lab::SipState::Connected),c.media.tx(duplex09::F),c.p100.attempts(),c.microphone.prefillWait,c.microphone.prefillStarts,c.microphone.maxPrefillUs,c.microphone.empty,c.microphone.played,station58::Playout::Capacity,station58::Playout::Prefill,c.jitter.prefillFrames(),c.jitter.capacityFrames(),c.jitter.waitCount,c.jitter.waitCount?unsigned(c.jitter.waitTotalUs/c.jitter.waitCount):0,c.jitter.waitMaxUs,c.jitter.waitCount?c.jitter.waitMinUs:0,uint32_t(c.jitter.transitMaxUs)-uint32_t(c.jitter.transitMinUs),c.voicePrefill,c.jitter.rxGaps,c.jitter.rxOld,c.jitter.rxDuplicates,c.cabinTimeline.missing,c.cabinTimeline.late,c.cabinTimeline.duplicate,c.cabinTimeline.overflow,c.cabinTimeline.invalid,c.cabinTimeline.plc.concealed,c.cabinTimeline.plc.muted,c.remotePlc.concealed,c.remotePlc.muted,c.cabinTimeline.resync,c.cabinTimeline.lateResyncs,c.cabinTimeline.maxLateShiftFrames,c.cabinTimeline.staleRejected,c.cabinTimeline.currentLateShiftFrames,c.cabinTimeline.maxTotalLateShiftFrames};return key<sizeof(values)/sizeof(values[0])?values[key]:0;}
}
