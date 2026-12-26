#pragma once
#include <NetworkClient.h>
#include <NetworkClientSecure.h>
#include <WiFiUdp.h>
#include <mbedtls/md5.h>
#include <mbedtls/sha256.h>
#include "voice_queue11.h"
#include "device_config.h"
#include "sip_lite.h"
#include "media_qos24.h"
namespace sipnet11 {
inline device::Config config;inline voice11::Queues io;
inline uint32_t signalingIP=0,advertisedIP=0;inline uint16_t advertisedSip=0,advertisedRtp=0;
inline std::atomic<uint32_t> mediaIP{0};inline std::atomic<uint16_t> mediaPort{0};inline std::atomic<int> phase{0};
inline std::atomic<int> rtpPriority{-1},sipPriority{-1};
inline std::string hash(const std::string& algorithm,const std::string& input){
    uint8_t bytes[32];size_t n=algorithm=="SHA-256"?32:16;
    int result=n==32?mbedtls_sha256((const uint8_t*)input.data(),input.size(),bytes,0):mbedtls_md5((const uint8_t*)input.data(),input.size(),bytes);
    if(result)return {};const char* hex="0123456789abcdef";std::string out;for(size_t i=0;i<n;i++){out+=hex[bytes[i]>>4];out+=hex[bytes[i]&15];}return out;
}
inline bool destination(std::string uri,std::string& host,uint16_t& port){
    if(uri.rfind("sips:",0)==0){port=5061;uri.erase(0,5);}else if(uri.rfind("sip:",0)==0)uri.erase(0,4);
    auto at=uri.find('@');if(at!=uri.npos)uri.erase(0,at+1);uri=uri.substr(0,uri.find_first_of(";>?"));
    auto colon=uri.find(':');if(colon!=uri.npos){auto digits=uri.substr(colon+1);if(digits.empty()||digits.find_first_not_of("0123456789")!=digits.npos)return false;unsigned value=strtoul(digits.c_str(),nullptr,10);if(!value||value>65535)return false;port=value;uri.resize(colon);}
    if(uri.empty()||uri.size()>95||uri.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-")!=uri.npos)return false;host=uri;return true;
}
inline bool stun(WiFiUDP& udp,const IPAddress& server,uint16_t port,IPAddress& mapped,uint16_t& mappedPort){
    uint8_t request[20]={0,1,0,0,0x21,0x12,0xa4,0x42};esp_fill_random(request+8,12);uint8_t data[768];
    for(int attempt=0;attempt<3;attempt++){
        udp.beginPacket(server,port);udp.write(request,sizeof(request));udp.endPacket();uint32_t started=millis();
        while(millis()-started<700){int n=udp.parsePacket();if(n>0){
            if(n>int(sizeof(data))||udp.remoteIP()!=server||udp.remotePort()!=port){while(udp.available())udp.read();continue;}
            if(udp.read(data,n)!=n||n<20||data[0]!=1||data[1]!=1||memcmp(data+4,request+4,16))continue;
            unsigned length=(unsigned(data[2])<<8)|data[3];if(length+20!=unsigned(n))continue;
            for(unsigned at=20;at+4<=unsigned(n);){unsigned type=(unsigned(data[at])<<8)|data[at+1],size=(unsigned(data[at+2])<<8)|data[at+3];at+=4;if(at+size>unsigned(n))break;
                if(type==0x20&&size==8&&data[at+1]==1){uint16_t p=((unsigned(data[at+2])<<8)|data[at+3])^0x2112;IPAddress ip(data[at+4]^0x21,data[at+5]^0x12,data[at+6]^0xa4,data[at+7]^0x42);if(ip[0]&&ip[0]<224&&p){mapped=ip;mappedPort=p;return true;}}
                at+=(size+3)&~3u;
            }
        }vTaskDelay(1);}
    }return false;
}
inline bool sendSIP(const std::string& data,const std::string& hop){
    if(!io.ready)return false;auto* p=voice11::packet(1,0,data.data(),data.size());if(!p)return false;
    if(hop.size()>=sizeof(p->host)){free(p);return false;}strlcpy(p->host,hop.c_str(),sizeof(p->host));return io.push(io.txSip,p,false);
}
inline void task(void*){
    unsigned backoff=1;std::map<std::string,IPAddress> cache;
    for(;;){
        io.ready=false;io.clear();phase=1;mediaIP=0;mediaPort=0;
        while(WiFi.status()!=WL_CONNECTED||!uint32_t(WiFi.localIP())||(config.sip_transport==2&&time(nullptr)<1700000000))vTaskDelay(pdMS_TO_TICKS(200));
        const char* peerHost=config.sip_proxy[0]?config.sip_proxy:config.sip_registrar;
        uint16_t peerPort=config.sip_proxy[0]?config.sip_proxy_port:config.sip_server_port;
        IPAddress peer;bool ok=WiFi.hostByName(peerHost,peer)==1;WiFiUDP sip,rtp;NetworkClient plain;NetworkClientSecure secure;NetworkClient* stream=nullptr;
        if(ok){ok=rtp.begin(config.rtp_port);if(ok)rtpPriority=media24::prioritizeDatagramPort(config.rtp_port);}IPAddress mapped=WiFi.localIP();uint16_t sipPort=config.sip_port,rtpPort=config.rtp_port;
        if(ok&&config.sip_transport==0){ok=sip.begin(config.sip_port);
            if(ok)sipPriority=media24::prioritizeDatagramPort(config.sip_port);
            if(ok&&config.sip_stun[0]){IPAddress server;ok=WiFi.hostByName(config.sip_stun,server)==1;
                IPAddress sipMap,rtpMap;if(ok)ok=stun(sip,server,config.sip_stun_port,sipMap,sipPort)&&stun(rtp,server,config.sip_stun_port,rtpMap,rtpPort)&&sipMap==rtpMap;if(ok)mapped=sipMap;}
        }else if(ok){
            stream=config.sip_transport==2?static_cast<NetworkClient*>(&secure):&plain;stream->setTimeout(2000);
            if(config.sip_transport==2){secure.setCACert(config.sip_tls_ca);secure.setHandshakeTimeout(5);}
            ok=stream->connect(peerHost,peerPort,5000);if(ok){sipPriority=media24::prioritizeSocket(stream->fd());stream->setNoDelay(true);}
        }
        if(ok){
            signalingIP=uint32_t(peer);advertisedIP=uint32_t(mapped);advertisedSip=sipPort;advertisedRtp=rtpPort;io.generation++;io.ready=true;phase=2;backoff=1;cache.clear();cache[peerHost]=peer;
            std::string input;uint32_t lastKeepalive=millis();std::vector<std::pair<IPAddress,uint16_t>> allowed={{peer,peerPort}};
            while(ok&&io.ready&&WiFi.status()==WL_CONNECTED&&(config.sip_transport==0||stream->connected())){
                if(config.sip_transport==0){
                    for(int i=0;i<8;i++){int n=sip.parsePacket();if(n<=0)break;
                        bool trusted=false;for(auto& source:allowed)if(source.first==sip.remoteIP()&&source.second==sip.remotePort())trusted=true;
                        if(n>8192||!trusted){while(sip.available())sip.read();continue;}
                        uint8_t* b=(uint8_t*)heap_caps_malloc(n,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
                        if(!b){ok=false;break;}int count=sip.read(b,n);if(count==n)io.push(io.rxSip,voice11::packet(1,sip.remotePort(),b,n),false);free(b);
                    }
                }else{
                    uint8_t bytes[1024];if(stream->available()){int n=stream->read(bytes,std::min(int(sizeof(bytes)),stream->available()));if(n>0)input.append((char*)bytes,n);}
                    while(input.rfind("\r\n",0)==0)input.erase(0,2);
                    for(int i=0;i<8&&!input.empty();i++){int n=lab::sipStreamLength11(input);if(n<0){ok=false;break;}if(!n)break;io.push(io.rxSip,voice11::packet(1,peerPort,input.data(),n),false);input.erase(0,n);}
                    if(millis()-lastKeepalive>=15000){lastKeepalive=millis();ok=stream->write((const uint8_t*)"\r\n",2)==2;}
                }
                for(int i=0;i<12;i++){int n=rtp.parsePacket();if(n<=0)break;
                    if(n>1500||uint32_t(rtp.remoteIP())!=mediaIP.load()||rtp.remotePort()!=mediaPort.load()){while(rtp.available())rtp.read();continue;}
                    uint8_t bytes[1500];if(rtp.read(bytes,n)==n)io.push(io.rxRtp,voice11::packet(2,rtp.remotePort(),bytes,n),true);
                }
                auto* p=io.take(io.txSip);
                if(p){
                    if(config.sip_transport==0){std::string host;uint16_t port=peerPort;IPAddress ip;
                        ok=destination(p->host,host,port);if(ok){auto found=cache.find(host);if(found!=cache.end())ip=found->second;else{ok=WiFi.hostByName(host.c_str(),ip)==1;if(ok&&cache.size()<16)cache[host]=ip;}}
                        if(ok){bool known=false;for(auto& source:allowed)if(source.first==ip&&source.second==port)known=true;if(!known&&allowed.size()<16)allowed.push_back({ip,port});sip.beginPacket(ip,port);sip.write(p->data,p->size);ok=sip.endPacket()==1;}
                    }else ok=stream->write(p->data,p->size)==p->size;
                    free(p);
                }
                p=io.take(io.txRtp);if(p){if(millis()-p->at<160&&mediaIP.load()&&mediaPort.load()){rtp.beginPacket(IPAddress(mediaIP.load()),mediaPort.load());rtp.write(p->data,p->size);rtp.endPacket();}free(p);}
                vTaskDelay(1);
            }
        }
        io.ready=false;phase=3;io.clear();sip.stop();rtp.stop();if(stream)stream->stop();vTaskDelay(pdMS_TO_TICKS(backoff*1000+(esp_random()%500)));backoff=std::min(60u,backoff*2);
    }
}
inline void begin(const device::Config& c){config=c;if(c.sip_profile==3){io.begin();xTaskCreatePinnedToCore(task,"sip_network",16384,nullptr,3,nullptr,0);}}
}
