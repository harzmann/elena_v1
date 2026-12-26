#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <WiFi.h>
#include "lab_core.h"
#include "network_policy10.h"
#ifndef NODE_ROLE
#define NODE_ROLE 0
#endif

namespace device {
inline const char* roleName(){return NODE_ROLE==0?"ZENTRALE":NODE_ROLE==1?"FAHRKORB":"MASCHINENRAUM";}
inline const char* version(){
#ifdef ELENA_STATION_TIMELINE106
    return "0.11.30-timeline107";
#endif
#ifdef LAB_DUPLEX_V09
#if NODE_ROLE == 0 || defined(ELENA_DIRECT_CABIN98)
#ifdef ELENA_DIRECT_CABIN98
    return "0.12.0-direct98";
#else
    return "0.11.35";
#endif
#else
#if defined(ELENA_STATION_PCMA101)
    return "0.11.28-pcma101";
#elif defined(ELENA_SEQUENCE_AUDIT99)
    return "0.11.27-seq99";
#else
    return "0.11.27";
#endif
#endif
#elif defined(LAB_TOUCH_V08)
    return "0.8.2";
#else
    return "0.7.0";
#endif
}
inline const char* boardName(){
#ifdef LAB_TOUCH_V08
    return NODE_ROLE==0?"Waveshare ESP32-S3-Touch-LCD-4.3B":"Waveshare ESP32-S3-Touch-AMOLED-1.32";
#else
    return "ESP32-S3 N16R8 Einzelmodule V0.7";
#endif
}
inline const char* nvsName(){
#ifdef LAB_DUPLEX_V09
    return "notruf-v11";
#elif defined(LAB_TOUCH_V08)
    return "notruf-v08";
#else
    return "notruf-v07";
#endif
}
struct Config {
    uint32_t magic;uint8_t role;char ssid[33],wifi_password[65],central_ip[16],pc_ip[16],link_key[65],p100_id[9];
    uint16_t sip_port,pc_sip_port,rtp_port,station_port,tone_ms,gap_ms,max_call_s,test_interval_min;
    uint8_t lcd_addr,mic_slot,sender_start,mirror_io;float mic_gain,speaker_gain;
#ifdef LAB_TOUCH_V08
    uint8_t touch_transform;
#endif
#ifdef LAB_DUPLEX_V09
    uint8_t duplex_mode,aec_enabled;uint16_t aec_ref_lead_ms;
    uint8_t sip_profile; // 0: unchanged laboratory profile; 1: standard SIP over site VPN
#endif
    uint8_t ip_mode; // 0 DHCP, 1 static; DHCP is deliberately not a fallback.
    char static_ip[16],netmask[16],gateway[16],dns[16];
    uint8_t simulator_enabled,simulator_mode,simulator_autostart,elena_enabled;
    uint16_t elena_interval_s;
    char elena_host[96],elena_device_id[37],elena_token[97];
    char sip_registrar[96],sip_domain[96],sip_user[65],sip_auth_user[65],sip_password[97],sip_target[192],sip_proxy[96],sip_stun[96];
    char sip_tls_ca[4096];
    uint16_t sip_server_port,sip_proxy_port,sip_register_s,sip_stun_port;
    uint8_t sip_transport,sip_p100; // UDP, TCP, TLS; P100 or plain voice
    uint32_t crc;
};
inline Config defaults(){
    Config c;memset(&c,0,sizeof(c));c.magic=0x4E370701;
#ifdef LAB_TOUCH_V08
    c.magic=0x4E380801;
#endif
#ifdef LAB_DUPLEX_V09
    c.magic=0x4E3B1101;c.duplex_mode=0;c.aec_enabled=1;c.aec_ref_lead_ms=20;c.sip_profile=0;
#endif
    c.role=NODE_ROLE;
#ifdef LAB_TOUCH_V08
    c.touch_transform=NODE_ROLE==0?0:6;
#endif
    strcpy(c.static_ip,network10::defaultIP(NODE_ROLE));strcpy(c.netmask,"255.255.255.0");strcpy(c.gateway,"0.0.0.0");strcpy(c.dns,"0.0.0.0");
    strcpy(c.central_ip,"192.168.77.1");strcpy(c.elena_host,"elena.fleeton.info");c.elena_interval_s=10;c.sip_server_port=5060;c.sip_proxy_port=5060;c.sip_register_s=300;c.sip_stun_port=3478;c.sip_p100=1;
    strcpy(c.p100_id,"12345678");c.sip_port=5070;c.pc_sip_port=5080;c.rtp_port=40000;c.station_port=42000;c.tone_ms=c.gap_ms=100;c.max_call_s=180;c.lcd_addr=0x27;c.mirror_io=1;c.mic_gain=2;c.speaker_gain=.15;return c;
}
inline bool ipv4(const char* s){IPAddress ip;if(!ip.fromString(s))return false;return ip[0]!=0&&ip[0]<224&&uint32_t(ip)!=0xffffffffu;}
inline bool hexKey(const char* s){if(strlen(s)!=64)return false;for(int i=0;i<64;i++)if(!isxdigit((unsigned char)s[i]))return false;return true;}
inline bool wifiConfigured(const Config& c){return c.ssid[0]&&c.wifi_password[0];}
inline bool configured(const Config& c){return wifiConfigured(c)&&hexKey(c.link_key)&&(NODE_ROLE==0||ipv4(c.central_ip));}
inline void load(Config& c){
    c=defaults();Preferences p;Config loaded={};bool ok=false;
    if(p.begin(nvsName(),true)){ok=p.getBytesLength("config")==sizeof(loaded)&&p.getBytes("config",&loaded,sizeof(loaded))==sizeof(loaded);p.end();}
    if(ok&&loaded.magic==c.magic&&loaded.role==NODE_ROLE&&loaded.crc==lab::crc32(&loaded,offsetof(Config,crc))){c=loaded;return;}
#ifdef LAB_DUPLEX_V09
    struct LegacyV10 {
    uint32_t magic;uint8_t role;char ssid[33],wifi_password[65],central_ip[16],pc_ip[16],link_key[65],p100_id[9];
    uint16_t sip_port,pc_sip_port,rtp_port,station_port,tone_ms,gap_ms,max_call_s,test_interval_min;
    uint8_t lcd_addr,mic_slot,sender_start,mirror_io;float mic_gain,speaker_gain;
#ifdef LAB_TOUCH_V08
    uint8_t touch_transform;
#endif
#ifdef LAB_DUPLEX_V09
    uint8_t duplex_mode,aec_enabled;uint16_t aec_ref_lead_ms;
    uint8_t sip_profile; // 0: unchanged laboratory profile; 1: standard SIP over site VPN
#endif
    uint8_t ip_mode; // 0 DHCP, 1 static; DHCP is deliberately not a fallback.
    char static_ip[16],netmask[16],gateway[16],dns[16];
    uint8_t simulator_enabled,simulator_mode,simulator_autostart,elena_enabled;
    uint16_t elena_interval_s;
    char elena_host[96],elena_device_id[37],elena_token[97];
    uint32_t crc;
};
    LegacyV10 old10={};
    if(p.begin("notruf-v10",true)){
        bool valid=p.getBytesLength("config")==sizeof(old10)&&p.getBytes("config",&old10,sizeof(old10))==sizeof(old10);p.end();
        if(valid&&old10.magic==0x4E3A1001&&old10.role==NODE_ROLE&&old10.crc==lab::crc32(&old10,offsetof(LegacyV10,crc))){
            memcpy(&c,&old10,offsetof(LegacyV10,crc));c.magic=0x4E3B1101;return;
        }
    }
    struct LegacyV0910 {
        uint32_t magic;uint8_t role;char ssid[33],wifi_password[65],central_ip[16],pc_ip[16],link_key[65],p100_id[9];
        uint16_t sip_port,pc_sip_port,rtp_port,station_port,tone_ms,gap_ms,max_call_s,test_interval_min;
        uint8_t lcd_addr,mic_slot,sender_start,mirror_io;float mic_gain,speaker_gain;uint8_t touch_transform;
        uint8_t duplex_mode,aec_enabled;uint16_t aec_ref_lead_ms;uint8_t sip_profile;uint32_t crc;
    } old0910={};
    if(p.begin("notruf-v09",true)){
        bool valid=p.getBytesLength("config")==sizeof(old0910)&&p.getBytes("config",&old0910,sizeof(old0910))==sizeof(old0910);p.end();
        if(valid&&old0910.magic==0x4E391001&&old0910.role==NODE_ROLE&&old0910.crc==lab::crc32(&old0910,offsetof(LegacyV0910,crc))){
            memcpy(&c,&old0910,offsetof(LegacyV0910,sip_profile)+sizeof(old0910.sip_profile));c.magic=0x4E3B1101;return;
        }
    }
    struct LegacyV09 {
        uint32_t magic;uint8_t role;char ssid[33],wifi_password[65],central_ip[16],pc_ip[16],link_key[65],p100_id[9];
        uint16_t sip_port,pc_sip_port,rtp_port,station_port,tone_ms,gap_ms,max_call_s,test_interval_min;
        uint8_t lcd_addr,mic_slot,sender_start,mirror_io;float mic_gain,speaker_gain;uint8_t touch_transform;
        uint8_t duplex_mode,aec_enabled;uint16_t aec_ref_lead_ms;uint32_t crc;
    } old09={};
    if(p.begin("notruf-v09",true)){
        bool valid=p.getBytesLength("config")==sizeof(old09)&&p.getBytes("config",&old09,sizeof(old09))==sizeof(old09);p.end();
        if(valid&&old09.magic==0x4E390900&&old09.role==NODE_ROLE&&old09.crc==lab::crc32(&old09,offsetof(LegacyV09,crc))){
            memcpy(&c,&old09,offsetof(LegacyV09,aec_ref_lead_ms)+sizeof(old09.aec_ref_lead_ms));
            c.magic=0x4E3B1101;c.sip_profile=0;return;
        }
    }
    struct Legacy {
        uint32_t magic;uint8_t role;char ssid[33],wifi_password[65],central_ip[16],pc_ip[16],link_key[65],p100_id[9];
        uint16_t sip_port,pc_sip_port,rtp_port,station_port,tone_ms,gap_ms,max_call_s,test_interval_min;
        uint8_t lcd_addr,mic_slot,sender_start,mirror_io;float mic_gain,speaker_gain;uint8_t touch_transform;uint32_t crc;
    } old={};
    if(p.begin("notruf-v08",true)){
        bool valid=p.getBytesLength("config")==sizeof(old)&&p.getBytes("config",&old,sizeof(old))==sizeof(old);p.end();
        if(valid&&old.magic==0x4E380801&&old.role==NODE_ROLE&&old.crc==lab::crc32(&old,offsetof(Legacy,crc))){
            memcpy(&c,&old,offsetof(Legacy,touch_transform)+1);c.magic=0x4E3B1101;c.duplex_mode=0;c.aec_enabled=1;c.aec_ref_lead_ms=20;c.sip_profile=0;
        }
    }
#endif
}
inline bool save(Config c){
    c.crc=lab::crc32(&c,offsetof(Config,crc));Preferences p;if(!p.begin(nvsName(),false))return false;size_t n=p.putBytes("config",&c,sizeof(c));p.end();return n==sizeof(c);
}
inline void publicConfig(const Config& c,JsonObject o){
    o["role"]=roleName();o["board"]=boardName();
    o["ip_mode"]=c.ip_mode?"static":"dhcp";o["static_ip"]=c.static_ip;o["netmask"]=c.netmask;o["gateway"]=c.gateway;o["dns"]=c.dns;
#if NODE_ROLE == 0 || defined(ELENA_DIRECT_CABIN98)
    o["simulator_enabled"]=bool(c.simulator_enabled);o["simulator_mode"]=c.simulator_mode;o["simulator_autostart"]=bool(c.simulator_autostart);
    o["elena_enabled"]=bool(c.elena_enabled);o["elena_interval_s"]=c.elena_interval_s;o["elena_host"]=c.elena_host;o["elena_device_id"]=c.elena_device_id;o["elena_token_set"]=bool(c.elena_token[0]);
#endif
#ifdef LAB_TOUCH_V08
    o["touch_transform"]=c.touch_transform;
#endif
#ifdef LAB_DUPLEX_V09
    o["duplex_mode"]=c.duplex_mode?"full":"half";o["aec_enabled"]=bool(c.aec_enabled);o["aec_ref_lead_ms"]=c.aec_ref_lead_ms;
    o["sip_profile"]=c.sip_profile==3?"sip_account":c.sip_profile==2?"elena_cloud":c.sip_profile==1?"standard_vpn":"lab_v09";
#if NODE_ROLE == 0 || defined(ELENA_DIRECT_CABIN98)
    o["sip_registrar"]=c.sip_registrar;o["sip_domain"]=c.sip_domain;o["sip_user"]=c.sip_user;o["sip_auth_user"]=c.sip_auth_user;o["sip_password_set"]=bool(c.sip_password[0]);
    o["sip_p100"]=bool(c.sip_p100);o["sip_target"]=c.sip_target;o["sip_proxy"]=c.sip_proxy;o["sip_stun"]=c.sip_stun;o["sip_tls_ca_set"]=bool(c.sip_tls_ca[0]);
    o["sip_server_port"]=c.sip_server_port;o["sip_proxy_port"]=c.sip_proxy_port;o["sip_register_s"]=c.sip_register_s;o["sip_stun_port"]=c.sip_stun_port;
    o["sip_transport"]=c.sip_transport==2?"tls":c.sip_transport==1?"tcp":"udp";
#endif
#endif
    o["ssid"]=c.ssid;o["wifi_password_set"]=bool(c.wifi_password[0]);o["central_ip"]=c.central_ip;o["pc_ip"]=c.pc_ip;o["link_key_set"]=bool(c.link_key[0]);o["p100_id"]=c.p100_id;
    o["sip_port"]=c.sip_port;o["pc_sip_port"]=c.pc_sip_port;o["rtp_port"]=c.rtp_port;o["station_port"]=c.station_port;o["tone_ms"]=c.tone_ms;o["gap_ms"]=c.gap_ms;o["max_call_s"]=c.max_call_s;o["test_interval_min"]=c.test_interval_min;
    o["lcd_addr"]=c.lcd_addr;o["mic_slot"]=c.mic_slot;o["sender_start"]=bool(c.sender_start);o["mirror_io"]=bool(c.mirror_io);o["mic_gain"]=c.mic_gain;o["speaker_gain"]=c.speaker_gain;
}
inline bool patch(const Config& old,JsonObjectConst obj,Config& c,String& error){
    c=old;
    auto str=[&](JsonVariantConst v,char* p,size_t cap)->bool{if(!v.is<const char*>())return false;const char* s=v.as<const char*>();if(strlen(s)>=cap||strchr(s,'\r')||strchr(s,'\n'))return false;strlcpy(p,s,cap);return true;};
    for(JsonPairConst kv:obj){
        String k=kv.key().c_str();auto v=kv.value();bool ok=true;
        if(k=="ssid")ok=str(v,c.ssid,sizeof(c.ssid));
        else if(k=="ip_mode"){ok=v.is<const char*>()&&(String(v.as<const char*>())=="dhcp"||String(v.as<const char*>())=="static");if(ok)c.ip_mode=String(v.as<const char*>())=="static";}
        else if(k=="static_ip")ok=str(v,c.static_ip,sizeof(c.static_ip));
        else if(k=="netmask")ok=str(v,c.netmask,sizeof(c.netmask));
        else if(k=="gateway")ok=str(v,c.gateway,sizeof(c.gateway));
        else if(k=="dns")ok=str(v,c.dns,sizeof(c.dns));
#if NODE_ROLE == 0 || defined(ELENA_DIRECT_CABIN98)
        else if(k=="sip_p100"){ok=v.is<bool>();if(ok)c.sip_p100=v.as<bool>();}
        else if(k=="sip_registrar")ok=str(v,c.sip_registrar,sizeof(c.sip_registrar));
        else if(k=="sip_domain")ok=str(v,c.sip_domain,sizeof(c.sip_domain));
        else if(k=="sip_user")ok=str(v,c.sip_user,sizeof(c.sip_user));
        else if(k=="sip_auth_user")ok=str(v,c.sip_auth_user,sizeof(c.sip_auth_user));
        else if(k=="sip_password")ok=str(v,c.sip_password,sizeof(c.sip_password));
        else if(k=="sip_target")ok=str(v,c.sip_target,sizeof(c.sip_target));
        else if(k=="sip_proxy")ok=str(v,c.sip_proxy,sizeof(c.sip_proxy));
        else if(k=="sip_stun")ok=str(v,c.sip_stun,sizeof(c.sip_stun));
        else if(k=="sip_tls_ca"){
            ok=v.is<const char*>()&&strlen(v.as<const char*>())<sizeof(c.sip_tls_ca);
            if(ok)strlcpy(c.sip_tls_ca,v.as<const char*>(),sizeof(c.sip_tls_ca));
        }
        else if(k=="sip_transport"){
            String t=v.is<const char*>()?v.as<const char*>():"";ok=t=="udp"||t=="tcp"||t=="tls";if(ok)c.sip_transport=t=="tls"?2:t=="tcp"?1:0;
        }
        else if(k=="sip_server_port"||k=="sip_proxy_port"||k=="sip_register_s"||k=="sip_stun_port"){
            ok=v.is<int>()&&v.as<int>()>=1&&v.as<int>()<=65535;
            if(ok){int n=v.as<int>();if(k=="sip_server_port")c.sip_server_port=n;else if(k=="sip_proxy_port")c.sip_proxy_port=n;else if(k=="sip_stun_port")c.sip_stun_port=n;else {ok=n>=60&&n<=3600;c.sip_register_s=n;}}
        }
        else if(k=="elena_host")ok=str(v,c.elena_host,sizeof(c.elena_host));
        else if(k=="elena_device_id")ok=str(v,c.elena_device_id,sizeof(c.elena_device_id));
        else if(k=="elena_token")ok=str(v,c.elena_token,sizeof(c.elena_token));
        else if(k=="elena_enabled"||k=="simulator_enabled"||k=="simulator_autostart"){
            ok=v.is<bool>();if(ok){if(k=="elena_enabled")c.elena_enabled=v.as<bool>();else if(k=="simulator_enabled")c.simulator_enabled=v.as<bool>();else c.simulator_autostart=v.as<bool>();}
        }
        else if(k=="simulator_mode"){ok=v.is<int>()&&v.as<int>()>=0&&v.as<int>()<=2;if(ok)c.simulator_mode=v.as<int>();}
        else if(k=="elena_interval_s"){ok=v.is<int>()&&v.as<int>()>=1&&v.as<int>()<=3600;if(ok)c.elena_interval_s=v.as<int>();}
#endif
        else if(k=="wifi_password")ok=str(v,c.wifi_password,sizeof(c.wifi_password));
        else if(k=="central_ip")ok=str(v,c.central_ip,sizeof(c.central_ip));
        else if(k=="pc_ip")ok=str(v,c.pc_ip,sizeof(c.pc_ip));
        else if(k=="link_key")ok=str(v,c.link_key,sizeof(c.link_key));
        else if(k=="p100_id")ok=str(v,c.p100_id,sizeof(c.p100_id));
        else if(k=="sip_port"||k=="pc_sip_port"||k=="rtp_port"||k=="station_port"||k=="tone_ms"||k=="gap_ms"||k=="max_call_s"||k=="test_interval_min"||k=="lcd_addr"||k=="mic_slot"){
            ok=v.is<int>()&&v.as<int>()>=0&&v.as<int>()<=65535;int n=v.as<int>();
            if(k=="sip_port")c.sip_port=n;else if(k=="pc_sip_port")c.pc_sip_port=n;else if(k=="rtp_port")c.rtp_port=n;else if(k=="station_port")c.station_port=n;else if(k=="tone_ms")c.tone_ms=n;else if(k=="gap_ms")c.gap_ms=n;else if(k=="max_call_s")c.max_call_s=n;else if(k=="test_interval_min")c.test_interval_min=n;else if(k=="lcd_addr"){ok=ok&&n<128;c.lcd_addr=n;}else {ok=ok&&n<2;c.mic_slot=n;}
        }
#ifdef LAB_TOUCH_V08
        else if(k=="touch_transform"){ok=v.is<int>()&&v.as<int>()>=0&&v.as<int>()<=7;c.touch_transform=v.as<int>();}
#endif
#ifdef LAB_DUPLEX_V09
        else if(k=="sip_profile"){
            ok=(NODE_ROLE==0
#ifdef ELENA_DIRECT_CABIN98
                ||true
#endif
                )&&v.is<const char*>()&&(String(v.as<const char*>())=="lab_v09"||String(v.as<const char*>())=="standard_vpn"||String(v.as<const char*>())=="elena_cloud"||String(v.as<const char*>())=="sip_account");
            if(ok){String t=v.as<const char*>();c.sip_profile=t=="sip_account"?3:t=="elena_cloud"?2:t=="standard_vpn"?1:0;}
        }
        else if(k=="duplex_mode"){
            ok=(NODE_ROLE==0
#ifdef ELENA_DIRECT_CABIN98
                ||true
#endif
                )&&v.is<const char*>()&&(String(v.as<const char*>())=="half"||String(v.as<const char*>())=="full");
            if(ok)c.duplex_mode=String(v.as<const char*>())=="full";
        }
        else if(k=="aec_enabled"){ok=v.is<bool>();if(ok)c.aec_enabled=v.as<bool>();}
        else if(k=="aec_ref_lead_ms"){ok=v.is<int>()&&v.as<int>()>=0&&v.as<int>()<=80&&v.as<int>()%20==0;if(ok)c.aec_ref_lead_ms=v.as<int>();}
#endif
        else if(k=="mic_gain"||k=="speaker_gain"){
            ok=v.is<float>()||v.is<int>();float f=v.as<float>();ok=ok&&isfinite(f);if(k=="mic_gain")c.mic_gain=f;else c.speaker_gain=f;
        }else if(k=="mirror_io"||k=="sender_start"){
            ok=v.is<bool>();if(k=="mirror_io")c.mirror_io=v.as<bool>();else c.sender_start=v.as<bool>();
        }else{error="unknown/read-only field: "+k;return false;}
        if(!ok){error="invalid field: "+k;return false;}
    }
    #ifdef LAB_DUPLEX_V09
    if(c.sip_profile)c.duplex_mode=1; // Standard peers have no proprietary push-to-talk control.
    #endif
    const size_t pw=strlen(c.wifi_password);
    const char* ipError=network10::validate(c.static_ip,c.netmask,c.gateway,c.dns);
    if(ipError)error=ipError;
    else if(c.ip_mode&&NODE_ROLE!=0&&String(c.static_ip)==c.central_ip)error="static_ip conflicts with central_ip";
#if NODE_ROLE == 0 || defined(ELENA_DIRECT_CABIN98)
    else if(!network10::hostname(c.elena_host))error="elena_host: DNS hostname required";
    else if(c.elena_device_id[0]&&!network10::uuid(c.elena_device_id))error="elena_device_id: lowercase UUID required";
    else if(c.elena_token[0]&&!network10::token(c.elena_token))error="elena_token: invalid device token";
    else if((c.elena_enabled||c.sip_profile==2)&&(!network10::uuid(c.elena_device_id)||!network10::token(c.elena_token)))error="ELENA device identity/token required";
#endif
#ifdef ELENA_DIRECT_CABIN98
    else if(c.sip_profile!=2)error="Direct cabin requires elena_cloud profile";
#endif
    else if(c.sip_profile==3&&(!network10::hostname(c.sip_registrar)&&!ipv4(c.sip_registrar)))error="SIP registrar: hostname/IP required";
    else if(c.sip_profile==3&&(!c.sip_user[0]||!c.sip_password[0]||!c.sip_target[0]))error="SIP user/password/target required";
    else if(c.sip_proxy[0]&&!network10::hostname(c.sip_proxy)&&!ipv4(c.sip_proxy))error="SIP proxy: hostname/IP required";
    else if(c.sip_stun[0]&&!network10::hostname(c.sip_stun)&&!ipv4(c.sip_stun))error="STUN: hostname/IP required";
    else if(c.sip_domain[0]&&!network10::hostname(c.sip_domain)&&!ipv4(c.sip_domain))error="SIP domain: hostname/IP required";
    else if(strpbrk(c.sip_user," <>@\"\\;:")||strpbrk(c.sip_auth_user,"\"\\")||strpbrk(c.sip_target," <>\"\\"))error="SIP identity/target: invalid characters";
    else if(c.sip_profile==3&&c.sip_transport==2&&!strstr(c.sip_tls_ca,"-----BEGIN CERTIFICATE-----"))error="SIP TLS: trusted CA certificate required";
    else if(c.ssid[0]&&(pw<8||pw>64||(pw==64&&!hexKey(c.wifi_password))))error="wifi_password: 8..63 chars or 64 hex";
    else if(c.link_key[0]&&!hexKey(c.link_key))error="link_key: 64 hex characters required";
    else if(c.central_ip[0]&&!ipv4(c.central_ip))error="central_ip: IPv4 required";
    else if(c.pc_ip[0]&&!ipv4(c.pc_ip))error="pc_ip: IPv4 required";
    else if(strlen(c.p100_id)!=8||strspn(c.p100_id,"0123456789")!=8)error="p100_id: 8 decimal digits";
    else if(c.sip_port<1024||c.pc_sip_port<1024||c.rtp_port<1024||c.rtp_port>65504||c.station_port<1024||c.sip_port==c.rtp_port||c.station_port==c.rtp_port||c.station_port==c.sip_port)error="ports: invalid/conflicting";
    else if(c.tone_ms<60||c.tone_ms>140||c.tone_ms%10||c.gap_ms<60||c.gap_ms>140||c.gap_ms%10)error="DTMF timing: 60..140 in 10 ms steps";
    else if(c.max_call_s<15||c.max_call_s>600||c.test_interval_min>1440)error="call/test interval out of range";
    else if(c.lcd_addr<0x20||c.lcd_addr>0x3f)error="LCD address: 0x20..0x3f";
    else if(c.mic_gain<.1||c.mic_gain>16||c.speaker_gain<0||c.speaker_gain>1)error="audio gain out of range";
    else{error="";return true;}
    return false;
}
} // namespace device
