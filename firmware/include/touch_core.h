#pragma once
// Portable decisions shared by the device UI and native host tests.
#include <stdint.h>
#include <stddef.h>
namespace touch08 {
struct Point { bool down=false; int16_t x=0,y=0; };
struct Rect {int16_t x,y,w,h;bool contains(Point p)const{return p.down&&p.x>=x&&p.y>=y&&p.x<x+w&&p.y<y+h;}};
inline constexpr Rect alarmArea={90,150,286,180};
inline int berlinOffset(int month,int day,int weekday,int hour){
    bool dst=month>3&&month<10;
    if(month==3||month==10){int lastSunday=31-(weekday+31-day)%7;bool after=day>lastSunday||(day==lastSunday&&hour>=1);dst=month==3?after:!after;}
    return dst?7200:3600;
}
struct Calendar {int year,month,day,hour,minute,second,weekday;};
inline bool leap(int y){return y%4==0&&(y%100!=0||y%400==0);}
inline int monthDays(int y,int m){static const int d[]={31,28,31,30,31,30,31,31,30,31,30,31};return m>=1&&m<=12?d[m-1]+(m==2&&leap(y)):0;}
inline Calendar calendar(uint32_t utc){
    uint32_t days=utc/86400,sec=utc%86400;Calendar c={1970,1,1,int(sec/3600),int(sec/60%60),int(sec%60),int((days+4)%7)};
    while(days>=uint32_t(leap(c.year)?366:365)){days-=leap(c.year)?366:365;c.year++;}
    while(days>=uint32_t(monthDays(c.year,c.month))){days-=monthDays(c.year,c.month);c.month++;}c.day=days+1;return c;
}
inline uint32_t epoch(const Calendar& c){
    if(c.year<2020||c.year>2099||c.month<1||c.month>12||c.day<1||c.day>monthDays(c.year,c.month)||c.hour<0||c.hour>23||c.minute<0||c.minute>59||c.second<0||c.second>59)return 0;
    uint32_t days=0;for(int y=1970;y<c.year;y++)days+=leap(y)?366:365;for(int m=1;m<c.month;m++)days+=monthDays(c.year,m);
    return (days+c.day-1)*86400u+c.hour*3600u+c.minute*60u+c.second;
}
struct Clock {
    static constexpr uint32_t freshnessMs=10000;
    mutable uint32_t base=0,at=0,remainder=0;
    mutable uint64_t age=0;
    mutable bool sourceValid=false;
    static bool valid(uint32_t utc){return utc>=1577836800u&&utc<4102444800u;}
    // Called regularly by the main task. Incremental advancement survives millis()
    // wrap during long outages, provided this is polled at least once per 49 days.
    void advance(uint32_t ms)const{
        uint32_t elapsed=ms-at;at=ms;if(!base)return;
        uint64_t total=uint64_t(remainder)+elapsed;
        base+=uint32_t(total/1000);remainder=total%1000;age+=elapsed;
        if(age>=freshnessMs)sourceValid=false;
        if(!valid(base)){base=0;sourceValid=false;}
    }
    void sync(uint32_t ms,uint32_t utc){
        advance(ms);
        if(!valid(utc)){sourceValid=false;return;}
        base=utc;at=ms;remainder=0;age=0;sourceValid=true;
    }
    // Existing 5-byte controls still control the call, but carry no valid time.
    // Packet authentication/session/sequence checks precede this function.
    bool receiveControl(uint32_t ms,const uint8_t* data,size_t n){
        if(n!=5&&n!=9&&n!=13)return false;
        uint32_t utc=0;if(n>=9)for(int i=5;i<9;i++)utc=(utc<<8)|data[i];
        sync(ms,utc);return true;
    }
    uint32_t now(uint32_t ms)const{advance(ms);return base;}
    bool fresh(uint32_t ms)const{advance(ms);return base&&sourceValid;}
    uint32_t ageMs(uint32_t ms)const{advance(ms);return !base||age>UINT32_MAX?UINT32_MAX:uint32_t(age);}
    const char* state(uint32_t ms,bool link)const{return !now(ms)?"unknown":link&&fresh(ms)?"synchronized":"holdover";}
};
class Hold {
    bool tracking=false,blocked=false;uint32_t started=0;
public:
    uint16_t progress=0;
    bool update(uint32_t now,Point p,bool ready){
        if(!p.down){tracking=blocked=false;progress=0;return false;}
        if(!ready||!alarmArea.contains(p)){tracking=false;blocked=true;progress=0;return false;}
        if(blocked)return false;
        if(!tracking){tracking=true;started=now;}
        uint32_t elapsed=now-started;progress=elapsed>=2000?1000:elapsed/2;
        if(elapsed>=2000){blocked=true;tracking=false;return true;}return false;
    }
};
inline uint8_t inputByte(uint8_t raw){return uint8_t(0xfc|(raw&1)|((raw>>4)&2));}
// CH422G OC0/1 sink the optocoupler LEDs: logical ON requires a low OC pin.
inline uint8_t outputRegister(uint8_t mask){return uint8_t(0x0f&~(mask&3));}
inline uint8_t mirrorOutputs(uint8_t input){return uint8_t(~input)&3;}
inline bool validMask(int mask){return mask>=0&&mask<=3;}
inline bool canRequest(int role,bool ready,bool pending,bool active,bool service,bool serviceReady){return ready&&!pending&&(role==1?(!active||service):role==2?(serviceReady&&!active):false);}
inline Point transform(Point p,int width,int height,uint8_t flags){
    if(flags&1){auto t=p.x;p.x=p.y;p.y=t;}
    if(flags&2)p.x=width-1-p.x;if(flags&4)p.y=height-1-p.y;
    if(p.x<0||p.y<0||p.x>=width||p.y>=height)p.down=false;return p;
}
enum Action:uint8_t {None,Alarm,CallF,CallM,Selftest,Fault,Hangup,Output0,Output1,Mirror,ServiceEnd,ConferenceJoin,ConferenceLeave,
SimStart,SimStop,SimPause,SimResume,SimClear,SimFloor0,SimFloor1,SimFloor2,SimFloor3,SimFloor4,SimFault1,SimFault2,SimFault3,SimFault4,SimFault5,SimFault6,SimFault7,SimFault8,SimFault9,WiFiDiagnostic};
inline int liftIndicatorFloor(int position,int floor,int direction){
    if(floor>=0&&floor<=4)return floor;
    if(!direction)return -1;position=position<0?0:position>12000?12000:position;
    return direction<0?(position+2999)/3000:position/3000;
}
struct View {
    bool configured=false,wifi=false,link=false,audio=false,f=false,m=false,pc=false,pending=false,active=false,talking=false,failed=false;
    bool service=false,serviceReady=false,serviceBusy=false,technicianTalking=false;
    bool full=false,conference=false,joinReady=false,mediaReady=false,fallback=false,aec=false,remoteSpeaking=false;
    uint8_t inputs=255,outputs=0;bool rtc=false,sd=false,io=false,mirror=true;
    uint32_t lost=0,auth=0,uptime=0,utc=0;bool timeFresh=false;int16_t rssi=0;char ip[16]={},phase[24]={},message[64]={};
    bool staticIP=false,simulator=false,simRunning=false,simPaused=false,simEmergency=false,simBlocked=false,elena=false;
    int8_t simFloor=0,simTarget=0,simDirection=0;uint8_t simDoor=0,simLoad=0,simFault=0;uint32_t simTrips=0,elenaQueued=0,elenaAccepted=0;
    int32_t simPosition=0,simSpeed=0;int elenaHTTP=0;char simState[24]={},elenaPhase[28]={};
    bool wifiConfigured=false,wifiDiagRunning=false,wifiPasswordSet=false,wifiKeySet=false,wifiAssociated=false,wifiAPFound=false;
    uint16_t wifiReason=0;int16_t wifiScanRSSI=0,wifiChannel=0;
    char wifiSSID[33]={},wifiDiagPhase[28]={},wifiDiagResult[64]={},wifiDiagHint[80]={},wifiGateway[16]={},wifiDNS[16]={};
    enum class Telemetry:uint8_t {Off,Waiting,Checking,Sending,Confirmed,Paused,Fault,Stale};
    enum class Call:uint8_t {Idle,Connecting,Emergency,Service,Test};
    Telemetry telemetry=Telemetry::Off;Call call=Call::Idle;
    bool ntpSynced=false,ntpTimeOnly=false;
    bool waitingOperator=false;
    bool simClockBlocked=false,simTimeHold=false,elenaTimeBlocked=false,elenaStoredUntimed=false;
};
inline View::Telemetry telemetryIndicator(bool enabled,bool wifi,bool storageFault,bool checking,bool sending,bool paused,bool fault,bool identity,bool acknowledged,uint32_t ageMs,uint32_t intervalMs){
    using T=View::Telemetry;
    if(!enabled)return T::Off;if(!wifi)return T::Waiting;
    if(storageFault)return T::Fault;if(paused)return T::Paused;
    if(checking)return T::Checking;if(sending)return T::Sending;if(fault)return T::Fault;
    uint32_t freshness=intervalMs>10000?intervalMs*3:30000;
    if(identity&&acknowledged)return ageMs<=freshness?T::Confirmed:T::Stale;
    return T::Waiting;
}
inline const char* telemetryLabel(View::Telemetry s){
    using T=View::Telemetry;switch(s){case T::Off:return "AUS";case T::Waiting:return "WARTET";case T::Checking:return "PRUEFT";case T::Sending:return "SENDET";case T::Confirmed:return "OK";case T::Paused:return "RUFPAUSE";case T::Fault:return "FEHLER";default:return "VERALTET";}
}
inline View::Call callIndicator(int current,int type,bool alarmQueued,bool voice,bool incoming,bool service,bool otherQueued){
    using C=View::Call;
    if(current==1&&type==1&&!incoming&&voice)return C::Emergency;
    if(alarmQueued||(current==1&&type==1&&!incoming))return C::Connecting;
    if(service||incoming)return C::Service;
    return current>=0||otherQueued?C::Test:C::Idle;
}
inline const char* callLabel(View::Call s){using C=View::Call;switch(s){case C::Connecting:return "VERBIND.";case C::Emergency:return "AKTIV";case C::Service:return "SERVICE";case C::Test:return "PRUEFUNG";default:return "RUHE";}}
inline const char* simulatorLabel(const View& v){
    if(!v.simulator)return "SIM: AUS";
    if(v.simEmergency)return v.simBlocked?"SIM: RUFHALT":"SIM: HALT / FORTSETZEN";
    if(v.simClockBlocked)return "SIM: ZEIT FEHLT";
    if(v.simTimeHold)return "SIM: ZEITPAUSE / FORTSETZEN";
    if(!v.simRunning)return "SIM: GESTOPPT";
    if(v.simPaused)return "SIM: PAUSE";
    return v.simFault?"SIM: FEHLER":"SIM: LAEUFT";
}
}
