#include "sip_lite.h"
#include <cstring>
#ifndef _WIN32
#define __declspec(x) __attribute__((visibility("default")))
#endif
#define API extern "C" __declspec(dllexport)
typedef void(*Hash11)(const char*,const char*,char*);
API void* sip11_new(Hash11 hash){auto* c=new lab::SipClient;c->configure("192.168.3.20","192.168.3.1",5070,5060,40000,42);c->standardProfile=true;c->allowIncoming=true;auto& a=c->account;
 a.enabled=true;a.registrar="pbx.example";a.domain="pbx.example";a.user="30";a.authUser="auth30";a.password="secret";a.target="40";a.localIP="192.168.3.20";a.contactIP=a.localIP;
 a.hash=[hash](const std::string& algorithm,const std::string& input){char out[65]={};hash(algorithm.c_str(),input.c_str(),out);return std::string(out);};a.start(0,"1234567890abcdef");return c;}
API void sip11_delete(void* p){delete (lab::SipClient*)p;}
API void sip11_tick(void* p,unsigned at){((lab::SipClient*)p)->tick(at);}
API void sip11_feed(void* p,const char* data,unsigned at){((lab::SipClient*)p)->receive(data,at);}
API int sip11_pop(void* p,char* out,int size){auto s=((lab::SipClient*)p)->pop();if((int)s.size()>=size)return -1;memcpy(out,s.c_str(),s.size()+1);return s.size();}
API int sip11_registered(void* p){return ((lab::SipClient*)p)->account.registered;}
API int sip11_dial(void* p,unsigned at){return ((lab::SipClient*)p)->dial(at);}
API void sip11_hangup(void* p,unsigned at){((lab::SipClient*)p)->hangup(at);}
API int sip11_state(void* p){return int(((lab::SipClient*)p)->state);}
API int sip11_rtp(void* p){return ((lab::SipClient*)p)->remoteRtp;}
API int sip11_stream(const char* s){return lab::sipStreamLength11(s);}

API void sip11_network(void* p,const char* local,const char* peer,const char* transport){auto& c=*(lab::SipClient*)p;unsigned port=std::string(transport)=="TLS"?5061:5060;c.configure(local,peer,5070,port,40000,std::string(transport)=="TLS"?4244:std::string(transport)=="TCP"?4243:4242);auto& a=c.account;a.registrar="asterisk";a.domain="asterisk";a.protocol=transport;a.localIP=local;a.contactIP=local;a.serverPort=port;a.start(0,std::string("1234567890abcdef")+transport);}
