#pragma once
// Hardware-independent wire formats / audio primitives. All wire integers are big-endian.
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string.h>
#include <string>
#include <algorithm>

namespace lab {
constexpr int RATE=8000, FRAME=160, INTERNAL_FRAME=320;
constexpr const char* DIGITS="0123456789ABCD*#";
inline int value(char c){const char* p=strchr(DIGITS,c);return p&&c?int(p-DIGITS):-1;}
inline int16_t clip(float v){return int16_t(std::max(-32768.f,std::min(32767.f,v)));}
inline uint16_t get16(const uint8_t* p){return (uint16_t(p[0])<<8)|p[1];}
inline uint32_t get32(const uint8_t* p){return (uint32_t(p[0])<<24)|(uint32_t(p[1])<<16)|(uint32_t(p[2])<<8)|p[3];}
inline void put16(uint8_t* p,uint16_t v){p[0]=v>>8;p[1]=v;}
inline void put32(uint8_t* p,uint32_t v){p[0]=v>>24;p[1]=v>>16;p[2]=v>>8;p[3]=v;}
inline uint32_t crc32(const void* ptr,size_t n){uint32_t c=~0u;const auto* p=(const uint8_t*)ptr;while(n--){c^=*p++;for(int i=0;i<8;i++)c=(c>>1)^(0xEDB88320u&uint32_t(-int(c&1)));}return ~c;}
inline uint8_t alaw(int16_t input){
    int pcm=input>>3;uint8_t mask=0xD5;if(pcm<0){mask=0x55;pcm=-pcm-1;}
    const int ends[]={0x1F,0x3F,0x7F,0xFF,0x1FF,0x3FF,0x7FF,0xFFF};
    int seg=0;while(seg<8&&pcm>ends[seg])seg++;
    if(seg==8)return 0x7F^mask;
    int a=seg<<4;a|=(pcm>>(seg<2?1:seg))&15;return uint8_t(a)^mask;
}
inline int16_t unalaw(uint8_t a){a^=0x55;int t=(a&15)<<4,seg=(a&0x70)>>4;t+=seg?0x108:8;if(seg>1)t<<=seg-1;return (a&0x80)?t:-t;}

inline std::string p100(unsigned type,const std::string& data){
    if(type>15||data.size()>15)return {};
    unsigned sum=type+data.size();for(char c:data){int v=value(c);if(v<0)return {};sum+=v;}
    std::string s;s+=DIGITS[type];s+=DIGITS[data.size()];s+=data;s+=DIGITS[(sum>>4)&15];s+=DIGITS[sum&15];return s;
}
struct Telegram{int type=-1;std::string data;bool valid=false;};
// Every frame keeps its declared boundary.
// Length is checked before the payload is sliced.
// Embedded tone symbols remain ordinary nibbles.
// Neither a familiar prefix nor a plausible ID repairs a checksum.
// Acceptance still depends on the regenerated frame.
inline Telegram parseP100(const std::string& s){
    Telegram t;if(s.size()<4)return t;int ty=value(s[0]),n=value(s[1]);
    if(ty<0||n<0||s.size()!=size_t(n+4))return t;
    auto expected=p100(ty,s.substr(2,n));t.type=ty;t.data=s.substr(2,n);t.valid=expected==s;return t;
}
inline bool semanticP100(const Telegram& t){
    if(!t.valid||t.type<1||t.type>3||t.data.size()!=size_t(t.type==2?11:8))return false;
    return t.data.find_first_not_of("0123456789")==std::string::npos;
}

class ToneStream {
    std::string chars_;size_t pos_=0;int sample_=0,tone_=800,gap_=800;
public:
    void start(const std::string& s,int toneMs=100,int gapMs=100){chars_=s;pos_=0;sample_=0;tone_=toneMs*8;gap_=gapMs*8;}
    void clear(){chars_.clear();pos_=0;sample_=0;}
    bool busy()const{return pos_<chars_.size();}
    int16_t next(){
        if(!busy())return 0;
        static const char keys[4][5]={"123A","456B","789C","*0#D"};
        static const int rows[]={697,770,852,941},cols[]={1209,1336,1477,1633};
        char ch=chars_[pos_];int r=0,c=0;bool found=false;
        for(int i=0;i<4;i++)for(int j=0;j<4;j++)if(keys[i][j]==ch){r=i;c=j;found=true;}
        int16_t out=0;
        if(found&&sample_<tone_){double a=2*3.141592653589793*sample_/RATE;out=int16_t(4000*(sin(a*rows[r])+sin(a*cols[c])));}
        if(++sample_>=tone_+gap_){sample_=0;pos_++;}return out;
    }
    void render(int16_t* out,int n=FRAME){for(int i=0;i<n;i++)out[i]=next();}
};

// 40 ms Goertzel windows, 10 ms hop. A digit requires two consecutive windows;
// a released tone is required before another digit can be emitted.
class Dtmf {
    int16_t ring_[320]={};int ptr_=0,filled_=0,hop_=0,count_=0,quiet_=0;char candidate_=0;bool latched_=false;
    char classify(){
        static const double fs[]={697,770,852,941,1209,1336,1477,1633};
        double energy=0,mean=0;
        for(auto v:ring_)mean+=v;mean/=320.;for(auto v:ring_){double a=v-mean;energy+=a*a;}
        if(energy/320.<2500)return 0;
        double powers[8];
        for(int f=0;f<8;f++){
            double k=2*cos(2*3.141592653589793*fs[f]/RATE),a=0,b=0;
            for(int i=0;i<320;i++){double q=ring_[(ptr_+i)%320]-mean+k*a-b;b=a;a=q;}
            powers[f]=a*a+b*b-k*a*b;
        }
        int r=0,c=4;for(int i=1;i<4;i++)if(powers[i]>powers[r])r=i;for(int i=5;i<8;i++)if(powers[i]>powers[c])c=i;
        double r2=1,c2=1;for(int i=0;i<4;i++)if(i!=r)r2=std::max(r2,powers[i]);for(int i=4;i<8;i++)if(i!=c)c2=std::max(c2,powers[i]);
        double twist=powers[r]/std::max(1.,powers[c]);
        if(powers[r]<3*r2||powers[c]<3*c2||twist<.25||twist>4||(powers[r]+powers[c])/(160*energy)<.60)return 0;
        static const char keys[4][5]={"123A","456B","789C","*0#D"};return keys[r][c-4];
    }
public:
    void reset(){*this=Dtmf();}
    char sample(int16_t v){
        ring_[ptr_]=v;ptr_=(ptr_+1)%320;if(filled_<320)filled_++;
        if(++hop_<80||filled_<320)return 0;hop_=0;char c=classify();
        if(!c){candidate_=0;count_=0;if(++quiet_>=2)latched_=false;return 0;}
        quiet_=0;if(c!=candidate_){candidate_=c;count_=1;}else count_++;
        if(count_>=2&&!latched_){latched_=true;return c;}return 0;
    }
};

// 31-tap Hamming low-pass, cutoff 3.4 kHz at 16 kHz. Stateful 2:1 converter.
class Resampler {
    float hist_[31]={},coeff_[31]={};int at_=0;
    float filter(float x){hist_[at_]=x;float sum=0;for(int k=0;k<31;k++)sum+=hist_[(at_-k+31)%31]*coeff_[k];at_=(at_+1)%31;return sum;}
public:
    Resampler(){double sum=0;for(int i=0;i<31;i++){int j=i-15;double v=j?sin(2*3.141592653589793*.2125*j)/(3.141592653589793*j):.425;coeff_[i]=v*(.54-.46*cos(2*3.141592653589793*i/30));sum+=coeff_[i];}for(auto& c:coeff_)c/=sum;}
    void reset(){memset(hist_,0,sizeof(hist_));at_=0;}
    void down(const int16_t* in,int16_t* out){for(int i=0;i<FRAME;i++){out[i]=clip(filter(in[2*i]));filter(in[2*i+1]);}}
    void up(const int16_t* in,int16_t* out){for(int i=0;i<FRAME;i++){out[2*i]=clip(2*filter(in[i]));out[2*i+1]=clip(2*filter(0));}}
};

struct RtpView{uint16_t seq=0;uint32_t timestamp=0,ssrc=0;const uint8_t* data=nullptr;size_t size=0;uint8_t pt=0;};
inline bool parseRtp(const uint8_t* b,size_t n,RtpView& v){
    if(n<12||(b[0]>>6)!=2)return false;size_t h=12+4*(b[0]&15);if(h>n)return false;
    if(b[0]&16){if(h+4>n)return false;size_t ext=4+4*get16(b+h+2);if(ext>n-h)return false;h+=ext;}
    size_t end=n;if(b[0]&32){unsigned pad=b[n-1];if(!pad||pad>n-h)return false;end-=pad;}
    if(end<h)return false;v.seq=get16(b+2);v.timestamp=get32(b+4);v.ssrc=get32(b+8);v.pt=b[1]&127;v.data=b+h;v.size=end-h;return true;
}
inline size_t rtp(uint8_t* out,const int16_t* pcm,uint16_t seq,uint32_t ts,uint32_t ssrc){
    out[0]=0x80;out[1]=8;put16(out+2,seq);put32(out+4,ts);put32(out+8,ssrc);for(int i=0;i<FRAME;i++)out[12+i]=alaw(pcm[i]);return 12+FRAME;
}
// Small, bounded RTP reorder buffer (160 samples per PCMA packet only).
template<unsigned Capacity=16,unsigned MaxPrefill=9> class JitterBuffer {
    struct Slot{bool used=false;uint16_t seq=0;int16_t data[FRAME]={};uint32_t receivedUs=0;};Slot slots_[Capacity];
    bool started_=false,ssrcSet_=false,rebuffering_=false;uint16_t expected_=0,newest_=0;uint32_t ssrc_=0;int warm_=0,missing_=0;unsigned prefill_=3;
public:
    uint32_t lost=0,late=0,overflow=0,resyncs=0;
    bool timing_=false,haveTransit_=false,haveRx_=false;uint16_t highestRx_=0;
    uint32_t rxGaps=0,rxOld=0,rxDuplicates=0;uint32_t baseUs_=0,baseStamp_=0;
    uint32_t waitCount=0,waitMaxUs=0,waitMinUs=UINT32_MAX;uint64_t waitTotalUs=0;
    int32_t transitMinUs=0,transitMaxUs=0;
    explicit JitterBuffer(unsigned prefill=3,bool timing=false):prefill_(std::max(3u,std::min(MaxPrefill,prefill))),timing_(timing){static_assert(Capacity>=MaxPrefill&&Capacity<=32,"Bounded jitter storage");}
    void configure(unsigned prefill){prefill_=std::max(3u,std::min(MaxPrefill,prefill));reset();}
    unsigned prefillFrames() const{return prefill_;}
    unsigned capacityFrames() const{return Capacity;}
    bool primed() const{return started_;}
    uint16_t nextSequence() const{return expected_;}
    unsigned queued() const{unsigned n=0;for(const auto& s:slots_)if(s.used)n++;return n;}
    bool nextBuffered() const{for(const auto& s:slots_)if(s.used&&s.seq==expected_)return true;return false;}
    void reset(){for(auto& s:slots_)s.used=false;started_=ssrcSet_=rebuffering_=false;warm_=missing_=0;lost=late=overflow=resyncs=0;waitCount=waitMaxUs=0;waitMinUs=UINT32_MAX;waitTotalUs=0;haveTransit_=haveRx_=false;rxGaps=rxOld=rxDuplicates=0;transitMinUs=transitMaxUs=0;}
    bool push(const RtpView& v,uint32_t nowUs=0){
        if(v.pt!=8||v.size!=FRAME)return false;
        if(!ssrcSet_){ssrc_=v.ssrc;ssrcSet_=true;expected_=newest_=v.seq;}
        if(v.ssrc!=ssrc_)return false;
        if(timing_){if(!haveRx_){highestRx_=v.seq;haveRx_=true;}else{int16_t d=int16_t(v.seq-highestRx_);if(d>0){rxGaps+=unsigned(d-1);highestRx_=v.seq;}else if(d<0)rxOld++;else rxDuplicates++;}}
        if(timing_){if(!haveTransit_){baseUs_=nowUs;baseStamp_=v.timestamp;haveTransit_=true;}int32_t transit=int32_t(uint32_t(nowUs-baseUs_)-uint32_t(v.timestamp-baseStamp_)*125u);transitMinUs=std::min(transitMinUs,transit);transitMaxUs=std::max(transitMaxUs,transit);}
        int16_t delta=int16_t(v.seq-expected_);
        // A sender may suppress silence: playout keeps advancing, RTP sequence
        // numbers do not. Rebuffer a fresh packet after sustained underflow;
        // duplicates, old packets and another SSRC cannot restart the stream.
        if(missing_>=8&&int16_t(v.seq-newest_)>0&&(delta<0||delta>32)){
            for(auto& s:slots_)s.used=false;expected_=v.seq;started_=false;rebuffering_=true;warm_=missing_=0;delta=0;resyncs++;
        }
        if((started_||rebuffering_)&&delta<0){late++;return false;}
        if(delta>32||delta< -8){overflow++;return false;}
        if(!started_&&delta<0)expected_=v.seq;
        for(auto& s:slots_)if(s.used&&s.seq==v.seq)return false;
        bool full=true;for(const auto& s:slots_)if(!s.used){full=false;break;}
        // Copyright (c) 2026 Joerg Harzmann. A delayed burst must not leave
        // playout permanently behind a full queue. Only a fresh packet of the
        // acquired stream can discard that backlog and start bounded playout.
        if(full){
            overflow++;
            if(int16_t(v.seq-newest_)<=0)return false;
            for(auto& s:slots_)s.used=false;
            expected_=v.seq;started_=false;rebuffering_=true;warm_=missing_=0;resyncs++;
        }
        for(auto& s:slots_)if(!s.used){s.used=true;s.seq=v.seq;s.receivedUs=nowUs;if(int16_t(v.seq-newest_)>0)newest_=v.seq;for(int i=0;i<FRAME;i++)s.data[i]=unalaw(v.data[i]);return true;}
        overflow++;return false;
    }
    bool pop(int16_t* out,uint32_t nowUs=0){
        memset(out,0,FRAME*2);if(!ssrcSet_)return false;
        if(!started_){if(unsigned(++warm_)<prefill_)return false;started_=true;rebuffering_=false;}
        bool got=false;for(auto& s:slots_)if(s.used&&s.seq==expected_){memcpy(out,s.data,FRAME*2);s.used=false;got=true;if(timing_){uint32_t wait=nowUs-s.receivedUs;waitCount++;waitTotalUs+=wait;waitMaxUs=std::max(waitMaxUs,wait);waitMinUs=std::min(waitMinUs,wait);}break;}
        if(got)missing_=0;else{lost++;if(missing_<8)missing_++;}expected_++;return got;
    }
};

using Jitter=JitterBuffer<>;

enum class PState{Idle,WaitStart,Sending,WaitAck,Voice,Done,Failed};
class P100Sender {
    std::string frame_;ToneStream tone_;uint32_t deadline_=0;unsigned attempts_=0;int toneMs_=100,gapMs_=100,type_=1;bool corrupt_=false;
    void send(uint32_t now,bool prefix=false){if(++attempts_>3){state=PState::Failed;return;}auto s=frame_;if(corrupt_){s.back()=DIGITS[(value(s.back())+1)&15];corrupt_=false;}tone_.start((prefix?"D":"")+s,toneMs_,gapMs_);state=PState::Sending;deadline_=now+10000;}
public:
    PState state=PState::Idle;
    void directVoice(){reset();state=PState::Voice;} // Authenticated callback on the site VPN.
    unsigned attempts()const{return attempts_;}
    void reset(){state=PState::Idle;tone_.clear();frame_.clear();attempts_=0;}
    bool begin(int type,const std::string& data,uint32_t now,bool senderStart=false,int toneMs=100,int gapMs=100,bool corrupt=false){
        reset();frame_=p100(type,data);if(frame_.empty())return false;type_=type;toneMs_=toneMs;gapMs_=gapMs;corrupt_=corrupt;
        state=PState::WaitStart;deadline_=now+8000;if(senderStart)send(now,true);return true;
    }
    void digit(char c,uint32_t now){if(state==PState::WaitStart&&c=='D')send(now);else if(state==PState::WaitAck){if(c=='A')state=type_==1?PState::Voice:PState::Done;else if(c=='C'||c=='D')send(now);}}
    void tick(uint32_t now){
        if(state==PState::Sending&&!tone_.busy()){state=PState::WaitAck;deadline_=now+3500;}
        if((state==PState::WaitStart||state==PState::WaitAck||state==PState::Sending)&&int32_t(now-deadline_)>=0){if(state==PState::WaitAck)send(now);else state=PState::Failed;}
    }
    void render(int16_t* out){tone_.render(out);}
};
} // namespace lab
