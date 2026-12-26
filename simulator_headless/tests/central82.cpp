// Copyright (c) 2026 Joerg Harzmann. Functional central media/restart regression.
#include "../voice/central_bridge.cpp"
#include <cassert>
#include <iostream>
#include <cstdlib>
// Keep checks and their side effects active under Zig ReleaseFast / NDEBUG.
static void require(bool okay,const char* expression,int line){if(!okay){std::cerr<<"CHECK failed line "<<line<<": "<<expression<<"\n";std::exit(1);}}
#undef assert
#define assert(expression) require(bool(expression),#expression,__LINE__)

int main(){
    auto* c=static_cast<Central*>(central_new("172.30.88.20","172.30.88.10",24002,24003,71,"12345678",1,180));
    assert(!central_playout_configure(c,8)&&!central_playout_configure(c,25));
    assert(central_playout_configure(c,24));assert(central_playout_configure(c,21));
    unsigned char control[13],packet[172];int16_t mic[320],speaker[320];
    central_peer(c,1,1,1,0);central_tick(c,1);assert(central_request(c,1,2));
    auto request=lab::parseSip(c->sip.pop());assert(request.valid);
    std::string answer=lab::sipResponse(request,200,"OK","test",lab::sdp("172.30.88.10",10000,7),"Content-Type: application/sdp\r\nX-Notruf-Features: duplex-v09\r\nX-Notruf-Full-Duplex: 1\r\n");
    central_sip_rx(c,answer.data(),answer.size(),3);central_tick(c,4);
    assert(c->sip.state==lab::SipState::Connected);assert(c->p100.state==lab::PState::WaitStart);assert(c->jitter.prefillFrames()==9);
    // P100 implementation is shared with the firmware; exercise the post-ACK media boundary.
    c->p100.directVoice();central_tick(c,5);assert(!c->active());
    assert(central_operator(c,c->sip.dialogId().c_str(),1,"connected"));central_tick(c,6);
    assert(c->active());assert(!c->media.ready());assert(c->jitter.prefillFrames()==c->voicePrefill);assert(!central_playout_configure(c,16));
    auto epoch=c->media.epoch();central_peer(c,1,1,1,epoch);central_remote_control(c,1,1,epoch,7);central_tick(c,7);
    assert(c->media.ready()&&c->media.full());
    central_control(c,control,91,0,1800000000);assert((control[0]&3)==3);assert(lab::get32(control+1)==91);assert(lab::get16(control+10)==epoch);assert(control[9]&duplex09::MediaReady);
    for(auto& sample:mic)sample=2000;
    auto flags=central_media(c,packet,mic,speaker,20);assert((flags&3)==3);lab::RtpView view;assert(lab::parseRtp(packet,172,view));assert(view.size==160&&view.pt==8);
    // A changed station epoch must close the media gate before accepting new microphone data.
    central_peer(c,1,1,1,0);central_tick(c,30);assert(!c->media.ready());
    central_peer(c,1,1,1,epoch);central_tick(c,40);assert(c->media.ready());
    unsigned char incoming[172];int16_t pc[160];for(auto& sample:pc)sample=1000;
    unsigned warmFrames=c->jitter.prefillFrames()+3;
    for(unsigned i=0;i<warmFrames;i++){lab::rtp(incoming,pc,i,i*160,82);central_rtp_rx(c,incoming,172,50+i*20);central_media(c,packet,mic,speaker,50+i*20);}
    bool heard=false;for(auto sample:speaker)heard|=sample!=0;assert(heard);
    // Delayed bursts remain bounded and recover through the shared jitter implementation.
    for(unsigned i=warmFrames;i<100;i++){lab::rtp(incoming,pc,i,i*160,82);central_rtp_rx(c,incoming,172,300);}
    assert(c->jitter.queued()<=c->jitter.capacityFrames());assert(c->jitter.overflow>0);
    central_peer(c,0,0,0,0);central_tick(c,2300);assert(c->closing);assert(!c->active());
    central_delete(c);
    c=static_cast<Central*>(central_new("172.30.88.20","172.30.88.10",24002,24003,72,"12345678",1,180));
    central_control(c,control,0,0,1800000000);assert(!(control[0]&3));assert(central_configure(c,0,60));
    assert(central_request(c,3,1));central_control(c,control,0,0,1800000000);assert(!(control[0]&4));
    central_delete(c);
    c=static_cast<Central*>(central_new("172.30.88.20","172.30.88.10",24002,24003,73,"12345678",1,180));
    central_peer(c,1,1,1,0);central_tick(c,1);
    std::string head="Via: SIP/2.0/UDP 172.30.88.10:5060;branch=callback\r\nFrom: <sip:operator@172.30.88.10>;tag=operator\r\nTo: <sip:zentrale@172.30.88.20>\r\nCall-ID: callback@fixture\r\nCSeq: 1 ";
    auto body=lab::sdp("172.30.88.10",10000,99);
    auto invite="INVITE sip:zentrale@172.30.88.20 SIP/2.0\r\n"+head+"INVITE\r\nContent-Type: application/sdp\r\nContent-Length: "+std::to_string(body.size())+"\r\n\r\n"+body;
    central_sip_rx(c,invite.data(),invite.size(),2);
    // Real transports deliver ACK in a later loop turn. No outgoing P100 before ACK.
    central_tick(c,2);assert(!c->started&&!c->closing);
    assert(c->p100.state==lab::PState::Idle);
    assert(central_media(c,packet,mic,speaker,2)==0);
    auto ack="ACK sip:zentrale@172.30.88.20 SIP/2.0\r\n"+head+"ACK\r\nContent-Length: 0\r\n\r\n";
    central_sip_rx(c,ack.data(),ack.size(),3);central_tick(c,4);assert(c->incoming&&!c->active());
    central_control(c,control,0,0,1800000000);assert(!(control[0]&5));
    assert(central_operator(c,"callback@fixture",1,"connected"));central_tick(c,5);assert(c->active());
    central_delete(c);std::cout<<"central82: SIP, outgoing/callback operator gates, full-duplex epoch handshake, bidirectional PCM, delayed burst, station loss and fresh restart passed\n";
}
