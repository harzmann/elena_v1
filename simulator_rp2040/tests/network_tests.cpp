#include "elena_config.h"
#include "elena_sample.h"
#include "elena_http.h"
#include <vector>
#include <string>
#include <stdio.h>
#include <stdlib.h>

using namespace lift::net;
unsigned checks=0;
void check(bool value,const char*text){++checks;if(!value){fprintf(stderr,"FAIL %u: %s\n",checks,text);exit(1);}}
struct IO {
 std::vector<uint8_t> disk;int writes=0,fail_write=0,syncs=0,fail_sync=0;
 bool read(uint32_t offset,void*data,size_t size){if(offset+size>disk.size())return false;memcpy(data,disk.data()+offset,size);return true;}
 bool write(uint32_t offset,const void*data,size_t size){
  ++writes;if(offset+size>disk.size())disk.resize(offset+size);
  if(writes==fail_write){memcpy(disk.data()+offset,data,size/2);return false;}
  memcpy(disk.data()+offset,data,size);return true;
 }
 bool sync(){return ++syncs!=fail_sync;}
 uint32_t size(){return uint32_t(disk.size());}
};
const char*device="c2aa1012-4155-4fad-9050-e18c5a670017";
Message message(unsigned n){
 Message m;lift::Snapshot s;s.state=lift::State::Cruising;s.floor=-1;s.target=4;s.pos=4.25f;s.vel=-.75f;s.trips=n;s.load=45;
 char event[37];snprintf(event,sizeof event,"c2aa1012-4155-4fad-9050-%012u",n);
 check(sample(m,s,event,device,n,1797163200,0),"encode sample");check(m.valid(),"sealed sample");return m;
}
void receipt(const std::string&body,int code,bool expect){
 std::string wire="HTTP/1.1 "+std::to_string(code)+" OK\r\nContent-Type: application/json\r\nContent-Length: "+std::to_string(body.size())+"\r\n\r\n"+body;
 Receipt parser;for(size_t i=0;i<wire.size();i++){check(parser.feed(&wire[i],1),"fragmented response bounds");if(i+1<wire.size())check(!parser.complete(),"wait for entire HTTP receipt");}
 check(parser.complete(),"full response");check(parser.accepted()==expect,"only valid application acceptance");
}
int main(int argc,char**argv){
 const std::string config="ELENA-PICO/1\r\nwifi=1\r\nssid=Labor\r\npassword=local-test-only\r\ntoken=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\r\ndevice_id=c2aa1012-4155-4fad-9050-e18c5a670017\r\nmode=2\r\nautostart=1\r\nseed=123\r\n";
 Config c;check(parse_config(config.data(),config.size(),c),"Windows-compatible configuration");check(c.wifi&&c.autostart&&c.mode==2&&c.seed==123,"settings preserved");
 std::string v2=config;v2.replace(0,12,"ELENA-PICO/2");v2.replace(v2.find("mode=2"),6,"mode=3");v2+="traffic_profile=2\ntraffic_clock=1\ntraffic_intensity=2\n";
 check(parse_config(v2.data(),v2.size(),c)&&c.mode==3&&c.traffic.profile==lift::TrafficProfile::Office&&c.traffic.clock==lift::TrafficClock::Continuous&&c.traffic.intensity==lift::TrafficIntensity::Busy,"version 2 people config");
 for(const std::string&bad:{v2+"traffic_clock=1\n",v2.substr(0,v2.find("traffic_profile")),config+"traffic_clock=1\n"})check(!parse_config(bad.data(),bad.size(),c),"strict cross-version field validation");
 for(const std::string&bad:{config+"wifi=1\n",config+"unknown=x\n",std::string(769,'x')})check(!parse_config(bad.data(),bad.size(),c),"strict config rejection");
 check(!uuid_valid("c2aa1012-4155-4fad-9050-e18c5a67001z"),"device identity validation");
 lift::Simulator simulator;simulator.end_run();simulator.initial_seed=123;simulator.begin_run();check(simulator.rng==123,"configured seed on start");simulator.end_run();simulator.begin_run();check(simulator.rng==123,"configured seed survives restart");
 receipt("{\"accepted\":true,\"duplicate\":false,\"quality\":[\"simulated\"]}",200,true);
 for(const std::string&body:{std::string("{\"accepted\":false}"),std::string("{\"accepted\":true,\"accepted\":false}"),std::string("{\"nested\":{\"accepted\":true}}"),std::string("garbage \"accepted\":true"),std::string("{\"accepted\":true,}"),std::string("{\"accepted\":true}junk")})receipt(body,200,false);
 receipt("{\"accepted\":true}",401,false);receipt("{\"accepted\":true}",507,false);
 Receipt transport;const char*chunked="HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n";transport.feed(chunked,strlen(chunked));check(!transport.accepted(),"unsupported framing cannot acknowledge");
 IO io;Journal<IO> journal(io,2,device);check(journal.open(true),"create queue");auto a=message(1),b=message(2),d=message(3);check(journal.append(a)&&journal.append(b),"queue append");check(!journal.append(d)&&journal.count()==2,"full queue preserves oldest");
 Message head;check(journal.peek(head)&&!strcmp(head.event,a.event),"FIFO head");check(!journal.acknowledge(b.event)&&journal.count()==2,"out-of-order ACK rejected");check(journal.acknowledge(a.event)&&journal.append(d),"ring wrap");
 Journal<IO> reboot(io,2,device);check(reboot.open(false)&&reboot.count()==2&&reboot.peek(head)&&!strcmp(head.event,b.event),"recover pending queue after reboot");
 int writes=io.writes;Journal<IO> wrong(io,2,"12345678-1234-4234-8234-123456789012");check(!wrong.open(false)&&io.writes==writes,"never reassign backlog to another device");
 IO torn;Journal<IO> transaction(torn,4,device);check(transaction.open(true)&&transaction.append(a),"prepare torn transaction");torn.fail_write=torn.writes+2;check(!transaction.append(b),"torn header detected");int failed_writes=torn.writes;check(!transaction.append(d)&&torn.writes==failed_writes,"uncertain disk state cannot be overwritten");
 torn.fail_write=0;Journal<IO> recover(torn,4,device);check(recover.open(false)&&recover.count()==1&&recover.peek(head)&&!strcmp(head.event,a.event),"torn checkpoint falls back safely");
 IO uncertain;Journal<IO> q(uncertain,4,device);check(q.open(true),"prepare sync failure");uncertain.fail_sync=uncertain.syncs+2;check(!q.append(a),"failed checkpoint sync");failed_writes=uncertain.writes;check(!q.append(b)&&uncertain.writes==failed_writes,"sync failure is fail-closed until reopen");
 uncertain.fail_sync=0;Journal<IO> persisted(uncertain,4,device);check(persisted.open(false)&&persisted.count()==1,"valid persisted checkpoint recovered");
 io.disk[1024+1024+100]^=1;check(!reboot.peek(head),"corrupt record is retained, never silently acknowledged");
 if(argc>1){FILE*f=fopen(argv[1],"wb");check(f!=nullptr,"fixture output");fwrite(a.json,1,a.length,f);fclose(f);}
 printf("SUCCESS %u network/configuration/journal checks\n",checks);
}
