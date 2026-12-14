// Actual production worker; only radio/TLS transport and storage scheduling mocked.
#include "network_types.h"
#include "elena_storage.h"
#include "elena_sample.h"
#include <deque>
#include <vector>
#include <memory>
#include <cstring>
#include <cstdio>
#include <cstdlib>

FakeCyw cyw43_state;
static std::deque<lift::net::Message> pending;
static std::vector<std::unique_ptr<altcp_pcb>> sockets;
static std::vector<std::string> requests,acks;
static std::vector<uint64_t> request_times;
static bool published=false,close_header=false,fin_after_reply=false,rst_after_reply=false,hold_reply=false,http10=false,reject_second=false;
static unsigned drop_first=0,reject_first=0,error_first=0,write_backpressure=0,ack_backpressure=0,verify_checks=0;
static std::string scheduled_ack;
static unsigned checks=0;
static void check(bool ok,const char*what){++checks;if(!ok){fprintf(stderr,"FAIL %u: %s\n",checks,what);exit(1);}}
static void finish(altcp_pcb*socket,bool reset){
 if(socket->closed)return;
 if(reset){auto callback=socket->error;auto arg=socket->arg;socket->closed=true;if(callback)callback(arg,ERR_CLSD);}
 else if(socket->receive)socket->receive(socket->arg,socket,nullptr,ERR_OK);
}
static void deliver(altcp_pcb*socket,const std::string&wire){
 if(!socket->receive)return;
 // Fragment headers and bodies to exercise normal TCP segmentation.
 for(size_t offset=0;offset<wire.size();){size_t length=std::min(size_t(13),wire.size()-offset);
  pbuf packet;packet.payload=const_cast<char*>(wire.data()+offset);packet.len=packet.tot_len=u16_t(length);
  socket->receive(socket->arg,socket,&packet,ERR_OK);offset+=length;
 }
}
int cyw43_arch_init(){return 0;}void cyw43_arch_deinit(){}void cyw43_arch_enable_sta_mode(){}
int cyw43_tcpip_link_status(FakeCyw*,int){return CYW43_LINK_UP;}
int cyw43_arch_wifi_connect_async(const char*,const char*,int){return 0;}
void cyw43_arch_poll(){
 for(auto&owned:sockets){auto*s=owned.get();if(s->closed)continue;
  if(s->connect_pending){s->connect_pending=false;s->connected(s->arg,s,ERR_OK);}
  if(s->reply_pending&&!hold_reply){s->reply_pending=false;
   if(drop_first){--drop_first;deliver(s,"HTTP/1.1 200 OK\r\nContent-Length: 17\r\n\r\n{\"accepted\":");finish(s,true);continue;}
   std::string body=(reject_first||(reject_second&&requests.size()==2))?"{\"accepted\":false}":"{\"accepted\":true}";if(reject_first)--reject_first;
   unsigned status=error_first?503:200;if(error_first)--error_first;
   std::string wire=std::string(http10?"HTTP/1.0 ":"HTTP/1.1 ")+std::to_string(status)+" OK\r\nContent-Length: "+std::to_string(body.size())+"\r\n";
   wire+=close_header?"cOnNeCtIoN: Keep-Alive, CLOSE\r\n":"Connection: keep-alive\r\n";wire+="\r\n"+body;
   deliver(s,wire);if(fin_after_reply)finish(s,false);if(rst_after_reply)finish(s,true);
  }
 }
}
uint32_t get_rand_32(){static uint32_t value=123;return ++value;}
int mbedtls_platform_set_time(mbedtls_time_t(*)(mbedtls_time_t*)){return 0;}
unsigned mbedtls_ssl_get_verify_result(mbedtls_ssl_context*s){++verify_checks;return s->verify;}
int mbedtls_ssl_set_hostname(mbedtls_ssl_context*,const char*host){check(!strcmp(host,"elena.fleeton.info"),"TLS hostname preserved");return 0;}
altcp_tls_config*altcp_tls_create_config_client(const uint8_t*,size_t){static altcp_tls_config config;return &config;}
void altcp_tls_free_config(altcp_tls_config*){}
altcp_pcb*altcp_tls_new(altcp_tls_config*,int){sockets.emplace_back(new altcp_pcb);return sockets.back().get();}
void*altcp_tls_context(altcp_pcb*s){return &s->ssl;}
void altcp_arg(altcp_pcb*s,void*arg){s->arg=arg;}void altcp_err(altcp_pcb*s,void(*callback)(void*,err_t)){s->error=callback;}
void altcp_recv(altcp_pcb*s,err_t(*callback)(void*,altcp_pcb*,pbuf*,err_t)){s->receive=callback;}
err_t altcp_connect(altcp_pcb*s,const ip_addr_t*,int,err_t(*callback)(void*,altcp_pcb*,err_t)){s->connected=callback;s->connect_pending=true;return ERR_OK;}
err_t altcp_close(altcp_pcb*s){s->closed=true;return ERR_OK;}void altcp_abort(altcp_pcb*s){s->closed=true;}
void altcp_recved(altcp_pcb*,u16_t){}void pbuf_free(pbuf*){}
u16_t altcp_sndbuf(altcp_pcb*){return 4096;}
err_t altcp_write(altcp_pcb*s,const void*data,u16_t length,int){
 if(write_backpressure){--write_backpressure;return ERR_MEM;}
 s->request.assign(static_cast<const char*>(data),length);requests.push_back(s->request);request_times.push_back(fake_us);
 check(s->request.find("Connection: keep-alive\r\n")!=std::string::npos,"keep-alive requested");return ERR_OK;
}
err_t altcp_output(altcp_pcb*s){s->reply_pending=true;return ERR_OK;}
err_t dns_gethostbyname(const char*,ip_addr_t*address,void(*)(const char*,const ip_addr_t*,void*),void*){address->address=1;return ERR_OK;}
unsigned elena_storage_config(lift::net::Config&config){config=lift::net::Config{};config.wifi=true;strcpy(config.device,"c2aa1012-4155-4fad-9050-e18c5a670017");memset(config.token,'x',48);config.token[48]=0;return 2;}
bool elena_storage_enqueue(const lift::net::Message&){return false;}
bool elena_storage_head(lift::net::Message&message){if(published||pending.empty())return false;message=pending.front();published=true;return true;}
bool elena_storage_ack(const char*event){if(ack_backpressure){--ack_backpressure;return false;}scheduled_ack=event;return true;}
bool elena_storage_note(const char*){return true;}
uint32_t elena_storage_count(){return uint32_t(pending.size());}uint32_t elena_storage_lost(){return 0;}unsigned elena_storage_error(){return 0;}
#include "../src/elena_runtime.cpp"
static void step(){
 fake_us+=10000;elena_runtime_worker();
 if(!scheduled_ack.empty()){
  check(!pending.empty()&&pending.front().event==scheduled_ack,"ACK belongs to persistent FIFO head");
  acks.push_back(scheduled_ack);pending.pop_front();published=false;scheduled_ack.clear();
 }
}
static void add(unsigned n){
 lift::Snapshot snapshot;char event[37];snprintf(event,sizeof event,"c2aa1012-4155-4fad-9050-%012u",n);
 lift::net::Message record;check(lift::net::sample(record,snapshot,event,"c2aa1012-4155-4fad-9050-e18c5a670017",n,1797249600,0),"encode queue record");pending.push_back(record);
}
static void drain(){for(unsigned i=0;i<100000&&!pending.empty();i++)step();check(pending.empty(),"all queued records confirmed");}
int main(int argc,char**argv){
 check(argc==2,"scenario");std::string scenario=argv[1];lift::Snapshot boot;elena_runtime_update(boot,1797249600,0,false);
 if(scenario=="reuse"||scenario=="rotation"){
  unsigned count=scenario=="reuse"?100:513;for(unsigned i=1;i<=count;i++)add(i);drain();
  check(sockets.size()==(count==100?1:2),"one handshake serves many requests; bounded rotation");
  check(acks.size()==count&&requests.size()==count,"exactly one receipt per event");check(verify_checks==sockets.size(),"each TLS connection verified");
  for(size_t i=1;i<request_times.size();i++)check(request_times[i]-request_times[i-1]>=200000,"maximum five requests per second");
 }else if(scenario=="partial_retry"||scenario=="rejected_retry"||scenario=="server_error"){
  drop_first=scenario=="partial_retry";reject_first=scenario=="rejected_retry";error_first=scenario=="server_error";add(1);drain();
  check(acks.size()==1&&requests.size()==2,"failed reply cannot remove queue head");check(requests[0]==requests[1],"retry uses identical event and payload");
 }else if(scenario=="close_header"||scenario=="fin_after_receipt"||scenario=="rst_after_receipt"||scenario=="http10"){
  http10=scenario=="http10";
  close_header=scenario=="close_header";fin_after_reply=scenario=="fin_after_receipt";rst_after_reply=scenario=="rst_after_receipt";
  add(1);add(2);drain();check(acks.size()==2&&requests.size()==2&&sockets.size()==2,"close after positive receipt acknowledges exactly once");
 }else if(scenario=="idle_fin"||scenario=="idle_rst"||scenario=="idle_timeout"){
  add(1);drain();if(scenario=="idle_timeout")fake_us+=16000000;
  else finish(sockets.back().get(),scenario=="idle_rst");
  step();add(2);drain();check(acks.size()==2&&requests.size()==2&&sockets.size()==2,"idle close reconnects without stale receipt or extra ACK");
 }else if(scenario=="connection_age"){
  add(1);drain();for(unsigned i=2;i<=12;i++){fake_us+=11000000;step();add(i);drain();}
  check(acks.size()==12&&requests.size()==12&&sockets.size()==2,"active connection rotates after two minutes without idle expiry");
 }else if(scenario=="stale_receipt"){
  reject_second=true;add(1);add(2);drain();
  check(acks.size()==2&&requests.size()==3,"previous positive receipt cannot acknowledge rejected next event");check(requests[1]==requests[2],"rejected second event replayed unchanged");
 }else if(scenario=="ack_backpressure"){
  ack_backpressure=20;add(1);add(2);for(unsigned i=0;i<10;i++)step();check(acks.empty(),"storage acknowledgement waits for queue space");
  finish(sockets.back().get(),true);drain();check(acks.size()==2&&requests.size()==2,"socket close while waiting for SD ACK does not repeat completed request");
 }else if(scenario=="usb_stop"){
  hold_reply=true;add(1);for(unsigned i=0;i<10;i++)step();check(!requests.empty(),"request started");elena_runtime_stop(true);
  for(unsigned i=0;i<3000;i++)step();check(acks.empty()&&pending.size()==1&&sockets.size()==1&&sockets[0]->closed,"USB shutdown retains unconfirmed data and stops reconnects");
 }else if(scenario=="backpressure"){
  write_backpressure=5;add(1);drain();check(acks.size()==1&&requests.size()==1&&sockets.size()==1,"write pressure retries without new TLS handshake");
 }else return 2;
 printf("PASS %s (%u checks, %zu TLS connections, %zu requests, %zu receipts)\n",scenario.c_str(),checks,sockets.size(),requests.size(),acks.size());
}
