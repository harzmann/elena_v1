#pragma once
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <ctype.h>
#include <stdlib.h>

namespace lift::net {
class JsonReceipt {
 const char*p;const char*end;bool seen=false,accepted_value=false;
 void ws(){while(p<end&&(*p==' '||*p=='\t'||*p=='\r'||*p=='\n'))++p;}
 bool string(const char*&start,size_t&length){
  if(p==end||*p++!='"')return false;start=p;
  while(p<end){unsigned char c=*p++;if(c=='"'){length=size_t(p-start-1);return true;}if(c<32)return false;
   if(c=='\\'){if(p==end)return false;char e=*p++;if(e=='u'){for(int i=0;i<4;i++)if(p==end||!isxdigit((unsigned char)*p++))return false;}else if(!strchr("\"\\/bfnrt",e))return false;}
  }return false;
 }
 bool literal(const char*s){size_t n=strlen(s);if(size_t(end-p)<n||memcmp(p,s,n))return false;p+=n;return true;}
 bool value(unsigned depth){
  ws();if(p==end||depth>6)return false;
  if(*p=='"'){const char*start;size_t length;return string(start,length);}
  if(*p=='{'||*p=='['){bool object=*p++=='{';char finish=object?'}':']';ws();if(p<end&&*p==finish){++p;return true;}
   while(p<end){if(object){const char*key;size_t length;if(!string(key,length))return false;ws();if(p==end||*p++!=':')return false;}
    if(!value(depth+1))return false;ws();if(p==end)return false;if(*p==finish){++p;return true;}if(*p++!=',')return false;ws();
   }return false;
  }
  if(*p=='t')return literal("true");if(*p=='f')return literal("false");if(*p=='n')return literal("null");
  const char*start=p;if(*p=='-')++p;if(p==end)return false;
  if(*p=='0')++p;else{if(*p<'1'||*p>'9')return false;while(p<end&&isdigit((unsigned char)*p))++p;}
  if(p<end&&*p=='.'){++p;if(p==end||!isdigit((unsigned char)*p))return false;while(p<end&&isdigit((unsigned char)*p))++p;}
  if(p<end&&(*p=='e'||*p=='E')){++p;if(p<end&&(*p=='+'||*p=='-'))++p;if(p==end||!isdigit((unsigned char)*p))return false;while(p<end&&isdigit((unsigned char)*p))++p;}
  return p>start;
 }
public:
 JsonReceipt(const char*data,size_t size):p(data),end(data+size){}
 bool accepted(){
  ws();if(p==end||*p++!='{')return false;ws();if(p<end&&*p=='}')return false;
  while(p<end){
   const char*key;size_t length;if(!string(key,length))return false;ws();if(p==end||*p++!=':')return false;ws();
   if(length==8&&!memcmp(key,"accepted",8)){
    if(seen)return false;seen=true;if(!literal("true"))return false;accepted_value=true;
   }else if(!value(1))return false;
   ws();if(p==end)return false;if(*p=='}'){++p;ws();return p==end&&seen&&accepted_value;}
   if(*p++!=',')return false;ws();
  }return false;
 }
};
// Bounded response; only an explicit successful application receipt removes a queued sample.
class Receipt {
 char data[2049]{};size_t used=0;bool bad=false;
 static bool lower_equal(const char*a,const char*b,size_t n){for(size_t i=0;i<n;i++)if(tolower((unsigned char)a[i])!=tolower((unsigned char)b[i]))return false;return true;}
public:
 void reset(){used=0;bad=false;data[0]=0;}
 bool feed(const void*p,size_t n){if(used+n>2048){bad=true;return false;}memcpy(data+used,p,n);used+=n;data[used]=0;return true;}
 int status()const{int code=0;if(sscanf(data,"HTTP/1.1 %d",&code)!=1&&sscanf(data,"HTTP/1.0 %d",&code)!=1)return 0;return code;}
 bool complete()const{
  if(bad)return false;const char*end=strstr(data,"\r\n\r\n");if(!end)return false;
  long length=-1;
  for(const char*p=strstr(data,"\r\n");p&&p<end;){p+=2;const char*line_end=strstr(p,"\r\n");if(!line_end)break;
   if(line_end-p>=15&&lower_equal(p,"Content-Length:",15)){
    if(length>=0)return false;char*tail=nullptr;length=strtol(p+15,&tail,10);if(length<0||length>512||tail!=line_end)return false;
   }
   if(line_end-p>=18&&lower_equal(p,"Transfer-Encoding:",18))return false;
   p=line_end;
  }
  return length>=0&&used==size_t(end+4-data)+size_t(length);
 }
 bool accepted()const{
  if(status()!=200||!complete())return false;
  const char*body=strstr(data,"\r\n\r\n")+4;
  return JsonReceipt(body,used-size_t(body-data)).accepted();
 }
 bool can_reuse()const{
  if(!complete()||strncmp(data,"HTTP/1.1 ",9))return false;
  const char*end=strstr(data,"\r\n\r\n");
  for(const char*p=strstr(data,"\r\n");p&&p<end;){
   p+=2;const char*line_end=strstr(p,"\r\n");if(!line_end)break;
   if(line_end-p>=11&&lower_equal(p,"Connection:",11)){
    const char*token=p+11;
    while(token<line_end){
     const char*finish=token;while(finish<line_end&&*finish!=',')++finish;
     const char*start=token;while(start<finish&&(*start==' '||*start=='\t'))++start;
     const char*trimmed=finish;while(trimmed>start&&(trimmed[-1]==' '||trimmed[-1]=='\t'))--trimmed;
     if(trimmed-start==5&&lower_equal(start,"close",5))return false;
     token=finish<line_end?finish+1:line_end;
    }
   }
   p=line_end;
  }
  return true;
 }
};
}
