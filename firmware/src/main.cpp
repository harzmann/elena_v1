#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <ArduinoJson.h>
#include <esp_system.h>
#include "device_config.h"
#include "lab_core.h"
#include "sip_lite.h"
#include "operator_state22.h"
#include "station_link.h"
#include "station_audio.h"
#include "playback_gate94.h"
#if NODE_ROLE != 0
#include "media_qos24.h"
#endif
#include "lab_hardware.h"
#include "service_intercom.h"
#include "wifi_diagnostics14.h"
#if NODE_ROLE == 0
#include "watchdog_diagnostics15.h"
#include "elena_client10.h"
#include "elena_voice11.h"
#include "sip_network11.h"
#include "network_clock18.h"
#include "service_web23.h"
#include "media_priority24.h"
#include "load_diagnostic25.h"
#include "receive_probe25.h"
#include "usb_json37.h"
#include "heap_failure38.h"
#include <esp_memory_utils.h>
#include "sram_diagnostic76.h"
#include "station_playout58.h"
#include <esp_heap_caps.h>
#include <freertos/queue.h>
lift10::Controller liftSimulator;
#endif
#ifdef LAB_DUPLEX_V09
#include "duplex_core.h"
#endif

using link07::AudioFrame;
device::Config cfg;
link07::Socket stationSocket;
#ifdef LAB_DUPLEX_V09
// Independent state per remote endpoint; no allocation in the media path.
station83::Codec stationCodecs[NODE_ROLE==0?3:1];
#endif
bool networkUp=false,networkConfigOK=false;
uint32_t lastReconnect=0,rebootAt=0;
String serialLine;
bool discardLine=false;

const char* pState(lab::PState s){switch(s){case lab::PState::Idle:return "IDLE";case lab::PState::WaitStart:return "WAIT_START";case lab::PState::Sending:return "SENDING";case lab::PState::WaitAck:return "WAIT_ACK";case lab::PState::Voice:return "VOICE";case lab::PState::Done:return "DONE";default:return "FAILED";}}

#if NODE_ROLE == 0
struct Peer{IPAddress ip;uint32_t boot=0,session=0,lastSeq=0,lastSeen=0,request=0;uint16_t rms=0,mediaAck=0;bool audio=false,failed=false,intercom=false,aec=false,techTalk=false;QueueHandle_t mic=nullptr;
#ifdef LAB_DUPLEX_V09
    StaticQueue_t micControl={};uint8_t* micStorage=nullptr;unsigned micCapacity=5;station58::Playout micPlayout;
#endif
};
Peer peers[3];
// Only loopTask parses SIP/RTP datagrams. Keep its bounded receive storage
// out of the call stack: authenticated station decoding nests in this path.
static char* sipDatagram=nullptr; // Signaling storage uses PSRAM; media stays internal.
static uint8_t rtpDatagram[1500];
uint32_t pendingAt11[3]={};uint32_t voiceGeneration11=0;bool voiceWasReady11=false;
uint8_t pending[3]={};char failureCodes[3][4]={{0}};
int current=-1;uint8_t currentType=1;char currentFailure[4]={};unsigned dialAttempts=0;uint32_t retryAt=0,voiceAt=0,lastRtp=0,lastProbe=0,lastControls=0,lastLCD=0,lastIOLog=0,lastTest=0;
bool pStarted=false,success=false,closing=false,pcTalk=false,corruptNext=false,incomingCall11=false;uint32_t talkLease=0;
lab::SipClient sipClient;lab::P100Sender pSender;lab::Dtmf dtmf;lab::Jitter rtpJitter{media24::VoicePrefill};lab::Resampler downSampler,upSampler;
operator22::State operatorState;bool p100AckLogged=false;
bool conversationActive(){return !closing&&sipClient.state==lab::SipState::Connected&&pSender.state==lab::PState::Voice&&(cfg.sip_profile!=2||operatorState.connected);}
WiFiUDP sipSocket,rtpSocket;IPAddress pcIP;uint16_t txSeq=0;uint32_t txTimestamp=0,txSSRC=0,nextMedia=0;
uint32_t mediaFramesRendered=0,mediaMaxWorkUs=0,mediaMaxGapMs=0,lastMediaRendered=0;
media24::Timing* rtpTiming=nullptr;
int stationPriority=-1,labRtpPriority=-1,labSipPriority=-1;
int requestedStationPriority=media24::StationTos;
#ifdef LAB_DUPLEX_V09
duplex09::Controller mediaController;
duplex09::SpeechActivity centralSpeech;
bool online(int r);
bool conferenceAttached=false;uint32_t pcControlAt=0,nextServiceMedia=0;
bool conferenceReady(){return current==1&&pSender.state==lab::PState::Voice&&!closing&&sipClient.peerDuplex&&online(2)&&peers[2].audio&&peers[2].intercom;}
bool joinConference();void leaveConference(const char* reason);void mediaUpdate(uint32_t now);void mediaFrames(const int16_t* pcIn,int16_t* pcOut);
#endif
bool online(int r){return r>0&&r<3&&peers[r].lastSeen&&millis()-peers[r].lastSeen<5000;}
#ifdef LAB_TOUCH_V08
service08::Intercom service;
void controls();
bool serviceAvailable(){return networkUp&&online(1)&&online(2)&&peers[1].audio&&peers[2].audio&&peers[1].intercom&&peers[2].intercom;}
bool serviceBusy(){return current>=0||pending[1]||pending[0];}
void stopService(const char* reason,bool alreadyStopped=false){
    if(!service.active()&&!alreadyStopped)return;service.stop();
    AudioFrame discard;for(int r=1;r<=2;r++)if(peers[r].mic)while(xQueueReceive(peers[r].mic,&discard,0)==pdTRUE){}
    hardware::event("service_end",reason);controls();
}
bool startService(){
    bool was=service.active();if(!service.start(millis(),serviceAvailable(),serviceBusy()))return false;
    peers[2].failed=false;if(!was)hardware::event("service_start","MASCHINENRAUM -> FAHRKORB");controls();return true;
}
#endif
void sendControl(int r){
    auto& p=peers[r];if(!p.session)return;
    uint8_t b[
#ifdef LAB_DUPLEX_V09
    13
#elif defined(LAB_TOUCH_V08)
    9
#else
    5
#endif
    ];bool speaking=current==r&&conversationActive();
    b[0]=(speaking?link07::ACTIVE:0)|(speaking&&pcTalk?link07::PC_TALK:0)|((pending[r]||current==r&&!speaking)?link07::PENDING:0)|(p.failed?link07::FAILED:0);lab::put32(b+1,p.request);
    #ifdef LAB_TOUCH_V08
    b[0]|=service.flags(r,serviceAvailable()&&!serviceBusy(),serviceBusy());
    #endif
    #ifdef LAB_TOUCH_V08
    auto clock=hardware::snapshot();lab::put32(b+5,clock.rtc?clock.epoch+uint32_t(millis()-clock.epochAt)/1000:0);
#endif
#ifdef LAB_DUPLEX_V09
    uint8_t party=r==1?duplex09::F:duplex09::M;
    b[0]&=uint8_t(~(link07::ACTIVE|link07::PC_TALK|service08::SERVICE|service08::TECH_TALK));
    if((service.active()||conversationActive())&&(mediaController.members()&party))b[0]|=link07::ACTIVE;
    if((service.active()||conversationActive())&&mediaController.receiveIntent(party))b[0]|=link07::PC_TALK;
    if(service.active())b[0]|=service08::SERVICE;
    if(mediaController.owner()==duplex09::M)b[0]|=service08::TECH_TALK;
    b[9]=mediaController.features(conferenceReady());lab::put16(b+10,mediaController.epoch());b[12]=cfg.duplex_mode|(centralSpeech.active()&&mediaController.rx(party)?duplex09::CentralSpeaking:0)|(current==r&&pSender.state==lab::PState::Voice?4:0)|(current==r&&closing?8:0);
#endif
    stationSocket.send(link07::CONTROL,0,p.ip,p.session,b,sizeof(b));
}
void controls(){for(int r=1;r<=2;r++)sendControl(r);}
void simulationPriority(uint32_t now,bool requested=false){
    bool wasHeld=liftSimulator.emergencyHold;liftSimulator.emergency(requested||pending[1]||current==1,now);
    if(!wasHeld&&liftSimulator.emergencyHold)hardware::event("simulator_notruf_hold",String(liftSimulator.model.s.pos,3)+"m floor="+String(int(liftSimulator.model.s.floor))+" load="+String(unsigned(liftSimulator.model.s.load)));
}
bool voiceReady11(){return networkUp&&(cfg.sip_profile==2?(cloud11::io.ready.load()&&sipClient.lastOptionsOk&&millis()-sipClient.lastOptionsOk<15000):cfg.sip_profile==3?sipnet11::io.ready.load()&&sipClient.account.registered:sipDatagram&&device::ipv4(cfg.pc_ip));}
bool requestCall(int station,int type,const char* failure="000"){
    if(station<0||station>2||type<1||type>3)return false;
#ifdef LAB_TOUCH_V08
    if(type==1&&station==2)return startService();
#endif
    if(type==1&&station==1)simulationPriority(millis(),true);
    if(cfg.sip_profile<2&&!device::ipv4(cfg.pc_ip))return false;
    if(type==1&&(!online(station)||!peers[station].audio))return false;
#ifdef LAB_TOUCH_V08
    if(type==1&&station==1)stopService("notruf_priority");
#endif
    int slot=type==1?station:0;
    if(current==slot&&current>=0){hardware::event("call_already_active",String(slot));return true;}
    if(pending[slot])return false;
    pending[slot]=type;pendingAt11[slot]=millis();strlcpy(failureCodes[slot],failure,4);if(station>0)peers[station].failed=false;
    simulationPriority(millis());
    hardware::event("call_queued",String(slot)+" type="+type);controls();return true;
}
void finishCall(){
#ifdef LAB_DUPLEX_V09
    leaveConference("call_end");
#endif
    if(current<0)return;hardware::event(success?"call_finished":"call_failed",String(current));
    if(!success&&dialAttempts<2&&networkUp){retryAt=millis()+5000;closing=false;pStarted=false;pcTalk=false;pSender.reset();return;}
    if(current>0)peers[current].failed=!success;current=-1;incomingCall11=false;retryAt=0;closing=false;pStarted=false;pcTalk=false;sipClient.reset();pSender.reset();controls();
}
void dial(){
    incomingCall11=false;
#ifdef LAB_DUPLEX_V09
    conferenceAttached=false;pcControlAt=0;
#endif
    operatorState.reset();p100AckLogged=false;
    dialAttempts++;success=false;closing=false;pStarted=false;pcTalk=false;voiceAt=0;lastRtp=millis();rtpJitter.reset();downSampler.reset();upSampler.reset();dtmf.reset();
    txSeq=esp_random();txTimestamp=esp_random();txSSRC=esp_random();nextMedia=millis();
    mediaFramesRendered=mediaMaxWorkUs=mediaMaxGapMs=lastMediaRendered=0;
    if(rtpTiming)rtpTiming->reset();probe25::reset();timing26::reset();
    if(!voiceReady11()){sipClient.state=lab::SipState::Failed;sipClient.error="Voice connection unavailable";finishCall();return;}
    sipClient.sourceStation=current;
    if(!sipClient.dial(millis())){hardware::event("dial_refused");finishCall();return;}hardware::event("sip_dial",String(current)+" attempt="+dialAttempts);controls();
}
void endCall(bool ok,const char* reason=nullptr){if(current<0||closing)return;if(reason)hardware::event("call_end_reason",reason);success=ok;closing=true;pcTalk=false;sipClient.hangup(millis());controls();}
#ifdef LAB_DUPLEX_V09
bool joinConference(){
    if(!conferenceReady())return false;
    if(!conferenceAttached){conferenceAttached=true;peers[2].failed=false;hardware::event("conference_join","MASCHINENRAUM");}return true;
}
void leaveConference(const char* reason){if(conferenceAttached){conferenceAttached=false;hardware::event("conference_leave",reason);}}
void mediaUpdate(uint32_t now){
    if(conferenceAttached&&(!online(2)||!peers[2].audio||!peers[2].intercom))leaveConference("station_lost");
    duplex09::Context c;c.now=now;c.requested=cfg.duplex_mode?duplex09::Mode::Full:duplex09::Mode::Half;
    c.service=service.active();c.voice=current==1&&conversationActive();
    c.conference=conferenceAttached&&c.voice;c.techTalk=service.active()?service.talking():(peers[2].lastSeen&&now-peers[2].lastSeen<1500&&peers[2].techTalk);
    c.pcTalk=pcTalk;c.pcManaged=sipClient.peerDuplex;c.pcCapable=sipClient.peerFull&&((pcControlAt&&now-pcControlAt<3000)||(voiceAt&&now-voiceAt<3000));c.pcAck=sipClient.mediaAckEpoch;
    if(sipClient.standardProfile){c.requested=duplex09::Mode::Full;c.pcManaged=false;c.pcCapable=true;c.pcTalk=c.voice;}
    c.f={online(1),peers[1].audio&&peers[1].mic,peers[1].aec&&now-peers[1].lastSeen<1500,peers[1].mediaAck};
    c.m={online(2),peers[2].audio&&peers[2].mic,peers[2].aec&&now-peers[2].lastSeen<1500,peers[2].mediaAck};
    if(sipClient.standardProfile&&c.voice&&(!c.f.aec||(c.conference&&!c.m.aec))){endCall(false,"aec_unavailable");return;}
    bool wasReady=mediaController.ready();uint8_t oldReason=mediaController.reason();
    bool changed=mediaController.update(c);
    if(changed){AudioFrame f;for(int r=1;r<=2;r++)if(peers[r].mic)while(xQueueReceive(peers[r].mic,&f,0)==pdTRUE){};upSampler.reset();downSampler.reset();rtpJitter.reset();hardware::event("media_mode",String(mediaController.epoch())+" full="+mediaController.full()+" parties="+mediaController.members());}
    if(mediaController.reason()!=oldReason)hardware::event("media_fallback",String(mediaController.reason()));
    bool speechChanged=!c.voice&&centralSpeech.update(nullptr,0,now,false);
    if(changed||wasReady!=mediaController.ready()||speechChanged)controls();
    if(c.voice&&sipClient.peerDuplex)sipClient.mediaConfig(now,mediaController.epoch(),mediaController.full(),conferenceAttached);
    if(mediaController.transitionFailed(now)){if(service.active())stopService("media_negotiation_timeout");else if(c.voice)endCall(false,"media_negotiation_timeout");}
}
void mediaFrames(const int16_t* pcIn,int16_t* pcOut){
    static int16_t f[320],m[320],pc[320],out[320];memset(f,0,sizeof(f));memset(m,0,sizeof(m));memset(pc,0,sizeof(pc));
    // Called only by loopTask; keep full audio packets off its bounded stack.
    static AudioFrame frame;static uint8_t payload[station83::PayloadBytes];
    auto microphone=[&](int role,int16_t* output){
        auto& peer=peers[role];if(!peer.mic)return;
        bool enabled=mediaController.tx(role==1?duplex09::F:duplex09::M);
        if(!peer.micPlayout.take(enabled,mediaController.full(),peer.micCapacity==station58::Playout::Capacity,
                                 mediaController.epoch(),uxQueueMessagesWaiting(peer.mic),micros()))return;
        bool got=xQueueReceive(peer.mic,&frame,0)==pdTRUE;
        bool matching=got&&frame.epoch==mediaController.epoch();peer.micPlayout.result(got,matching);
        if(matching)memcpy(output,frame.data,640);
    };
    microphone(1,f);microphone(2,m);
    if(pcIn)upSampler.up(pcIn,pc);
    for(int r=1;r<=2;r++){
        uint8_t party=r==1?duplex09::F:duplex09::M;if(!mediaController.rx(party))continue;
        mediaController.mix(party,f,m,pc,frame.data,320);lab::put16(payload,mediaController.epoch());stationCodecs[r].encode(frame.data,mediaController.epoch(),payload+2);
        stationSocket.send(link07::AUDIO,0,peers[r].ip,peers[r].session,payload,sizeof(payload));
    }
    if(pcOut){mediaController.mix(duplex09::PC,f,m,pc,out,320);downSampler.down(out,pcOut);}
}
#endif
void receiveStation(unsigned budget=16){
    // Called only by loopTask. Do not retain large decoded/audio packets on
    // the same stack as the authentication and SIP parser call chains.
    static link07::Packet p;IPAddress ip;
    for(unsigned count=0;count<budget&&stationSocket.receive(p,ip);count++){
        if(p.role<1||p.role>2)continue;auto& peer=peers[p.role];uint32_t now=millis();
        if(p.type==link07::HELLO&&p.size==0&&p.boot){
            if(peer.boot!=p.boot||peer.ip!=ip||!peer.session){
                if(online(p.role))continue;
                stationCodecs[p.role].reset();peer.ip=ip;peer.boot=p.boot;peer.session=esp_random();if(!peer.session)peer.session=1;peer.lastSeq=0;peer.lastSeen=0;peer.request=0;peer.failed=false;
                hardware::event("station_handshake",String(p.role));
            }
            uint8_t b[4];lab::put32(b,p.boot);stationSocket.send(link07::WELCOME,0,ip,peer.session,b,4);continue;
        }
        if(peer.ip!=ip||!wire09::accept(p.boot,p.session,p.seq,peer.boot,peer.session,peer.lastSeq))continue;
        if(p.type==link07::HEARTBEAT&&p.size==
#ifdef LAB_DUPLEX_V09
            12&&p.data[9]==9
#else
            8
#endif
        ){
            bool was=online(p.role);peer.lastSeen=now;peer.audio=p.data[5];peer.rms=lab::get16(p.data+6);peer.intercom=(p.data[4]&service08::CAPABLE)!=0;if(!was)hardware::event("station_online",String(p.role));
            uint32_t req=lab::get32(p.data);
#ifdef LAB_DUPLEX_V09
            peer.aec=(p.data[8]&3)==3;peer.mediaAck=lab::get16(p.data+10);
#endif
#ifdef LAB_TOUCH_V08
            bool talkBefore=service.talking();
            if(req!=peer.request){peer.request=req;
                if(!wire09::outstandingRequest(req,p.data[4]))hardware::event("station_request_baseline",String(p.role));
                else if(p.role==2&&(p.data[4]&service08::END)){
#ifdef LAB_DUPLEX_V09
                    if(conferenceAttached)leaveConference("technician_end");else
#endif
                    stopService("technician_end");
                }
#ifdef LAB_DUPLEX_V09
                else if(p.role==2&&(p.data[4]&8)){if(!joinConference())peer.failed=true;}
#endif
                else if(req&&!requestCall(p.role,1))peer.failed=true;
            }
            if(p.role==2&&service.active())service.technician(now,(p.data[4]&service08::PTT)!=0);
#ifdef LAB_DUPLEX_V09
            if(p.role==2)peer.techTalk=(p.data[4]&service08::PTT)!=0;
#endif
            if(talkBefore!=service.talking())controls();else sendControl(p.role);
#else
            if(req!=peer.request){peer.request=req;if(req&&!requestCall(p.role,1))peer.failed=true;}sendControl(p.role);
#endif
#ifdef LAB_DUPLEX_V09
        }else if(p.type==link07::AUDIO&&p.size==station83::PayloadBytes&&lab::get16(p.data)==mediaController.epoch()&&peer.mediaAck==mediaController.epoch()&&peer.mic&&mediaController.tx(p.role==1?duplex09::F:duplex09::M)){
            static AudioFrame f,old;f.epoch=mediaController.epoch();stationCodecs[p.role].decode(p.data+2,f.epoch,f.data);
            bool dropped=xQueueSend(peer.mic,&f,0)!=pdTRUE;
            if(dropped){xQueueReceive(peer.mic,&old,0);xQueueSend(peer.mic,&f,0);}
            peer.micPlayout.arrival(f.epoch,micros(),uxQueueMessagesWaiting(peer.mic),dropped);
#elif defined(LAB_TOUCH_V08)
        }else if(p.type==link07::AUDIO&&p.size==640&&service.active()){
            service.relay(p.role,p.data,p.size,[](int destination,const uint8_t* data,size_t n){if(online(destination))stationSocket.send(link07::AUDIO,0,peers[destination].ip,peers[destination].session,data,n);});
#endif
        }
#ifndef LAB_DUPLEX_V09
        else if(p.type==link07::AUDIO&&p.size==640&&current==p.role&&pSender.state==lab::PState::Voice&&!pcTalk){
            AudioFrame f;link07::decodeAudio(p.data,f);if(xQueueSend(peer.mic,&f,0)!=pdTRUE){AudioFrame old;xQueueReceive(peer.mic,&old,0);xQueueSend(peer.mic,&f,0);}
        }
#endif
    }
}
void flushSip(){for(int i=0;i<12;i++){auto s=sipClient.pop();if(s.empty())break;
    if(cfg.sip_profile==2)cloud11::io.send(1,5060,s.data(),s.size());
    else if(cfg.sip_profile==3)sipnet11::sendSIP(s,sipClient.nextHop(s));
    else{sipSocket.beginPacket(pcIP,cfg.pc_sip_port);sipSocket.write((const uint8_t*)s.data(),s.size());sipSocket.endPacket();}
}}
void acceptCallRtp(const uint8_t* bytes,size_t size,uint32_t now){
    lab::RtpView view;if(!lab::parseRtp(bytes,size,view))return;
    uint32_t us=micros();if(probe25::fd.load()>=0)probe25::consume(view,us);uint32_t late=rtpJitter.late,overflow=rtpJitter.overflow,resyncs=rtpJitter.resyncs;
    int16_t lead=int16_t(view.seq-rtpJitter.nextSequence());
    uint16_t flags=rtpTiming&&view.pt==8&&view.size==160?rtpTiming->arrival(us,view):0;
    if(rtpJitter.push(view))lastRtp=now;
    if(rtpTiming){
        if(rtpJitter.late!=late)flags|=media24::Timing::Late;
        if(rtpJitter.overflow!=overflow)flags|=media24::Timing::Overflow;
        if(rtpJitter.resyncs!=resyncs)flags|=media24::Timing::Resync;
        rtpTiming->note(us,view.timestamp,view.seq,lead,flags,rtpJitter.queued());
    }
}
void receiveCallRtp(unsigned budget){
    uint32_t started=micros();
    if(cfg.sip_profile<2){
        for(unsigned i=0;i<budget;i++){
            if(probe25::fd.load()>=0){
                unsigned size=0;uint32_t source=0;uint16_t port=0;
                if(!probe25::take(rtpDatagram,size,source,port))break;
                if(size>1500||uint32_t(micros()-probe25::currentUs)>160000||sipClient.state!=lab::SipState::Connected||source!=uint32_t(pcIP)||port!=sipClient.remoteRtp)continue;
                acceptCallRtp(rtpDatagram,size,millis());continue;
            }
            int n=rtpSocket.parsePacket();if(n<=0)break;
            if(n>1500||sipClient.state!=lab::SipState::Connected||rtpSocket.remoteIP()!=pcIP||rtpSocket.remotePort()!=sipClient.remoteRtp){while(rtpSocket.available())rtpSocket.read();continue;}
            int count=rtpSocket.read(rtpDatagram,n);if(count==n)acceptCallRtp(rtpDatagram,n,millis());
        }
    }else{
        auto& io=cfg.sip_profile==2?cloud11::io:sipnet11::io;
        for(unsigned i=0;i<budget;i++){
            auto* p=io.take(io.rxRtp);if(!p)break;
            uint32_t age=millis()-p->at;timing26::queue(age);
            if(age<160&&sipClient.state==lab::SipState::Connected&&p->port==sipClient.remoteRtp)acceptCallRtp(p->data,p->size,millis());
            free(p);
        }
    }
    if(rtpTiming)rtpTiming->maxDrainUs=std::max(rtpTiming->maxDrainUs,uint32_t(micros()-started));
}
void voiceTransport11(uint32_t now){
    if(cfg.sip_profile<2)return;
    auto& io=cfg.sip_profile==2?cloud11::io:sipnet11::io;bool ready=io.ready.load();
    if(!ready&&voiceWasReady11){sipClient.account.registered=false;sipClient.reset();if(current>=0){success=false;finishCall();}hardware::event("voice_disconnected");}
    voiceWasReady11=ready;
    if(ready&&voiceGeneration11!=io.generation.load()){
        voiceGeneration11=io.generation.load();sipClient.reset();
        if(cfg.sip_profile==2){sipClient.configure("172.30.88.20","172.30.88.10",cloud11::localSip,5060,cloud11::localRtp,esp_random());pcIP.fromString("172.30.88.10");}
        else{
            auto local=IPAddress(sipnet11::advertisedIP).toString();auto peer=IPAddress(sipnet11::signalingIP).toString();
            sipClient.configure(local.c_str(),peer.c_str(),sipnet11::advertisedSip,cfg.sip_proxy[0]?cfg.sip_proxy_port:cfg.sip_server_port,sipnet11::advertisedRtp,esp_random());
            auto& a=sipClient.account;a.enabled=true;a.registrar=cfg.sip_registrar;a.domain=cfg.sip_domain;a.user=cfg.sip_user;a.authUser=cfg.sip_auth_user;a.password=cfg.sip_password;a.target=cfg.sip_target;
            a.proxy=cfg.sip_proxy[0]?std::string(cfg.sip_proxy)+":"+std::to_string(cfg.sip_proxy_port):"";a.protocol=cfg.sip_transport==2?"TLS":cfg.sip_transport==1?"TCP":"UDP";
            a.localIP=local.c_str();a.contactIP=local.c_str();a.contactPort=sipnet11::advertisedSip;a.serverPort=cfg.sip_server_port;a.expires=cfg.sip_register_s;a.hash=sipnet11::hash;
            char nonce[33];snprintf(nonce,sizeof(nonce),"%08lx%08lx%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random());a.start(now,nonce);
        }
        sipClient.lastOptionsOk=0;lastProbe=now-5000;hardware::event("voice_transport_connected");
    }
    for(int i=0;i<8;i++){auto* p=io.take(io.rxSip);if(!p)break;
        if(cfg.sip_profile==2&&p->kind==3){
            StaticJsonDocument<512> d;
            if(!deserializeJson(d,p->data,p->size)&&operatorState.receive(sipClient.dialogId(),d["sip_call_id"]|"",d["sequence"]|0u,d["state"]|"")){
                hardware::event("operator_state",d["state"]|"");controls();
            }
        }else sipClient.receive(std::string((char*)p->data,p->size),now);
        free(p);
    }
    if(!ready||sipClient.state==lab::SipState::Idle||sipClient.state==lab::SipState::Failed)operatorState.reset();
    if(cfg.sip_profile==3){IPAddress media;sipnet11::mediaIP=sipClient.state==lab::SipState::Connected&&media.fromString(sipClient.remoteMediaHost.c_str())?uint32_t(media):0;sipnet11::mediaPort=sipClient.remoteRtp;}
    receiveCallRtp(12);
}
void centralNetwork(){
    // Heartbeats stamp lastSeen while being received. Sample time afterwards:
    // an older snapshot would turn their age into a huge unsigned interval.
    uint32_t stageAt=micros();receiveStation();timing26::note(timing26::StationRx,stageAt);
    uint32_t now=millis();stageAt=micros();voiceTransport11(now);timing26::note(timing26::VoiceRx,stageAt);stageAt=micros();
#ifdef LAB_DUPLEX_V09
    sipClient.allowIncoming=sipClient.standardProfile&&current<0&&!service.active()&&!pending[1]&&online(1)&&peers[1].audio&&peers[1].aec;
#endif
#ifdef LAB_TOUCH_V08
    auto stopped=service.tick(now,serviceAvailable()&&now-peers[1].lastSeen<1500&&now-peers[2].lastSeen<1500,current>=0||pending[1],uint32_t(cfg.max_call_s)*1000);
    if(stopped!=service08::Stop::None)stopService(stopped==service08::Stop::Emergency?"notruf_priority":stopped==service08::Stop::Timeout?"duration_limit":"link_or_control_lost",true);
#endif
    for(int i=0;cfg.sip_profile<2&&i<8;i++){
        int n=sipSocket.parsePacket();if(n<=0)break;
        if(!sipDatagram||n>8192||sipSocket.remoteIP()!=pcIP||sipSocket.remotePort()!=cfg.pc_sip_port){while(sipSocket.available())sipSocket.read();continue;}
        int count=sipSocket.read((uint8_t*)sipDatagram,n);if(count==n)sipClient.receive(std::string(sipDatagram,n),now);
    }
    if(sipClient.gotInfo){
        sipClient.gotInfo=false;StaticJsonDocument<256> d;
#ifdef LAB_DUPLEX_V09
        if(!deserializeJson(d,sipClient.infoBody)){
            pcControlAt=now;
            if(d["duplex_capable"].is<bool>())sipClient.peerFull=sipClient.peerDuplex&&d["duplex_capable"].as<bool>();
            if(d["media_ready"]==true&&d["media_epoch"].is<unsigned>()&&d["media_epoch"].as<unsigned>()==mediaController.epoch())sipClient.mediaAckEpoch=mediaController.epoch();
            String conf=d["conference_request"]|"";if(conf=="join")joinConference();else if(conf=="leave")leaveConference("pc_request");
        }
#endif
        if(!deserializeJson(d,sipClient.infoBody)&&d["talk"].is<bool>()&&d["station"].is<int>()){
            int r=d["station"];bool allowed=r==1;
#ifndef LAB_TOUCH_V08
            allowed=allowed||r==2;
#endif
            if(allowed&&online(r)&&peers[r].audio&&pSender.state==lab::PState::Voice){
                if(current!=r){hardware::event("station_selected",String(r));current=r;pending[r]=0;upSampler.reset();downSampler.reset();AudioFrame f;while(xQueueReceive(peers[r].mic,&f,0)==pdTRUE){}}
                pcTalk=d["talk"];talkLease=now+2500;controls();
            }
        }
    }
    if(pcTalk&&int32_t(now-talkLease)>=0){pcTalk=false;controls();hardware::event("talk_lease_expired");}
    if(cfg.sip_profile<2)receiveCallRtp(12);
    sipClient.tick(now);
    #ifdef LAB_DUPLEX_V09
    if(sipClient.incomingReady){
        sipClient.incomingReady=false;
        if(current<0&&!pending[1]&&!service.active()&&online(1)&&peers[1].audio&&peers[1].aec){
            current=1;currentType=1;incomingCall11=true;dialAttempts=2;success=true;closing=false;pStarted=true;retryAt=0;
            voiceAt=now;lastRtp=now;nextMedia=now;pcTalk=true;talkLease=now+2500;
            txSeq=esp_random();txTimestamp=esp_random();txSSRC=esp_random();rtpJitter.reset();dtmf.reset();
            mediaFramesRendered=mediaMaxWorkUs=mediaMaxGapMs=lastMediaRendered=0;if(rtpTiming)rtpTiming->reset();probe25::reset();timing26::reset();
            downSampler.reset();upSampler.reset();pSender.directVoice();hardware::event("sip_callback_voice");controls();
        }else sipClient.hangup(now);
    }
    #endif
    for(int r=0;r<3;r++)if(pending[r]&&now-pendingAt11[r]>60000){pending[r]=0;if(r)peers[r].failed=true;hardware::event("voice_unavailable_timeout",String(r));controls();}
    if(voiceReady11()&&current<0
#ifdef LAB_TOUCH_V08
       &&!service.active()
#endif
       &&sipClient.state==lab::SipState::Idle
    ){for(int r: {1,2,0})if(pending[r]){current=r;currentType=pending[r];pending[r]=0;strlcpy(currentFailure,failureCodes[r],4);dialAttempts=0;dial();break;}}
    if(current>=0&&retryAt&&int32_t(now-retryAt)>=0){retryAt=0;dial();}
    if(current>=0&&!retryAt){
        if(sipClient.state==lab::SipState::Connected&&!pStarted){
            pStarted=true;std::string data=cfg.p100_id;if(currentType==2)data+=currentFailure;
            if(cfg.sip_profile==3&&!cfg.sip_p100&&currentType==1)pSender.directVoice();else pSender.begin(currentType,data,now,cfg.sender_start,cfg.tone_ms,cfg.gap_ms,corruptNext);corruptNext=false;hardware::event("p100_begin",String(currentType));
        }
        auto before=pSender.state;pSender.tick(now);
        if(before!=pSender.state)hardware::event("p100_state",pState(pSender.state));
        if(pSender.state==lab::PState::Voice){success=true;if(!p100AckLogged){p100AckLogged=true;hardware::event("p100_ack_voice");}if(!voiceAt&&conversationActive()){voiceAt=now;hardware::event("operator_audio_ready");controls();}}
        if(pSender.state==lab::PState::Done)endCall(true);
        if(pSender.state==lab::PState::Failed)endCall(false,"p100_timeout");
        if(voiceAt&&now-voiceAt>=uint32_t(cfg.max_call_s)*1000)endCall(true,"duration_limit");
        if(pStarted&&media24::expired(millis(),lastRtp,6000))endCall(false,"rtp_timeout");
        if(current>0&&(!online(current)||!peers[current].audio))endCall(false,"station_unavailable");
        if(sipClient.state==lab::SipState::Failed||sipClient.state==lab::SipState::Idle)finishCall();
    }
    if((cfg.sip_profile==2?cloud11::io.ready.load():voiceReady11())&&now-lastProbe>=5000){lastProbe=now;sipClient.options(now);}
    if(now-lastControls>=1000){lastControls=now;controls();}
    if(cfg.test_interval_min&&now-lastTest>=uint32_t(cfg.test_interval_min)*60000&&current<0){lastTest=now;requestCall(0,3);}
#ifdef LAB_DUPLEX_V09
    mediaUpdate(now);
    if(service.active()&&int32_t(now-nextServiceMedia)>=0){nextServiceMedia+=20;if(int32_t(now-nextServiceMedia)>100)nextServiceMedia=now+20;mediaFrames(nullptr,nullptr);}
#endif
    flushSip();timing26::note(timing26::Control,stageAt);
    // Catch up short display/USB stalls without losing the 20-ms media clock.
    // Bound the burst so station control and other loop work remain serviced.
    for(unsigned frames=0;frames<4&&sipClient.state==lab::SipState::Connected&&pStarted&&int32_t(millis()-nextMedia)>=0;frames++){
        uint32_t workAt=micros();
        bool rescued=media24::prepare(rtpJitter,[]{receiveCallRtp(4);});
        uint32_t mediaNow=millis();if(int32_t(mediaNow-nextMedia)>100)nextMedia=mediaNow;nextMedia+=20;
        if(rtpTiming&&rescued){rtpTiming->rescued++;rtpTiming->note(micros(),0,rtpJitter.nextSequence(),0,media24::Timing::Rescued,rtpJitter.queued());}
        static int16_t incoming[160],outgoing[160];memset(outgoing,0,sizeof(outgoing));
        uint32_t lost=rtpJitter.lost;uint16_t expected=rtpJitter.nextSequence();rtpJitter.pop(incoming);
        if(rtpTiming&&rtpJitter.lost!=lost){rtpTiming->underflows++;rtpTiming->note(micros(),0,expected,0,media24::Timing::Underflow,rtpJitter.queued());}
        if(pSender.state!=lab::PState::Voice)for(auto sample:incoming){char ch=dtmf.sample(sample);if(ch){hardware::event("p100_rx",String(ch));pSender.digit(ch,mediaNow);}}
        if(pSender.state==lab::PState::Voice){
#ifdef LAB_DUPLEX_V09
            if(centralSpeech.update(incoming,160,mediaNow,true))controls();
            if(conversationActive())mediaFrames(incoming,outgoing);
#else
            if(!pcTalk&&current>0){AudioFrame f;if(xQueueReceive(peers[current].mic,&f,0)==pdTRUE)downSampler.down(f.data,outgoing);}
            if(pcTalk&&current>0){AudioFrame f;upSampler.up(incoming,f.data);uint8_t b[640];link07::encodeAudio(f,b);stationSocket.send(link07::AUDIO,0,peers[current].ip,peers[current].session,b,640);}
#endif
        }else pSender.render(outgoing);
        static uint8_t b[172];lab::rtp(b,outgoing,txSeq++,txTimestamp,txSSRC);txTimestamp+=160;
        if(cfg.sip_profile==2)cloud11::io.send(2,sipClient.remoteRtp,b,sizeof(b));
        else if(cfg.sip_profile==3)sipnet11::io.send(2,sipClient.remoteRtp,b,sizeof(b));
        else{rtpSocket.beginPacket(pcIP,sipClient.remoteRtp);rtpSocket.write(b,sizeof(b));rtpSocket.endPacket();}
        mediaFramesRendered++;mediaMaxWorkUs=std::max(mediaMaxWorkUs,uint32_t(micros()-workAt));timing26::note(timing26::Media,workAt);if(lastMediaRendered)mediaMaxGapMs=std::max(mediaMaxGapMs,uint32_t(mediaNow-lastMediaRendered));lastMediaRendered=mediaNow;
    }
}
touch08::View::Telemetry telemetryIndicator16(const elena10::Status& e,uint32_t now){
    const bool checking=!strcmp(e.phase,"IDENTITAET PRUEFEN"),sending=!strcmp(e.phase,"SENDET"),paused=!strcmp(e.phase,"RUF HAT VORRANG");
    const bool fault=strstr(e.phase,"FEHLER")||strstr(e.phase,"DEFEKT");
    return touch08::telemetryIndicator(e.enabled,networkUp,!e.storage&&fault,checking,sending,paused,fault||e.http<0||e.http>=400,e.identity,e.accepted>0,now-e.lastAcceptedMs,uint32_t(cfg.elena_interval_s)*1000);
}
touch08::View::Call callIndicator16(){return touch08::callIndicator(current,currentType,pending[1]==1,conversationActive(),incomingCall11&&current>=0,service.active(),pending[0]||pending[2]);}
void lcdTick(){
    uint32_t now=millis();if(now-lastLCD<250)return;lastLCD=now;auto hw=hardware::snapshot();char a[17]={},b[17]={};
    if(!device::configured(cfg)){strcpy(a,"USB KONFIG");strcpy(b,device::wifiConfigured(cfg)?"VERBUNDKEY FEHLT":"WLAN DATEN FEHLEN");}
    else if(!networkUp){strcpy(a,"WLAN GETRENNT");strcpy(b,"RUF NICHT BEREIT");}
#ifdef LAB_TOUCH_V08
    else if(service.active()){strcpy(a,"SERVICE FAHRKORB");strlcpy(b,service.talking()?"TECHN. SPRICHT":"FAHRKORB SPRICHT",sizeof(b));}
#endif
    else if(current>=0){
        if(closing){strcpy(a,"RUF ENDE");strcpy(b,"VERBINDUNG ENDE");}
        else if(pSender.state==lab::PState::Voice){strcpy(a,conversationActive()?"SPRACHE AKTIV":"P100 OK WARTEN");snprintf(b,17,"%s",conversationActive()?"OPERATOR VERBUND.":"AUF RUFANNAHME");}
        else{snprintf(a,17,"RUF %s",current==1?"FAHRKORB":current==2?"MASCH.RAUM":"SELBSTTEST");strlcpy(b,retryAt?"WIEDERHOLUNG":pStarted?pState(pSender.state):"SIP VERBINDUNG",17);}
    }else{
        unsigned page=(now/3000)%4;
        if(page==0){snprintf(a,17,"WLAN OK F:%d M:%d",online(1),online(2));snprintf(b,17,"RTC %s SD %s",hw.rtc?"OK":"ERR",hw.sd?"OK":"ERR");}
        else if(page==1){strcpy(a,"ZENTRALE IP");strlcpy(b,WiFi.localIP().toString().c_str(),17);}
        else if(page==2){snprintf(a,17,"IN:%02X OUT:%02X",hw.inputs,hw.outputs);snprintf(b,17,"IO %s PC %s",hw.mcp?"OK":"ERR",sipClient.lastOptionsOk&&now-sipClient.lastOptionsOk<15000?"OK":"ERR");}
        else if(!hw.sd){strcpy(a,"SD FEHLER");strcpy(b,"NOTRUF WEITER");}
        else{strcpy(a,"LOGGER BEREIT");snprintf(b,17,"VERLUST:%lu",(unsigned long)hw.logDropped);}
    }
    hardware::setLCD(a,b);
#ifdef LAB_TOUCH_V08
    touch08::View v={};v.configured=device::configured(cfg);v.wifi=networkUp;v.f=online(1);v.m=online(2);v.pc=sipClient.lastOptionsOk&&now-sipClient.lastOptionsOk<15000;v.active=conversationActive();v.inputs=hw.inputs;v.outputs=hw.outputs;v.rtc=hw.rtc;v.sd=hw.sd;v.io=hw.mcp;v.mirror=hardware::mirrorIO;v.rssi=networkUp?WiFi.RSSI():0;v.lost=rtpJitter.lost;v.auth=stationSocket.authErrors;v.uptime=now/1000;v.utc=hw.rtc?hw.epoch+uint32_t(now-hw.epochAt)/1000:0;v.timeFresh=hw.rtc;strlcpy(v.ip,WiFi.localIP().toString().c_str(),sizeof(v.ip));strlcpy(v.phase,a,sizeof(v.phase));strlcpy(v.message,b,sizeof(v.message));
    v.service=service.active();v.technicianTalking=service.talking();v.serviceReady=serviceAvailable()&&!serviceBusy();v.full=mediaController.full();v.conference=conferenceAttached;v.joinReady=conferenceReady();v.mediaReady=mediaController.ready();v.fallback=mediaController.reason()!=0;
    wifi14::publish(v,cfg,networkConfigOK);v.ntpSynced=clock18::rtcApplied;v.ntpTimeOnly=!hw.rtc&&clock18::hasNtp;v.utc=clock18::utc();v.staticIP=cfg.ip_mode;auto e=elena10::snapshot();v.elena=e.enabled;v.elenaQueued=e.queued;v.elenaAccepted=e.accepted;v.elenaHTTP=e.http;v.elenaTimeBlocked=e.enabled&&e.timeBlocked;v.elenaStoredUntimed=!strcmp(e.phase,"PUFFER ZEITFEHLER");strlcpy(v.elenaPhase,e.phase,sizeof(v.elenaPhase));v.telemetry=telemetryIndicator16(e,now);v.call=callIndicator16();
    auto& l=liftSimulator.model.s;v.simulator=liftSimulator.enabled;v.simClockBlocked=liftSimulator.enabled&&!liftSimulator.timeReady;v.simTimeHold=liftSimulator.timeHold;v.simRunning=l.running;v.simPaused=l.paused;v.simEmergency=liftSimulator.emergencyHold;v.simBlocked=liftSimulator.emergencyActive;v.simFloor=l.floor;v.simTarget=l.target;v.simDirection=l.dir;v.simDoor=l.door;v.simLoad=l.load;v.simFault=unsigned(l.fault);v.simTrips=l.trips;v.simPosition=lroundf(l.pos*1000);v.simSpeed=l.paused?0:lroundf(l.vel*1000);strlcpy(v.simState,v.simClockBlocked?"WARTE AUF UHRZEIT":!l.running?"GESTOPPT":l.paused?"PAUSE":lift::name(l.state),sizeof(v.simState));display08::publish(v);
    static char oldSim[24]={},oldClock[32]={};
    if(strcmp(oldSim,v.simState)){strlcpy(oldSim,v.simState,sizeof(oldSim));hardware::event("simulator_state",v.simState);}
    const char* clockPhase=clock18::phase(hw,now);if(strcmp(oldClock,clockPhase)){strlcpy(oldClock,clockPhase,sizeof(oldClock));hardware::event("clock_phase",clockPhase);}
#endif
    static int oldInputs=-1,oldOutputs=-1;if(hw.inputs!=oldInputs||hw.outputs!=oldOutputs){oldInputs=hw.inputs;oldOutputs=hw.outputs;hardware::event("io_change",String(hw.inputs,HEX)+"/"+String(hw.outputs,HEX));}
    static int oldHealth=-1;static bool oldOnline[3]={};int health=(hw.rtc?1:0)|(hw.mcp?2:0)|(hw.lcd?4:0)|(hw.sd?8:0);
    if(health!=oldHealth){oldHealth=health;hardware::event("hardware_health",String(health,HEX));}
    for(int r=1;r<=2;r++){bool up=online(r);if(up!=oldOnline[r]){oldOnline[r]=up;hardware::event(up?"station_available":"station_unavailable",String(r));}}
    if(now-lastIOLog>=10000){lastIOLog=now;hardware::event("status",String(health,HEX)+" IN="+String(hw.inputs,HEX)+" OUT="+String(hw.outputs,HEX)+" F="+online(1)+" M="+online(2)+" AUTHERR="+stationSocket.authErrors);}
}
#else
int stationPriority=-1,requestedStationPriority=media24::StationTos;
IPAddress centralIP;uint32_t centralBoot=0,session=0,rxSeq=0,lastControl=0,welcomedAt=0,lastHello=0,lastBeat=0,lastAudio=0,requestId=0,buttonChanged=0;
uint32_t stationSequenceRejects=0,stationAudioSequenceRejects=0,stationAudioGateRejects=0;
struct AudioRejectEvidence {uint32_t atUs=0,sequence=0,previous=0,bootMismatch=0,sessionMismatch=0,nonIncreasing=0;} stationAudioRejectEvidence;
uint8_t controlFlags=0;bool buttonRaw=false,buttonStable=false,waitingOperator=false;
#ifdef LAB_TOUCH_V08
uint32_t acknowledgedRequest=0;touch08::Clock stationClock;
bool serviceEndRequest=false,requestOutstanding=false,centralSpeaking=false;
uint8_t mediaFeatures=0;uint16_t mediaEpoch=0;bool conferenceRequest=false;
#endif
#ifdef ELENA_DIRECT_CABIN98
#include "direct_cabin98.h"
#endif
bool requestCall(int station,int type,const char* failure="000"){
#ifdef ELENA_DIRECT_CABIN98
    (void)station;(void)failure;return direct98::request(type);
#else
    (void)station;(void)failure;if(type!=1)return false;
#ifdef LAB_TOUCH_V08
    serviceEndRequest=false;conferenceRequest=false;requestOutstanding=true;
#endif
    requestId++;return true;
#endif
}
void stationNetwork(){
#ifdef ELENA_DIRECT_CABIN98
    direct98::tick();
#else
    uint32_t now=millis();
#ifndef LAB_TOUCH_V08
    bool pressed=digitalRead(16)==LOW;
    if(pressed!=buttonRaw){buttonRaw=pressed;buttonChanged=now;}
    if(now-buttonChanged>=35&&buttonStable!=buttonRaw){buttonStable=buttonRaw;if(buttonStable)requestId++;}
#else
    buttonStable=display08::lastPoint.down;
#endif
    if(now-lastHello>=1000&&(!session||now-lastControl>3000)){lastHello=now;stationSocket.send(link07::HELLO,NODE_ROLE,centralIP,0);}
    link07::Packet p;IPAddress ip;
#ifdef LAB_DUPLEX_V09
    uint32_t receiveAt=micros();
#endif
    for(int count=0;count<12&&stationSocket.receive(p,ip);count++){
        if(ip!=centralIP||p.role!=0)continue;
        if(p.type==link07::WELCOME&&p.size==4&&lab::get32(p.data)==stationSocket.boot()){
            if(p.boot==centralBoot&&int32_t(p.seq-rxSeq)<=0)continue;
            if(p.boot!=centralBoot&&lastControl&&now-lastControl<3000)continue;
            if(centralBoot!=p.boot||session!=p.session){stationSocket.cancelPending();welcomedAt=now;stationCodecs[0].reset();}
            centralBoot=p.boot;session=p.session;rxSeq=p.seq;lastBeat=now-1000;continue;
        }
        if(!wire09::accept(p.boot,p.session,p.seq,centralBoot,session,rxSeq)){stationSequenceRejects++;if(p.type==link07::AUDIO){stationAudioSequenceRejects++;auto& evidence=stationAudioRejectEvidence;evidence.atUs=micros();evidence.sequence=p.seq;evidence.previous=rxSeq;if(p.boot!=centralBoot)evidence.bootMismatch++;else if(p.session!=session)evidence.sessionMismatch++;else evidence.nonIncreasing++;}continue;}
        if(p.type==link07::CONTROL&&p.size==13){if(lab::get16(p.data+10)!=mediaEpoch||((controlFlags^p.data[0])&(link07::ACTIVE|link07::PC_TALK)))stationSocket.cancelPending();controlFlags=p.data[0];lastControl=now;
#ifdef LAB_TOUCH_V08
            acknowledgedRequest=lab::get32(p.data+1);stationClock.receiveControl(now,p.data,p.size);
            if(acknowledgedRequest==requestId&&!(controlFlags&(link07::ACTIVE|link07::PENDING)))requestOutstanding=false;
            mediaFeatures=p.data[9];mediaEpoch=lab::get16(p.data+10);audio07::setContext(mediaFeatures&duplex09::Full,mediaEpoch);
            centralSpeaking=(p.data[12]&duplex09::CentralSpeaking)!=0;
            waitingOperator=(p.data[12]&4)!=0&&!(controlFlags&link07::ACTIVE);
#endif
        }
        else if(p.type==link07::AUDIO&&p.size==station83::PayloadBytes&&(controlFlags&link07::ACTIVE)&&(controlFlags&link07::PC_TALK)&&(mediaFeatures&duplex09::MediaReady)&&lab::get16(p.data)==mediaEpoch){
            #ifdef ELENA_STATION_TIMELINE106
            audio07::pushEncoded(p.data);
#else
            AudioFrame f;f.epoch=mediaEpoch;stationCodecs[0].decode(p.data+2,f.epoch,f.data);audio07::push(f);
#endif
            lastAudio=now;
        }
        else if(p.type==link07::AUDIO)stationAudioGateRejects++;
    }
#ifdef LAB_DUPLEX_V09
    audio07::workTiming(playback27::Receive,receiveAt);uint32_t transmitAt=micros();
#endif
    uint32_t beatInterval=1000;uint8_t buttons=buttonStable;
#ifdef LAB_TOUCH_V08
    buttons|=service08::CAPABLE;
    buttons|=wire09::RequestState;if(requestOutstanding)buttons|=wire09::RequestPending;
    if(NODE_ROLE==2&&display08::servicePressed)buttons|=service08::PTT;
    if(serviceEndRequest)buttons|=service08::END;
    if(conferenceRequest)buttons|=8;
    beatInterval=100;
    static uint8_t previousButtons=0;if(buttons!=previousButtons){lastBeat=now-beatInterval;previousButtons=buttons;}
    if(serviceEndRequest&&acknowledgedRequest==requestId)serviceEndRequest=false;
    if(conferenceRequest&&acknowledgedRequest==requestId)conferenceRequest=false;
#endif
    if(session&&now-lastBeat>=beatInterval){lastBeat=now;uint8_t b[12];lab::put32(b,requestId);b[4]=buttons;b[5]=audio07::ready;lab::put16(b+6,std::min(65535u,(unsigned)audio07::micRms));b[8]=(cfg.aec_enabled?1:0)|(audio07::aecReady()?2:0);b[9]=9;lab::put16(b+10,audio07::contextReady()?mediaEpoch:0);stationSocket.send(link07::HEARTBEAT,NODE_ROLE,centralIP,session,b,sizeof(b));}
    if(wire09::controlExpired(now,lastControl,welcomedAt)){controlFlags=0;mediaFeatures=0;centralSpeaking=false;session=0;}
    bool speaker=playback94::demanded(controlFlags&link07::ACTIVE,controlFlags&link07::PC_TALK,mediaFeatures&duplex09::Full,now-lastControl,now-lastAudio);audio07::enable(speaker);
#ifdef LAB_TOUCH_V08
    if(NODE_ROLE==2&&display08::servicePressed&&!(mediaFeatures&duplex09::Full))audio07::enable(false);
#endif
    AudioFrame f;
    for(int count=0;count<5&&audio07::micQueue&&xQueueReceive(audio07::micQueue,&f,0)==pdTRUE;count++){
        if(session&&(controlFlags&link07::ACTIVE)&&(mediaFeatures&duplex09::MediaReady)&&f.epoch==mediaEpoch&&(!(controlFlags&link07::PC_TALK)||(mediaFeatures&duplex09::Full))&&(!(mediaFeatures&duplex09::Full)||audio07::aecReady())){uint8_t b[station83::PayloadBytes];lab::put16(b,mediaEpoch);
#ifdef ELENA_STATION_TIMELINE106
            lab::put32(b+2,f.audioFrame);lab::put32(b+6,f.audioStamp);stationCodecs[0].encode(f.data,mediaEpoch,b+10);
#else
            stationCodecs[0].encode(f.data,mediaEpoch,b+2);
#endif
            stationSocket.send(link07::AUDIO,NODE_ROLE,centralIP,session,b,sizeof(b));}
    }
#ifdef LAB_DUPLEX_V09
    audio07::workTiming(playback27::Transmit,transmitAt);
#endif
    #ifndef LAB_TOUCH_V08
    digitalWrite(17,(controlFlags&link07::PENDING)||(controlFlags&link07::FAILED&&((now/250)&1)));
    digitalWrite(21,(controlFlags&link07::ACTIVE)!=0);
    #endif
#endif // direct cabin uses its own endpoint, never station UDP audio
}
#endif

void statusJson(JsonObject o){
#ifdef ELENA_DIRECT_CABIN98
    direct98::metrics(o.createNestedObject("direct_voice"));
#endif
#ifdef LAB_TOUCH_V08
    auto touch=o.createNestedObject("touch");touch["initialized"]=display08::ready;touch["communication_ok"]=display08::touchReady;touch["errors"]=display08::touchErrors;touch["x"]=display08::lastPoint.x;touch["y"]=display08::lastPoint.y;
    auto display=o.createNestedObject("display");display["buffered"]=display08::bufferedReady.load();display["frames"]=uint32_t(display08::renderedFrames);display["frozen"]=display08::freezeRendering.load();display["input_polling"]=hardware::inputPolling.load();display["dma_bounce_lines"]=NODE_ROLE==0?10:0;display["buffer_bytes"]=display08::bufferedReady.load()?(NODE_ROLE==0?800u*480u*2u:466u*466u*2u):0;
#if NODE_ROLE == 0
    display["framebuffers"]=display08::bufferedReady.load()?2:0;display["framebuffer_total_bytes"]=display08::bufferedReady.load()?1536000:0;display["zero_copy"]=true;display["frame_swaps"]=display19::swaps.load();display["rgb_sync_timeouts"]=display19::timeouts.load();display["rgb_errors"]=display19::errors.load();display["pixel_clock_hz"]=display19::pixelClock.load();display["data_cache_line_bytes"]=CONFIG_ESP32S3_DATA_CACHE_LINE_SIZE;
#endif
#if NODE_ROLE == 0
    display["psram_xip"]=bool(CONFIG_SPIRAM_XIP_FROM_PSRAM);display["rgb_isr_iram_safe"]=bool(CONFIG_LCD_RGB_ISR_IRAM_SAFE);
    display["tls_external_alloc"]=bool(CONFIG_MBEDTLS_EXTERNAL_MEM_ALLOC);
    watchdog15::json(o.createNestedObject("last_task_watchdog"));
    features76::json(o.createNestedObject("diagnostic_profile"));
#endif
#endif
    #ifdef LAB_DUPLEX_V09
    o["station_codec"]=station83::CodecName;o["station_bitrate"]=station83::AudioBytes*8*50;o["station_protocol_version"]=wire09::Version;o["station_audio_bytes"]=station83::AudioBytes;
#endif
    o["loop_stack_min_free_bytes"]=uxTaskGetStackHighWaterMark(nullptr);o["role"]=device::roleName();o["version"]=device::version();o["board"]=device::boardName();o["configured"]=device::configured(cfg);o["wifi_connected"]=networkUp;o["ip"]=WiFi.localIP().toString();o["rssi"]=networkUp?WiFi.RSSI():0;o["uptime_ms"]=millis();o["free_heap"]=ESP.getFreeHeap();o["psram_bytes"]=ESP.getPsramSize();o["reset_reason"]=esp_reset_reason();o["link_auth_errors"]=stationSocket.authErrors;o["bad_packets"]=stationSocket.badPackets;
#ifdef LAB_DUPLEX_V09
    stationSocket.ingressStatus(o.createNestedObject("station_rx"));
#endif
    {auto n=o.createNestedObject("network");n["mode"]=cfg.ip_mode?"static":"dhcp";n["config_applied"]=networkConfigOK;n["static_ip"]=cfg.static_ip;n["netmask"]=WiFi.subnetMask().toString();n["gateway"]=WiFi.gatewayIP().toString();n["dns"]=WiFi.dnsIP().toString();}
    wifi14::json(o.createNestedObject("wifi_diagnostics"),cfg,networkConfigOK);
    #if NODE_ROLE == 0
    clock18::json(o.createNestedObject("clock_sync"),hardware::snapshot(),millis());
    heap38::json(o.createNestedObject("heap_allocation_failures"));
    {const auto& t=stationSocket.tx;auto j=o.createNestedObject("station_tx");j["requested"]=t.requested;j["submitted"]=t.submitted;j["unavailable"]=t.unavailable;j["encode_errors"]=t.encodeErrors;j["submit_errors"]=t.submitErrors;j["audio_requested"]=t.audioRequested;j["audio_submitted"]=t.audioSubmitted;j["audio_rejected"]=t.audioRejected;j["last_submit_errno"]=t.lastSubmitErrno;j["last_submit_stage"]=t.lastSubmitStage;j["last_submit_us"]=t.lastSubmitUs;j["last_submit_internal_free"]=t.lastSubmitInternalFree;j["last_submit_internal_largest"]=t.lastSubmitInternalLargest;}
    stationSocket.egressStatus(o.createNestedObject("station_egress"));
    {auto w=o.createNestedObject("service_web");w["ready"]=web23::ready.load();w["ap_active"]=web23::apReady.load();w["ap_ip"]=web23::addressText(web23::apAddress.load());w["port"]=8080;w["read_only"]=web23::busy.load();w["requests"]=web23::served.load();w["rejected"]=web23::rejected.load();w["max_command_us"]=web23::commandMaxUs.load();w["internal_free"]=web23::internalFree();w["requires_reboot"]=web23::needsReboot.load();}
    #endif
#if NODE_ROLE == 0
    {auto p=o.createNestedObject("lift_simulator");auto& s=liftSimulator.model.s;p["enabled"]=liftSimulator.enabled;p["time_ready"]=liftSimulator.timeReady;p["time_hold"]=liftSimulator.timeHold;p["autostart_pending"]=liftSimulator.pendingAutostart;p["running"]=s.running;p["paused"]=s.paused;p["notruf_hold"]=liftSimulator.emergencyHold;p["notruf_active"]=liftSimulator.emergencyActive;p["state"]=!liftSimulator.timeReady?"WARTE AUF UHRZEIT":!s.running?"GESTOPPT":s.paused?"PAUSE":lift::name(s.state);p["floor"]=s.floor;p["target"]=s.target;p["position_mm"]=int(lroundf(s.pos*1000));p["speed_mm_s"]=s.paused||liftSimulator.emergencyHold?0:int(lroundf(s.vel*1000));p["snapshot_speed_mm_s"]=int(lroundf(s.vel*1000));p["door_pct"]=int(s.door);p["load_pct"]=s.load;p["trips"]=s.trips;p["fault"]=unsigned(s.fault);p["overruns"]=liftSimulator.overruns;p["quality"]="simulated";}
    {auto p=o.createNestedObject("voice");p["profile"]=cfg.sip_profile==3?"sip_account":cfg.sip_profile==2?"elena_cloud":cfg.sip_profile==1?"standard_vpn":"lab_v09";p["ready"]=voiceReady11();p["registered"]=sipClient.account.registered;p["error"]=sipClient.account.error.c_str();p["transport_phase"]=cfg.sip_profile==2?cloud11::phase.load():cfg.sip_profile==3?sipnet11::phase.load():0;p["dropped"]=cfg.sip_profile==2?cloud11::io.drops.load():sipnet11::io.drops.load();p["rtp_priority"]=cfg.sip_profile==2?cloud11::voicePriority.load():cfg.sip_profile==3?sipnet11::rtpPriority.load():labRtpPriority;p["sip_priority"]=cfg.sip_profile==2?cloud11::voicePriority.load():cfg.sip_profile==3?sipnet11::sipPriority.load():labSipPriority;p["station_priority"]=stationPriority;p["requested_station_priority"]=requestedStationPriority;if(cfg.sip_profile==2)p["requested_priority"]=cloud11::prioritySelection.value();}
    {auto p=o.createNestedObject("elena");auto s=elena10::snapshot();p["enabled"]=s.enabled;p["time_valid"]=!s.timeBlocked;p["storage_ready"]=s.storage;p["identity_verified"]=s.identity;p["phase"]=s.phase;p["http_status"]=s.http;p["queued"]=s.queued;p["accepted"]=s.accepted;p["errors"]=s.errors;p["dropped"]=s.dropped;p["batch_limit"]=s.batchLimit;p["last_batch"]=s.lastBatch;p["last_request_ms"]=s.lastRequestMs;p["max_request_ms"]=s.maxRequestMs;p["tls_connections"]=s.tlsConnects;auto io=p.createNestedArray("io_max_us");io.add(s.readUs);io.add(s.writeUs);io.add(s.syncUs);
     auto icons=o.createNestedObject("status_icons");icons["telemetry"]=touch08::telemetryLabel(telemetryIndicator16(s,millis()));icons["call"]=touch08::callLabel(callIndicator16());if(s.accepted)icons["telemetry_ack_age_ms"]=uint32_t(millis()-s.lastAcceptedMs);else icons["telemetry_ack_age_ms"]=nullptr;}
    o["media_epoch"]=mediaController.epoch();o["duplex_requested"]=cfg.duplex_mode?"full":"half";o["duplex_actual"]=mediaController.full()?"full":"half";o["media_ready"]=mediaController.ready();o["fallback_reason"]=mediaController.reason();o["conference"]=conferenceAttached;o["central_speaking"]=centralSpeech.active();
    o["operator_connected"]=conversationActive();
    o["active_station"]=current;o["p100_state"]=pState(pSender.state);o["p100_attempts"]=pSender.attempts();o["pc_talk"]=pcTalk;o["rtp_lost"]=rtpJitter.lost;o["rtp_late"]=rtpJitter.late;o["rtp_resyncs"]=rtpJitter.resyncs;o["rtp_overflow"]=rtpJitter.overflow;
    o["media_frames_rendered"]=mediaFramesRendered;o["media_max_work_us"]=mediaMaxWorkUs;o["media_max_gap_ms"]=mediaMaxGapMs;
    o["rtp_prefill_ms"]=(rtpJitter.prefillFrames()-1)*20;
    o["wifi_channel"]=WiFi.channel();o["wifi_bssid"]=WiFi.BSSIDstr();
    probe25::status(o.createNestedObject("rtp_socket_probe"));
    timing26::status(o.createNestedObject("loop_timing"));
    if(rtpTiming){auto r=o.createNestedObject("rtp_receive");r["packets"]=rtpTiming->packets;r["max_gap_us"]=rtpTiming->maxGapUs;r["transit_min_us"]=rtpTiming->minTransitUs;r["transit_max_us"]=rtpTiming->maxTransitUs;r["rescued_frames"]=rtpTiming->rescued;r["underflows"]=rtpTiming->underflows;r["max_drain_us"]=rtpTiming->maxDrainUs;r["events"]=rtpTiming->stored;r["dropped_events"]=rtpTiming->dropped;}
    for(int r=1;r<=2;r++){auto a=o.createNestedObject(r==1?"fahrkorb":"maschinenraum");a["online"]=online(r);a["audio_ready"]=peers[r].audio;a["ip"]=peers[r].ip.toString();a["mic_rms"]=peers[r].rms;a["pending"]=bool(pending[r]);a["aec_ready"]=peers[r].aec;a["media_ack"]=peers[r].mediaAck;a["heartbeat_age_ms"]=peers[r].lastSeen?uint32_t(millis()-peers[r].lastSeen):0;
#ifdef LAB_DUPLEX_V09
        auto q=a.createNestedObject("mic_playback");auto& peer=peers[r];auto& m=peer.micPlayout;
        q["queued"]=peer.mic?uxQueueMessagesWaiting(peer.mic):0;q["capacity_frames"]=peer.micCapacity;q["payload_external"]=peer.micStorage!=nullptr;
        q["prefill_frames"]=peer.micCapacity==station58::Playout::Capacity?station58::Playout::Prefill:0;q["prefill_full_duplex_only"]=true;
        q["received"]=m.received;q["played"]=m.played;q["empty"]=m.empty;q["dropped"]=m.dropped;q["epoch_discarded"]=m.discarded;
        q["prefill_wait_frames"]=m.prefillWait;q["prefill_starts"]=m.prefillStarts;q["max_prefill_us"]=m.maxPrefillUs;
        q["max_arrival_gap_us"]=m.maxGapUs;q["max_queued"]=m.maxQueued;
#endif
    }
    auto s=hardware::snapshot();auto h=o.createNestedObject("hardware");
#ifdef LAB_TOUCH_V08
    h["io_channels"]=2;h["io_expander"]="CH422G";
    auto local=o.createNestedObject("service");local["active"]=service.active();local["technician_talking"]=service.talking();local["ready"]=serviceAvailable()&&!serviceBusy();
    o["time_source"]=clock18::hasNtp?"NTP / PCF85063":"PCF85063";o["time_state"]=clock18::utc()?"time_valid":"unknown";
#endif
    h["lcd"]=s.lcd;h["rtc"]=s.rtc;h["mcp"]=s.mcp;h["sd"]=s.sd;h["inputs"]=s.inputs;h["outputs"]=s.outputs;h["mirror_io"]=hardware::mirrorIO;h["log_dropped"]=s.logDropped;h["epoch_utc"]=s.epoch;
#ifdef LAB_TOUCH_V08
    h["epoch_utc"]=s.rtc?s.epoch+uint32_t(millis()-s.epochAt)/1000:0;
#endif
    hardware::UI ui={};xQueuePeek(hardware::uiQueue,&ui,0);auto l=o.createNestedArray("lcd");l.add(ui.first);l.add(ui.second);
#else
#ifdef LAB_TOUCH_V08
    uint32_t ms=millis();bool timeLink=networkUp&&session&&ms-lastControl<5000;
    o["epoch_utc"]=stationClock.now(ms);o["time_synced"]=timeLink&&stationClock.fresh(ms);
    o["time_state"]=stationClock.state(ms,timeLink);o["time_source"]="central_rtc";
#ifdef ELENA_DIRECT_CABIN98
    o["epoch_utc"]=clock18::utc();o["time_synced"]=clock18::utc()!=0;o["time_source"]="local_rtc_ntp";o["time_state"]=clock18::utc()?"synchronized":"unavailable";
#endif
    o["service_active"]=bool(controlFlags&service08::SERVICE);o["service_ready"]=bool(controlFlags&service08::READY);o["technician_talking"]=bool(controlFlags&service08::TECH_TALK);
    if(stationClock.now(ms))o["time_sync_age_ms"]=stationClock.ageMs(ms);else o["time_sync_age_ms"]=nullptr;
#endif
    o["aec_ready"]=audio07::aecReady();o["aec_fault"]=audio07::aecFault;o["aec_frames"]=audio07::aecFrames;o["media_epoch"]=mediaEpoch;o["media_features"]=mediaFeatures;o["request_outstanding"]=requestOutstanding;o["central_speaking"]=centralSpeaking;
    o["central_link"]=bool(session&&millis()-lastControl<5000);o["request_id"]=requestId;o["flags"]=controlFlags;o["audio_ready"]=audio07::ready;o["mic_rms"]=audio07::micRms;o["rx_errors"]=audio07::rxErrors;o["tx_errors"]=audio07::txErrors;o["mic_drops"]=audio07::micDrops;o["play_drops"]=audio07::playDrops;
    o["station_priority"]=stationPriority;o["requested_station_priority"]=requestedStationPriority;
    {auto t=o.createNestedObject("station_tx");auto& a=stationSocket.tx;t["requested"]=a.requested;t["submitted"]=a.submitted;t["unavailable"]=a.unavailable;t["encode_errors"]=a.encodeErrors;t["submit_errors"]=a.submitErrors;t["audio_requested"]=a.audioRequested;t["audio_submitted"]=a.audioSubmitted;t["audio_rejected"]=a.audioRejected;t["last_submit_errno"]=a.lastSubmitErrno;t["last_submit_stage"]=a.lastSubmitStage;t["last_submit_us"]=a.lastSubmitUs;t["last_submit_internal_free"]=a.lastSubmitInternalFree;t["last_submit_internal_largest"]=a.lastSubmitInternalLargest;}
    stationSocket.egressStatus(o.createNestedObject("station_egress"));
    audio07::timingJson(o.createNestedObject("playback_timing"));o["loop_priority"]=uxTaskPriorityGet(nullptr);
    o["link_sequence_rejects"]=stationSequenceRejects;o["link_audio_sequence_rejects"]=stationAudioSequenceRejects;o["link_audio_gate_rejects"]=stationAudioGateRejects;
    {auto j=o.createNestedObject("station_audio_reject");const auto& e=stationAudioRejectEvidence;j["at_us"]=e.atUs;j["sequence"]=e.sequence;j["previous"]=e.previous;j["boot_mismatch"]=e.bootMismatch;j["session_mismatch"]=e.sessionMismatch;j["non_increasing"]=e.nonIncreasing;}
#endif
}
bool operationBusy(){
#ifdef ELENA_DIRECT_CABIN98
    return direct98::busy();
#elif NODE_ROLE == 0
    return current>=0||pending[0]||pending[1]||pending[2]||service.active();
#else
    return (controlFlags&(link07::ACTIVE|link07::PENDING|service08::SERVICE))!=0;
#endif
}
void handleUSB(const String& line){
#if NODE_ROLE == 0
    usb37::Document req(6144),res(12288); // Include both bounded microphone-FIFO diagnostics in PSRAM.
    if(req.capacity()<6144||res.capacity()<8192){hardware::errorReply(0,"USB diagnostic memory unavailable");return;}
#else
    #ifdef ELENA_DIRECT_CABIN98
    usb37::Document req(6144),res(12288);
    #else
    DynamicJsonDocument req(6144),res(8192);
    #endif
#endif
    auto err=deserializeJson(req,line);uint32_t id=req["id"]|0;
    res["id"]=id;res["ok"]=true;String cmd=req["cmd"]|"";const char* failure=nullptr;
    if(err||!req["id"].is<uint32_t>()||!req["cmd"].is<const char*>()){res["ok"]=false;res["error"]="invalid JSON request";}
    else if(cmd=="hello"||cmd=="status")statusJson(res.createNestedObject("status"));
#if NODE_ROLE != 0 && defined(LAB_DUPLEX_V09)
#ifdef ELENA_SEQUENCE_AUDIT99
    else if(cmd=="sequence_audit"){stationSocket.sequenceAudit(res.createNestedObject("sequence_audit"),req["first"]|0u,req["count"]|0u);}
#endif
    else if(cmd=="audio_diagnostic"){
        if(req.containsKey("loop_priority")||req.containsKey("prefill_frames")||req.containsKey("station_tos")){
            bool occupied=operationBusy();
#ifdef LAB_TOUCH_V08
            occupied=occupied||requestOutstanding;
#endif
            if(occupied)failure="call pending/active: playback change blocked";
            else if(req.containsKey("loop_priority")&&(!req["loop_priority"].is<uint32_t>()||(req["loop_priority"].as<uint32_t>()!=1&&req["loop_priority"].as<uint32_t>()!=4)))failure="loop_priority: 1 or 4 required";
            else if(req.containsKey("prefill_frames")&&(!req["prefill_frames"].is<uint32_t>()||(req["prefill_frames"].as<uint32_t>()!=0&&req["prefill_frames"].as<uint32_t>()!=4&&(req["prefill_frames"].as<uint32_t>()<9||req["prefill_frames"].as<uint32_t>()>std::min<unsigned>(playback88::Reserve::Maximum,audio07::playbackCapacity)))))failure="prefill_frames: 0, 4 or 9..18 within capacity required";
            else if(req.containsKey("station_tos")&&(!req["station_tos"].is<uint32_t>()||(req["station_tos"].as<uint32_t>()!=0&&req["station_tos"].as<uint32_t>()!=160)))failure="station_tos: 0 or 160 required";
            else{
                if(req.containsKey("station_tos")){
                    int wanted=req["station_tos"].as<int>();int applied=media24::prioritizeDatagramPort(cfg.station_port,wanted);
                    if(applied!=wanted)failure="station priority not applied";
                    else{requestedStationPriority=wanted;stationPriority=applied;}
                }
                if(req.containsKey("loop_priority"))vTaskPrioritySet(nullptr,req["loop_priority"].as<uint32_t>());
                if(req.containsKey("prefill_frames"))audio07::playbackReserveFrames.store(req["prefill_frames"].as<uint8_t>(),std::memory_order_relaxed);
            }
        }
        if(!failure){res["station_priority"]=stationPriority;res["requested_station_priority"]=requestedStationPriority;res["loop_priority"]=uxTaskPriorityGet(nullptr);res["prefill_frames"]=audio07::playbackReserveFrames.load(std::memory_order_relaxed);audio07::timingEvents(res.as<JsonObject>(),req["offset"]|0u,req["limit"]|16u);}
    }
#endif
#if NODE_ROLE == 0
    else if(cmd=="voice_diagnostic"){
        if(operationBusy())failure="call pending/active: cloud priority change blocked";
        else if(cfg.sip_profile!=2)failure="cloud voice profile required";
        else if(req.containsKey("ip_tos")&&(!req["ip_tos"].is<uint32_t>()||!priority36::valid(req["ip_tos"].as<int>())))failure="ip_tos: integer 0, 160 or 192 required";
        else if(req.containsKey("station_tos")&&(!req["station_tos"].is<uint32_t>()||!priority36::valid(req["station_tos"].as<int>())))failure="station_tos: integer 0, 160 or 192 required";
        else{
            if(req.containsKey("station_tos")){
                int wanted=req["station_tos"].as<int>();stationPriority=media24::prioritizeDatagramPort(cfg.station_port,wanted);
                if(stationPriority!=wanted)failure="station priority unavailable";
                else requestedStationPriority=wanted;
            }
            if(!failure&&req.containsKey("ip_tos"))cloud11::requestPriority(req["ip_tos"].as<int>());
            res["requested_priority"]=cloud11::prioritySelection.value();
            res["applied_priority"]=cloud11::voicePriority.load();
            res["requested_station_priority"]=requestedStationPriority;res["applied_station_priority"]=stationPriority;
            res["ready"]=cloud11::io.ready.load();
        }
    }
    else if(cmd=="radio_diagnostic"){
        if(operationBusy())failure="call pending/active: radio changes blocked";
        else if(req["legacy"]==true){esp_err_t a=esp_wifi_set_protocol(WIFI_IF_STA,WIFI_PROTOCOL_11B|WIFI_PROTOCOL_11G);esp_err_t b=esp_wifi_set_protocol(WIFI_IF_AP,WIFI_PROTOCOL_11B|WIFI_PROTOCOL_11G);res["sta_result"]=int(a);res["ap_result"]=int(b);if(a==ESP_OK){WiFi.disconnect(false,false);WiFi.begin(cfg.ssid,cfg.wifi_password);}}
        else if(req["disable_ap"]==true){res["result"]=int(esp_wifi_set_mode(WIFI_MODE_STA));web23::apReady=false;}
        uint8_t proto=0;esp_wifi_get_protocol(WIFI_IF_STA,&proto);res["sta_protocol"]=proto;
    }
    else if(cmd=="load_diagnostic"){
        if(!load25::snapshot(res.createNestedObject("load")))failure="runtime snapshot unavailable";
        else if(res.overflowed())failure="runtime snapshot exceeds response capacity";
    }
    else if(cmd=="heap_diagnostic"){
        if(operationBusy())failure="call pending/active: heap scan/export blocked";
        else{
            unsigned offset=req["offset"]|0u,limit=req["limit"]|4u;
            if(req["capture"]==true&&!sram76::capture())failure="heap owner snapshot unavailable";
            if(!failure){sram76::json(res.createNestedObject("heap"),offset,limit);heap38::details(res.createNestedObject("failures"),req["failure_offset"]|0u,req["failure_limit"]|4u);}
        }
    }
    else if(cmd=="heap_self_test"){
        if(operationBusy())failure="call pending/active: heap self-test blocked";
        else{sram76::selfTest();res["expected_failure_bytes"]=1024*1024;}
    }
    else if(cmd=="diagnostic_profile"){
        if(operationBusy())failure="call pending/active: boot profile change blocked";
        else if(req.containsKey("mask")&&(!req["mask"].is<unsigned>()||req["mask"].as<unsigned>()>7))failure="mask0..7 required";
        else if(req.containsKey("mask")&&!features76::select(req["mask"].as<unsigned>()))failure="diagnostic profile save failed";
        if(!failure)features76::json(res.createNestedObject("profile"));
    }
    else if(cmd=="rtp_diagnostic"){
        if(operationBusy())failure="call pending/active: trace export blocked";
        else if(!rtpTiming)failure="trace memory unavailable";
        else{
            unsigned offset=req["offset"]|0u,limit=std::min(req["limit"]|16u,16u);res["total"]=rtpTiming->stored;res["dropped"]=rtpTiming->dropped;
            auto a=res.createNestedArray("events");unsigned end=std::min(offset+std::min(limit,16u),rtpTiming->stored);
            if(offset>rtpTiming->stored)end=offset=rtpTiming->stored;
            for(unsigned i=offset;i<end;i++){const auto& e=rtpTiming->events[i];auto v=a.createNestedArray();v.add(e.us);v.add(e.timestamp);v.add(e.sequence);v.add(e.lead);v.add(e.flags);v.add(e.queued);}
            res["next_offset"]=end;
        }
    }
    else if(cmd=="wifi_diagnose"){
        if(!wifi14::start(cfg,networkConfigOK,operationBusy()))failure="active call: WLAN diagnostic blocked";
        else wifi14::json(res.createNestedObject("wifi_diagnostics"),cfg,networkConfigOK);
    }
#endif
    else if(cmd=="config_get")device::publicConfig(cfg,res.createNestedObject("config"));
#if NODE_ROLE == 0
    else if(cmd=="service_web_reset"){
        if(operationBusy())failure="call pending/active: service reset blocked";
        else{
            web23::Settings defaults;esp_fill_random(defaults.salt,16);web23::hashPassword("elena123",defaults.salt,defaults.passwordHash);
            if(!web23::saveSettings(defaults))failure="service NVS save failed";
            else{web23::needsReboot=true;res["requires_reboot"]=true;hardware::event("service_web_reset");}
        }
    }
#endif
#if defined(LAB_TOUCH_V08) && NODE_ROLE == 0
    else if(cmd=="display_diagnostic"){
        if(operationBusy())failure="active call: diagnostic unavailable";
        else if((req.containsKey("freeze")&&!req["freeze"].is<bool>())||(req.containsKey("input_polling")&&!req["input_polling"].is<bool>()))failure="boolean required";
        else if(req.containsKey("pclk_hz")&&(!req["pclk_hz"].is<uint32_t>()||req["pclk_hz"].as<uint32_t>()<8000000||req["pclk_hz"].as<uint32_t>()>16000000))failure="pclk_hz: integer 8000000..16000000 required";
        else{
            if(req.containsKey("pclk_hz")&&(!display08::ready||!display08::centralCanvas||!display08::centralCanvas->setPixelClock(req["pclk_hz"].as<uint32_t>())))failure="RGB clock change unavailable";
            if(!failure){
                if(req.containsKey("freeze"))display08::freezeRendering.store(req["freeze"].as<bool>());
                if(req.containsKey("input_polling"))hardware::inputPolling.store(req["input_polling"].as<bool>());
            }
        }
    }
#endif
    else if(cmd=="config_set"){
        bool busy=operationBusy();
        device::Config next;String why;
        if(busy)failure="active call: hang up first";
        else if(!req["config"].is<JsonObject>())failure="config object required";
        else if(!device::patch(cfg,req["config"].as<JsonObjectConst>(),next,why)){res["ok"]=false;res["error"]=why;}
#if NODE_ROLE == 0
        else if(String(next.elena_device_id)!=cfg.elena_device_id&&elena10::snapshot().queued)failure="ELENA queue pending/unknown: empty or explicitly reset before changing identity";
#endif
        else if(!device::save(next))failure="NVS save failed";
        else{res["requires_reboot"]=true;hardware::event("config_saved");}
    }else if(cmd=="reboot"){
        if(operationBusy())failure="call pending/active: reboot blocked";else rebootAt=millis()+500;
    }else if(cmd=="call"){
        int type=req["type"]|1,station=req["station"]|1;String code=req["failure_code"]|"000";
        if(!networkUp)failure="WLAN not connected";
        else if(code.length()!=3||strspn(code.c_str(),"0123456789")!=3)failure="failure_code: 3 digits";
        else if(!requestCall(station,type,code.c_str()))failure="station unavailable / request already queued / unsupported type";
    }
#if NODE_ROLE == 0
    else if(cmd=="lift_simulator"){
        if(!req["action"].is<unsigned>()||!liftSimulator.command(req["action"].as<unsigned>()))failure=liftSimulator.emergencyActive?"notruf active: simulator snapshot locked":liftSimulator.emergencyHold?"simulator on notruf hold: resume or stop first":!liftSimulator.timeReady?"Date/time missing: wait for NTP or set RTC via USB":"enable simulator, reboot and use action 0..18";
        else hardware::event("simulator_command",String(req["action"].as<unsigned>()));
    }
    else if(cmd=="elena_queue_reset"){
        if(!req["confirm"].is<bool>()||!req["confirm"].as<bool>())failure="confirm=true required: discards unsent telemetry";
        else if(operationBusy())failure="call pending/active: hang up first";
        else if(!cfg.elena_enabled)failure="ELENA must be enabled and rebooted first";
        else{elena10::resetRequested.store(true);res["queued_action"]=true;}
    }
    else if(cmd=="hangup"){
#ifdef LAB_TOUCH_V08
        stopService("central_end");
#endif
        endCall(true);}
    else if(cmd=="conference"){if(!req["enabled"].is<bool>())failure="enabled boolean required";else if(req["enabled"]==true){if(!joinConference())failure="confirmed Fahrkorb call and Maschinenraum required";}else leaveConference("usb_request");}
    else if(cmd=="corrupt_next"){corruptNext=true;}
    else if(cmd=="outputs"){
        if(req["mirror"].is<bool>())hardware::mirrorIO=req["mirror"].as<bool>();
        if(req["mask"].is<int>()&&req["mask"].as<int>()>=0&&req["mask"].as<int>()<=
#ifdef LAB_TOUCH_V08
        3
#else
        255
#endif
        ){hardware::wantedOutputs=req["mask"].as<int>();hardware::mirrorIO=false;}
        else if(!req["mirror"].is<bool>())failure="mask 0..255 or mirror boolean required";
    }else if(cmd=="time_set"||cmd=="i2c_scan"){
        hardware::Request r={};r.id=id;r.type=cmd=="time_set"?1:2;r.value=req["epoch_utc"]|0u;
        if(xQueueSend(hardware::peripheralQueue,&r,0)!=pdTRUE)failure="peripheral busy";else return;
    }else if(cmd=="log_read"){
        hardware::Request r={};r.id=id;r.type=3;r.value=req["offset"]|0u;r.limit=std::min(1024,req["limit"]|1024);
        if(xQueueSend(hardware::logRequests,&r,0)!=pdTRUE)failure="logger busy";else return;
    }
#endif
    else failure="unknown / role-specific command";
    if(failure){res["ok"]=false;res["error"]=(const char*)failure;}
    String out;
#if NODE_ROLE == 0
    // Copyright (c) 2026 Joerg Harzmann. Large idle diagnostic export must not add another internal reply buffer.
    if(cmd=="heap_diagnostic"&&(!out.reserve(32768)||!esp_ptr_external_ram(out.c_str()))){hardware::errorReply(id,"PSRAM diagnostic output unavailable");return;}
#endif
    serializeJson(res,out);
#if NODE_ROLE == 0
    hardware::reply(std::move(out));
#else
    hardware::reply(out);
#endif
}
void usbTick(){
    for(int count=0;count<1024&&Serial.available();count++){
        char ch=Serial.read();if(ch=='\r')continue;
        if(ch=='\n'){
            if(!discardLine&&!serialLine.isEmpty())handleUSB(serialLine);
            else if(discardLine)hardware::errorReply(0,"request too long");
            serialLine="";discardLine=false;
        }else if(!discardLine){if(serialLine.length()<6143)serialLine+=ch;else{discardLine=true;serialLine="";}}
    }
    static String pendingReply;static size_t offset=0;
    if(!Serial){
#if NODE_ROLE != 0
        pendingReply="";offset=0;String* p;while(xQueueReceive(hardware::replies,&p,0)==pdTRUE)delete p;
#endif
        // Central HWCDC can briefly report disconnected during an otherwise
        // healthy transfer. Keep the bounded reply/offset until it recovers;
        // dropping it here truncates JSON status and SD-export responses.
        return;
    }
    if(pendingReply.isEmpty()){
        String* p;if(xQueueReceive(hardware::replies,&p,0)==pdTRUE){
#if NODE_ROLE == 0
            pendingReply=std::move(*p);pendingReply+='\n';
#else
            pendingReply=*p+"\n";
#endif
            delete p;offset=0;
        }
    }
    if(!pendingReply.isEmpty()){
        int space=Serial.availableForWrite();size_t n=std::min(size_t(std::max(0,space)),pendingReply.length()-offset);
        if(n)offset+=Serial.write((const uint8_t*)pendingReply.c_str()+offset,n);
        if(offset>=pendingReply.length()){pendingReply="";offset=0;}
    }
}
#if NODE_ROLE == 0
// Copyright (c) 2026 Joerg Harzmann. The service mailbox never owns media state.
void serviceWebTick(uint32_t now){
    bool occupied=operationBusy();web23::busy.store(occupied);
    // Network receive/dispatch has already run for this iteration. A packet
    // received at the restart deadline must get the same call priority.
    if(web23::webReboot&&rebootAt&&int32_t(now-rebootAt)>=0){
        if(occupied){rebootAt=0;web23::webReboot=false;hardware::event("web_reboot_cancelled","call priority");}
        else ESP.restart();
    }
    if(web23::request&&web23::request->box.claim()){
        auto& r=*web23::request;uint32_t started=micros();const char* error=nullptr;
        if(occupied)error="Notruf/Sprachbetrieb: Ãƒâ€žnderungen gesperrt.";
        else switch(r.op){
            case web23::Operation::Config:
                if(strcmp(r.next.elena_device_id,cfg.elena_device_id)&&elena10::snapshot().queued)error="ELENA-Puffer zuerst leeren; GerÃƒÂ¤tekennung bleibt geschÃƒÂ¼tzt.";
                else if(!device::save(r.next))error="NVS-Speicherung fehlgeschlagen.";
                else hardware::event("web_config_saved");
                break;
            case web23::Operation::Simulator:
                if(!liftSimulator.command(r.action))error="Simulator gesperrt: Aktivierung/Uhrzeit/Notruf-Halt prÃƒÂ¼fen.";
                else hardware::event("web_simulator_command",String(r.action));
                break;
            case web23::Operation::Scan:
                if(!wifi14::start(cfg,networkConfigOK,occupied))error="WLAN-Diagnose gesperrt.";
                break;
            case web23::Operation::Reboot:
                rebootAt=now+1000;web23::webReboot=true;break;
            case web23::Operation::Settings:
                if(!web23::saveSettings(r.settings))error="Service-Einstellungen nicht gespeichert.";
                break;
            case web23::Operation::Time:{
                hardware::Request t={};t.type=1;t.id=0;t.value=r.epoch;
                if(xQueueSend(hardware::peripheralQueue,&t,0)!=pdTRUE)error="Uhrzeitauftrag nicht angenommen.";
                break;
            }
        }
        r.ok=!error;if(error)strlcpy(r.error,error,sizeof(r.error));
        uint32_t elapsed=micros()-started;if(elapsed>web23::commandMaxUs.load())web23::commandMaxUs=elapsed;
        r.box.phase.store(web23::Phase::Done);
    }
    static uint32_t last=0,lastNetwork=0;if(!web23::ready.load())return;
    if(now-lastNetwork>=1000){lastNetwork=now;web23::networkTick(cfg);}
    if(now-last<(occupied?1000u:200u))return;last=now;
    auto& s=*web23::producer;s.at=now;s.utc=clock18::utc();s.lift=liftSimulator.model.s;s.enabled=liftSimulator.enabled;s.timeReady=liftSimulator.timeReady;s.hold=liftSimulator.emergencyHold;s.emergency=liftSimulator.emergencyActive;s.overruns=liftSimulator.overruns;s.busy=occupied;
    s.active=current;s.runningService=service.active();s.voice=voiceReady11();s.full=mediaController.full();s.fahrkorb=online(1);s.maschinenraum=online(2);s.rtpLost=rtpJitter.lost;s.rtpLate=rtpJitter.late;s.mediaFrames=mediaFramesRendered;s.mediaGap=mediaMaxGapMs;s.mediaWork=mediaMaxWorkUs;s.authErrors=stationSocket.authErrors;
    s.rtpPriority=cfg.sip_profile==2?cloud11::voicePriority.load():cfg.sip_profile==3?sipnet11::rtpPriority.load():labRtpPriority;s.stationPriority=stationPriority;
    auto h=hardware::snapshot();s.sd=h.sd;s.rtc=h.rtc;s.io=h.mcp;s.inputs=h.inputs;s.outputs=h.outputs;s.logDropped=h.logDropped;
    auto diagnosis=wifi14::finding(cfg,networkConfigOK);strlcpy(s.wifiPhase,diagnosis.phase,sizeof(s.wifiPhase));strlcpy(s.wifiResult,diagnosis.result,sizeof(s.wifiResult));strlcpy(s.wifiHint,diagnosis.hint,sizeof(s.wifiHint));s.wifiScan=wifi14::running;
    auto e=elena10::snapshot();s.queued=e.queued;s.accepted=e.accepted;s.errors=e.errors;s.dropped=e.dropped;s.http=e.http;strlcpy(s.telemetry,e.phase,sizeof(s.telemetry));strlcpy(s.call,touch08::callLabel(callIndicator16()),sizeof(s.call));
    s.heap=web23::internalFree();s.minHeap=heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);s.largest=heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);s.psramFree=ESP.getFreePsram();web23::publish(s);
}
#endif
void setup(){
    Serial.begin(115200);Serial.setRxBufferSize(8192);Serial.setTxTimeoutMs(0);
#if NODE_ROLE == 0
    heap38::begin();
    features76::begin();sram76::begin();
#endif
    setenv("TZ","UTC0",1);tzset();device::load(cfg);hardware::begin(cfg);
#if NODE_ROLE == 0
    vTaskPrioritySet(nullptr,2); // Media/control outrank the HTTPS telemetry worker.
    sipDatagram=static_cast<char*>(heap_caps_malloc(8193,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));if(!sipDatagram)hardware::event("sip_buffer_unavailable");
    {void* p=heap_caps_malloc(sizeof(media24::Timing),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(p)rtpTiming=new(p) media24::Timing;}
    liftSimulator.begin(cfg.simulator_enabled,cfg.simulator_mode,cfg.simulator_autostart,millis(),false);elena10::begin(cfg);cloud11::begin(cfg);sipnet11::begin(cfg);hardware::event("firmware",device::version());hardware::event("reset_reason",String(int(esp_reset_reason())));
    sipClient.extendedMedia=true;
#ifdef LAB_DUPLEX_V09
    sipClient.standardProfile=cfg.sip_profile!=0;
#endif
    for(int r=1;r<=2;r++){
#ifdef LAB_DUPLEX_V09
        // Queue control and DSP working buffers stay internal. Only payloads
        // used by loopTask (never an ISR or DMA) occupy the abundant PSRAM.
        auto& peer=peers[r];peer.micStorage=static_cast<uint8_t*>(heap_caps_malloc(station58::Playout::Capacity*sizeof(AudioFrame),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        if(peer.micStorage)peer.mic=xQueueCreateStatic(station58::Playout::Capacity,sizeof(AudioFrame),peer.micStorage,&peer.micControl);
        if(peer.mic)peer.micCapacity=station58::Playout::Capacity;
        else{
            if(peer.micStorage){heap_caps_free(peer.micStorage);peer.micStorage=nullptr;}
            peer.mic=xQueueCreate(5,sizeof(AudioFrame)); // Diagnostic degraded fallback retains previous timing/capacity.
        }
#else
        peers[r].mic=xQueueCreate(5,sizeof(AudioFrame));
#endif
    }
    pcIP.fromString(cfg.pc_ip);
#else
#ifdef LAB_DUPLEX_V09
    // Keep station media/control dispatch alongside AEC; codec TX remains above both.
    vTaskPrioritySet(nullptr,4);
#endif
#ifndef LAB_TOUCH_V08
    pinMode(16,INPUT);pinMode(17,OUTPUT);pinMode(21,OUTPUT);digitalWrite(17,LOW);digitalWrite(21,LOW);
#endif
    centralIP.fromString(cfg.central_ip);audio07::begin(cfg);
#ifdef ELENA_DIRECT_CABIN98
    direct98::begin();
#endif
#endif
#if NODE_ROLE == 0
    watchdog15::begin();clock18::begin();
#endif
    wifi14::begin();
    if(device::wifiConfigured(cfg)){
        WiFi.persistent(false);
#if NODE_ROLE == 0
        // Select both interfaces before STA association/DHCP begins. Adding AP
        // later must not race the operating network's connection setup.
        WiFi.mode(features76::ap()?WIFI_AP_STA:WIFI_STA);
#else
        WiFi.mode(WIFI_STA);
#endif
        WiFi.setSleep(false);WiFi.setAutoReconnect(true);
        // Scan only when associating: choose the strongest cell of a shared SSID.
        WiFi.setScanMethod(WIFI_ALL_CHANNEL_SCAN);
        WiFi.setSortMethod(WIFI_CONNECT_AP_BY_SIGNAL);
        IPAddress local,gateway,mask,dns;bool ok=true;
        if(cfg.ip_mode){local.fromString(cfg.static_ip);gateway.fromString(cfg.gateway);mask.fromString(cfg.netmask);dns.fromString(cfg.dns);ok=WiFi.STA.begin()&&WiFi.STA.config(local,gateway,mask,dns);}
        else ok=WiFi.STA.begin()&&WiFi.STA.config(IPAddress(uint32_t(0)),IPAddress(uint32_t(0)),IPAddress(uint32_t(0)));
        networkConfigOK=ok;
#if NODE_ROLE != 0 && defined(LAB_DUPLEX_V09)
        // Restore the standard radio capabilities after the B/G compatibility comparison.
        if(ok){esp_err_t result=esp_wifi_set_protocol(WIFI_IF_STA,WIFI_PROTOCOL_11B|WIFI_PROTOCOL_11G|WIFI_PROTOCOL_11N);if(result!=ESP_OK)hardware::event("wifi_protocol_failed",String(int(result)));}
#endif
        if(ok)WiFi.begin(cfg.ssid,cfg.wifi_password);else hardware::event("network_config_failed");
    }
    serialLine.reserve(6144);
#if NODE_ROLE == 0
    if(features76::web())web23::begin(cfg,features76::ap());probe25::begin();
#endif
}
#ifdef LAB_TOUCH_V08
void touchTick(){
    touch08::Action a;for(int i=0;display08::actions&&i<8&&xQueueReceive(display08::actions,&a,0)==pdTRUE;i++){
#if NODE_ROLE == 0
        if(a>=touch08::SimStart&&a<=touch08::SimFault9){liftSimulator.command(unsigned(a)-unsigned(touch08::SimStart));}
        else if(a==touch08::WiFiDiagnostic){wifi14::start(cfg,networkConfigOK,operationBusy());}
        else if(a==touch08::Output0||a==touch08::Output1){hardware::wantedOutputs=hardware::snapshot().outputs^(a==touch08::Output0?1:2);hardware::mirrorIO=false;}
        else if(a==touch08::ConferenceJoin)joinConference();
        else if(a==touch08::ConferenceLeave)leaveConference("central_touch");
        else if(a==touch08::Mirror)hardware::mirrorIO=!hardware::mirrorIO;
        else if(a==touch08::Hangup){stopService("central_end");endCall(true);}
        else if(a==touch08::CallM&&service.active())stopService("central_end");
        else if(networkUp){bool ok=requestCall(a==touch08::CallF?1:a==touch08::CallM?2:0,a==touch08::Selftest?3:a==touch08::Fault?2:1,"200");hardware::event(ok?"touch_request":"touch_request_rejected",String(a));}
#else
        if(a==touch08::ConferenceJoin&&NODE_ROLE==2&&session){conferenceRequest=true;serviceEndRequest=false;requestOutstanding=true;requestId++;lastBeat=millis()-1000;}
        if(a==touch08::ServiceEnd&&NODE_ROLE==2&&session){serviceEndRequest=true;requestOutstanding=true;requestId++;lastBeat=millis()-1000;}
#ifdef ELENA_DIRECT_CABIN98
        if(a==touch08::Alarm)requestCall(NODE_ROLE,1);
#else
        if(a==touch08::Alarm&&networkUp&&session&&(!(controlFlags&(link07::ACTIVE|link07::PENDING))||(NODE_ROLE==1&&(controlFlags&service08::SERVICE))))requestCall(NODE_ROLE,1);
#endif
#endif
    }
#if NODE_ROLE != 0
    static uint32_t lastView=0;uint32_t now=millis();if(now-lastView<150)return;lastView=now;
    touch08::View v={};v.configured=device::configured(cfg);v.wifi=networkUp;v.link=session&&now-lastControl<5000;v.audio=audio07::ready;v.pending=(controlFlags&link07::PENDING)||(requestId!=acknowledgedRequest&&v.link);v.active=controlFlags&link07::ACTIVE;v.talking=controlFlags&link07::PC_TALK;v.failed=controlFlags&link07::FAILED;v.utc=stationClock.now(now);v.timeFresh=stationClock.fresh(now)&&v.link;strlcpy(v.ip,WiFi.localIP().toString().c_str(),sizeof(v.ip));
    wifi14::publish(v,cfg,networkConfigOK);v.rssi=networkUp?WiFi.RSSI():0;
    v.full=mediaFeatures&duplex09::Full;v.conference=mediaFeatures&duplex09::Conference;v.joinReady=mediaFeatures&duplex09::JoinReady;v.mediaReady=mediaFeatures&duplex09::MediaReady;v.fallback=mediaFeatures&duplex09::Fallback;v.aec=audio07::aecReady();
#ifdef ELENA_DIRECT_CABIN98
    v.utc=clock18::utc();v.timeFresh=v.utc!=0;
#endif
    v.remoteSpeaking=centralSpeaking&&v.link&&v.mediaReady&&v.active;
#ifdef ELENA_DIRECT_CABIN98
    v.pending=direct98::busy()&&!v.active;
#endif
    v.waitingOperator=waitingOperator&&v.pending&&v.link;
    v.service=(controlFlags&service08::SERVICE)&&v.link&&networkUp;v.technicianTalking=controlFlags&service08::TECH_TALK;v.serviceReady=controlFlags&service08::READY;v.serviceBusy=controlFlags&service08::BUSY;if(serviceEndRequest)v.pending=false;display08::publish(v);
#endif
}
#endif
void loop(){
#if NODE_ROLE == 0
    timing26::loop();uint32_t stageAt=micros();
#elif defined(LAB_DUPLEX_V09)
    audio07::loopTiming();uint32_t stationStageAt=micros();
#endif
    usbTick();
#if NODE_ROLE != 0 && defined(LAB_DUPLEX_V09)
    audio07::workTiming(playback27::Usb,stationStageAt);stationStageAt=micros();
#endif
#if NODE_ROLE == 0
    timing26::note(timing26::Usb,stageAt);stageAt=micros();
#endif
#ifdef LAB_TOUCH_V08
    touchTick();
#endif
#if NODE_ROLE != 0 && defined(LAB_DUPLEX_V09)
    audio07::workTiming(playback27::Touch,stationStageAt);
#endif
#if NODE_ROLE == 0
    timing26::note(timing26::Touch,stageAt);stageAt=micros();
#endif
    uint32_t now=millis();
#if NODE_ROLE == 0
    wifi14::tick(cfg,operationBusy(),now);
    clock18::tick(hardware::snapshot(),WiFi.status()==WL_CONNECTED&&uint32_t(WiFi.localIP())!=0,now);
    liftSimulator.setTimeReady(clock18::utc()!=0,now);
    timing26::note(timing26::Clock,stageAt);
#endif
    if(rebootAt&&int32_t(now-rebootAt)>=0){
#if NODE_ROLE == 0
        // Web restart is arbitrated after centralNetwork(), in serviceWebTick.
        if(!web23::webReboot)ESP.restart();
#else
#ifdef ELENA_DIRECT_CABIN98
        if(!direct98::busy())ESP.restart();else rebootAt=0;
#else
        ESP.restart();
#endif
#endif
    }
    bool connected=WiFi.status()==WL_CONNECTED&&uint32_t(WiFi.localIP())!=0;
    if(connected!=networkUp){
        networkUp=connected;
        if(connected){
#if NODE_ROLE == 0
            web23::networkTick(cfg);
#endif
            #ifndef ELENA_DIRECT_CABIN98
            if(device::configured(cfg))stationSocket.begin(cfg.link_key,cfg.station_port);
#endif
#if NODE_ROLE == 0
            if(device::configured(cfg))stationPriority=media24::prioritizeDatagramPort(cfg.station_port,requestedStationPriority);
            if(cfg.sip_profile<2){sipSocket.begin(cfg.sip_port);rtpSocket.begin(cfg.rtp_port);labSipPriority=media24::prioritizeDatagramPort(cfg.sip_port);labRtpPriority=media24::prioritizeDatagramPort(cfg.rtp_port);sipClient.configure(WiFi.localIP().toString().c_str(),cfg.pc_ip,cfg.sip_port,cfg.pc_sip_port,cfg.rtp_port,esp_random());}probe25::bind(cfg.sip_profile<2?cfg.rtp_port:0);lastProbe=now-5000;hardware::event("wifi_up",WiFi.localIP().toString());
#else
            if(device::configured(cfg))stationPriority=media24::prioritizeDatagramPort(cfg.station_port,requestedStationPriority);
            session=0;centralBoot=0;rxSeq=0;lastHello=now-1000;lastControl=0;
#endif
        }else{
#if NODE_ROLE == 0
            probe25::unbind();sipSocket.stop();rtpSocket.stop();sipClient.reset();if(current>=0){dialAttempts=2;success=false;finishCall();}for(int r=1;r<=2;r++){peers[r].lastSeen=0;peers[r].session=0;}
#ifdef LAB_TOUCH_V08
            stopService("wifi_down");
#endif
            hardware::event("wifi_down");
#else
            session=0;controlFlags=0;audio07::enable(false);
#ifndef LAB_TOUCH_V08
            digitalWrite(21,LOW);
#endif
#endif
        }
    }
    #ifndef ELENA_DIRECT_CABIN98
    stationSocket.poll();
    #endif
    if(networkUp){
#if NODE_ROLE == 0
        centralNetwork();
#else
        if(device::configured(cfg))stationNetwork();
#endif
    }else if(networkConfigOK&&device::wifiConfigured(cfg)&&now-lastReconnect>20000){lastReconnect=now;WiFi.reconnect();}
#if NODE_ROLE == 0
    stageAt=micros();
    simulationPriority(now);
    liftSimulator.tick(now,operationBusy());
    {auto h=hardware::snapshot();elena10::Input s;s.lift=liftSimulator.model.s;s.run=liftSimulator.generation;s.emergencyHold=liftSimulator.emergencyHold;s.simulated=liftSimulator.enabled;s.inputs=h.inputs;s.outputs=h.outputs;s.epoch=clock18::utc();s.f=online(1);s.m=online(2);elena10::publish(s,current>=0||service.active()||pending[0]||pending[1]);}
    lcdTick();
    serviceWebTick(millis());
    timing26::note(timing26::Tail,stageAt);
#else
    if(!networkUp){audio07::enable(false);
#ifndef LAB_TOUCH_V08
        digitalWrite(17,((now/500)&1)!=0);
#endif
        AudioFrame discard;if(audio07::micQueue)while(xQueueReceive(audio07::micQueue,&discard,0)==pdTRUE){}}
#endif
    delay(1);
}
