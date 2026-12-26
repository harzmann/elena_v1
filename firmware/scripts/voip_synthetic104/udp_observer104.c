/* Copyright (c) 2026 Joerg Harzmann. Read-only UDP API outcomes and clear RTP headers; no SRTP payload access. */
#include "synthetic104.h"
#include "lwip/sockets.h"
#include "esp_timer.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
typedef struct {uint32_t packets,bytes,failed,again,nomem,other,holes,reordered,duplicates,ssrc;uint16_t seq;int have;} counts_t;
static counts_t tx,rx;
static int media_fd=-1;
#define ADD(v,n) __atomic_fetch_add(&(v),(n),__ATOMIC_RELAXED)
#define LOAD(v) __atomic_load_n(&(v),__ATOMIC_RELAXED)
static int media_peer(int fd,const struct sockaddr*address,socklen_t size){
 struct sockaddr_storage storage;socklen_t capacity=sizeof(storage);int saved=errno;
 if(!address){if(lwip_getpeername(fd,(struct sockaddr*)&storage,&capacity)){errno=saved;return 0;}address=(struct sockaddr*)&storage;size=capacity;}
 int result=0;if(size>=sizeof(struct sockaddr_in)&&address->sa_family==AF_INET){unsigned port=ntohs(((const struct sockaddr_in*)address)->sin_port);result=port>=10000&&port<10040;}
 errno=saved;return result;
}
static int rtp_header(const void*data,size_t bytes){const uint8_t*p=data;return p&&bytes>=12&&(p[0]>>6)==2&&(p[1]&127)==8;}
static void observed(counts_t*c,const void*data,size_t bytes,int result,int error){
 const uint8_t*p=data;uint16_t sequence=((uint16_t)p[2]<<8)|p[3];uint32_t ssrc=((uint32_t)p[8]<<24)|((uint32_t)p[9]<<16)|((uint32_t)p[10]<<8)|p[11];
 ADD(c->packets,1);if(result>=0)ADD(c->bytes,bytes);else{ADD(c->failed,1);if(error==EAGAIN||error==EWOULDBLOCK)ADD(c->again,1);else if(error==ENOMEM||error==ENOBUFS)ADD(c->nomem,1);else ADD(c->other,1);}
 // One media socket and one serialized sender/receiver per profile. New SSRC starts a new range.
 if(c->have&&c->ssrc==ssrc){int16_t step=(int16_t)(sequence-c->seq);if(step>1)ADD(c->holes,(unsigned)step-1);else if(step==0)ADD(c->duplicates,1);else if(step<0)ADD(c->reordered,1);if(step<=0)return;}
 c->ssrc=ssrc;c->seq=sequence;c->have=1;
}
ssize_t __real_lwip_sendto(int,const void*,size_t,int,const struct sockaddr*,socklen_t);
ssize_t __wrap_lwip_sendto(int fd,const void*data,size_t bytes,int flags,const struct sockaddr*to,socklen_t size){
 int check=rtp_header(data,bytes)&&media_peer(fd,to,size);ssize_t result=__real_lwip_sendto(fd,data,bytes,flags,to,size);int saved=errno;
 if(check){__atomic_store_n(&media_fd,fd,__ATOMIC_RELAXED);observed(&tx,data,bytes,(int)result,saved);}errno=saved;return result;
}
ssize_t __real_lwip_recvfrom(int,void*,size_t,int,struct sockaddr*,socklen_t*);
ssize_t __wrap_lwip_recvfrom(int fd,void*data,size_t capacity,int flags,struct sockaddr*from,socklen_t*size){
 socklen_t before=size?*size:0;ssize_t result=__real_lwip_recvfrom(fd,data,capacity,flags,from,size);int saved=errno;
 if(result>0&&capacity>=12&&rtp_header(data,(size_t)result)){
  const struct sockaddr*address=(from&&size&&before>=sizeof(struct sockaddr_in)&&*size>=sizeof(struct sockaddr_in))?from:NULL;
  if(fd==__atomic_load_n(&media_fd,__ATOMIC_RELAXED)||media_peer(fd,address,address?*size:0))observed(&rx,data,(size_t)result,(int)result,0);
 }
 errno=saved;return result;
}
void elena_synthetic104_udp_report(void){
 printf("UDP104_TX {\"rtp_api_calls\":%lu,\"bytes_accepted\":%lu,\"api_errors\":%lu,\"again\":%lu,\"no_memory\":%lu,\"other_errors\":%lu,\"forward_sequence_gaps\":%lu,\"reordered\":%lu,\"consecutive_duplicates\":%lu}\n",(unsigned long)LOAD(tx.packets),(unsigned long)LOAD(tx.bytes),(unsigned long)LOAD(tx.failed),(unsigned long)LOAD(tx.again),(unsigned long)LOAD(tx.nomem),(unsigned long)LOAD(tx.other),(unsigned long)LOAD(tx.holes),(unsigned long)LOAD(tx.reordered),(unsigned long)LOAD(tx.duplicates));
 printf("UDP104_RX {\"rtp_api_packets\":%lu,\"bytes\":%lu,\"forward_sequence_gaps\":%lu,\"reordered\":%lu,\"consecutive_duplicates\":%lu,\"boundary\":\"before normal SDK authentication\"}\n",(unsigned long)LOAD(rx.packets),(unsigned long)LOAD(rx.bytes),(unsigned long)LOAD(rx.holes),(unsigned long)LOAD(rx.reordered),(unsigned long)LOAD(rx.duplicates));
}
