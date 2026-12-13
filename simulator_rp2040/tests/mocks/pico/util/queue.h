#pragma once
#include <deque>
#include <vector>
#include <string.h>
struct queue_t {size_t size=0,capacity=0;std::deque<std::vector<unsigned char>> data;};
inline void queue_init(queue_t*q,size_t size,unsigned count){q->size=size;q->capacity=count;q->data.clear();}
inline bool queue_try_add(queue_t*q,const void*p){if(q->data.size()>=q->capacity)return false;q->data.emplace_back((const unsigned char*)p,(const unsigned char*)p+q->size);return true;}
inline bool queue_try_remove(queue_t*q,void*p){if(q->data.empty())return false;memcpy(p,q->data.front().data(),q->size);q->data.pop_front();return true;}
inline bool queue_is_empty(queue_t*q){return q->data.empty();}
