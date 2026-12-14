#include "device_config.h"
#define CAT_(a,b) a##b
#define CAT(a,b) CAT_(a,b)
#define API extern "C" __declspec(dllexport)
API int CAT(config_readiness_,NODE_ROLE)(void* p){auto& c=*(device::Config*)p;return (device::wifiConfigured(c)?1:0)|(device::configured(c)?2:0);}
API void* CAT(config_new_,NODE_ROLE)(){return new device::Config(device::defaults());}
API void CAT(config_delete_,NODE_ROLE)(void* p){delete (device::Config*)p;}
API int CAT(config_patch_,NODE_ROLE)(void* p,const char* json,char* output,int size){
    DynamicJsonDocument d(6144);if(deserializeJson(d,json))return -1;device::Config next;String error;
    bool ok=device::patch(*(device::Config*)p,d.as<JsonObjectConst>(),next,error);
    if(ok)*(device::Config*)p=next;strlcpy(output,error.c_str(),size);return ok;
}
API void CAT(config_public_,NODE_ROLE)(void* p,char* out,int n){DynamicJsonDocument d(4096);device::publicConfig(*(device::Config*)p,d.to<JsonObject>());serializeJson(d,out,n);}
API int CAT(config_migrate_,NODE_ROLE)(void* p,int corrupt){
    auto c=device::defaults();strcpy(c.ssid,"old wifi");strcpy(c.wifi_password,"secret 123");memset(c.link_key,'a',64);c.link_key[64]=0;strcpy(c.central_ip,"10.1.2.3");strcpy(c.pc_ip,"10.1.2.4");c.sip_profile=1;c.duplex_mode=1;
    size_t prefix=offsetof(device::Config,sip_profile)+1,crcAt=(prefix+3)&~size_t(3);std::vector<uint8_t> bytes(crcAt+4);memcpy(bytes.data(),&c,prefix);
    uint32_t magic=0x4E391001;memcpy(bytes.data(),&magic,4);uint32_t crc=lab::crc32(bytes.data(),crcAt);if(corrupt)crc^=1;memcpy(bytes.data()+crcAt,&crc,4);
    nvsTest.clear();nvsTest["notruf-v09/config"]=bytes;device::load(*(device::Config*)p);return 1;
}
API int CAT(config_roundtrip_,NODE_ROLE)(void* p){nvsTest.clear();if(!device::save(*(device::Config*)p))return 0;device::Config c;device::load(c);return !memcmp(&c,p,offsetof(device::Config,crc));}

API int CAT(config_migrate10_,NODE_ROLE)(void* p,int corrupt){
    auto c=device::defaults();strcpy(c.ssid,"old wifi");strcpy(c.wifi_password,"secret 123");memset(c.link_key,'a',64);c.link_key[64]=0;
    c.sip_profile=1;c.elena_enabled=1;strcpy(c.elena_host,"elena.fleeton.info");strcpy(c.elena_device_id,"11111111-2222-4333-8444-555555555555");memset(c.elena_token,'z',48);c.elena_token[48]=0;
    size_t prefix=offsetof(device::Config,sip_registrar),crcAt=(prefix+3)&~size_t(3);std::vector<uint8_t> bytes(crcAt+4);memcpy(bytes.data(),&c,prefix);
    uint32_t magic=0x4E3A1001;memcpy(bytes.data(),&magic,4);uint32_t crc=lab::crc32(bytes.data(),crcAt);if(corrupt)crc^=1;memcpy(bytes.data()+crcAt,&crc,4);
    nvsTest.clear();nvsTest["notruf-v10/config"]=bytes;device::load(*(device::Config*)p);return 1;
}
