#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "people_types.h"

namespace lift::net {
struct Config {
 bool wifi=false,autostart=false;
 uint8_t mode=0;
 uint32_t seed=0x20405;
 TrafficSettings traffic;
 char ssid[33]{},password[64]{},token[97]{},device[37]{};
};
inline bool uuid_valid(const char*s){
 if(strlen(s)!=36)return false;
 for(unsigned i=0;i<36;i++){
  if(i==8||i==13||i==18||i==23){if(s[i]!='-')return false;}
  else if(!((s[i]>='0'&&s[i]<='9')||(s[i]>='a'&&s[i]<='f')))return false;
 }return true;
}
inline bool token_valid(const char*s){
 size_t n=strlen(s);if(n<32||n>96)return false;
 for(;*s;s++)if(!((*s>='a'&&*s<='z')||(*s>='A'&&*s<='Z')||(*s>='0'&&*s<='9')||strchr("-_.~",*s)))return false;
 return true;
}
// UTF-8 bytes are preserved; CR/LF and other control bytes are never allowed in values.
inline bool parse_config(const char*input,size_t length,Config&result){
 if(!length||length>768||memchr(input,0,length))return false;
 Config c;char data[769];memcpy(data,input,length);data[length]=0;unsigned seen=0;
 char*line=data;bool first=true;unsigned version=0;
 while(line&&*line){
  char*next=strchr(line,'\n');if(next)*next++=0;size_t n=strlen(line);if(n&&line[n-1]=='\r')line[--n]=0;
  if(first){version=!strcmp(line,"ELENA-PICO/1")?1:!strcmp(line,"ELENA-PICO/2")?2:0;if(!version)return false;first=false;line=next;continue;}
  if(!*line){line=next;continue;}
  char*value=strchr(line,'=');if(!value)return false;*value++=0;
  for(const unsigned char*p=(const unsigned char*)value;*p;p++)if(*p<32||*p==127)return false;
  unsigned bit=0;
  if(!strcmp(line,"wifi")){bit=1;if(strcmp(value,"0")&&strcmp(value,"1"))return false;c.wifi=*value=='1';}
  else if(!strcmp(line,"ssid")){bit=2;if(strlen(value)>32)return false;strcpy(c.ssid,value);}
  else if(!strcmp(line,"password")){bit=4;if(strlen(value)>63)return false;strcpy(c.password,value);}
  else if(!strcmp(line,"token")){bit=8;if(strlen(value)>96)return false;strcpy(c.token,value);}
  else if(!strcmp(line,"device_id")){bit=128;if(strlen(value)>36)return false;strcpy(c.device,value);}
  else if(!strcmp(line,"mode")){bit=16;if(strlen(value)!=1||*value<'0'||*value>(version==2?'3':'2'))return false;c.mode=*value-'0';}
  else if(version==2&&!strcmp(line,"traffic_profile")){bit=256;if(strlen(value)!=1||*value<'0'||*value>'2')return false;c.traffic.profile=TrafficProfile(*value-'0');}
  else if(version==2&&!strcmp(line,"traffic_clock")){bit=512;if(strlen(value)!=1||*value<'0'||*value>'1')return false;c.traffic.clock=TrafficClock(*value-'0');}
  else if(version==2&&!strcmp(line,"traffic_intensity")){bit=1024;if(strlen(value)!=1||*value<'0'||*value>'2')return false;c.traffic.intensity=TrafficIntensity(*value-'0');}
  else if(!strcmp(line,"autostart")){bit=32;if(strcmp(value,"0")&&strcmp(value,"1"))return false;c.autostart=*value=='1';}
  else if(!strcmp(line,"seed")){
   bit=64;char*end=nullptr;if(!*value||strlen(value)>10)return false;
   for(const char*p=value;*p;p++)if(*p<'0'||*p>'9')return false;
   unsigned long long seed=strtoull(value,&end,10);if(*end||!seed||seed>0xffffffffu)return false;c.seed=(uint32_t)seed;
  }else return false;
  if(seen&bit)return false;seen|=bit;line=next;
 }
 if(first||seen!=(version==2?2047u:255u))return false;
 if(c.wifi&&(!*c.ssid||strlen(c.password)<8||!token_valid(c.token)||!uuid_valid(c.device)))return false;
 result=c;return true;
}
}
