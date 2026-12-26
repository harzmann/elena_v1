#pragma once
// Central-only HTTPS client. Durable receipt queue runs independently of audio/USB/UI.
#include <atomic>
#include <LittleFS.h>
#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <esp_partition.h>
#include <esp_heap_caps.h>
#include <new>
#include <unistd.h>
#include <sys/stat.h>
#include "device_config.h"
#include "lift_integration.h"
#include "lift/elena_journal.h"
#include "lift/elena_http.h"
#include "lift/elena_ca.h"
#include "telemetry10.h"
#include "time_policy18.h"
#include "telemetry_batch26.h"
#include "journal_migration26.h"
#include "web_resource26.h"
namespace elena10 {
constexpr uint32_t capacity=512;
struct Status {uint32_t queued=0,accepted=0,errors=0,dropped=0,lastAcceptedMs=0,lastRequestMs=0,maxRequestMs=0,tlsConnects=0,readUs=0,writeUs=0,syncUs=0;unsigned batchLimit=1,lastBatch=0;int http=0;bool enabled=false,storage=false,identity=false,timeBlocked=true;char phase[28]="AUS";};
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
struct FileIO:paged26::IO {
    FileIO():paged26::IO("/elena/journal26",elena10::capacity){}
    bool read(uint32_t off,void* p,size_t n){uint32_t at=micros();bool ok=paged26::IO::read(off,p,n);uint32_t elapsed=micros()-at;portENTER_CRITICAL(&mux);state.readUs=std::max(state.readUs,elapsed);portEXIT_CRITICAL(&mux);return ok;}
    bool write(uint32_t off,const void* p,size_t n){uint32_t at=micros();bool ok=paged26::IO::write(off,p,n);uint32_t elapsed=micros()-at;portENTER_CRITICAL(&mux);state.writeUs=std::max(state.writeUs,elapsed);portEXIT_CRITICAL(&mux);return ok;}
    bool sync(){uint32_t at=micros();bool ok=paged26::IO::sync();uint32_t elapsed=micros()-at;portENTER_CRITICAL(&mux);state.syncUs=std::max(state.syncUs,elapsed);portEXIT_CRITICAL(&mux);return ok;}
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
struct PsramAllocator {
    void* allocate(size_t n){return heap_caps_malloc(n,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);}
    void deallocate(void* p){free(p);}
    void* reallocate(void* p,size_t n){return heap_caps_realloc(p,n,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);}
};
struct Transport {
    NetworkClientSecure tls;HTTPClient http;bool active=false;
    Transport(){tls.setCACert(elena_ca);tls.setHandshakeTimeout(5);tls.setTimeout(5000);http.setConnectTimeout(5000);http.setTimeout(5000);http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);http.useHTTP10(false);http.setReuse(true);}
    void close(){if(!active)return;http.setReuse(false);http.end();tls.stop();http.setReuse(true);active=false;}
};
inline Transport* currentTransport=nullptr;
inline void releaseTransport(){
    if(currentTransport){currentTransport->close();delete currentTransport;currentTransport=nullptr;}
    webresource26::budget.telemetryHeld=false;
}
inline int request(const char* path,const char* body,String& response){
    if(busy.load()||webresource26::budget.requested(millis())){releaseTransport();return -3;}
    uint32_t started=millis();
    webresource26::budget.telemetryHeld=true;
    if(busy.load()||webresource26::budget.requested(millis())){releaseTransport();return -3;}
    if(!currentTransport){
        const uint32_t caps=MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT;
        if(heap_caps_get_free_size(caps)<sizeof(sslclient_context)+sizeof(Transport)+24576||heap_caps_get_largest_free_block(caps)<sizeof(sslclient_context)){
            webresource26::budget.telemetryHeld=false;return -3;
        }
        currentTransport=new(std::nothrow) Transport;
    }
    if(!currentTransport){webresource26::budget.telemetryHeld=false;return -1;}
    auto& t=*currentTransport;auto& tls=t.tls;auto& http=t.http;t.active=true;
    if(!tls.connected()){
        if(!tls.connect(cfg.elena_host,443,5000)){releaseTransport();return -1;}
        tls.setNoDelay(true);portENTER_CRITICAL(&mux);state.tlsConnects++;portEXIT_CRITICAL(&mux);
    }
    if(busy.load()||webresource26::budget.requested(millis())){releaseTransport();return -3;}
    if(!http.begin(tls,String(cfg.elena_host),443,String(path),true)){releaseTransport();return -1;}
    http.addHeader("Authorization",String("Bearer ")+cfg.elena_token);http.addHeader("X-ELENA-Device-Id",cfg.elena_device_id);
    int code;if(body){http.addHeader("Content-Type","application/json");code=http.POST((uint8_t*)body,strlen(body));}else code=http.GET();
    if(http.getSize()<0||http.getSize()>1024){releaseTransport();return -2;}
    response=http.getString();if(response.length()>1024){releaseTransport();return -2;}http.end();
    uint32_t elapsed=millis()-started;portENTER_CRITICAL(&mux);state.lastRequestMs=elapsed;state.maxRequestMs=std::max(state.maxRequestMs,elapsed);portEXIT_CRITICAL(&mux);
    if(code<0||busy.load()||webresource26::budget.requested(millis()))releaseTransport();return code;
}
inline void task(void*){
    if(!cfg.elena_enabled){phase("AUS");vTaskDelete(nullptr);return;}
    bool mounted=mount();FileIO io;lift::net::Journal<FileIO> queue(io,capacity,cfg.elena_device_id);
    bool opened=false;
    if(mounted){
        phase("PUFFER UEBERNAHME");auto* work=static_cast<uint8_t*>(heap_caps_malloc(8192,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        auto migrated=migration26::initialize("/elena",capacity,cfg.elena_device_id,[]{while(busy.load()){phase("RUF HAT VORRANG");vTaskDelay(pdMS_TO_TICKS(20));}vTaskDelay(1);return true;},work,4096);if(work)free(work);
        bool ready=migrated==migration26::Result::Existing||migrated==migration26::Result::Migrated||migrated==migration26::Result::Fresh;
        if(ready&&io.open(false))opened=queue.open(false);
        if(ready&&!opened){
            // A valid empty journal may be reassigned to a new device identity.
            lift::net::Header a{},b{};bool av=io.read(0,&a,sizeof(a))&&a.valid(capacity,a.device),bv=io.read(512,&b,sizeof(b))&&b.valid(capacity,b.device);
            const auto& latest=av&&(!bv||a.generation>=b.generation)?a:b;
            if((av||bv)&&latest.count==0)opened=queue.open(true);
        }
    }
    portENTER_CRITICAL(&mux);state.storage=opened;state.queued=opened?queue.count():UINT32_MAX;portEXIT_CRITICAL(&mux);
    char boot[37];uuid(boot);uint32_t seq=0,lastSample=0,nextSend=0;Input input;bool have=false,identified=false,receiptReady=false;unsigned backoff=1,batchLimit=1;
    void* batchMemory=heap_caps_malloc(sizeof(batch26::Batch),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    auto* transfer=batchMemory?new(batchMemory) batch26::Batch:nullptr;
    // Publishing may keep the overwrite queue continuously nonempty. Always
    // block for one tick so HTTP retries cannot turn into a ready-task spin.
    for(;;){vTaskDelay(1);uint32_t now=millis();Input latest;if(xQueueReceive(samples,&latest,pdMS_TO_TICKS(20))==pdTRUE){
            if(have&&latest.run!=input.run){uuid(boot);seq=0;lastSample=0;}input=latest;have=true;
        }
        if(resetRequested.exchange(false)){
            // Explicit local USB action only; no remote deletion endpoint.
            if(mounted&&io.meta){receiptReady=false;if(transfer)transfer->count=transfer->cursor=0;opened=queue.open(true);portENTER_CRITICAL(&mux);state.storage=opened;state.queued=opened?0:UINT32_MAX;portEXIT_CRITICAL(&mux);}
        }
        bool dated=have&&touch08::Clock::valid(input.epoch);portENTER_CRITICAL(&mux);state.timeBlocked=!dated;portEXIT_CRITICAL(&mux);
        if(!opened){phase("PUFFER FEHLER");continue;}
        if(dated&&(!lastSample||now-lastSample>=uint32_t(cfg.elena_interval_s)*1000)){
            lastSample=now;lift::net::Message message;auto s=snapshot();
            if(!makeMessage(message,input,boot,++seq,s.dropped)||!queue.append(message)){portENTER_CRITICAL(&mux);state.dropped++;portEXIT_CRITICAL(&mux);}
            portENTER_CRITICAL(&mux);state.queued=queue.count();portEXIT_CRITICAL(&mux);
        }
        if(busy.load()||webresource26::budget.requested(millis())){releaseTransport();phase(busy.load()?"RUF HAT VORRANG":"VERBUNDEN");continue;}
        // A server-confirmed batch remains in the journal until its exact IDs
        // can be acknowledged locally. An alarm suspends this work between IDs.
        if(receiptReady&&transfer){
            if(int32_t(now-nextSend)<0)continue;
            bool removed=queue.acknowledge(transfer->events[transfer->cursor]);
            portENTER_CRITICAL(&mux);state.queued=queue.count();if(removed){state.accepted++;state.lastAcceptedMs=millis();}else state.errors++;portEXIT_CRITICAL(&mux);
            if(!removed){phase("PUFFER FEHLER");nextSend=millis()+60000;continue;}
            if(++transfer->cursor==transfer->count){receiptReady=false;phase("BESTAETIGT");}
            nextSend=millis();continue;
        }
        if(WiFi.status()!=WL_CONNECTED||uint32_t(WiFi.localIP())==0){identified=false;portENTER_CRITICAL(&mux);state.identity=false;state.http=0;portEXIT_CRITICAL(&mux);phase("NETZ FEHLT");continue;}
        if(!dated){phase("ZEIT FEHLT / KEIN VERSAND");continue;}
        if(int32_t(now-nextSend)<0)continue;
        String reply;int code;
        if(!identified){
            phase("IDENTITAET PRUEFEN");code=request("/api/v1/ingest/identity",nullptr,reply);DynamicJsonDocument d(1200);
            identified=code==200&&!deserializeJson(d,reply)&&String(d["device_id"]|"")==cfg.elena_device_id&&String(d["kind"]|"")=="elena";
            portENTER_CRITICAL(&mux);state.identity=identified;state.http=code;portEXIT_CRITICAL(&mux);
            if(code==-3){phase(busy.load()?"RUF HAT VORRANG":"VERBUNDEN");continue;}
            if(!identified){phase("ZUGANG FEHLER");nextSend=now+60000;continue;}
            // Older servers keep the original single-record receipt path.
            batchLimit=1;
            if(!busy.load()&&transfer){
                code=request("/api/v1/ingest/capabilities",nullptr,reply);d.clear();
                if(code==200&&!deserializeJson(d,reply)&&String(d["device_id"]|"")==cfg.elena_device_id&&String(d["telemetry_batch"]["path"]|"")=="/api/v1/ingest/telemetry/batch"){
                    unsigned limit=d["telemetry_batch"]["max_records"]|0u;if(limit>=2&&limit<=64)batchLimit=std::min(limit,batch26::Limit);
                }
            }
            portENTER_CRITICAL(&mux);state.batchLimit=batchLimit;portEXIT_CRITICAL(&mux);
        }
        if(busy.load()||webresource26::budget.requested(millis())){releaseTransport();phase(busy.load()?"RUF HAT VORRANG":"VERBUNDEN");continue;}
        lift::net::Message message;if(!queue.count()){phase("VERBUNDEN");continue;}
        if(!queue.peek(message)){phase("PUFFER DEFEKT");nextSend=now+60000;continue;}
        // Never invent a date for historical untimed records, or delete them.
        // Keep the head in place and surface the condition for explicit review.
        StaticJsonDocument<80> filter;filter["measured_at"]=true;StaticJsonDocument<160> stamp;
        if(deserializeJson(stamp,static_cast<const char*>(message.json),DeserializationOption::Filter(filter))||!time18::datedStamp(stamp["measured_at"]|static_cast<const char*>(nullptr))){phase("PUFFER ZEITFEHLER");nextSend=now+60000;continue;}
        if(!transfer){phase("PUFFER RAM FEHLER");nextSend=millis()+60000;continue;}
        bool batch=batchLimit>1;
        if(batch){
            auto result=transfer->prepare(queue,batchLimit,[]{vTaskDelay(1);return busy.load();},[](const char* json){StaticJsonDocument<80> f;f["measured_at"]=true;StaticJsonDocument<160> d;return !deserializeJson(d,json,DeserializationOption::Filter(f))&&time18::datedStamp(d["measured_at"]|static_cast<const char*>(nullptr));});
            if(result==batch26::Result::Interrupted){phase("RUF HAT VORRANG");continue;}
            if(result!=batch26::Result::Ready){phase(result==batch26::Result::Undated?"PUFFER ZEITFEHLER":"PUFFER DEFEKT");nextSend=millis()+60000;continue;}
        }else{transfer->count=1;transfer->cursor=0;memcpy(transfer->events[0],message.event,37);}
        phase("SENDET");code=request(batch?"/api/v1/ingest/telemetry/batch":"/api/v1/ingest/telemetry",batch?transfer->body:message.json,reply);
        if(code==-3){phase(busy.load()?"RUF HAT VORRANG":"VERBUNDEN");continue;}
        bool accepted=code==200&&(batch?transfer->accepted<PsramAllocator>(reply.c_str(),reply.length(),cfg.elena_device_id):lift::net::JsonReceipt(reply.c_str(),reply.length()).accepted());
        portENTER_CRITICAL(&mux);state.http=code;state.queued=queue.count();if(accepted)state.lastBatch=transfer->count;else state.errors++;portEXIT_CRITICAL(&mux);
        if(accepted){receiptReady=true;backoff=1;nextSend=millis();}
        else{releaseTransport();phase("UEBERTRAGUNG FEHLER");if(code==401||code==403){identified=false;portENTER_CRITICAL(&mux);state.identity=false;portEXIT_CRITICAL(&mux);}nextSend=millis()+backoff*1000;backoff=std::min(60u,backoff*2);}
    }
}
// Core 0 already owns RGB refresh, Wi-Fi and the voice tunnel. Put the
// lower-priority telemetry worker on core 1 alongside the yielding main loop.
inline void begin(const device::Config& c){cfg=c;samples=xQueueCreate(1,sizeof(Input));if(c.elena_enabled){portENTER_CRITICAL(&mux);state.enabled=true;state.queued=UINT32_MAX;portEXIT_CRITICAL(&mux);xTaskCreatePinnedToCore(task,"elena_https",14336,nullptr,1,nullptr,1);}}
}
