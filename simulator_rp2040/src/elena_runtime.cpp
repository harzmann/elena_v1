#include "elena_runtime.h"
#include "elena_storage.h"
#include "elena_sample.h"
#include "elena_http.h"
#include "elena_ca.h"
#include "pico/cyw43_arch.h"
#include "pico/rand.h"
#include "lwip/dns.h"
#include "lwip/altcp_tls.h"
#include "mbedtls/platform_time.h"
#include "mbedtls/ssl.h"
#include <atomic>
#include <stdio.h>

namespace {
using namespace lift::net;
constexpr const char*host="elena.fleeton.info";
std::atomic<uint32_t> clock_epoch{0},confirmed{0},last_success{0};
std::atomic<unsigned> visible_state{0};std::atomic<int> http_status{0};std::atomic<bool> suspended{false};
std::atomic<bool> halted{false};
std::atomic<WifiStatus> wifi_status{WifiStatus::Off};
enum Phase {Idle,Wifi,Resolving,Connecting,Sending,Receiving,Acknowledging,Backoff};
Phase phase=Idle;Config config;
bool configured=false,initialized=false,have_message=false,response_done=false,eof=false;
bool tls_ready=false;
uint64_t connection_started=0,last_request=0,next_send=0;
unsigned connection_requests=0;
unsigned deferred_failure=0;
uint64_t deadline=0,next_attempt=0;unsigned failures=0;uintptr_t dns_serial=0;
altcp_pcb*connection=nullptr;altcp_tls_config*tls=nullptr;
Message message;Receipt receipt;char request[1536];size_t request_length=0;
mbedtls_time_t rtc_time(mbedtls_time_t*out){mbedtls_time_t now=clock_epoch.load();if(out)*out=now;return now;}
void close_connection(){
 tls_ready=false;connection_requests=0;
 if(connection){auto*p=connection;connection=nullptr;altcp_arg(p,nullptr);altcp_err(p,nullptr);altcp_recv(p,nullptr);if(altcp_close(p)!=ERR_OK)altcp_abort(p);}
}
void fail(unsigned state){
 response_done=eof=false;
 close_connection();++dns_serial;visible_state.store(state);phase=Backoff;
 unsigned seconds=2u<<((failures<5)?failures++:5);if(seconds>60)seconds=60;
 next_attempt=time_us_64()+uint64_t(seconds)*1000000;
}
void transport_error(void*,err_t){
 connection=nullptr;tls_ready=false;
 // A server close after a complete positive receipt must not undo that receipt.
 if(phase==Idle||phase==Acknowledging){eof=false;return;}
 if(phase==Receiving&&receipt.accepted()){response_done=eof=true;return;}
 deferred_failure=7;
}
err_t received(void*,altcp_pcb*pcb,pbuf*p,err_t error){
 if(!p){eof=true;return ERR_OK;}
 if(phase!=Receiving){altcp_recved(pcb,p->tot_len);pbuf_free(p);eof=true;return ERR_OK;}
 if(error!=ERR_OK){pbuf_free(p);response_done=true;return ERR_OK;}
 for(pbuf*part=p;part;part=part->next)if(!receipt.feed(part->payload,part->len))response_done=true;
 altcp_recved(pcb,p->tot_len);pbuf_free(p);
 if(receipt.complete())response_done=true;
 return ERR_OK;
}
void send_request(){
 if(!connection||phase!=Sending)return;
 if(altcp_sndbuf(connection)<request_length)return;
 err_t result=altcp_write(connection,request,u16_t(request_length),TCP_WRITE_FLAG_COPY);
 if(result==ERR_MEM)return;
 if(result!=ERR_OK){fail(7);return;}
 last_request=time_us_64();++connection_requests;
 if(altcp_output(connection)!=ERR_OK){fail(7);return;}
 phase=Receiving;visible_state.store(5);
}
err_t connected(void*,altcp_pcb*pcb,err_t error){
 if(pcb!=connection)return ERR_OK;
 if(error!=ERR_OK){deferred_failure=7;return ERR_OK;}
 auto*ssl=static_cast<mbedtls_ssl_context*>(altcp_tls_context(pcb));
 if(!ssl||mbedtls_ssl_get_verify_result(ssl)!=0){deferred_failure=7;return ERR_OK;}
 tls_ready=true;connection_started=time_us_64();connection_requests=0;phase=Sending;return ERR_OK;
}
void connect_tls(const ip_addr_t*address){
 if(!address){fail(6);return;}
 connection=altcp_tls_new(tls,IPADDR_TYPE_V4);
 if(!connection){fail(7);return;}
 auto*ssl=static_cast<mbedtls_ssl_context*>(altcp_tls_context(connection));
 if(!ssl||mbedtls_ssl_set_hostname(ssl,host)!=0){fail(7);return;}
 altcp_arg(connection,nullptr);altcp_err(connection,transport_error);altcp_recv(connection,received);
 phase=Connecting;visible_state.store(5);
 if(altcp_connect(connection,address,443,connected)!=ERR_OK)fail(7);
}
void dns_found(const char*,const ip_addr_t*address,void*serial){
 if(phase==Resolving&&uintptr_t(serial)==dns_serial&&!suspended.load())connect_tls(address);
}
void start_request(){
 receipt.reset();response_done=false;eof=false;http_status.store(0);
 int n=snprintf(request,sizeof request,
  "POST /api/v1/ingest/telemetry HTTP/1.1\r\nHost: %s\r\nAuthorization: Bearer %s\r\nX-ELENA-Device-Id: %s\r\nContent-Type: application/json\r\nContent-Length: %u\r\nConnection: keep-alive\r\n\r\n%s",
  host,config.token,config.device,unsigned(message.length),message.json);
 if(n<=0||n>=int(sizeof request)){fail(6);return;}request_length=size_t(n);
 deadline=time_us_64()+20000000;
 if(connection&&tls_ready){phase=Sending;return;}
 phase=Resolving;++dns_serial;
 ip_addr_t address;err_t result=dns_gethostbyname(host,&address,dns_found,reinterpret_cast<void*>(dns_serial));
 if(result==ERR_OK)connect_tls(&address);else if(result!=ERR_INPROGRESS)fail(6);
}
void uuid(char*dest){
 uint32_t a=get_rand_32(),b=get_rand_32(),c=get_rand_32(),d=get_rand_32();
 snprintf(dest,37,"%08lx-%04lx-%04lx-%04lx-%04lx%08lx",(unsigned long)a,(unsigned long)(b>>16),(unsigned long)((b&0xfff)|0x4000),(unsigned long)(((c>>16)&0x3fff)|0x8000),(unsigned long)(c&0xffff),(unsigned long)d);
}
}
void elena_runtime_update(const lift::Snapshot&s,uint32_t epoch,uint32_t lost,bool pause){
 clock_epoch.store(epoch);suspended.store(pause);
 static char boot[37]{};static uint32_t sequence=0;static bool previous_valid=false;
 static lift::Snapshot previous;static uint64_t full_at=0,try_at=0;
 Config c;if(pause||halted.load()||elena_storage_config(c)!=2||!c.wifi)return;
 if(!*boot)uuid(boot);
 uint64_t now=time_us_64();if(now<try_at)return;
 if(!previous_valid||changed(previous,s)||now>=full_at){
  Message next;char event[37];uuid(event);++sequence;
  if(sample(next,s,event,boot,sequence,epoch,lost+elena_storage_lost())&&elena_storage_enqueue(next)){
   previous=s;previous_valid=true;full_at=now+60000000;try_at=now+100000;
  }else try_at=now+1000000;
 }
}
void elena_runtime_worker(){
 if(halted.load()||suspended.load()){elena_runtime_stop();visible_state.store(9);return;}
 if(!configured){
  unsigned state=elena_storage_config(config);if(state==0)return;
  if(state!=2){visible_state.store(state==3?10:0);return;}
  configured=true;
 }
 if(!config.wifi){wifi_status.store(WifiStatus::Off);visible_state.store(1);return;}
 if(elena_storage_error()==1||elena_storage_error()>=3){elena_runtime_stop();visible_state.store(8);return;}
 uint64_t now=time_us_64();
 if(!initialized){
  if(now<next_attempt)return;
  wifi_status.store(WifiStatus::Connecting);
  if(cyw43_arch_init()!=0){wifi_status.store(WifiStatus::Disconnected);visible_state.store(7);next_attempt=now+60000000;return;}
  initialized=true;mbedtls_platform_set_time(rtc_time);cyw43_arch_enable_sta_mode();
  tls=altcp_tls_create_config_client(reinterpret_cast<const uint8_t*>(elena_ca),sizeof elena_ca);
  if(!tls){cyw43_arch_deinit();initialized=false;wifi_status.store(WifiStatus::Disconnected);visible_state.store(7);next_attempt=now+60000000;return;}
 }
 cyw43_arch_poll();now=time_us_64();
 // Track association/IP independently of HTTPS and refresh even during retries.
 int link=cyw43_tcpip_link_status(&cyw43_state,CYW43_ITF_STA);
 wifi_status.store(link==CYW43_LINK_UP?WifiStatus::Connected:link<0?WifiStatus::Disconnected:phase==Wifi?WifiStatus::Connecting:WifiStatus::Disconnected);
 if(deferred_failure){unsigned failure=deferred_failure;deferred_failure=0;fail(failure);return;}
 if(eof&&(phase==Idle||phase==Acknowledging)){close_connection();eof=false;}
 if(phase==Backoff){if(now<next_attempt)return;phase=Idle;}
 if(phase==Acknowledging){
  if(elena_storage_ack(message.event)){
   have_message=false;confirmed.fetch_add(1);last_success.store(clock_epoch.load());visible_state.store(11);next_send=now+200000;phase=Idle;
  }return;
 }
 if(phase==Receiving&&(response_done||eof)){
  bool ok=receipt.accepted();bool reusable=ok&&connection&&tls_ready&&!eof&&receipt.can_reuse();
  http_status.store(receipt.status());response_done=eof=false;if(!reusable)close_connection();
  if(ok){failures=0;phase=Acknowledging;}else fail(6);return;
 }
 if(eof){eof=false;fail(7);return;}
 // Bound idle sockets, certificate revalidation interval and per-connection work.
 if(phase==Idle&&connection&&(now-last_request>=15000000||now-connection_started>=120000000||connection_requests>=512))close_connection();
 if(phase>=Resolving&&phase<=Receiving){
  if(now>deadline){fail(7);return;}
  send_request();return;
 }
 if(link!=CYW43_LINK_UP){
  close_connection();
  if(phase!=Wifi){
   if(cyw43_arch_wifi_connect_async(config.ssid,config.password,CYW43_AUTH_WPA2_AES_PSK)!=0){wifi_status.store(WifiStatus::Disconnected);fail(3);return;}
   wifi_status.store(WifiStatus::Connecting);
   phase=Wifi;deadline=now+30000000;visible_state.store(3);
  }else if(link<0||now>deadline)fail(3);
  return;
 }
 if(clock_epoch.load()<1577836800u){close_connection();visible_state.store(2);phase=Idle;return;}
 if(now<next_send)return;
 if(!have_message)have_message=elena_storage_head(message);
 if(have_message)start_request();else {phase=Idle;if(!confirmed.load())visible_state.store(4);}
}
void elena_runtime_stop(bool permanent){
 if(permanent)halted.store(true);
 wifi_status.store(WifiStatus::Off);
 close_connection();++dns_serial;phase=Idle;
 if(tls){altcp_tls_free_config(tls);tls=nullptr;}
 if(initialized){cyw43_arch_deinit();initialized=false;}
}
ElenaView elena_runtime_view(){return {visible_state.load(),http_status.load(),elena_storage_count(),elena_storage_lost(),confirmed.load(),last_success.load(),wifi_status.load()};}
void elena_runtime_note(){
 auto s=elena_runtime_view();char text[256];snprintf(text,sizeof text,"Firmware 1.5.2\r\nNetz: %s\r\nHTTP: %d\r\nPuffer: %lu\r\nVerluste: %lu\r\nBestaetigte Anfragen: %lu\r\nLetzte Bestaetigung UTC-Epoch: %lu\r\n",elena_state_name(s.state),s.http,(unsigned long)s.pending,(unsigned long)s.lost,(unsigned long)s.confirmed,(unsigned long)s.last_success);elena_storage_note(text);
}
