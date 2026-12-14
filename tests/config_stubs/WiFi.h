#pragma once
#include "network_policy10.h"
class IPAddress {
    uint32_t value=0;
public:
    bool fromString(const char* s){return network10::parse(s,value);}
    unsigned char operator[](int i)const{return (value>>(24-i*8))&255;}
    operator uint32_t()const{return value;}
};
