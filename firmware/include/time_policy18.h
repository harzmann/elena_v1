#pragma once
#include "touch_core.h"
#include <cstring>
namespace time18 {
inline bool datedStamp(const char* s){
    if(!s||strlen(s)!=20||s[4]!='-'||s[7]!='-'||s[10]!='T'||s[13]!=':'||s[16]!=':'||s[19]!='Z')return false;
    for(int i=0;i<19;i++){if(i==4||i==7||i==10||i==13||i==16)continue;if(s[i]<'0'||s[i]>'9')return false;}
    auto two=[&](int i){return (s[i]-'0')*10+s[i+1]-'0';};
    touch08::Calendar c={two(0)*100+two(2),two(5),two(8),two(11),two(14),two(17),0};
    return touch08::epoch(c)!=0;
}
}
