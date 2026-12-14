#include "sip_lite.h"
#include <cassert>
#include <iostream>

std::string incoming(const std::string& method="INVITE",const std::string& id="callback-1",unsigned sequence=1){
    std::string body=method=="INVITE"?lab::sdp("10.77.0.1",10000,1):"";
    return method+" sip:zentrale@10.77.0.2:5070 SIP/2.0\r\nVia: SIP/2.0/UDP 10.77.0.1:5060;branch=z9hG4bK1\r\nFrom: <sip:leitstelle@10.77.0.1>;tag=pbx\r\nTo: <sip:zentrale@10.77.0.2>\r\nCall-ID: "+id+"\r\nCSeq: "+std::to_string(sequence)+" "+method+"\r\n"+(method=="INVITE"?"Content-Type: application/sdp\r\n":"")+"Content-Length: "+std::to_string(body.size())+"\r\n\r\n"+body;
}
int main(){
    lab::SipClient c;c.configure("10.77.0.2","10.77.0.1",5070,5060,40000,42);
    c.standardProfile=true;c.allowIncoming=true;
    c.receive(incoming("OPTIONS"),0);assert(c.pop().find("200 OK")!=std::string::npos);
    c.receive(incoming(),10);auto response=c.pop();assert(response.find("200 OK")!=std::string::npos);assert(!c.incomingReady);
    c.receive(incoming(),20);assert(c.pop()==response);
    c.receive(incoming("ACK"),30);assert(c.incomingReady);assert(c.remoteRtp==10000);
    c.receive(incoming("INVITE","other-call"),40);assert(c.pop().find("486")!=std::string::npos);
    c.receive(incoming("BYE","callback-1",2),50);assert(c.pop().find("200 OK")!=std::string::npos);assert(c.state==lab::SipState::Idle);
    c.reset();c.allowIncoming=false;c.receive(incoming(),60);assert(c.pop().find("486")!=std::string::npos);
    c.allowIncoming=true;c.receive(incoming(),70);c.pop();c.tick(32071);assert(c.state==lab::SipState::Idle);
    lab::P100Sender p;p.directVoice();assert(p.state==lab::PState::Voice);p.reset();assert(p.state==lab::PState::Idle);
    std::cout<<"Standard SIP callback, retransmission, busy, ACK timeout and voice checks passed\n";
}
