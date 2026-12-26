#include "lab_core.h"
#include "touch_core.h"
#include "service_intercom.h"
#include "sip_lite.h"
#include "duplex_core.h"
#include "station_protocol.h"
#include "aec_reference09.h"
#include "network_policy10.h"
#include "lift_integration.h"
#include "telemetry10.h"
#include "wifi_diagnostics_policy14.h"
#include "lift/elena_http.h"
#include <cstring>
#include <memory>
#ifndef _WIN32
#define __declspec(x) __attribute__((visibility("default")))
#endif
#define API extern "C" __declspec(dllexport)
API const char* wifi_phase14(const int* a){return wifi14::evaluate(a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8],a[9],a[10],a[11]).phase;}
struct Core{lab::SipClient sip;lab::P100Sender p100;lab::Dtmf dtmf;lab::Jitter jitter;};
API int ip_validate(const char* a,const char* m,const char* g,const char* d){return network10::validate(a,m,g,d)==nullptr;}
API int lift_indicator(int position,int floor,int direction){return touch08::liftIndicatorFloor(position,floor,direction);}
API void* lift_new(int mode){auto* c=new lift10::Controller;c->begin(true,mode,false,0);return c;}
API void lift_delete(void* p){delete (lift10::Controller*)p;}
API int lift_command(void* p,unsigned command){return ((lift10::Controller*)p)->command(command);}
API unsigned lift_generation(void* p){return ((lift10::Controller*)p)->generation;}
API void lift_emergency(void* p,int active,unsigned now){((lift10::Controller*)p)->emergency(active,now);}
API void lift_tick(void* p,unsigned now){((lift10::Controller*)p)->tick(now);}
API int lift_telemetry(void* p,unsigned epoch,int simulated,unsigned sequence,char* out,int size){elena10::Input in;in.lift=((lift10::Controller*)p)->model.s;in.emergencyHold=((lift10::Controller*)p)->emergencyHold;in.simulated=simulated;in.epoch=epoch;in.inputs=254;lift::net::Message m;
    if(!elena10::encode(m,in,"c2aa1012-4155-4fad-9050-e18c5a670017","c2aa1012-4155-4fad-9050-e18c5a670018",sequence,0))return 0;strncpy(out,m.json,size-1);out[size-1]=0;return m.valid();}
API int elena_receipt(const char* data){return lift::net::JsonReceipt(data,strlen(data)).accepted();}
API void* core_new(){return new Core;}
API void core_delete(void* p){delete (Core*)p;}
API unsigned core_encode_alaw(int value){return lab::alaw((int16_t)value);}
API int core_decode_alaw(unsigned v){return lab::unalaw(v);}
API int core_frame(int type,const char* data,char* out,int cap){auto s=lab::p100(type,data);if(cap<=int(s.size()))return -1;strcpy(out,s.c_str());return s.size();}
API int core_parse_frame(const char* s){auto t=lab::parseP100(s);return (t.valid?1:0)|(lab::semanticP100(t)?2:0);}
API int core_dtmf(const int16_t* in,int n,char* out,int cap){lab::Dtmf d;int count=0;for(int i=0;i<n;i++){char c=d.sample(in[i]);if(c&&count<cap-1)out[count++]=c;}out[count]=0;return count;}
API int core_tones(const char* text,int tone,int gap,int16_t* out,int cap){lab::ToneStream t;t.start(text,tone,gap);int n=0;while(t.busy()&&n<cap)out[n++]=t.next();return n;}
API void core_down(const int16_t* in,int16_t* out,int frames){lab::Resampler r;for(int f=0;f<frames;f++)r.down(in+f*320,out+f*160);}
API int core_parse_sip(const char* s){return lab::parseSip(s).valid;}
API int core_parse_sip_n(const char* s,int n){return lab::parseSip(std::string(s,n)).valid;}
API void core_station(void* p,int station){((Core*)p)->sip.sourceStation=station;}
API void core_config(void* p,const char* ip,const char* peer,unsigned sip,unsigned peerSip,unsigned rtp){((Core*)p)->sip.configure(ip,peer,sip,peerSip,rtp,1234567);}
API int core_dial(void* p,unsigned now){return ((Core*)p)->sip.dial(now);}
API void core_sip_rx(void* p,const char* data,unsigned now){((Core*)p)->sip.receive(data,now);}
API void core_tick(void* p,unsigned now){auto& c=*(Core*)p;c.sip.tick(now);c.p100.tick(now);}
API int core_sip_state(void* p){return int(((Core*)p)->sip.state);}
API int core_remote_rtp(void* p){return ((Core*)p)->sip.remoteRtp;}
API int core_sip_pop(void* p,char* out,int cap){auto s=((Core*)p)->sip.pop();if(cap<=int(s.size()))return -1;strcpy(out,s.c_str());return s.size();}
API int core_p100_begin(void* p,int kind,const char* data,unsigned now,int senderStart,int bad){return ((Core*)p)->p100.begin(kind,data,now,senderStart,100,100,bad);}
API int core_p100_state(void* p){return int(((Core*)p)->p100.state);}
API int core_p100_attempts(void* p){return ((Core*)p)->p100.attempts();}
API void core_audio_rx(void* p,const int16_t* data,int n,unsigned now){auto& c=*(Core*)p;for(int i=0;i<n;i++){char ch=c.dtmf.sample(data[i]);if(ch)c.p100.digit(ch,now);}}
API int core_rtp_out(void* p,uint8_t* out,unsigned seq,unsigned ts){int16_t data[160];((Core*)p)->p100.render(data);return lab::rtp(out,data,seq,ts,12345);}
API void core_hangup(void* p,unsigned now){((Core*)p)->sip.hangup(now);}
API void core_extended(void* p,int enabled){((Core*)p)->sip.extendedMedia=enabled;}
API int core_features(void* p){auto& s=((Core*)p)->sip;return (s.peerDuplex?1:0)|(s.peerFull?2:0)|(s.mediaFailed?4:0);}
API int core_media(void* p,unsigned now,unsigned epoch,int full,int conference){return ((Core*)p)->sip.mediaConfig(now,epoch,full,conference);}
API unsigned core_media_ack(void* p){return ((Core*)p)->sip.mediaAckEpoch;}
API void* duplex_new(){return new duplex09::Controller;}
API void duplex_delete(void* p){delete (duplex09::Controller*)p;}
API int duplex_update(void* p,const unsigned* a){
    duplex09::Context c;c.now=a[0];c.requested=a[1]?duplex09::Mode::Full:duplex09::Mode::Half;
    c.service=a[2];c.voice=a[3];c.conference=a[4];c.techTalk=a[5];c.pcTalk=a[6];c.pcCapable=a[7];c.pcManaged=a[8];c.pcAck=a[9];
    c.f={bool(a[10]),bool(a[11]),bool(a[12]),uint16_t(a[13])};c.m={bool(a[14]),bool(a[15]),bool(a[16]),uint16_t(a[17])};return ((duplex09::Controller*)p)->update(c);
}
API unsigned duplex_get(void* p,unsigned field,unsigned now){auto& c=*(duplex09::Controller*)p;unsigned fields[]={c.epoch(),c.members(),c.owner(),c.full(),c.ready(),c.reason(),c.transitionFailed(now),c.features(false)};return field<8?fields[field]:0;}
API int duplex_tx(void* p,unsigned party){return ((duplex09::Controller*)p)->tx(party);}
API int duplex_rx(void* p,unsigned party){return ((duplex09::Controller*)p)->rx(party);}
API void duplex_mix(void* p,unsigned dest,const int16_t* f,const int16_t* m,const int16_t* pc,int16_t* out,unsigned n){((duplex09::Controller*)p)->mix(dest,f,m,pc,out,n);}
using Sign09=bool(*)(const uint8_t*,size_t,uint8_t*);
API int wire_encode(unsigned type,unsigned role,unsigned boot,unsigned session,unsigned seq,const uint8_t* data,unsigned n,uint8_t* out,unsigned cap,Sign09 sign){wire09::Packet p;p.type=type;p.role=role;p.boot=boot;p.session=session;p.seq=seq;if(n>wire09::Payload)return 0;p.size=n;memcpy(p.data,data,n);return wire09::encode(p,out,cap,sign);}
API int wire_decode(const uint8_t* data,unsigned n,uint8_t* out,Sign09 sign){wire09::Packet p;auto error=wire09::decode(data,n,p,sign);if(error!=wire09::Error::None)return -int(error);memcpy(out,p.data,p.size);return p.size;}
API int wire_accept(unsigned boot,unsigned session,unsigned seq,unsigned expectedBoot,unsigned expectedSession,unsigned* previous){return wire09::accept(boot,session,seq,expectedBoot,expectedSession,*previous);}
API void* reference_new(){return new aec09::Reference;}
API void reference_delete(void* p){delete (aec09::Reference*)p;}
API void reference_append(void* p,const int32_t* data,unsigned n,int audible){((aec09::Reference*)p)->append(data,n,audible);}
API int reference_read(void* p,unsigned first,int16_t* out,unsigned n){return ((aec09::Reference*)p)->read(first,out,n);}
API void reference_count(void* p,unsigned count){((aec09::Reference*)p)->count=count;}

extern "C" {
__declspec(dllexport) void* touch_new(){return new touch08::Hold;}
__declspec(dllexport) void touch_delete(void* p){delete static_cast<touch08::Hold*>(p);}
__declspec(dllexport) int touch_update(void* p,unsigned ms,int down,int x,int y,int ready){return static_cast<touch08::Hold*>(p)->update(ms,{bool(down),int16_t(x),int16_t(y)},bool(ready));}
__declspec(dllexport) int touch_progress(void* p){return static_cast<touch08::Hold*>(p)->progress;}
__declspec(dllexport) unsigned touch_inputs(unsigned raw){return touch08::inputByte(raw);}
__declspec(dllexport) unsigned touch_outputs(unsigned mask){return touch08::outputRegister(mask);}
__declspec(dllexport) int touch_can_request(int role,int ready,int pending,int active,int service,int remoteReady){return touch08::canRequest(role,ready,pending,active,service,remoteReady);}
__declspec(dllexport) int touch_valid_mask(int mask){return touch08::validMask(mask);}
__declspec(dllexport) int touch_berlin_offset(int month,int day,int weekday,int hour){return touch08::berlinOffset(month,day,weekday,hour);}
__declspec(dllexport) unsigned touch_clock(unsigned base,unsigned at,unsigned now){touch08::Clock c;c.sync(at,base);return c.now(now);}
__declspec(dllexport) int touch_fresh(unsigned base,unsigned at,unsigned now){touch08::Clock c;c.sync(at,base);return c.fresh(now);}
__declspec(dllexport) void* clock_new(){return new touch08::Clock;}
__declspec(dllexport) void clock_delete(void* p){delete static_cast<touch08::Clock*>(p);}
__declspec(dllexport) int clock_control(void* p,unsigned ms,const uint8_t* data,unsigned n){return static_cast<touch08::Clock*>(p)->receiveControl(ms,data,n);}
__declspec(dllexport) unsigned clock_now(void* p,unsigned ms){return static_cast<touch08::Clock*>(p)->now(ms);}
__declspec(dllexport) unsigned clock_age(void* p,unsigned ms){return static_cast<touch08::Clock*>(p)->ageMs(ms);}
__declspec(dllexport) int clock_state(void* p,unsigned ms,int link){auto c=static_cast<touch08::Clock*>(p);return !c->now(ms)?0:link&&c->fresh(ms)?2:1;}
__declspec(dllexport) unsigned clock_epoch(int y,int m,int d,int h,int mi,int s){return touch08::epoch({y,m,d,h,mi,s,0});}
__declspec(dllexport) int clock_calendar(unsigned utc,int index){auto c=touch08::calendar(utc);int fields[]={c.year,c.month,c.day,c.hour,c.minute,c.second,c.weekday};return index>=0&&index<7?fields[index]:-1;}
__declspec(dllexport) void* service_new(){return new service08::Intercom;}
__declspec(dllexport) void service_delete(void* p){delete static_cast<service08::Intercom*>(p);}
__declspec(dllexport) int service_start(void* p,unsigned ms,int available,int busy){return static_cast<service08::Intercom*>(p)->start(ms,available,busy);}
__declspec(dllexport) void service_stop(void* p){static_cast<service08::Intercom*>(p)->stop();}
__declspec(dllexport) void service_talk(void* p,unsigned ms,int talk){static_cast<service08::Intercom*>(p)->technician(ms,talk);}
__declspec(dllexport) int service_tick(void* p,unsigned ms,int available,int emergency,unsigned limit){return int(static_cast<service08::Intercom*>(p)->tick(ms,available,emergency,limit));}
__declspec(dllexport) unsigned service_flags(void* p,int role,int ready,int busy){return static_cast<service08::Intercom*>(p)->flags(role,ready,busy);}
__declspec(dllexport) int service_relay(void* p,int source,const uint8_t* data,unsigned n,uint8_t* out){int target=0;static_cast<service08::Intercom*>(p)->relay(source,data,n,[&](int r,const uint8_t* bytes,size_t size){target=r;memcpy(out,bytes,size);});return target;}
}

API void core_standard(void* p,int enabled){auto& sip=((Core*)p)->sip;sip.standardProfile=enabled;sip.allowIncoming=enabled;}
API int core_callback_ready(void* p){auto& sip=((Core*)p)->sip;bool ready=sip.incomingReady;sip.incomingReady=false;return ready;}

API void core_config_seed(void* p,const char* ip,const char* peer,unsigned sip,unsigned peerSip,unsigned rtp,unsigned seed){((Core*)p)->sip.configure(ip,peer,sip,peerSip,rtp,seed);}

// Keep service policy coverage in the existing native test build entry points.
#include "native_web23.cpp"
