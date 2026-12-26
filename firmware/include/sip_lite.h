#pragma once
// Bounded direct SIP and registered accounts. Transport is platform-owned.
#include <string>
#include <vector>
#include <deque>
#include <map>
#include <sstream>
#include <ctype.h>
#include <functional>
#include <cstdio>
#include <algorithm>
#include "lab_core.h"

namespace lab {
inline std::string trim(std::string s){size_t a=s.find_first_not_of(" \t\r\n"),b=s.find_last_not_of(" \t\r\n");return a==s.npos?"":s.substr(a,b-a+1);}
inline std::string lower(std::string s){for(auto& c:s)c=char(tolower((unsigned char)c));return s;}
struct SipMessage {
    std::string first,body;std::map<std::string,std::string> headers;bool valid=false;
    std::string h(const std::string& k)const{auto p=headers.find(lower(k));return p==headers.end()?"":p->second;}
    int status()const{return first.rfind("SIP/2.0 ",0)==0?atoi(first.c_str()+8):0;}
    std::string method()const{return first.substr(0,first.find(' '));}
    unsigned cseq()const{return strtoul(h("cseq").c_str(),nullptr,10);}
    std::string cseqMethod()const{auto c=h("cseq");auto n=c.find(' ');return n==c.npos?"":trim(c.substr(n+1));}
};
inline SipMessage parseSip(const std::string& data,bool routed=false){
    SipMessage m;if(data.size()>8192||data.find('\0')!=data.npos)return m;
    auto end=data.find("\r\n\r\n");if(end==data.npos)return m;
    std::istringstream in(data.substr(0,end));std::string line;if(!std::getline(in,line))return m;m.first=trim(line);
    int count=0;while(std::getline(in,line)){
        if(++count>64||line.size()>2048||line.empty()||isspace((unsigned char)line[0]))return m;
        auto p=line.find(':');if(p==line.npos)return m;auto key=lower(trim(line.substr(0,p)));
        if(key=="v")key="via";if(key=="f")key="from";if(key=="t")key="to";if(key=="i")key="call-id";if(key=="l")key="content-length";if(key=="c")key="content-type";
        // A direct peer needs one Via; route sets / multiple Via are outside this profile.
        if(m.headers.count(key)){if(routed&&(key=="via"||key=="record-route"||key=="route")){m.headers[key]+=","+trim(line.substr(p+1));continue;}return m;}m.headers[key]=trim(line.substr(p+1));
    }
    auto len=m.h("content-length");size_t n=0;if(!len.empty()){
        if(len.find_first_not_of("0123456789")!=len.npos)return m;n=strtoul(len.c_str(),nullptr,10);
    }else n=data.size()-end-4;
    if(n>4096||n!=data.size()-end-4)return m;
    if(m.h("via").empty()||m.h("from").empty()||m.h("to").empty()||m.h("call-id").empty()||m.h("cseq").empty())return m;
    m.body=data.substr(end+4,n);m.valid=true;return m;
}
inline std::string sipResponse(const SipMessage& m,int code,const std::string& reason,const std::string& tag="",const std::string& body="",const std::string& extra=""){
    std::string to=m.h("to");if(!tag.empty()&&to.find(";tag=")==to.npos)to+=";tag="+tag;
    return "SIP/2.0 "+std::to_string(code)+" "+reason+"\r\nVia: "+m.h("via")+"\r\nFrom: "+m.h("from")+"\r\nTo: "+to+"\r\nCall-ID: "+m.h("call-id")+"\r\nCSeq: "+m.h("cseq")+"\r\n"+extra+"Content-Length: "+std::to_string(body.size())+"\r\n\r\n"+body;
}
inline bool sdpAudio(const std::string& s,const std::string& allowedIP,uint16_t& port){
    std::istringstream in(s);std::string line,ip;int p=0;bool pcma=false;
    while(std::getline(in,line)){
        line=trim(line);if(line.rfind("c=IN IP4 ",0)==0)ip=trim(line.substr(9));
        if(line.rfind("m=audio ",0)==0){std::istringstream a(line.substr(8));std::string transport,fmt;a>>p>>transport;pcma=false;if(transport!="RTP/AVP")return false;while(a>>fmt)if(fmt=="8")pcma=true;}
        if(line=="a=inactive"||line=="a=sendonly"||line=="a=recvonly")return false;
    }
    if(ip!=allowedIP||p<1024||p>65534||!pcma)return false;port=p;return true;
}
inline std::string sdp(const std::string& ip,unsigned port,unsigned session){
    return "v=0\r\no=notruf "+std::to_string(session)+" 1 IN IP4 "+ip+"\r\ns=Notruf V07\r\nc=IN IP4 "+ip+"\r\nt=0 0\r\nm=audio "+std::to_string(port)+" RTP/AVP 8\r\na=rtpmap:8 PCMA/8000\r\na=ptime:20\r\na=sendrecv\r\n";
}
#include "sip_account11.h"
enum class SipState{Idle,Calling,Connected,Ending,Failed};
class SipClient {
    std::string local_,peer_,uri_,branch_,from_,to_,call_,invite_,bye_,optionId_;unsigned localPort_=5070,peerPort_=5080,rtpPort_=40000,seq_=1,byeSeq_=0,optionSeq_=0,rand_=1;
    uint32_t started_=0,next_=0,delay_=500,endAt_=0,optionSent_=0;bool provisional_=false;
    unsigned remoteCseq_=0;std::string lastInfoReply_;std::deque<std::string> out_;
    unsigned inviteSeq_=0,mediaSeq_=0,mediaTries_=0;uint16_t mediaEpoch_=0;
    uint32_t mediaNext_=0;std::string mediaMessage_;
    unsigned dialogAuthTries_=0;std::vector<std::string> routeSet_;std::string remoteTarget_;
    bool uasPending_=false;unsigned uasSeq_=0;uint32_t uasStarted_=0,uasNext_=0;std::string uasAnswer_;
    std::string token(){rand_^=rand_<<13;rand_^=rand_>>17;rand_^=rand_<<5;return std::to_string(rand_);}
    void emit(const std::string& s){if(out_.size()<12)out_.push_back(s);}
    std::string request(const std::string& method,unsigned number,const std::string& branch,const std::string& body="",const std::string& ct=""){
        std::string destination=uri_,route;
        if(account.enabled&&!routeSet_.empty()){
            if(lower(routeSet_[0]).find(";lr")==std::string::npos){destination=uri11(routeSet_[0]);for(size_t i=1;i<routeSet_.size();i++)route+="Route: "+routeSet_[i]+"\r\n";route+="Route: <"+uri_+">\r\n";}
            else for(auto& value:routeSet_)route+="Route: "+value+"\r\n";
        }
        return method+" "+destination+" SIP/2.0\r\nVia: SIP/2.0/"+(account.enabled?account.protocol:"UDP")+" "+local_+":"+std::to_string(localPort_)+";branch="+branch+";rport\r\nMax-Forwards: "+(account.enabled?"70":"1")+"\r\nFrom: "+from_+"\r\nTo: "+to_+"\r\nCall-ID: "+call_+"\r\nCSeq: "+std::to_string(number)+" "+method+"\r\nContact: "+(account.enabled?account.contact():"<sip:zentrale@"+local_+":"+std::to_string(localPort_)+">")+"\r\n"+route+(account.enabled?account.auth(method,destination):"")+(method=="INVITE"?"X-Notruf-Station: "+std::to_string(sourceStation)+"\r\n":"")+(ct.empty()?"":"Content-Type: "+ct+"\r\n")+"Content-Length: "+std::to_string(body.size())+"\r\n\r\n"+body;
    }
public:
    const std::string& dialogId()const{return call_;}
    SipAccount11 account;std::string remoteMediaHost;
    SipState state=SipState::Idle;uint16_t remoteRtp=0;uint32_t lastOptionsOk=0;std::string infoBody,error;bool gotInfo=false;int sourceStation=0;
    bool extendedMedia=false,peerDuplex=false,peerFull=false,mediaFailed=false;
    bool standardProfile=false,allowIncoming=false,incomingReady=false;
    uint16_t mediaAckEpoch=0,mediaAcceptedEpoch=0;
    void configure(const std::string& local,const std::string& peer,unsigned lp,unsigned pp,unsigned rp,uint32_t seed){local_=local;peer_=peer;localPort_=lp;peerPort_=pp;rtpPort_=rp;rand_=seed?seed:1;}
    bool audioDescription(const std::string& body,uint16_t& port){
        if(!account.enabled){remoteMediaHost=peer_;return sdpAudio(body,peer_,port);}
        std::string address;std::istringstream lines(body);std::string line;
        while(std::getline(lines,line))if(trim(line).rfind("c=IN IP4 ",0)==0)address=trim(trim(line).substr(9));
        unsigned a,b,c,d;char extra;if(sscanf(address.c_str(),"%u.%u.%u.%u%c",&a,&b,&c,&d,&extra)!=4||!a||a>=224||a==127||a>255||b>255||c>255||d>255)return false;
        if(!sdpAudio(body,address,port))return false;remoteMediaHost=address;return true;
    }
    bool dial(uint32_t now){
        if(account.enabled&&!account.registered){error="SIP account not registered";return false;}
        if(state==SipState::Calling||state==SipState::Connected||state==SipState::Ending)return false;
        call_=token()+"@"+local_;branch_="z9hG4bK"+token();from_="<sip:zentrale@"+local_+">;tag="+token();to_="<sip:leitstelle@"+peer_+">";uri_="sip:leitstelle@"+peer_+":"+std::to_string(peerPort_);
        if(account.enabled){from_="<"+account.identity()+">;tag="+token();uri_=account.targetURI();to_="<"+uri_+">";}
        routeSet_.clear();remoteTarget_.clear();dialogAuthTries_=0;
        seq_++;inviteSeq_=seq_;remoteCseq_=0;lastInfoReply_.clear();error.clear();remoteRtp=0;gotInfo=false;started_=now;next_=now+500;delay_=500;provisional_=false;
        peerDuplex=peerFull=mediaFailed=false;mediaAckEpoch=mediaAcceptedEpoch=mediaEpoch_=0;mediaMessage_.clear();
        invite_=request("INVITE",inviteSeq_,branch_,sdp(local_,rtpPort_,rand_),"application/sdp");emit(invite_);state=SipState::Calling;return true;
    }
    bool mediaConfig(uint32_t now,uint16_t epoch,bool full,bool conference){
        if(state!=SipState::Connected||!peerDuplex||!epoch)return false;
        if(mediaAckEpoch==epoch||mediaAcceptedEpoch==epoch)return true;
        if(mediaEpoch_==epoch&&!mediaMessage_.empty())return false;
        mediaEpoch_=epoch;mediaSeq_=++seq_;mediaTries_=0;mediaFailed=false;mediaNext_=now+400;
        std::string body="{\"media_epoch\":"+std::to_string(epoch)+",\"duplex_mode\":\""+(full?"full":"half")+"\",\"conference\":"+(conference?"true":"false")+"}";
        mediaMessage_=request("INFO",mediaSeq_,"z9hG4bK"+token(),body,"application/x-notruf-media");emit(mediaMessage_);return false;
    }
    void options(uint32_t now){
        optionId_=token()+"-ping@"+local_;optionSeq_++;optionSent_=now;
        emit("OPTIONS "+(account.enabled?account.registrationURI():"sip:leitstelle@"+peer_+":"+std::to_string(peerPort_))+" SIP/2.0\r\nVia: SIP/2.0/"+(account.enabled?account.protocol:"UDP")+" "+local_+":"+std::to_string(localPort_)+";branch=z9hG4bK"+token()+";rport\r\nFrom: <sip:zentrale@"+local_+">;tag=probe\r\nTo: <sip:leitstelle@"+peer_+">\r\nCall-ID: "+optionId_+"\r\nCSeq: "+std::to_string(optionSeq_)+" OPTIONS\r\nMax-Forwards: 1\r\nContent-Length: 0\r\n\r\n");
    }
    void hangup(uint32_t now){
        if(state==SipState::Connected){byeSeq_=++seq_;bye_=request("BYE",byeSeq_,"z9hG4bK"+token());emit(bye_);state=SipState::Ending;endAt_=now+5000;next_=now+500;delay_=500;}
        else if(state==SipState::Calling){emit(request("CANCEL",inviteSeq_,branch_));state=SipState::Ending;endAt_=now+5000;bye_.clear();}
    }
    void reset(){routeSet_.clear();remoteTarget_.clear();remoteMediaHost.clear();state=SipState::Idle;out_.clear();remoteRtp=0;gotInfo=false;mediaMessage_.clear();mediaAckEpoch=mediaAcceptedEpoch=0;peerDuplex=peerFull=false;uasPending_=false;incomingReady=false;uasAnswer_.clear();}
    void receive(const std::string& data,uint32_t now){
        auto m=parseSip(data,account.enabled);if(!m.valid)return;int status=m.status();if(account.receive(m,now))return;
        if(standardProfile&&!status&&m.method()=="OPTIONS"){emit(sipResponse(m,200,"OK"));return;}
        if(standardProfile&&!status&&m.method()=="INVITE"){
            if(m.h("call-id")==call_&&!uasAnswer_.empty()&&m.cseq()==uasSeq_){emit(uasAnswer_);return;}
            if(state!=SipState::Idle||!allowIncoming){emit(sipResponse(m,486,"Busy Here"));return;}
            uint16_t port=0;
            if((!account.enabled&&!m.h("record-route").empty())||lower(m.h("content-type"))!="application/sdp"||!audioDescription(m.body,port)){
                emit(sipResponse(m,488,"Not Acceptable Here"));return;
            }
            call_=m.h("call-id");uasSeq_=m.cseq();from_=m.h("to")+";tag="+token();to_=m.h("from");
            uri_="sip:leitstelle@"+peer_+":"+std::to_string(peerPort_);remoteRtp=port;seq_=1;
            if(account.enabled){uri_=uri11(m.h("contact"));if(uri_.empty()){emit(sipResponse(m,400,"Contact Required"));state=SipState::Idle;return;}routeSet_=routes11(m.h("record-route"));}
            remoteCseq_=uasSeq_;peerDuplex=peerFull=false;incomingReady=false;uasPending_=true;
            uasStarted_=now;uasNext_=now+500;state=SipState::Connected;
            std::string tag=from_.substr(from_.rfind(";tag=")+5);
            uasAnswer_=sipResponse(m,200,"OK",tag,sdp(local_,rtpPort_,rand_),"Content-Type: application/sdp\r\nContact: "+(account.enabled?account.contact():"<sip:zentrale@"+local_+":"+std::to_string(localPort_)+">")+"\r\n");
            emit(uasAnswer_);return;
        }
        if(status&&m.h("call-id")==optionId_&&m.cseqMethod()=="OPTIONS"&&m.cseq()==optionSeq_){if(status==200)lastOptionsOk=now;return;}
        if(m.h("call-id")!=call_){if(!status)emit(sipResponse(m,481,"Call Does Not Exist"));return;}
        if(!status&&standardProfile&&m.method()=="ACK"&&uasPending_&&m.cseq()==uasSeq_){uasPending_=false;incomingReady=true;return;}
        if(status){
            if(m.cseqMethod()=="INFO"&&m.cseq()==mediaSeq_&&!mediaMessage_.empty()&&status>=200){
                mediaMessage_.clear();mediaFailed=status>=300;
                if(status<300){mediaAcceptedEpoch=mediaEpoch_;if(m.h("x-notruf-media-ready")=="1")mediaAckEpoch=mediaEpoch_;}
                else peerDuplex=peerFull=false;
                return;
            }
            if(m.cseqMethod()=="INVITE"&&m.cseq()==inviteSeq_&&(state==SipState::Calling||state==SipState::Connected||state==SipState::Ending)){
                if(status<200){provisional_=true;return;}
                if(account.enabled&&(status==401||status==407)&&state==SipState::Calling){
                    auto originalTo=to_;to_=m.h("to");emit(request("ACK",inviteSeq_,branch_));to_=originalTo;
                    if(dialogAuthTries_++>=3||!account.challenge(m)){state=SipState::Failed;error="Unsupported SIP authentication";return;}
                    branch_="z9hG4bK"+token();inviteSeq_=++seq_;provisional_=false;next_=now+500;delay_=500;
                    invite_=request("INVITE",inviteSeq_,branch_,sdp(local_,rtpPort_,rand_),"application/sdp");emit(invite_);return;
                }
                to_=m.h("to");
                if(status>=300){emit(request("ACK",inviteSeq_,branch_));if(state==SipState::Calling){state=SipState::Failed;error="SIP "+std::to_string(status);}else if(state==SipState::Ending)state=SipState::Idle;return;}
                if(account.enabled&&remoteTarget_.empty()){
                    remoteTarget_=uri11(m.h("contact"));if(remoteTarget_.empty()){state=SipState::Failed;error="Missing SIP Contact";return;}
                    uri_=remoteTarget_;routeSet_=routes11(m.h("record-route"));std::reverse(routeSet_.begin(),routeSet_.end());
                }
                // Laboratory/direct profile keeps its configured peer URI.
                emit(request("ACK",inviteSeq_,"z9hG4bK"+token()));
                if(state==SipState::Connected)return;
                if((!account.enabled&&!m.h("record-route").empty())||lower(m.h("content-type"))!="application/sdp"||!audioDescription(m.body,remoteRtp)){
                    state=SipState::Connected;hangup(now);error="SDP/route unsupported";return;
                }
                peerDuplex=extendedMedia&&m.h("x-notruf-features")=="duplex-v09";peerFull=peerDuplex&&m.h("x-notruf-full-duplex")=="1";
                bool cancelled=state==SipState::Ending;state=SipState::Connected;if(cancelled)hangup(now);return;
            }
            if(state==SipState::Ending&&m.cseqMethod()=="BYE"&&m.cseq()==byeSeq_&&status>=200){
                if(account.enabled&&(status==401||status==407)&&dialogAuthTries_++<3&&account.challenge(m)){
                    byeSeq_=++seq_;bye_=request("BYE",byeSeq_,"z9hG4bK"+token());emit(bye_);endAt_=now+5000;next_=now+500;
                }else{if(status>=300)error="SIP BYE "+std::to_string(status);state=SipState::Idle;}
            }
            return;
        }
        if(m.method()=="BYE"&&(state==SipState::Connected||state==SipState::Ending)){emit(sipResponse(m,200,"OK"));state=SipState::Idle;uasPending_=false;incomingReady=false;return;}
        if(m.method()=="INFO"&&state==SipState::Connected){
            if(m.cseq()<remoteCseq_){emit(sipResponse(m,500,"CSeq Out Of Order"));return;}
            if(m.cseq()==remoteCseq_&&!lastInfoReply_.empty()){emit(lastInfoReply_);return;}
            if(lower(m.h("content-type"))!="application/x-notruf-control"){emit(sipResponse(m,415,"Unsupported Media Type"));return;}
            remoteCseq_=m.cseq();infoBody=m.body;gotInfo=true;lastInfoReply_=sipResponse(m,200,"OK");emit(lastInfoReply_);return;
        }
        if(m.method()=="OPTIONS"){emit(sipResponse(m,200,"OK"));return;}
        if(m.method()!="ACK")emit(sipResponse(m,501,"Not Implemented"));
    }
    void tick(uint32_t now){
        account.tick(now);
        while(!account.out.empty()){emit(account.out.front());account.out.pop_front();}
        if(uasPending_){
            if(now-uasStarted_>=32000){uasPending_=false;state=SipState::Idle;error="Callback ACK timeout";}
            else if(int32_t(now-uasNext_)>=0){emit(uasAnswer_);uasNext_=now+1000;}
        }
        if(state==SipState::Connected&&!mediaMessage_.empty()&&int32_t(now-mediaNext_)>=0){
            if(++mediaTries_>4){mediaMessage_.clear();mediaFailed=true;peerDuplex=peerFull=false;}
            else{emit(mediaMessage_);mediaNext_=now+std::min<uint32_t>(1600,400u<<mediaTries_);}
        }
        if(state==SipState::Calling){
            if(now-started_>=32000){emit(request("CANCEL",inviteSeq_,branch_));state=SipState::Ending;endAt_=now+5000;bye_.clear();error="SIP timeout";}
            else if(!provisional_&&int32_t(now-next_)>=0){emit(invite_);delay_=std::min<uint32_t>(4000,delay_*2);next_=now+delay_;}
        }else if(state==SipState::Ending){
            if(int32_t(now-endAt_)>=0)state=SipState::Idle;
            else if(!bye_.empty()&&int32_t(now-next_)>=0){emit(bye_);delay_=std::min<uint32_t>(2000,delay_*2);next_=now+delay_;}
        }
    }
    std::string nextHop(const std::string& wire)const{
        if(!account.enabled)return peer_+":"+std::to_string(peerPort_);
        if(!account.proxy.empty())return account.proxy;
        auto m=parseSip(wire,true);if(m.status())return peer_+":"+std::to_string(peerPort_);
        auto routes=routes11(m.h("route"));if(!routes.empty())return uri11(routes[0]);
        auto first=m.first.find(' ');auto last=m.first.rfind(' ');return m.first.substr(first+1,last-first-1);
    }
    std::string pop(){if(out_.empty())return {};auto s=out_.front();out_.pop_front();return s;}
};
} // namespace lab
