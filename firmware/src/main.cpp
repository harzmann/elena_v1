#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <ArduinoJson.h>
#include <esp_system.h>
#include "device_config.h"
#include "lab_core.h"
#include "sip_lite.h"
#include "station_link.h"
#include "station_audio.h"
#include "lab_hardware.h"
#include "service_intercom.h"
#include "wifi_diagnostics14.h"
#if NODE_ROLE == 0
#include "watchdog_diagnostics15.h"
#include "elena_client10.h"
#include "elena_voice11.h"
#include "sip_network11.h"
#include "network_clock18.h"
lift10::Controller liftSimulator;
#endif
#ifdef LAB_DUPLEX_V09
#include "duplex_core.h"
#endif

using link07::AudioFrame;
device::Config cfg;
link07::Socket stationSocket;
bool networkUp=false,networkConfigOK=false;
uint32_t lastReconnect=0,rebootAt=0;
String serialLine;
bool discardLine=false;

const char* pState(lab::PState s){switch(s){case lab::PState::Idle:return "IDLE";case lab::PState::WaitStart:return "WAIT_START";case lab::PState::Sending:return "SENDING";case lab::PState::WaitAck:return "WAIT_ACK";case lab::PState::Voice:return "VOICE";case lab::PState::Done:return "DONE";default:return "FAILED";}}

#if NODE_ROLE == 0
struct Peer{IPAddress ip;uint32_t boot=0,session=0,lastSeq=0,lastSeen=0,request=0;uint16_t rms=0,mediaAck=0;bool audio=false,failed=false,intercom=false,aec=false,techTalk=false;QueueHandle_t mic=nullptr;};
Peer peers[3];
uint32_t pendingAt11[3]={};uint32_t voiceGeneration11=0;bool voiceWasReady11=false;
uint8_t pending[3]={};char failureCodes[3][4]={{0}};
int current=-1;uint8_t currentType=1;char currentFailure[4]={};unsigned dialAttempts=0;uint32_t retryAt=0,voiceAt=0,lastRtp=0,lastProbe=0,lastControls=0,lastLCD=0,lastIOLog=0,lastTest=0;
bool pStarted=false,success=false,closing=false,pcTalk=false,corruptNext=false,incomingCall11=false;uint32_t talkLease=0;
lab::SipClient sipClient;lab::P100Sender pSender;lab::Dtmf dtmf;lab::Jitter rtpJitter;lab::Resampler downSampler,upSampler;
WiFiUDP sipSocket,rtpSocket;IPAddress pcIP;uint16_t txSeq=0;uint32_t txTimestamp=0,txSSRC=0,nextMedia=0;
#ifdef LAB_DUPLEX_V09
duplex09::Controller mediaController;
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
    ];bool speaking=current==r&&pSender.state==lab::PState::Voice;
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
    if(mediaController.members()&party)b[0]|=link07::ACTIVE;
    if(mediaController.receiveIntent(party))b[0]|=link07::PC_TALK;
    if(service.active())b[0]|=service08::SERVICE;
    if(mediaController.owner()==duplex09::M)b[0]|=service08::TECH_TALK;
    b[9]=mediaController.features(conferenceReady());lab::put16(b+10,mediaController.epoch());b[12]=cfg.duplex_mode;
#endif
    stationSocket.send(link07::CONTROL,0,p.ip,p.session,b,sizeof(b));
}
void controls(){for(int r=1;r<=2;r++)sendControl(r);}
void simulationPriority(uint32_t now,bool requested=false){
    bool wasHeld=liftSimulator.emergencyHold;liftSimulator.emergency(requested||pending[1]||current==1,now);
    if(!wasHeld&&liftSimulator.emergencyHold)hardware::event("simulator_notruf_hold",String(liftSimulator.model.s.pos,3)+"m floor="+String(int(liftSimulator.model.s.floor))+" load="+String(unsigned(liftSimulator.model.s.load)));
}
bool voiceReady11(){return networkUp&&(cfg.sip_profile==2?(cloud11::io.ready.load()&&sipClient.lastOptionsOk&&millis()-sipClient.lastOptionsOk<15000):cfg.sip_profile==3?sipnet11::io.ready.load()&&sipClient.account.registered:device::ipv4(cfg.pc_ip));}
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
    dialAttempts++;success=false;closing=false;pStarted=false;pcTalk=false;voiceAt=0;lastRtp=millis();rtpJitter.reset();downSampler.reset();upSampler.reset();dtmf.reset();
    txSeq=esp_random();txTimestamp=esp_random();txSSRC=esp_random();nextMedia=millis();
    if(!voiceReady11()){sipClient.state=lab::SipState::Failed;sipClient.error="Voice connection unavailable";finishCall();return;}
    sipClient.sourceStation=current;
    if(!sipClient.dial(millis())){hardware::event("dial_refused");finishCall();return;}hardware::event("sip_dial",String(current)+" attempt="+dialAttempts);controls();
}
void endCall(bool ok){if(current<0||closing)return;success=ok;closing=true;pcTalk=false;sipClient.hangup(millis());controls();}
#ifdef LAB_DUPLEX_V09
bool joinConference(){
    if(!conferenceReady())return false;
    if(!conferenceAttached){conferenceAttached=true;peers[2].failed=false;hardware::event("conference_join","MASCHINENRAUM");}return true;
}
void leaveConference(const char* reason){if(conferenceAttached){conferenceAttached=false;hardware::event("conference_leave",reason);}}
void mediaUpdate(uint32_t now){
    if(conferenceAttached&&(!online(2)||!peers[2].audio||!peers[2].intercom))leaveConference("station_lost");
    duplex09::Context c;c.now=now;c.requested=cfg.duplex_mode?duplex09::Mode::Full:duplex09::Mode::Half;
    c.service=service.active();c.voice=current==1&&pSender.state==lab::PState::Voice&&!closing;
    c.conference=conferenceAttached&&c.voice;c.techTalk=service.active()?service.talking():(peers[2].lastSeen&&now-peers[2].lastSeen<1500&&peers[2].techTalk);
    c.pcTalk=pcTalk;c.pcManaged=sipClient.peerDuplex;c.pcCapable=sipClient.peerFull&&((pcControlAt&&now-pcControlAt<3000)||(voiceAt&&now-voiceAt<3000));c.pcAck=sipClient.mediaAckEpoch;
    if(sipClient.standardProfile){c.requested=duplex09::Mode::Full;c.pcManaged=false;c.pcCapable=true;c.pcTalk=c.voice;}
    c.f={online(1),peers[1].audio,peers[1].aec&&now-peers[1].lastSeen<1500,peers[1].mediaAck};
    c.m={online(2),peers[2].audio,peers[2].aec&&now-peers[2].lastSeen<1500,peers[2].mediaAck};
    if(sipClient.standardProfile&&c.voice&&(!c.f.aec||(c.conference&&!c.m.aec))){endCall(false);return;}
    bool wasReady=mediaController.ready();uint8_t oldReason=mediaController.reason();
    bool changed=mediaController.update(c);
    if(changed){AudioFrame f;for(int r=1;r<=2;r++)if(peers[r].mic)while(xQueueReceive(peers[r].mic,&f,0)==pdTRUE){};upSampler.reset();downSampler.reset();rtpJitter.reset();hardware::event("media_mode",String(mediaController.epoch())+" full="+mediaController.full()+" parties="+mediaController.members());}
    if(mediaController.reason()!=oldReason)hardware::event("media_fallback",String(mediaController.reason()));
    if(changed||wasReady!=mediaController.ready())controls();
    if(c.voice&&sipClient.peerDuplex)sipClient.mediaConfig(now,mediaController.epoch(),mediaController.full(),conferenceAttached);
    if(mediaController.transitionFailed(now)){if(service.active())stopService("media_negotiation_timeout");else if(c.voice)endCall(false);}
}
void mediaFrames(const int16_t* pcIn,int16_t* pcOut){
    static int16_t f[320],m[320],pc[320],out[320];memset(f,0,sizeof(f));memset(m,0,sizeof(m));memset(pc,0,sizeof(pc));
    AudioFrame frame;
    if(xQueueReceive(peers[1].mic,&frame,0)==pdTRUE&&frame.epoch==mediaController.epoch())memcpy(f,frame.data,sizeof(f));
    if(xQueueReceive(peers[2].mic,&frame,0)==pdTRUE&&frame.epoch==mediaController.epoch())memcpy(m,frame.data,sizeof(m));
    if(pcIn)upSampler.up(pcIn,pc);
    for(int r=1;r<=2;r++){
        uint8_t party=r==1?duplex09::F:duplex09::M;if(!mediaController.rx(party))continue;
        mediaController.mix(party,f,m,pc,frame.data,320);uint8_t payload[642];lab::put16(payload,mediaController.epoch());link07::encodeAudio(frame,payload+2);
        stationSocket.send(link07::AUDIO,0,peers[r].ip,peers[r].session,payload,sizeof(payload));
    }
    if(pcOut){mediaController.mix(duplex09::PC,f,m,pc,out,320);downSampler.down(out,pcOut);}
}
#endif
void receiveStation(){
    link07::Packet p;IPAddress ip;
    for(int count=0;count<16&&stationSocket.receive(p,ip);count++){
        if(p.role<1||p.role>2)continue;auto& peer=peers[p.role];uint32_t now=millis();
        if(p.type==link07::HELLO&&p.size==0&&p.boot){
            if(peer.boot!=p.boot||peer.ip!=ip||!peer.session){
                if(online(p.role))continue;
                peer.ip=ip;peer.boot=p.boot;peer.session=esp_random();if(!peer.session)peer.session=1;peer.lastSeq=0;peer.lastSeen=0;peer.request=0;peer.failed=false;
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
                if(p.role==2&&(p.data[4]&service08::END)){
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
        }else if(p.type==link07::AUDIO&&p.size==642&&lab::get16(p.data)==mediaController.epoch()&&peer.mediaAck==mediaController.epoch()&&mediaController.tx(p.role==1?duplex09::F:duplex09::M)){
            AudioFrame f;f.epoch=mediaController.epoch();link07::decodeAudio(p.data+2,f);if(xQueueSend(peer.mic,&f,0)!=pdTRUE){AudioFrame old;xQueueReceive(peer.mic,&old,0);xQueueSend(peer.mic,&f,0);}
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
    for(int i=0;i<8;i++){auto* p=io.take(io.rxSip);if(!p)break;sipClient.receive(std::string((char*)p->data,p->size),now);free(p);}
    if(cfg.sip_profile==3){IPAddress media;sipnet11::mediaIP=sipClient.state==lab::SipState::Connected&&media.fromString(sipClient.remoteMediaHost.c_str())?uint32_t(media):0;sipnet11::mediaPort=sipClient.remoteRtp;}
    for(int i=0;i<12;i++){auto* p=io.take(io.rxRtp);if(!p)break;lab::RtpView view;
        if(millis()-p->at<160&&sipClient.state==lab::SipState::Connected&&p->port==sipClient.remoteRtp&&lab::parseRtp(p->data,p->size,view)&&rtpJitter.push(view))lastRtp=now;free(p);
    }
}
void centralNetwork(){
    uint32_t now=millis();receiveStation();voiceTransport11(now);
#ifdef LAB_DUPLEX_V09
    sipClient.allowIncoming=sipClient.standardProfile&&current<0&&!service.active()&&!pending[1]&&online(1)&&peers[1].audio&&peers[1].aec;
#endif
#ifdef LAB_TOUCH_V08
    auto stopped=service.tick(now,serviceAvailable()&&now-peers[1].lastSeen<1500&&now-peers[2].lastSeen<1500,current>=0||pending[1],uint32_t(cfg.max_call_s)*1000);
    if(stopped!=service08::Stop::None)stopService(stopped==service08::Stop::Emergency?"notruf_priority":stopped==service08::Stop::Timeout?"duration_limit":"link_or_control_lost",true);
#endif
    for(int i=0;cfg.sip_profile<2&&i<8;i++){
        int n=sipSocket.parsePacket();if(n<=0)break;
        if(n>8192||sipSocket.remoteIP()!=pcIP||sipSocket.remotePort()!=cfg.pc_sip_port){while(sipSocket.available())sipSocket.read();continue;}
        char b[8193];int count=sipSocket.read((uint8_t*)b,n);if(count==n)sipClient.receive(std::string(b,n),now);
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
    for(int i=0;cfg.sip_profile<2&&i<12;i++){
        int n=rtpSocket.parsePacket();if(n<=0)break;
        if(n>1500||sipClient.state!=lab::SipState::Connected||rtpSocket.remoteIP()!=pcIP||rtpSocket.remotePort()!=sipClient.remoteRtp){while(rtpSocket.available())rtpSocket.read();continue;}
        uint8_t b[1500];int count=rtpSocket.read(b,n);lab::RtpView view;
        if(count==n&&lab::parseRtp(b,n,view)&&rtpJitter.push(view))lastRtp=now;
    }
    sipClient.tick(now);
    #ifdef LAB_DUPLEX_V09
    if(sipClient.incomingReady){
        sipClient.incomingReady=false;
        if(current<0&&!pending[1]&&!service.active()&&online(1)&&peers[1].audio&&peers[1].aec){
            current=1;currentType=1;incomingCall11=true;dialAttempts=2;success=true;closing=false;pStarted=true;retryAt=0;
            voiceAt=now;lastRtp=now;nextMedia=now;pcTalk=true;talkLease=now+2500;
            txSeq=esp_random();txTimestamp=esp_random();txSSRC=esp_random();rtpJitter.reset();dtmf.reset();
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
        if(pSender.state==lab::PState::Voice&&!voiceAt){voiceAt=now;success=true;hardware::event("p100_ack_voice");controls();}
        if(pSender.state==lab::PState::Done)endCall(true);
        if(pSender.state==lab::PState::Failed)endCall(false);
        if(voiceAt&&now-voiceAt>=uint32_t(cfg.max_call_s)*1000)endCall(true);
        if(pStarted&&now-lastRtp>6000)endCall(false);
        if(current>0&&(!online(current)||!peers[current].audio))endCall(false);
        if(sipClient.state==lab::SipState::Failed||sipClient.state==lab::SipState::Idle)finishCall();
    }
    if((cfg.sip_profile==2?cloud11::io.ready.load():voiceReady11())&&now-lastProbe>=5000){lastProbe=now;sipClient.options(now);}
    if(now-lastControls>=1000){lastControls=now;controls();}
    if(cfg.test_interval_min&&now-lastTest>=uint32_t(cfg.test_interval_min)*60000&&current<0){lastTest=now;requestCall(0,3);}
#ifdef LAB_DUPLEX_V09
    mediaUpdate(now);
    if(service.active()&&int32_t(now-nextServiceMedia)>=0){nextServiceMedia+=20;if(int32_t(now-nextServiceMedia)>100)nextServiceMedia=now+20;mediaFrames(nullptr,nullptr);}
#endif
    flushSip();
    if(sipClient.state==lab::SipState::Connected&&pStarted&&int32_t(now-nextMedia)>=0){
        nextMedia+=20;if(int32_t(now-nextMedia)>100)nextMedia=now+20;
        int16_t incoming[160],outgoing[160]={};rtpJitter.pop(incoming);
        for(auto sample:incoming){char ch=dtmf.sample(sample);if(ch){hardware::event("p100_rx",String(ch));pSender.digit(ch,now);}}
        if(pSender.state==lab::PState::Voice){
#ifdef LAB_DUPLEX_V09
            mediaFrames(incoming,outgoing);
#else
            if(!pcTalk&&current>0){AudioFrame f;if(xQueueReceive(peers[current].mic,&f,0)==pdTRUE)downSampler.down(f.data,outgoing);}
            if(pcTalk&&current>0){AudioFrame f;upSampler.up(incoming,f.data);uint8_t b[640];link07::encodeAudio(f,b);stationSocket.send(link07::AUDIO,0,peers[current].ip,peers[current].session,b,640);}
#endif
        }else pSender.render(outgoing);
        uint8_t b[172];lab::rtp(b,outgoing,txSeq++,txTimestamp,txSSRC);txTimestamp+=160;
        if(cfg.sip_profile==2)cloud11::io.send(2,sipClient.remoteRtp,b,sizeof(b));
        else if(cfg.sip_profile==3)sipnet11::io.send(2,sipClient.remoteRtp,b,sizeof(b));
        else{rtpSocket.beginPacket(pcIP,sipClient.remoteRtp);rtpSocket.write(b,sizeof(b));rtpSocket.endPacket();}
    }
}
touch08::View::Telemetry telemetryIndicator16(const elena10::Status& e,uint32_t now){
    const bool checking=!strcmp(e.phase,"IDENTITAET PRUEFEN"),sending=!strcmp(e.phase,"SENDET"),paused=!strcmp(e.phase,"RUF HAT VORRANG");
    const bool fault=strstr(e.phase,"FEHLER")||strstr(e.phase,"DEFEKT");
    return touch08::telemetryIndicator(e.enabled,networkUp,!e.storage&&fault,checking,sending,paused,fault||e.http<0||e.http>=400,e.identity,e.accepted>0,now-e.lastAcceptedMs,uint32_t(cfg.elena_interval_s)*1000);
}
touch08::View::Call callIndicator16(){return touch08::callIndicator(current,currentType,pending[1]==1,pSender.state==lab::PState::Voice,incomingCall11&&current>=0,service.active(),pending[0]||pending[2]);}
void lcdTick(){
    uint32_t now=millis();if(now-lastLCD<250)return;lastLCD=now;auto hw=hardware::snapshot();char a[17]={},b[17]={};
    if(!device::configured(cfg)){strcpy(a,"USB KONFIG");strcpy(b,device::wifiConfigured(cfg)?"VERBUNDKEY FEHLT":"WLAN DATEN FEHLEN");}
    else if(!networkUp){strcpy(a,"WLAN GETRENNT");strcpy(b,"RUF NICHT BEREIT");}
#ifdef LAB_TOUCH_V08
    else if(service.active()){strcpy(a,"SERVICE FAHRKORB");strlcpy(b,service.talking()?"TECHN. SPRICHT":"FAHRKORB SPRICHT",sizeof(b));}
#endif
    else if(current>=0){
        if(pSender.state==lab::PState::Voice){strcpy(a,"P100 OK SPRACHE");snprintf(b,17,"%s %s",current==1?"FAHRKORB":"MASCH.RAUM",pcTalk?"HOERT":"AKTIV");}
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
    touch08::View v={};v.configured=device::configured(cfg);v.wifi=networkUp;v.f=online(1);v.m=online(2);v.pc=sipClient.lastOptionsOk&&now-sipClient.lastOptionsOk<15000;v.active=pSender.state==lab::PState::Voice;v.inputs=hw.inputs;v.outputs=hw.outputs;v.rtc=hw.rtc;v.sd=hw.sd;v.io=hw.mcp;v.mirror=hardware::mirrorIO;v.rssi=networkUp?WiFi.RSSI():0;v.lost=rtpJitter.lost;v.auth=stationSocket.authErrors;v.uptime=now/1000;v.utc=hw.rtc?hw.epoch+uint32_t(now-hw.epochAt)/1000:0;v.timeFresh=hw.rtc;strlcpy(v.ip,WiFi.localIP().toString().c_str(),sizeof(v.ip));strlcpy(v.phase,a,sizeof(v.phase));strlcpy(v.message,b,sizeof(v.message));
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
IPAddress centralIP;uint32_t centralBoot=0,session=0,rxSeq=0,lastControl=0,lastHello=0,lastBeat=0,lastAudio=0,requestId=0,buttonChanged=0;
uint8_t controlFlags=0;bool buttonRaw=false,buttonStable=false;
#ifdef LAB_TOUCH_V08
uint32_t acknowledgedRequest=0;touch08::Clock stationClock;
bool serviceEndRequest=false;
uint8_t mediaFeatures=0;uint16_t mediaEpoch=0;bool conferenceRequest=false;
#endif
bool requestCall(int station,int type,const char* failure="000"){(void)station;(void)failure;if(type!=1)return false;
#ifdef LAB_TOUCH_V08
    serviceEndRequest=false;conferenceRequest=false;
#endif
    requestId++;return true;}
void stationNetwork(){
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
    for(int count=0;count<12&&stationSocket.receive(p,ip);count++){
        if(ip!=centralIP||p.role!=0)continue;
        if(p.type==link07::WELCOME&&p.size==4&&lab::get32(p.data)==stationSocket.boot()){
            if(p.boot==centralBoot&&int32_t(p.seq-rxSeq)<=0)continue;
            if(p.boot!=centralBoot&&lastControl&&now-lastControl<3000)continue;
            centralBoot=p.boot;session=p.session;rxSeq=p.seq;lastBeat=now-1000;continue;
        }
        if(!wire09::accept(p.boot,p.session,p.seq,centralBoot,session,rxSeq))continue;
        if(p.type==link07::CONTROL&&p.size==13){controlFlags=p.data[0];lastControl=now;
#ifdef LAB_TOUCH_V08
            acknowledgedRequest=lab::get32(p.data+1);stationClock.receiveControl(now,p.data,p.size);
            mediaFeatures=p.data[9];mediaEpoch=lab::get16(p.data+10);audio07::setContext(mediaFeatures&duplex09::Full,mediaEpoch);
#endif
        }
        else if(p.type==link07::AUDIO&&p.size==642&&(controlFlags&link07::ACTIVE)&&(controlFlags&link07::PC_TALK)&&(mediaFeatures&duplex09::MediaReady)&&lab::get16(p.data)==mediaEpoch){
            AudioFrame f;f.epoch=mediaEpoch;link07::decodeAudio(p.data+2,f);audio07::push(f);lastAudio=now;
        }
    }
    uint32_t beatInterval=1000;uint8_t buttons=buttonStable;
#ifdef LAB_TOUCH_V08
    buttons|=service08::CAPABLE;
    if(NODE_ROLE==2&&display08::servicePressed)buttons|=service08::PTT;
    if(serviceEndRequest)buttons|=service08::END;
    if(conferenceRequest)buttons|=8;
    beatInterval=100;
    static uint8_t previousButtons=0;if(buttons!=previousButtons){lastBeat=now-beatInterval;previousButtons=buttons;}
    if(serviceEndRequest&&acknowledgedRequest==requestId)serviceEndRequest=false;
    if(conferenceRequest&&acknowledgedRequest==requestId)conferenceRequest=false;
#endif
    if(session&&now-lastBeat>=beatInterval){lastBeat=now;uint8_t b[12];lab::put32(b,requestId);b[4]=buttons;b[5]=audio07::ready;lab::put16(b+6,std::min(65535u,(unsigned)audio07::micRms));b[8]=(cfg.aec_enabled?1:0)|(audio07::aecReady()?2:0);b[9]=9;lab::put16(b+10,audio07::contextReady()?mediaEpoch:0);stationSocket.send(link07::HEARTBEAT,NODE_ROLE,centralIP,session,b,sizeof(b));}
    if(now-lastControl>5000){controlFlags=0;mediaFeatures=0;session=0;}
    bool speaker=(controlFlags&link07::ACTIVE)&&(controlFlags&link07::PC_TALK)&&now-lastControl<2500&&now-lastAudio<300;audio07::enable(speaker);
#ifdef LAB_TOUCH_V08
    if(NODE_ROLE==2&&display08::servicePressed&&!(mediaFeatures&duplex09::Full))audio07::enable(false);
#endif
    AudioFrame f;
    for(int count=0;count<5&&audio07::micQueue&&xQueueReceive(audio07::micQueue,&f,0)==pdTRUE;count++){
        if(session&&(controlFlags&link07::ACTIVE)&&(mediaFeatures&duplex09::MediaReady)&&f.epoch==mediaEpoch&&(!(controlFlags&link07::PC_TALK)||(mediaFeatures&duplex09::Full))&&(!(mediaFeatures&duplex09::Full)||audio07::aecReady())){uint8_t b[642];lab::put16(b,mediaEpoch);link07::encodeAudio(f,b+2);stationSocket.send(link07::AUDIO,NODE_ROLE,centralIP,session,b,sizeof(b));}
    }
    #ifndef LAB_TOUCH_V08
    digitalWrite(17,(controlFlags&link07::PENDING)||(controlFlags&link07::FAILED&&((now/250)&1)));
    digitalWrite(21,(controlFlags&link07::ACTIVE)!=0);
    #endif
}
#endif

void statusJson(JsonObject o){
#ifdef LAB_TOUCH_V08
    auto touch=o.createNestedObject("touch");touch["initialized"]=display08::ready;touch["communication_ok"]=display08::touchReady;touch["errors"]=display08::touchErrors;touch["x"]=display08::lastPoint.x;touch["y"]=display08::lastPoint.y;
    auto display=o.createNestedObject("display");display["buffered"]=display08::bufferedReady.load();display["frames"]=uint32_t(display08::renderedFrames);display["frozen"]=display08::freezeRendering.load();display["input_polling"]=hardware::inputPolling.load();display["dma_bounce_lines"]=NODE_ROLE==0?10:0;display["buffer_bytes"]=display08::bufferedReady.load()?(NODE_ROLE==0?800u*480u*2u:466u*466u*2u):0;
#if NODE_ROLE == 0
    display["psram_xip"]=bool(CONFIG_SPIRAM_XIP_FROM_PSRAM);display["rgb_isr_iram_safe"]=bool(CONFIG_LCD_RGB_ISR_IRAM_SAFE);
    display["tls_external_alloc"]=bool(CONFIG_MBEDTLS_EXTERNAL_MEM_ALLOC);
    watchdog15::json(o.createNestedObject("last_task_watchdog"));
#endif
#endif
    o["role"]=device::roleName();o["version"]=device::version();o["board"]=device::boardName();o["configured"]=device::configured(cfg);o["wifi_connected"]=networkUp;o["ip"]=WiFi.localIP().toString();o["rssi"]=networkUp?WiFi.RSSI():0;o["uptime_ms"]=millis();o["free_heap"]=ESP.getFreeHeap();o["psram_bytes"]=ESP.getPsramSize();o["reset_reason"]=esp_reset_reason();o["link_auth_errors"]=stationSocket.authErrors;o["bad_packets"]=stationSocket.badPackets;
    {auto n=o.createNestedObject("network");n["mode"]=cfg.ip_mode?"static":"dhcp";n["config_applied"]=networkConfigOK;n["static_ip"]=cfg.static_ip;n["netmask"]=WiFi.subnetMask().toString();n["gateway"]=WiFi.gatewayIP().toString();n["dns"]=WiFi.dnsIP().toString();}
    wifi14::json(o.createNestedObject("wifi_diagnostics"),cfg,networkConfigOK);
    #if NODE_ROLE == 0
    clock18::json(o.createNestedObject("clock_sync"),hardware::snapshot(),millis());
    #endif
#if NODE_ROLE == 0
    {auto p=o.createNestedObject("lift_simulator");auto& s=liftSimulator.model.s;p["enabled"]=liftSimulator.enabled;p["time_ready"]=liftSimulator.timeReady;p["time_hold"]=liftSimulator.timeHold;p["autostart_pending"]=liftSimulator.pendingAutostart;p["running"]=s.running;p["paused"]=s.paused;p["notruf_hold"]=liftSimulator.emergencyHold;p["notruf_active"]=liftSimulator.emergencyActive;p["state"]=!liftSimulator.timeReady?"WARTE AUF UHRZEIT":!s.running?"GESTOPPT":s.paused?"PAUSE":lift::name(s.state);p["floor"]=s.floor;p["target"]=s.target;p["position_mm"]=int(lroundf(s.pos*1000));p["speed_mm_s"]=s.paused||liftSimulator.emergencyHold?0:int(lroundf(s.vel*1000));p["snapshot_speed_mm_s"]=int(lroundf(s.vel*1000));p["door_pct"]=int(s.door);p["load_pct"]=s.load;p["trips"]=s.trips;p["fault"]=unsigned(s.fault);p["overruns"]=liftSimulator.overruns;p["quality"]="simulated";}
    {auto p=o.createNestedObject("voice");p["profile"]=cfg.sip_profile==3?"sip_account":cfg.sip_profile==2?"elena_cloud":cfg.sip_profile==1?"standard_vpn":"lab_v09";p["ready"]=voiceReady11();p["registered"]=sipClient.account.registered;p["error"]=sipClient.account.error.c_str();p["transport_phase"]=cfg.sip_profile==2?cloud11::phase.load():cfg.sip_profile==3?sipnet11::phase.load():0;p["dropped"]=cfg.sip_profile==2?cloud11::io.drops.load():sipnet11::io.drops.load();}
    {auto p=o.createNestedObject("elena");auto s=elena10::snapshot();p["enabled"]=s.enabled;p["time_valid"]=!s.timeBlocked;p["storage_ready"]=s.storage;p["identity_verified"]=s.identity;p["phase"]=s.phase;p["http_status"]=s.http;p["queued"]=s.queued;p["accepted"]=s.accepted;p["errors"]=s.errors;p["dropped"]=s.dropped;
     auto icons=o.createNestedObject("status_icons");icons["telemetry"]=touch08::telemetryLabel(telemetryIndicator16(s,millis()));icons["call"]=touch08::callLabel(callIndicator16());if(s.accepted)icons["telemetry_ack_age_ms"]=uint32_t(millis()-s.lastAcceptedMs);else icons["telemetry_ack_age_ms"]=nullptr;}
    o["media_epoch"]=mediaController.epoch();o["duplex_requested"]=cfg.duplex_mode?"full":"half";o["duplex_actual"]=mediaController.full()?"full":"half";o["media_ready"]=mediaController.ready();o["fallback_reason"]=mediaController.reason();o["conference"]=conferenceAttached;
    o["active_station"]=current;o["p100_state"]=pState(pSender.state);o["p100_attempts"]=pSender.attempts();o["pc_talk"]=pcTalk;o["rtp_lost"]=rtpJitter.lost;o["rtp_late"]=rtpJitter.late;
    for(int r=1;r<=2;r++){auto a=o.createNestedObject(r==1?"fahrkorb":"maschinenraum");a["online"]=online(r);a["audio_ready"]=peers[r].audio;a["ip"]=peers[r].ip.toString();a["mic_rms"]=peers[r].rms;a["pending"]=bool(pending[r]);}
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
    o["service_active"]=bool(controlFlags&service08::SERVICE);o["service_ready"]=bool(controlFlags&service08::READY);o["technician_talking"]=bool(controlFlags&service08::TECH_TALK);
    if(stationClock.now(ms))o["time_sync_age_ms"]=stationClock.ageMs(ms);else o["time_sync_age_ms"]=nullptr;
#endif
    o["aec_ready"]=audio07::aecReady();o["aec_fault"]=audio07::aecFault;o["aec_frames"]=audio07::aecFrames;o["media_epoch"]=mediaEpoch;o["media_features"]=mediaFeatures;
    o["central_link"]=bool(session&&millis()-lastControl<5000);o["request_id"]=requestId;o["flags"]=controlFlags;o["audio_ready"]=audio07::ready;o["mic_rms"]=audio07::micRms;o["rx_errors"]=audio07::rxErrors;o["tx_errors"]=audio07::txErrors;o["mic_drops"]=audio07::micDrops;o["play_drops"]=audio07::playDrops;
#endif
}
bool operationBusy(){
#if NODE_ROLE == 0
    return current>=0||pending[0]||pending[1]||pending[2]||service.active();
#else
    return (controlFlags&(link07::ACTIVE|link07::PENDING|service08::SERVICE))!=0;
#endif
}
void handleUSB(const String& line){
    DynamicJsonDocument req(6144),res(8192);auto err=deserializeJson(req,line);uint32_t id=req["id"]|0;
    res["id"]=id;res["ok"]=true;String cmd=req["cmd"]|"";const char* failure=nullptr;
    if(err||!req["id"].is<uint32_t>()||!req["cmd"].is<const char*>()){res["ok"]=false;res["error"]="invalid JSON request";}
    else if(cmd=="hello"||cmd=="status")statusJson(res.createNestedObject("status"));
#if NODE_ROLE == 0
    else if(cmd=="wifi_diagnose"){
        if(!wifi14::start(cfg,networkConfigOK,operationBusy()))failure="active call: WLAN diagnostic blocked";
        else wifi14::json(res.createNestedObject("wifi_diagnostics"),cfg,networkConfigOK);
    }
#endif
    else if(cmd=="config_get")device::publicConfig(cfg,res.createNestedObject("config"));
#if defined(LAB_TOUCH_V08) && NODE_ROLE == 0
    else if(cmd=="display_diagnostic"){
        if(operationBusy())failure="active call: diagnostic unavailable";
        else if((req.containsKey("freeze")&&!req["freeze"].is<bool>())||(req.containsKey("input_polling")&&!req["input_polling"].is<bool>()))failure="boolean required";
        else{
            if(req.containsKey("freeze"))display08::freezeRendering.store(req["freeze"].as<bool>());
            if(req.containsKey("input_polling"))hardware::inputPolling.store(req["input_polling"].as<bool>());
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
    String out;serializeJson(res,out);hardware::reply(out);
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
        String* p;if(xQueueReceive(hardware::replies,&p,0)==pdTRUE){pendingReply=*p+"\n";delete p;offset=0;}
    }
    if(!pendingReply.isEmpty()){
        int space=Serial.availableForWrite();size_t n=std::min(size_t(std::max(0,space)),pendingReply.length()-offset);
        if(n)offset+=Serial.write((const uint8_t*)pendingReply.c_str()+offset,n);
        if(offset>=pendingReply.length()){pendingReply="";offset=0;}
    }
}
void setup(){
    Serial.begin(115200);Serial.setRxBufferSize(8192);Serial.setTxTimeoutMs(0);
    setenv("TZ","UTC0",1);tzset();device::load(cfg);hardware::begin(cfg);
#if NODE_ROLE == 0
    liftSimulator.begin(cfg.simulator_enabled,cfg.simulator_mode,cfg.simulator_autostart,millis(),false);elena10::begin(cfg);cloud11::begin(cfg);sipnet11::begin(cfg);hardware::event("firmware",device::version());
    sipClient.extendedMedia=true;
#ifdef LAB_DUPLEX_V09
    sipClient.standardProfile=cfg.sip_profile!=0;
#endif
    for(int r=1;r<=2;r++)peers[r].mic=xQueueCreate(5,sizeof(AudioFrame));pcIP.fromString(cfg.pc_ip);
#else
#ifndef LAB_TOUCH_V08
    pinMode(16,INPUT);pinMode(17,OUTPUT);pinMode(21,OUTPUT);digitalWrite(17,LOW);digitalWrite(21,LOW);
#endif
    centralIP.fromString(cfg.central_ip);audio07::begin(cfg);
#endif
#if NODE_ROLE == 0
    watchdog15::begin();clock18::begin();
#endif
    wifi14::begin();
    if(device::wifiConfigured(cfg)){
        WiFi.persistent(false);WiFi.mode(WIFI_STA);WiFi.setSleep(false);WiFi.setAutoReconnect(true);
        IPAddress local,gateway,mask,dns;bool ok=true;
        if(cfg.ip_mode){local.fromString(cfg.static_ip);gateway.fromString(cfg.gateway);mask.fromString(cfg.netmask);dns.fromString(cfg.dns);ok=WiFi.STA.begin()&&WiFi.STA.config(local,gateway,mask,dns);}
        else ok=WiFi.STA.begin()&&WiFi.STA.config(IPAddress(uint32_t(0)),IPAddress(uint32_t(0)),IPAddress(uint32_t(0)));
        networkConfigOK=ok;if(ok)WiFi.begin(cfg.ssid,cfg.wifi_password);else hardware::event("network_config_failed");
    }
    serialLine.reserve(6144);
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
        if(a==touch08::ConferenceJoin&&NODE_ROLE==2&&session){conferenceRequest=true;serviceEndRequest=false;requestId++;lastBeat=millis()-1000;}
        if(a==touch08::ServiceEnd&&NODE_ROLE==2&&session){serviceEndRequest=true;requestId++;lastBeat=millis()-1000;}
        if(a==touch08::Alarm&&networkUp&&session&&(!(controlFlags&(link07::ACTIVE|link07::PENDING))||(NODE_ROLE==1&&(controlFlags&service08::SERVICE))))requestCall(NODE_ROLE,1);
#endif
    }
#if NODE_ROLE != 0
    static uint32_t lastView=0;uint32_t now=millis();if(now-lastView<150)return;lastView=now;
    touch08::View v={};v.configured=device::configured(cfg);v.wifi=networkUp;v.link=session&&now-lastControl<5000;v.audio=audio07::ready;v.pending=(controlFlags&link07::PENDING)||(requestId!=acknowledgedRequest&&v.link);v.active=controlFlags&link07::ACTIVE;v.talking=controlFlags&link07::PC_TALK;v.failed=controlFlags&link07::FAILED;v.utc=stationClock.now(now);v.timeFresh=stationClock.fresh(now)&&v.link;strlcpy(v.ip,WiFi.localIP().toString().c_str(),sizeof(v.ip));
    wifi14::publish(v,cfg,networkConfigOK);v.rssi=networkUp?WiFi.RSSI():0;
    v.full=mediaFeatures&duplex09::Full;v.conference=mediaFeatures&duplex09::Conference;v.joinReady=mediaFeatures&duplex09::JoinReady;v.mediaReady=mediaFeatures&duplex09::MediaReady;v.fallback=mediaFeatures&duplex09::Fallback;v.aec=audio07::aecReady();
    v.service=(controlFlags&service08::SERVICE)&&v.link&&networkUp;v.technicianTalking=controlFlags&service08::TECH_TALK;v.serviceReady=controlFlags&service08::READY;v.serviceBusy=controlFlags&service08::BUSY;if(serviceEndRequest)v.pending=false;display08::publish(v);
#endif
}
#endif
void loop(){
    usbTick();
#ifdef LAB_TOUCH_V08
    touchTick();
#endif
    uint32_t now=millis();
#if NODE_ROLE == 0
    wifi14::tick(cfg,operationBusy(),now);
    clock18::tick(hardware::snapshot(),WiFi.status()==WL_CONNECTED&&uint32_t(WiFi.localIP())!=0,now);
    liftSimulator.setTimeReady(clock18::utc()!=0,now);
#endif
    if(rebootAt&&int32_t(now-rebootAt)>=0)ESP.restart();
    bool connected=WiFi.status()==WL_CONNECTED&&uint32_t(WiFi.localIP())!=0;
    if(connected!=networkUp){
        networkUp=connected;
        if(connected){
            if(device::configured(cfg))stationSocket.begin(cfg.link_key,cfg.station_port);
#if NODE_ROLE == 0
            if(cfg.sip_profile<2){sipSocket.begin(cfg.sip_port);rtpSocket.begin(cfg.rtp_port);sipClient.configure(WiFi.localIP().toString().c_str(),cfg.pc_ip,cfg.sip_port,cfg.pc_sip_port,cfg.rtp_port,esp_random());}lastProbe=now-5000;hardware::event("wifi_up",WiFi.localIP().toString());
#else
            session=0;centralBoot=0;rxSeq=0;lastHello=now-1000;lastControl=0;
#endif
        }else{
#if NODE_ROLE == 0
            sipSocket.stop();rtpSocket.stop();sipClient.reset();if(current>=0){dialAttempts=2;success=false;finishCall();}for(int r=1;r<=2;r++){peers[r].lastSeen=0;peers[r].session=0;}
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
    if(networkUp){
#if NODE_ROLE == 0
        centralNetwork();
#else
        if(device::configured(cfg))stationNetwork();
#endif
    }else if(networkConfigOK&&device::wifiConfigured(cfg)&&now-lastReconnect>20000){lastReconnect=now;WiFi.reconnect();}
#if NODE_ROLE == 0
    simulationPriority(now);
    liftSimulator.tick(now);
    {auto h=hardware::snapshot();elena10::Input s;s.lift=liftSimulator.model.s;s.run=liftSimulator.generation;s.emergencyHold=liftSimulator.emergencyHold;s.simulated=liftSimulator.enabled;s.inputs=h.inputs;s.outputs=h.outputs;s.epoch=clock18::utc();s.f=online(1);s.m=online(2);elena10::publish(s,current>=0||service.active()||pending[0]||pending[1]);}
    lcdTick();
#else
    if(!networkUp){audio07::enable(false);
#ifndef LAB_TOUCH_V08
        digitalWrite(17,((now/500)&1)!=0);
#endif
        AudioFrame discard;if(audio07::micQueue)while(xQueueReceive(audio07::micQueue,&discard,0)==pdTRUE){}}
#endif
    delay(1);
}
