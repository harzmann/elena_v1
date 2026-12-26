#ifdef NDEBUG
#error Policy tests require active assertions
#endif
// Copyright (c) 2026 Joerg Harzmann. P100 wire and microphone-permission regression tests.
#include "call_policy103.h"
#include <cassert>
#include <iostream>

static void receive(native103::Policy& p,const uint8_t* audio,size_t n,uint32_t now){
#ifdef ELENA_DETACHED_RX
 static lab::Dtmf decoder;char digits[4];size_t count=0;
 if(p.needsDigits())for(size_t i=0;i<n;i++){char d=decoder.sample(lab::unalaw(audio[i]));if(d&&count<sizeof(digits))digits[count++]=d;}
 p.receiveDigits(digits,count,now);
#else
 p.receive(audio,n,now);
#endif
}
int main(){
 using native103::Policy;const std::string nonce(32,'a');uint8_t audio[160];
 Policy p;assert(!p.begin(2,"12345678",nonce,100));assert(!p.begin(1,"123",nonce,100));assert(!p.begin(1,"12345678","bad",100));
 assert(p.begin(1,"12345678",nonce,100));memset(audio,0x44,160);p.transmit(audio,160,120);for(auto c:audio)assert(c==0xd5);
 assert(!p.state(nonce,1,"connected",7000));p.answer(true,7000);assert(p.busy());p.tick(7010);assert(!p.failed());
 assert(!p.state(std::string(32,'b'),1,"connected",7000));assert(p.state(nonce,1,"connected",7000));assert(!p.voice());
 lab::Dtmf decoder;std::string telegram; auto observe=[&](){for(auto a:audio){char c=decoder.sample(lab::unalaw(a));if(c)telegram+=c;}};
 lab::ToneStream remote;remote.start("D",200,100);int16_t tone[160];uint32_t t=7020;
 for(int f=0;f<20;f++,t+=20){remote.render(tone);for(int i=0;i<160;i++)audio[i]=lab::alaw(tone[i]);receive(p,audio,160,t);p.transmit(audio,160,t);observe();}
 for(int f=0;f<200&&p.phase()!=unsigned(lab::PState::WaitAck);f++,t+=20){memset(audio,0xd5,160);receive(p,audio,160,t);p.transmit(audio,160,t);observe();}
 auto parsed=lab::parseP100(telegram);assert(lab::semanticP100(parsed));assert(telegram==lab::p100(1,"12345678"));
 remote.start("A",200,100);
 for(int f=0;f<20;f++,t+=20){remote.render(tone);for(int i=0;i<160;i++)audio[i]=lab::alaw(tone[i]);receive(p,audio,160,t);p.transmit(audio,160,t);}
 assert(p.voice());assert(p.state(nonce,2,"connected",t));assert(p.voice());assert(!p.state(nonce,1,"waiting",t));assert(p.voice());assert(p.state(nonce,3,"waiting",t));assert(!p.voice());
 memset(audio,0x44,160);p.transmit(audio,160,t);for(auto c:audio)assert(c==0xd5);
 assert(p.state(nonce,4,"connected",t));assert(p.voice());memset(audio,0xd5,160);receive(p,audio,160,t+2001);p.tick(t+2001);assert(p.voice());assert(p.state(nonce,5,"connected",t+2002));assert(p.voice());native103::Policy completed=p;assert(completed.state(nonce,6,"ended",t+2002));assert(!completed.failed()&&completed.finished());assert(p.state(nonce,6,"interrupted",t+2002));assert(p.failed());assert(!p.voice());assert(!p.state(nonce,7,"connected",t+2002));
 p.reset();assert(p.begin(1,"12345678",nonce,t));p.answer(false,t);assert(p.failed()&&!p.voice());
 p.reset();assert(p.begin(1,"12345678",nonce,t));p.answer(true,t);p.tick(t+6001);assert(p.failed());
 p.reset();assert(p.begin(3,"12345678",nonce,t));p.tick(t+30000);assert(p.failed());
 std::cout<<"P100 wire handshake, delayed answer, secure-media requirement, operator gate/replay/terminal state and deadlines PASS\n";
}
