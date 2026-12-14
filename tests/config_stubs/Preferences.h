#pragma once
#include <map>
#include <vector>
#include <string>
#include <cstring>
inline std::map<std::string,std::vector<unsigned char>> nvsTest;
class Preferences {
    std::string space;
public:
    bool begin(const char* s,bool){space=s;return true;}void end(){}
    size_t getBytesLength(const char* k){return nvsTest[space+"/"+k].size();}
    size_t getBytes(const char* k,void* dest,size_t n){auto& b=nvsTest[space+"/"+k];size_t size=std::min(n,b.size());memcpy(dest,b.data(),size);return size;}
    size_t putBytes(const char* k,const void* source,size_t n){auto* p=(const unsigned char*)source;nvsTest[space+"/"+k]={p,p+n};return n;}
};
