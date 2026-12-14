#pragma once
#include "pico/stdlib.h"
#include <stdint.h>
#include <stddef.h>
#include <string>
using err_t=int;using u16_t=uint16_t;
constexpr int ERR_OK=0,ERR_MEM=-1,ERR_INPROGRESS=-5,ERR_ABRT=-13,ERR_CLSD=-15;
constexpr int IPADDR_TYPE_V4=0,CYW43_ITF_STA=0,CYW43_LINK_UP=3,CYW43_AUTH_WPA2_AES_PSK=1,TCP_WRITE_FLAG_COPY=1;
struct ip_addr_t {uint32_t address=0;};
struct pbuf {void*payload=nullptr;u16_t len=0,tot_len=0;pbuf*next=nullptr;};
struct mbedtls_ssl_context {unsigned verify=0;};
struct altcp_tls_config {};
struct altcp_pcb {
 void*arg=nullptr;void(*error)(void*,err_t)=nullptr;
 err_t(*receive)(void*,altcp_pcb*,pbuf*,err_t)=nullptr;
 err_t(*connected)(void*,altcp_pcb*,err_t)=nullptr;
 mbedtls_ssl_context ssl;bool connect_pending=false,reply_pending=false,closed=false;
 std::string request;
};
struct FakeCyw {};extern FakeCyw cyw43_state;
int cyw43_arch_init();void cyw43_arch_deinit();void cyw43_arch_enable_sta_mode();void cyw43_arch_poll();
int cyw43_tcpip_link_status(FakeCyw*,int);int cyw43_arch_wifi_connect_async(const char*,const char*,int);
uint32_t get_rand_32();
using mbedtls_time_t=int64_t;
int mbedtls_platform_set_time(mbedtls_time_t(*)(mbedtls_time_t*));
unsigned mbedtls_ssl_get_verify_result(mbedtls_ssl_context*);int mbedtls_ssl_set_hostname(mbedtls_ssl_context*,const char*);
altcp_tls_config*altcp_tls_create_config_client(const uint8_t*,size_t);void altcp_tls_free_config(altcp_tls_config*);
altcp_pcb*altcp_tls_new(altcp_tls_config*,int);void*altcp_tls_context(altcp_pcb*);
void altcp_arg(altcp_pcb*,void*);void altcp_err(altcp_pcb*,void(*)(void*,err_t));
void altcp_recv(altcp_pcb*,err_t(*)(void*,altcp_pcb*,pbuf*,err_t));
err_t altcp_connect(altcp_pcb*,const ip_addr_t*,int,err_t(*)(void*,altcp_pcb*,err_t));
err_t altcp_close(altcp_pcb*);void altcp_abort(altcp_pcb*);void altcp_recved(altcp_pcb*,u16_t);void pbuf_free(pbuf*);
u16_t altcp_sndbuf(altcp_pcb*);err_t altcp_write(altcp_pcb*,const void*,u16_t,int);err_t altcp_output(altcp_pcb*);
err_t dns_gethostbyname(const char*,ip_addr_t*,void(*)(const char*,const ip_addr_t*,void*),void*);
