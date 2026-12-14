#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
// Host-tested IPv4 policy. Addresses are stored in network byte order as integers.
namespace network10 {
inline const char* defaultIP(int role){return role==0?"192.168.77.1":role==1?"192.168.77.11":"192.168.77.12";}
inline bool parse(const char* s,uint32_t& out){
    out=0;if(!s||!*s)return false;
    for(int part=0;part<4;part++){
        unsigned value=0,digits=0;while(*s>='0'&&*s<='9'){if(++digits>3)return false;value=value*10+(*s++-'0');}
        if(!digits||value>255||(part<3?*s++!='.':*s!=0))return false;out=(out<<8)|value;
    }return true;
}
inline bool unicast(uint32_t ip){return (ip>>24)>0&&(ip>>24)<224&&(ip>>24)!=127&&(ip&0xffff0000u)!=0xa9fe0000u;}
inline bool host(uint32_t ip,uint32_t mask){uint32_t h=ip&~mask;return unicast(ip)&&h!=0&&h!=~mask;}
inline const char* validate(const char* ip,const char* mask,const char* gateway,const char* dns){
    uint32_t a,m,g,d;if(!parse(ip,a)||!parse(mask,m)||!parse(gateway,g)||!parse(dns,d))return "IPv4: four decimal octets required";
    uint32_t inverse=~m;if(!m||inverse<3||(inverse&(inverse+1)))return "netmask: contiguous /1../30 required";
    if(!host(a,m))return "static_ip: unicast host address required";
    if(g&&(!host(g,m)||(a&m)!=(g&m)||a==g))return "gateway: different host in same subnet required";
    if(d&&!unicast(d))return "dns: unicast or 0.0.0.0 required";
    return nullptr;
}
inline bool uuid(const char* s){if(strlen(s)!=36)return false;for(int i=0;i<36;i++){if(i==8||i==13||i==18||i==23){if(s[i]!='-')return false;}else if(!((s[i]>='0'&&s[i]<='9')||(s[i]>='a'&&s[i]<='f')))return false;}return true;}
inline bool token(const char* s){size_t n=strlen(s);if(n<32||n>96)return false;for(;*s;s++)if(!((*s>='a'&&*s<='z')||(*s>='A'&&*s<='Z')||(*s>='0'&&*s<='9')||strchr("-_.~",*s)))return false;return true;}
inline bool hostname(const char* s){size_t n=strlen(s);if(n<1||n>95||s[0]=='.'||s[n-1]=='.')return false;for(;*s;s++)if(!((*s>='a'&&*s<='z')||(*s>='A'&&*s<='Z')||(*s>='0'&&*s<='9')||*s=='.'||*s=='-'))return false;return true;}
}
