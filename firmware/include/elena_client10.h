#pragma once
// Central-only HTTPS client. Durable receipt queue runs independently of audio/USB/UI.
#include <atomic>
#include <LittleFS.h>
#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <esp_partition.h>
#include <unistd.h>
#include <sys/stat.h>
#include "device_config.h"
#include "lift_integration.h"
#include "lift/elena_journal.h"
#include "lift/elena_http.h"
#include "lift/elena_ca.h"
#include "telemetry10.h"
#include "time_policy18.h"
namespace elena10 {
constexpr uint32_t capacity=512;
struct Status {uint32_t queued=0,accepted=0,errors=0,dropped=0,lastAcceptedMs=0;int http=0;bool enabled=false,storage=false,identity=false,timeBlocked=true;char phase[28]="AUS";};
inline portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;inline Status state;
inline Status snapshot(){portENTER_CRITICAL(&mux);auto s=state;portEXIT_CRITICAL(&mux);return s;}
inline void phase(const char* p){
    static int loggedHTTP=0;bool changed;int code;uint32_t queued;
    portENTER_CRITICAL(&mux);changed=strcmp(state.phase,p)||loggedHTTP!=state.http;strlcpy(state.phase,p,sizeof(state.phase));code=state.http;queued=state.queued;loggedHTTP=code;portEXIT_CRITICAL(&mux);
    if(changed)hardware::event("elena_phase",String(p)+" HTTP="+code+" queued="+queued);
}
inline std::atomic<bool> busy{false},resetRequested{false};inline QueueHandle_t samples=nullptr;inline device::Config cfg;
inline void publish(const Input& s,bool active){busy.store(active);if(samples)xQueueOverwrite(samples,&s);}
inline void uuid(char* out){uint8_t b[16];esp_fill_random(b,sizeof(b));b[6]=(b[6]&15)|64;b[8]=(b[8]&63)|128;snprintf(out,37,"%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",b[0],b[1],b[2],b[3],b[4],b[5],b[6],b[7],b[8],b[9],b[10],b[11],b[12],b[13],b[14],b[15]);}
struct FileIO {
    FILE* file=nullptr;
    bool read(uint32_t off,void* data,size_t n){return file&&fseek(file,off,SEEK_SET)==0&&fread(data,1,n,file)==n;}
    bool write(uint32_t off,const void* data,size_t n){return file&&fseek(file,off,SEEK_SET)==0&&fwrite(data,1,n,file)==n;}
    bool sync(){return file&&fflush(file)==0&&fsync(fileno(file))==0;}
    uint64_t size(){struct stat st{};return file&&fstat(fileno(file),&st)==0?uint64_t(st.st_size):0;}
};
inline bool mount(){
    if(LittleFS.begin(false,"/elena",5,"elena"))return true;
    // Only initialise a wholly erased dedicated partition; never erase corruption.
    const auto* part=esp_partition_find_first(ESP_PARTITION_TYPE_DATA,ESP_PARTITION_SUBTYPE_ANY,"elena");if(!part)return false;
    uint8_t bytes[256];for(size_t off=0;off<part->size;off+=sizeof(bytes)){
        if(esp_partition_read(part,off,bytes,sizeof(bytes))!=ESP_OK)return false;
        for(uint8_t b:bytes)if(b!=0xff)return false;
        if(off%4096==0)vTaskDelay(1);
    }
    return LittleFS.begin(true,"/elena",5,"elena");
}
inline bool makeMessage(lift::net::Message& out,const Input& in,const char* boot,uint32_t seq,uint32_t dropped){
    char event[37];uuid(event);return encode(out,in,event,boot,seq,dropped);
}
inline int request(const char* path,const char* body,String& response){
    NetworkClientSecure tls;tls.setCACert(elena_ca);tls.setHandshakeTimeout(5);tls.setTimeout(5000);
    HTTPClient http;http.setConnectTimeout(5000);http.setTimeout(5000);http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);http.useHTTP10(true);
    String url=String("https://")+cfg.elena_host+path;if(!http.begin(tls,url))return -1;
    http.addHeader("Authorization",String("Bearer ")+cfg.elena_token);http.addHeader("X-ELENA-Device-Id",cfg.elena_device_id);
    int code;if(body){http.addHeader("Content-Type","application/json");code=http.POST((uint8_t*)body,strlen(body));}else code=http.GET();
    if(http.getSize()<0||http.getSize()>1024){http.end();return -2;}
    response=http.getString();if(response.length()>1024){http.end();return -2;}http.end();return code;
}
inline void task(void*){
    if(!cfg.elena_enabled){phase("AUS");vTaskDelete(nullptr);return;}
    bool mounted=mount();FileIO io;lift::net::Journal<FileIO> queue(io,capacity,cfg.elena_device_id);
    bool opened=false;
    if(mounted){
        bool fresh=!LittleFS.exists("/queue.bin");io.file=fopen("/elena/queue.bin",fresh?"w+b":"r+b");opened=io.file&&queue.open(fresh);
        if(!opened&&io.file){
            // A valid empty journal may be reassigned to a new device identity.
            lift::net::Header a{},b{};bool av=io.read(0,&a,sizeof(a))&&a.valid(capacity,a.device),bv=io.read(512,&b,sizeof(b))&&b.valid(capacity,b.device);
            const auto& latest=av&&(!bv||a.generation>=b.generation)?a:b;
            if((av||bv)&&latest.count==0)opened=queue.open(true);
        }
    }
    portENTER_CRITICAL(&mux);state.storage=opened;state.queued=opened?queue.count():UINT32_MAX;portEXIT_CRITICAL(&mux);
    char boot[37];uuid(boot);uint32_t seq=0,lastSample=0,nextSend=0;Input input;bool have=false,identified=false;unsigned backoff=1;
    // Publishing may keep the overwrite queue continuously nonempty. Always
    // block for one tick so HTTP retries cannot turn into a ready-task spin.
    for(;;){vTaskDelay(1);uint32_t now=millis();Input latest;if(xQueueReceive(samples,&latest,pdMS_TO_TICKS(20))==pdTRUE){
            if(have&&latest.run!=input.run){uuid(boot);seq=0;lastSample=0;}input=latest;have=true;
        }
        if(resetRequested.exchange(false)){
            // Explicit local USB action only; no remote deletion endpoint.
            if(mounted&&io.file){opened=queue.open(true);portENTER_CRITICAL(&mux);state.storage=opened;state.queued=opened?0:UINT32_MAX;portEXIT_CRITICAL(&mux);}
        }
        bool dated=have&&touch08::Clock::valid(input.epoch);portENTER_CRITICAL(&mux);state.timeBlocked=!dated;portEXIT_CRITICAL(&mux);
        if(!opened){phase("PUFFER FEHLER");continue;}
        if(dated&&(!lastSample||now-lastSample>=uint32_t(cfg.elena_interval_s)*1000)){
            lastSample=now;lift::net::Message message;auto s=snapshot();
            if(!makeMessage(message,input,boot,++seq,s.dropped)||!queue.append(message)){portENTER_CRITICAL(&mux);state.dropped++;portEXIT_CRITICAL(&mux);}
            portENTER_CRITICAL(&mux);state.queued=queue.count();portEXIT_CRITICAL(&mux);
        }
        if(busy.load()){phase("RUF HAT VORRANG");continue;}
        if(WiFi.status()!=WL_CONNECTED||uint32_t(WiFi.localIP())==0){identified=false;portENTER_CRITICAL(&mux);state.identity=false;state.http=0;portEXIT_CRITICAL(&mux);phase("NETZ FEHLT");continue;}
        if(!dated){phase("ZEIT FEHLT / KEIN VERSAND");continue;}
        if(int32_t(now-nextSend)<0)continue;
        String reply;int code;
        if(!identified){
            phase("IDENTITAET PRUEFEN");code=request("/api/v1/ingest/identity",nullptr,reply);DynamicJsonDocument d(1200);
            identified=code==200&&!deserializeJson(d,reply)&&String(d["device_id"]|"")==cfg.elena_device_id&&String(d["kind"]|"")=="elena";
            portENTER_CRITICAL(&mux);state.identity=identified;state.http=code;portEXIT_CRITICAL(&mux);
            if(!identified){phase("ZUGANG FEHLER");nextSend=now+60000;continue;}
        }
        lift::net::Message message;if(!queue.count()){phase("VERBUNDEN");continue;}
        if(!queue.peek(message)){phase("PUFFER DEFEKT");nextSend=now+60000;continue;}
        // Never invent a date for historical untimed records, or delete them.
        // Keep the head in place and surface the condition for explicit review.
        StaticJsonDocument<80> filter;filter["measured_at"]=true;StaticJsonDocument<160> stamp;
        if(deserializeJson(stamp,static_cast<const char*>(message.json),DeserializationOption::Filter(filter))||!time18::datedStamp(stamp["measured_at"]|static_cast<const char*>(nullptr))){phase("PUFFER ZEITFEHLER");nextSend=now+60000;continue;}
        phase("SENDET");code=request("/api/v1/ingest/telemetry",message.json,reply);
        bool accepted=code==200&&lift::net::JsonReceipt(reply.c_str(),reply.length()).accepted();
        bool removed=accepted&&queue.acknowledge(message.event);
        portENTER_CRITICAL(&mux);state.http=code;state.queued=queue.count();if(removed){state.accepted++;state.lastAcceptedMs=millis();}else state.errors++;portEXIT_CRITICAL(&mux);
        if(removed){phase("BESTAETIGT");backoff=1;nextSend=millis()+200;}
        else{phase(accepted?"PUFFER FEHLER":"UEBERTRAGUNG FEHLER");if(code==401||code==403){identified=false;portENTER_CRITICAL(&mux);state.identity=false;portEXIT_CRITICAL(&mux);}nextSend=millis()+backoff*1000;backoff=std::min(60u,backoff*2);}
    }
}
// Core 0 already owns RGB refresh, Wi-Fi and the voice tunnel. Put the
// lower-priority telemetry worker on core 1 alongside the yielding main loop.
inline void begin(const device::Config& c){cfg=c;samples=xQueueCreate(1,sizeof(Input));if(c.elena_enabled){portENTER_CRITICAL(&mux);state.enabled=true;state.queued=UINT32_MAX;portEXIT_CRITICAL(&mux);xTaskCreatePinnedToCore(task,"elena_https",14336,nullptr,1,nullptr,1);}}
}
