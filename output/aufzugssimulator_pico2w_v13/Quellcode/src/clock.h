#pragma once
#include "hardware/i2c.h"
#include "board_profile.h"
#ifndef SIM_PICO2W_LCD
#include "hardware/rtc.h"
#endif
#include "pico/stdlib.h"
struct Calendar {int y,m,d,h,mi,se;};
inline bool leap(int y){return y%4==0&&(y%100!=0||y%400==0);}
inline int mdays(int y,int m){static const int d[]={31,28,31,30,31,30,31,31,30,31,30,31};return d[m-1]+(m==2&&leap(y));}
inline bool valid(Calendar c){return c.y>=2000&&c.y<=2099&&c.m>=1&&c.m<=12&&c.d>=1&&c.d<=mdays(c.y,c.m)&&c.h>=0&&c.h<24&&c.mi>=0&&c.mi<60&&c.se>=0&&c.se<60;}
inline uint32_t to_epoch(Calendar c){uint32_t d=10957;for(int y=2000;y<c.y;y++)d+=365+leap(y);for(int m=1;m<c.m;m++)d+=mdays(c.y,m);return ((d+c.d-1)*24+c.h)*3600+c.mi*60+c.se;}
inline Calendar calendar(uint32_t t){Calendar c{};c.se=t%60;t/=60;c.mi=t%60;t/=60;c.h=t%24;t/=24;c.y=1970;while(t>=unsigned(365+leap(c.y))){t-=365+leap(c.y);++c.y;}c.m=1;while(t>=unsigned(mdays(c.y,c.m))){t-=mdays(c.y,c.m);++c.m;}c.d=t+1;return c;}
inline void internal_clock(Calendar c){
#ifndef SIM_PICO2W_LCD
 datetime_t d={};d.year=c.y;d.month=c.m;d.day=c.d;d.hour=c.h;d.min=c.mi;d.sec=c.se;d.dotw=(to_epoch(c)/86400+4)%7;rtc_set_datetime(&d);
#else
 (void)c; // RP2350 has no RP2040 calendar RTC. DS3231 + monotonic anchor supply UTC.
#endif
}
class Ds3231 {
 uint32_t base=0;uint64_t anchor=0;
 bool read(uint8_t r,uint8_t*b,int n){return i2c_write_timeout_us(SIM_RTC_I2C,0x68,&r,1,true,2500)==1&&i2c_read_timeout_us(SIM_RTC_I2C,0x68,b,n,false,2500)==n;}
 bool write(uint8_t r,uint8_t*b,int n){uint8_t v[9];v[0]=r;for(int i=0;i<n;i++)v[i+1]=b[i];return i2c_write_timeout_us(SIM_RTC_I2C,0x68,v,n+1,false,2500)==n+1;}
 static int bcd(uint8_t n){if((n&15)>9||(n>>4)>9)return -100;return (n>>4)*10+(n&15);}
 static uint8_t enc(int n){return (n/10)*16+n%10;}
 bool decode(Calendar&c){uint8_t b[7];if(!read(0,b,7))return false;
  if((b[0]&128)||(b[1]&128)||(b[5]&128)||b[3]<1||b[3]>7)return false;
  c={2000+bcd(b[6]),bcd(b[5]),bcd(b[4]),0,bcd(b[1]),bcd(b[0])};
  if(b[2]&64){int h=bcd(b[2]&31);if(h<1||h>12)return false;c.h=h%12+((b[2]&32)?12:0);}else c.h=bcd(b[2]);
  return valid(c);
 }
public:
 bool ok=false;
 void init(){i2c_init(SIM_RTC_I2C,100000);gpio_set_function(SIM_RTC_SDA,GPIO_FUNC_I2C);gpio_set_function(SIM_RTC_SCL,GPIO_FUNC_I2C);gpio_pull_up(SIM_RTC_SDA);gpio_pull_up(SIM_RTC_SCL);
#ifndef SIM_PICO2W_LCD
 rtc_init();internal_clock({2000,1,1,0,0,0});
#endif
 refresh();}
 bool refresh(){Calendar c;uint8_t status;ok=read(0x0f,&status,1)&&!(status&128)&&decode(c);if(ok){base=to_epoch(c);anchor=time_us_64();internal_clock(c);}return ok;}
 uint32_t epoch()const{return ok?base+uint32_t((time_us_64()-anchor)/1000000):0;}
 bool set(uint32_t epoch){Calendar c=calendar(epoch);if(!valid(c))return false;
  uint8_t b[]={enc(c.se),enc(c.mi),enc(c.h),uint8_t((epoch/86400+4)%7+1),enc(c.d),enc(c.m),enc(c.y-2000)};
  uint8_t ctrl;if(!read(0x0e,&ctrl,1))return false;ctrl&=~128;
  if(!write(0x0e,&ctrl,1)||!write(0,b,7))return false;
  Calendar back;if(!decode(back)||to_epoch(back)<epoch||to_epoch(back)>epoch+1)return false;
  uint8_t status;if(!read(0x0f,&status,1))return false;status&=~128;
  return write(0x0f,&status,1)&&refresh();
 }
};
