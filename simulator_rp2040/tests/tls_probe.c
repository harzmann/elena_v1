// Host regression probe: exact firmware Mbed TLS config, Windows transport/entropy.

#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <bcrypt.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "mbedtls/ssl.h"
#include "mbedtls/entropy.h"
#include "mbedtls/ctr_drbg.h"
#include "mbedtls/x509_crt.h"
#include "mbedtls/error.h"
#include "mbedtls/platform_time.h"
#include "probe_ca.h"
int mbedtls_hardware_poll(void *data,unsigned char *out,size_t len,size_t *olen){(void)data;*olen=0;if(BCryptGenRandom(NULL,out,(ULONG)len,BCRYPT_USE_SYSTEM_PREFERRED_RNG)!=0)return -1;*olen=len;return 0;}
mbedtls_ms_time_t mbedtls_ms_time(void){return (mbedtls_ms_time_t)GetTickCount64();}
static time_t simulated_time;
static mbedtls_time_t rtc(mbedtls_time_t *out){time_t value=simulated_time?simulated_time:time(NULL);if(out)*out=value;return value;}
static int output(void *ctx,const unsigned char *buf,size_t len){int n=send(*(SOCKET*)ctx,(const char*)buf,(int)len,0);return n<0?MBEDTLS_ERR_SSL_INTERNAL_ERROR:n;}
static int input(void *ctx,unsigned char *buf,size_t len){int n=recv(*(SOCKET*)ctx,(char*)buf,(int)len,0);return n<0?MBEDTLS_ERR_SSL_TIMEOUT:n;}
static int error(const char *where,int code,mbedtls_ssl_context *ssl){char text[512];mbedtls_strerror(code,text,sizeof text);printf("FAIL %s: %d / -0x%04x %s, verify=%lu\n",where,code,-code,text,(unsigned long)mbedtls_ssl_get_verify_result(ssl));return 1;}
int main(int argc,char **argv){
 mbedtls_ssl_context ssl;mbedtls_ssl_config conf;mbedtls_x509_crt cert;mbedtls_entropy_context entropy;mbedtls_ctr_drbg_context drbg;
 mbedtls_ssl_init(&ssl);mbedtls_ssl_config_init(&conf);mbedtls_x509_crt_init(&cert);mbedtls_entropy_init(&entropy);mbedtls_ctr_drbg_init(&drbg);

 int offline=argc>1&&!strcmp(argv[1],"--verify");
 if(offline){if(argc!=5)return 5;simulated_time=(time_t)_strtoi64(argv[4],NULL,10);}
 else if(argc>1)simulated_time=(time_t)_strtoi64(argv[1],NULL,10);
 mbedtls_platform_set_time(rtc);

 int ret=mbedtls_ctr_drbg_seed(&drbg,mbedtls_entropy_func,&entropy,(const unsigned char*)"pico-probe",10);if(ret)return error("seed",ret,&ssl);
 ret=mbedtls_x509_crt_parse(&cert,(const unsigned char*)ca,sizeof ca);if(ret)return error("ca",ret,&ssl);

 if(offline){
  FILE *file=fopen(argv[2],"rb");if(!file)return 6;
  unsigned char pem[16384];size_t size=fread(pem,1,sizeof pem-1,file);int complete=feof(file);fclose(file);if(!complete)return 7;pem[size]=0;
  mbedtls_x509_crt chain;mbedtls_x509_crt_init(&chain);
  ret=mbedtls_x509_crt_parse(&chain,pem,size+1);if(ret)return error("chain parse",ret,&ssl);
  uint32_t flags=0;ret=mbedtls_x509_crt_verify(&chain,&cert,NULL,argv[3],&flags,NULL,NULL);
  printf("VERIFY ret=%d flags=%lu\n",ret,(unsigned long)flags);
  mbedtls_x509_crt_free(&chain);mbedtls_x509_crt_free(&cert);mbedtls_ctr_drbg_free(&drbg);mbedtls_entropy_free(&entropy);
  return ret?1:0;
 }
 ret=mbedtls_ssl_config_defaults(&conf,MBEDTLS_SSL_IS_CLIENT,MBEDTLS_SSL_TRANSPORT_STREAM,MBEDTLS_SSL_PRESET_DEFAULT);if(ret)return error("defaults",ret,&ssl);
 mbedtls_ssl_conf_authmode(&conf,MBEDTLS_SSL_VERIFY_REQUIRED);mbedtls_ssl_conf_ca_chain(&conf,&cert,NULL);mbedtls_ssl_conf_rng(&conf,mbedtls_ctr_drbg_random,&drbg);
 ret=mbedtls_ssl_setup(&ssl,&conf);if(ret)return error("setup",ret,&ssl);
 ret=mbedtls_ssl_set_hostname(&ssl,"elena.fleeton.info");if(ret)return error("hostname",ret,&ssl);
 WSADATA wsa;WSAStartup(MAKEWORD(2,2),&wsa);struct addrinfo hints={0},*addresses=NULL;hints.ai_family=AF_INET;hints.ai_socktype=SOCK_STREAM;
 if(getaddrinfo("elena.fleeton.info","443",&hints,&addresses))return 2;
 SOCKET socket_fd=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);DWORD timeout=10000;
 setsockopt(socket_fd,SOL_SOCKET,SO_RCVTIMEO,(const char*)&timeout,sizeof timeout);setsockopt(socket_fd,SOL_SOCKET,SO_SNDTIMEO,(const char*)&timeout,sizeof timeout);
 if(connect(socket_fd,addresses->ai_addr,(int)addresses->ai_addrlen))return 3;freeaddrinfo(addresses);
 mbedtls_ssl_set_bio(&ssl,&socket_fd,output,input,NULL);
 ret=mbedtls_ssl_handshake(&ssl);if(ret)return error("handshake",ret,&ssl);
 printf("TLS OK %s / %s verify=%lu\n",mbedtls_ssl_get_version(&ssl),mbedtls_ssl_get_ciphersuite(&ssl),(unsigned long)mbedtls_ssl_get_verify_result(&ssl));
 const char request[]="GET /health/ready HTTP/1.1\r\nHost: elena.fleeton.info\r\nConnection: close\r\n\r\n";
 ret=mbedtls_ssl_write(&ssl,(const unsigned char*)request,sizeof request-1);if(ret<0)return error("write",ret,&ssl);
 unsigned char response[512]={0};ret=mbedtls_ssl_read(&ssl,response,sizeof response-1);if(ret<0)return error("read",ret,&ssl);printf("%.80s\n",response);
 int ok=!memcmp(response,"HTTP/1.1 200",12);mbedtls_ssl_free(&ssl);mbedtls_ssl_config_free(&conf);mbedtls_x509_crt_free(&cert);mbedtls_ctr_drbg_free(&drbg);mbedtls_entropy_free(&entropy);closesocket(socket_fd);WSACleanup();return ok?0:4;
}
