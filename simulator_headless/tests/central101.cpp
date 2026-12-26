// Copyright (c) 2026 Joerg Harzmann. Actual PCMA station/native boundary, frame bounds and fresh-call state.
#include "../voice/central_bridge.cpp"
#include <iostream>
#include <cstdlib>
static void check(bool okay){if(!okay){std::cerr<<"central101 PCMA boundary failed\n";std::exit(1);}}
int main(){
 auto* c=static_cast<Central*>(central_new("172.30.88.20","172.30.88.10",24002,24003,71,"12345678",1,180));
 unsigned char p[174],mic[162],speaker[162],rtp[172];
 memset(p,0x71,sizeof(p));memset(mic,0x72,sizeof(mic));memset(speaker,0x73,sizeof(speaker));
 check(central_station_media(c,p+1,mic+1,speaker+1,1)==0);
 check(p[0]==0x71&&p[173]==0x71&&speaker[0]==0x73&&speaker[161]==0x73);
 c->sip.state=lab::SipState::Connected;c->started=true;c->incoming=true;c->p100.directVoice();
 c->oper.connected=true;c->oper.dialog=c->sip.dialogId();central_peer(c,1,1,1,0);central_tick(c,2);
 auto epoch=c->media.epoch();central_peer(c,1,1,1,epoch);central_tick(c,3);check(c->media.ready()&&c->active());
 for(unsigned i=1;i<=160;i++)mic[i]=lab::alaw(2000);
 int16_t remote[160];for(auto& x:remote)x=1000;
 bool uplink=false,downlink=false;station83::Codec receiver;
 for(unsigned n=0;n<40;n++){
  lab::rtp(rtp,remote,n,n*160,82);central_rtp_rx(c,rtp,172,20+n*20);
  check((central_station_media(c,p+1,mic+1,speaker+1,20+n*20)&3)==3);
  lab::RtpView view;check(lab::parseRtp(p+1,172,view)&&view.pt==8&&view.size==160);
  int16_t decoded[320];receiver.decode(speaker+1,epoch,decoded);
  if(n>25){for(unsigned i=0;i<160;i++)uplink|=lab::unalaw(view.data[i])>500;for(auto x:decoded)downlink|=x>500;}
  check(p[0]==0x71&&p[173]==0x71&&mic[0]==0x72&&mic[161]==0x72&&speaker[0]==0x73&&speaker[161]==0x73);
 }
 check(uplink&&downlink);
 c->resetMedia();check((central_station_media(c,p+1,nullptr,speaker+1,900)&3)==3);
 for(unsigned i=1;i<=160;i++)check(speaker[i]==lab::alaw(0));
 central_delete(c);std::cout<<"central101: PCMA160 frame bounds, bidirectional speech energy and fresh-call silence passed\n";
}
