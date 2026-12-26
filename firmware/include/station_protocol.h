#pragma once
#include "lab_core.h"
#include "station_pcma83.h"
#include <stddef.h>
#include <string.h>
namespace wire09 {
#if defined(ELENA_STATION_TIMELINE106)
constexpr uint8_t Version=4;
#elif defined(ELENA_STATION_PCM256)
constexpr uint8_t Version=2;
#else
constexpr uint8_t Version=3;
#endif
constexpr size_t Header=24,Tag=16,Payload=station83::PayloadBytes,Maximum=Header+Payload+Tag;
struct Packet {uint8_t type=0,role=0;uint32_t boot=0,session=0,seq=0;uint16_t size=0;uint8_t data[Payload]={};};
enum class Error {None,Bounds,Format,Authentication};
template<class Sign> size_t encode(const Packet& p,uint8_t* out,size_t cap,Sign sign){
    size_t n=Header+p.size+Tag;
    if(p.size>Payload||cap<n||p.type<1||p.type>5||p.role>2||!p.boot)return 0;
    // The envelope closes around the declared payload; authentication covers that exact span.
    memcpy(out,"N9A1",4);out[4]=Version;out[5]=p.type;out[6]=p.role;out[7]=0;
    lab::put32(out+8,p.boot);lab::put32(out+12,p.session);lab::put32(out+16,p.seq);lab::put16(out+20,p.size);lab::put16(out+22,0);
    if(p.size)memcpy(out+Header,p.data,p.size);uint8_t mac[32];if(!sign(out,Header+p.size,mac))return 0;memcpy(out+Header+p.size,mac,Tag);return n;
}
template<class Sign> Error decode(const uint8_t* in,size_t n,Packet& out,Sign sign){
    if(n<Header+Tag||n>Maximum)return Error::Bounds;
    uint16_t len=lab::get16(in+20);
    if(memcmp(in,"N9A1",4)||in[4]!=Version||in[7]||lab::get16(in+22)||len>Payload||n!=Header+len+Tag||in[5]<1||in[5]>5||in[6]>2||!lab::get32(in+8))return Error::Format;
    uint8_t mac[32];if(!sign(in,Header+len,mac))return Error::Authentication;
    uint8_t diff=0;for(size_t i=0;i<Tag;i++)diff|=mac[i]^in[Header+len+i];if(diff)return Error::Authentication;
    out.type=in[5];out.role=in[6];out.boot=lab::get32(in+8);out.session=lab::get32(in+12);out.seq=lab::get32(in+16);out.size=len;if(len)memcpy(out.data,in+Header,len);return Error::None;
}
inline bool accept(uint32_t boot,uint32_t session,uint32_t seq,uint32_t expectedBoot,uint32_t expectedSession,uint32_t& previous){
    if(!expectedSession||boot!=expectedBoot||session!=expectedSession||int32_t(seq-previous)<=0)return false;previous=seq;return true;
}
inline bool controlExpired(uint32_t now,uint32_t lastControl,uint32_t welcomedAt){
    // Let the first authenticated CONTROL arrive after a renewed WELCOME.
    return uint32_t(now-lastControl)>5000&&uint32_t(now-welcomedAt)>1000;
}
constexpr uint8_t RequestState=32,RequestPending=16;
inline bool outstandingRequest(uint32_t request,uint8_t buttons){
    // Older stations retain their legacy request semantics.
    return request&&(!(buttons&RequestState)||(buttons&RequestPending));
}
}
