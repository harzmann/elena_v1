#pragma once
#include "calendar.h"
#include <string.h>
#include <stdio.h>
// Nonce/version handshake adapted from Tiny DLTNG firmware/app/usb_time.py.
class LiftTimeProtocol {
 char token[33]{};uint64_t issued=0;bool pending=false;
 static bool hex(char c){return(c>='0'&&c<='9')||(c>='a'&&c<='f')||(c>='A'&&c<='F');}
public:
 void reset(){pending=false;token[0]=0;}
 template<class Setter> bool process(const char*line,uint64_t ms,char*reply,unsigned size,Setter set){
  if(strncmp(line,"LIFT-TIME",9))return false;
  if(!strncmp(line,"LIFT-TIME? ",11)){
   const char*t=line+11;unsigned n=strlen(t);bool ok=n>=8&&n<=32;
   for(unsigned i=0;ok&&i<n;i++)ok=hex(t[i]);
   if(ok){memcpy(token,t,n+1);issued=ms;pending=true;snprintf(reply,size,"LIFT-TIME READY %s V1",token);}
   else{reset();snprintf(reply,size,"LIFT-TIME ERR");}return true;
  }
  char nonce[33]{},stamp[21]{},extra=0;bool ok=sscanf(line,"LIFT-TIME %32s %20s %c",nonce,stamp,&extra)==2;
  ok=ok&&pending&&!strcmp(token,nonce)&&ms-issued<=5000&&strlen(stamp)==20;
  ok=ok&&stamp[4]=='-'&&stamp[7]=='-'&&stamp[10]=='T'&&stamp[13]==':'&&stamp[16]==':'&&stamp[19]=='Z';
  int digits[14]{},count=0;
  for(int i=0;ok&&i<19;i++){if(i==4||i==7||i==10||i==13||i==16)continue;if(stamp[i]<'0'||stamp[i]>'9')ok=false;else digits[count++]=stamp[i]-'0';}
  Calendar c{};if(ok){c={digits[0]*1000+digits[1]*100+digits[2]*10+digits[3],digits[4]*10+digits[5],digits[6]*10+digits[7],digits[8]*10+digits[9],digits[10]*10+digits[11],digits[12]*10+digits[13]};ok=valid(c);}
  pending=false;if(ok)ok=set(to_epoch(c));
  if(ok)snprintf(reply,size,"LIFT-TIME OK %s %s",nonce,stamp);else snprintf(reply,size,"LIFT-TIME ERR %s",nonce);
  return true;
 }
};
