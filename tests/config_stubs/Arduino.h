#pragma once
#include <string>
#include <cstring>
#include <cmath>
#include <cctype>
#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>
using std::isfinite;
inline size_t strlcpy(char* d,const char* s,size_t n){size_t len=strlen(s);if(n){size_t k=std::min(n-1,len);memcpy(d,s,k);d[k]=0;}return len;}
class String {
    std::string value;
public:
    String()=default;String(const char* s):value(s?s:""){}String(std::string s):value(std::move(s)){}
    const char* c_str()const{return value.c_str();}
    bool operator==(const char* s)const{return value==s;}
    friend String operator+(const char* a,const String& b){return String(std::string(a)+b.value);}
};
