#pragma once
#include <stdint.h>
struct Calendar {int y,m,d,h,mi,se;};
inline bool leap(int y){return y%4==0&&(y%100!=0||y%400==0);}
inline int mdays(int y,int m){static const int d[]={31,28,31,30,31,30,31,31,30,31,30,31};return d[m-1]+(m==2&&leap(y));}
inline bool valid(Calendar c){return c.y>=2000&&c.y<=2099&&c.m>=1&&c.m<=12&&c.d>=1&&c.d<=mdays(c.y,c.m)&&c.h>=0&&c.h<24&&c.mi>=0&&c.mi<60&&c.se>=0&&c.se<60;}
inline uint32_t to_epoch(Calendar c){uint32_t d=10957;for(int y=2000;y<c.y;y++)d+=365+leap(y);for(int m=1;m<c.m;m++)d+=mdays(c.y,m);return ((d+c.d-1)*24+c.h)*3600+c.mi*60+c.se;}
inline Calendar calendar(uint32_t t){Calendar c{};c.se=t%60;t/=60;c.mi=t%60;t/=60;c.h=t%24;t/=24;c.y=1970;while(t>=unsigned(365+leap(c.y))){t-=365+leap(c.y);++c.y;}c.m=1;while(t>=unsigned(mdays(c.y,c.m))){t-=mdays(c.y,c.m);++c.m;}c.d=t+1;return c;}
