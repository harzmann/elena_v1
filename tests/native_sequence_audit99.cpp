// Copyright (c) 2026 Joerg Harzmann. Actual sender audit/observer tests, including non-audio loss.
#include "sequence_audit99.h"
#include "datagram_retry94.h"
#include <assert.h>
#include <vector>
#include <iostream>
int main(){
 seq99::Audit<4> a;seq99::Row rows[4]{};a.attach(rows);
 a.create(7,8,1,3,0xfffffff0u);a.attempt(7,1,20,ENOMEM,3);a.finish(7,1,30,3);
 auto r=a.find(1,7);assert(r&&r->kind==3&&r->attempts==1&&r->error==ENOMEM&&r->outcome==3&&uint32_t(r->finalUs-r->createdUs)==46);
 assert(!a.find(1,9));a.create(7,8,5,5,40);assert(!a.find(1,7)&&a.find(5,7)->kind==5);assert(!a.find(2,7));
 using Q=egress94::Retry<2,2>;Q q;Q::Item items[2];q.attach(items);std::vector<std::pair<unsigned,unsigned>> events;unsigned now=0;int error=ENOMEM;
 auto obs=[&](const uint8_t* b,size_t n,egress94::Outcome o){assert(n==1);events.emplace_back(*b,unsigned(o));};
 auto send=[&](uint32_t,const uint8_t*,size_t){return egress94::Result{error==0,error,3};};auto finish=[](uint8_t,bool){};
 uint8_t one=1,two=2,three=3;q.submit(0,3,&one,1,now,send,finish,obs);q.submit(0,5,&two,1,now,send,finish,obs);q.submit(0,5,&three,1,now,send,finish,obs);assert(events.back()==std::make_pair(3u,4u));
 q.poll(120000,send,finish,obs);assert(events[1]==std::make_pair(1u,3u)&&events[2]==std::make_pair(2u,3u));
 q.submit(0,3,&one,1,0,send,finish,obs);q.cancel(finish,obs);assert(events.back()==std::make_pair(1u,5u));
 error=EINVAL;q.submit(0,5,&two,1,0,send,finish,obs);assert(events.back()==std::make_pair(2u,2u));
 error=0;q.submit(0,5,&two,1,0,send,finish,obs);assert(events.back()==std::make_pair(2u,1u));
 q.submit(0,5,&two,3,0,send,finish,[](const uint8_t*,size_t n,egress94::Outcome o){assert(n==3&&o==egress94::Outcome::Invalid);});
 error=ENOMEM;q.submit(0,5,&three,1,0,send,finish,obs);error=0;q.poll(2000,send,finish,obs);assert(events.back()==std::make_pair(3u,1u)&&q.stats.recovered==1);
 std::cout<<"seq99: public type, sender outcome, wrap, overwritten/unknown rows, all retry outcomes passed\n";
}
