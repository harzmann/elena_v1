#pragma once
// Copyright (c) 2026 Joerg Harzmann. Bounded public-envelope audit; no payload, keys or tags.
#include <stdint.h>
#include <stddef.h>
namespace seq99 {
struct Row {uint32_t boot,session,seq,createdUs,attemptUs,finalUs;int16_t error;uint16_t attempts;uint8_t kind,stage,outcome,reserved;};
template<unsigned Capacity=8192> class Audit {
 Row* rows_=nullptr;uint32_t latest_=0,allocated_=0;
public:
 void attach(Row* rows){rows_=rows;latest_=allocated_=0;}
 bool ready()const{return rows_!=nullptr;}
 uint32_t latest()const{return latest_;} uint32_t allocated()const{return allocated_;}
 Row* find(uint32_t seq,uint32_t boot){if(!rows_)return nullptr;Row& r=rows_[seq%Capacity];return r.seq==seq&&r.boot==boot?&r:nullptr;}
 void create(uint32_t boot,uint32_t session,uint32_t seq,uint8_t kind,uint32_t now){if(!rows_)return;rows_[seq%Capacity]={boot,session,seq,now,0,0,0,0,kind,0,0,0};latest_=seq;++allocated_;}
 void attempt(uint32_t boot,uint32_t seq,uint32_t now,int error,unsigned stage){if(auto r=find(seq,boot)){r->attemptUs=now;r->error=error;r->stage=stage;if(r->attempts!=65535)++r->attempts;}}
 void finish(uint32_t boot,uint32_t seq,uint32_t now,uint8_t outcome){if(auto r=find(seq,boot)){r->finalUs=now;r->outcome=outcome;}}
};
}
