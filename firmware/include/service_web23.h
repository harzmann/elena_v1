#pragma once
// Copyright (c) 2026 Joerg Harzmann. ELENA local service UI, independent of media I/O.
// Only loopTask owns the plant/call state. HTTP owns parsing, authentication and I/O.
#include <esp_http_server.h>
#include <esp_heap_caps.h>
#include <mbedtls/base64.h>
#include <mbedtls/sha256.h>
#include <new>
#include "web_policy23.h"
#include "service_web_assets.h"
#include "web_resource26.h"

namespace web23 {
struct Settings {
    uint32_t magic=0x57454223;
    char ssid[33]="ELENA-Service",apPassword[64]="elena123";
    unsigned char salt[16]={},passwordHash[32]={};
    uint32_t crc=0;
};
struct Live {
    lift::Snapshot lift;
    uint32_t at=0,utc=0,overruns=0,rtpLost=0,rtpLate=0,mediaFrames=0,mediaGap=0,mediaWork=0,authErrors=0;
    uint32_t queued=0,accepted=0,errors=0,dropped=0,heap=0,minHeap=0,largest=0,psramFree=0,logDropped=0;
    int http=0,active=-1,rtpPriority=-1,stationPriority=-1;uint8_t inputs=0,outputs=0;
    bool busy=false,enabled=false,timeReady=false,hold=false,emergency=false,runningService=false;
    bool fahrkorb=false,maschinenraum=false,voice=false,full=false,sd=false,rtc=false,io=false;
    char telemetry[40]={},call[32]={};
    char wifiPhase[40]={},wifiResult[112]={},wifiHint[192]={};bool wifiScan=false;
};
enum class Operation:uint8_t {Config,Simulator,Scan,Reboot,Settings,Time};
struct Request {
    Mailbox box;Operation op=Operation::Simulator;unsigned action=0;uint32_t epoch=0;
    device::Config next;Settings settings;bool ok=false;char error[160]={};
};
struct PsramAllocator {
    void* allocate(size_t n){return heap_caps_malloc(n,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);}
    void deallocate(void* p){heap_caps_free(p);}
    void* reallocate(void* p,size_t n){return heap_caps_realloc(p,n,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);}
};
using Document=BasicJsonDocument<PsramAllocator>;
inline Request* request=nullptr;
inline device::Config* saved=nullptr;
inline Settings settings;
inline char activeSSID[33]={};
inline QueueHandle_t liveQueue=nullptr;
inline Live* producer=nullptr;
inline std::atomic<bool> busy{false},ready{false},apReady{false},needsReboot{false};
inline std::atomic<uint32_t> apAddress{0},served{0},rejected{0},commandMaxUs{0};
inline httpd_handle_t server=nullptr;
inline StatusBudget statusBudget;
inline uint32_t authWindow=0,lastWrite=0;inline unsigned authFailures=0;
inline bool webReboot=false;

inline void hashPassword(const char* password,const unsigned char* salt,unsigned char* output){
    mbedtls_sha256_context c;mbedtls_sha256_init(&c);mbedtls_sha256_starts(&c,0);
    mbedtls_sha256_update(&c,salt,16);mbedtls_sha256_update(&c,reinterpret_cast<const unsigned char*>(password),strlen(password));
    mbedtls_sha256_finish(&c,output);mbedtls_sha256_free(&c);
}
inline bool passwordMatches(const char* password){unsigned char digest[32];hashPassword(password,settings.salt,digest);return secretEqual(digest,settings.passwordHash,32);}
inline void loadSettings(){
    Preferences p;Settings stored;bool valid=false;
    if(p.begin("elena-web23",true)){valid=p.getBytesLength("settings")==sizeof(stored)&&p.getBytes("settings",&stored,sizeof(stored))==sizeof(stored);p.end();}
    if(valid&&stored.magic==settings.magic&&stored.crc==lab::crc32(&stored,offsetof(Settings,crc))&&memchr(stored.ssid,0,sizeof(stored.ssid))&&memchr(stored.apPassword,0,sizeof(stored.apPassword))&&printable(stored.ssid,1,32)&&printable(stored.apPassword,8,63))settings=stored;
    else {esp_fill_random(settings.salt,sizeof(settings.salt));hashPassword("elena123",settings.salt,settings.passwordHash);}
}
inline bool saveSettings(Settings& next){next.crc=lab::crc32(&next,offsetof(Settings,crc));Preferences p;if(!p.begin("elena-web23",false))return false;bool ok=p.putBytes("settings",&next,sizeof(next))==sizeof(next);p.end();return ok;}
inline String addressText(uint32_t ip){return IPAddress(uint8_t(ip>>24),uint8_t(ip>>16),uint8_t(ip>>8),uint8_t(ip)).toString();}
inline uint32_t networkNumber(IPAddress ip){return (uint32_t(ip[0])<<24)|(uint32_t(ip[1])<<16)|(uint32_t(ip[2])<<8)|ip[3];}
inline uint32_t internalFree(){return heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);}
struct MemoryLease {
    MemoryLease(){webresource26::budget.begin(millis());}
    MemoryLease(const MemoryLease&)=delete;MemoryLease& operator=(const MemoryLease&)=delete;
    ~MemoryLease(){webresource26::budget.end(millis());}
    bool available(){
        uint32_t at=millis();
        while(webresource26::budget.telemetryHeld.load()||internalFree()<MinInternalHeap+8192){
            if(busy.load()||uint32_t(millis()-at)>=5000)return false;vTaskDelay(pdMS_TO_TICKS(5));
        }
        return !busy.load()&&internalFree()>=MinInternalHeap;
    }
};
inline void publish(const Live& value){if(liveQueue)xQueueOverwrite(liveQueue,&value);}

inline esp_err_t fail(httpd_req_t* r,const char* status,const char* message){
    rejected.fetch_add(1);httpd_resp_set_status(r,status);httpd_resp_set_type(r,"application/json; charset=utf-8");
    httpd_resp_set_hdr(r,"Cache-Control","no-store");Document d(512);d["ok"]=false;d["error"]=message;String out;serializeJson(d,out);return httpd_resp_send(r,out.c_str(),out.length());
}
inline bool header(httpd_req_t* r,const char* name,char* out,size_t size){return httpd_req_get_hdr_value_len(r,name)<size&&httpd_req_get_hdr_value_str(r,name,out,size)==ESP_OK;}
inline bool authorize(httpd_req_t* r){
    char host[72]={};if(!header(r,"Host",host,sizeof(host))){fail(r,"403 Forbidden","Lokale Geräteadresse erforderlich.");return false;}
    String ap=addressText(apAddress.load()),sta=WiFi.localIP().toString();
    if(String(host)!=ap+":8080"&&String(host)!=sta+":8080"){fail(r,"403 Forbidden","Lokale Geräteadresse erforderlich.");return false;}
    uint32_t now=millis();if(now-authWindow>=30000){authWindow=now;authFailures=0;}
    if(authFailures>=5){fail(r,"429 Too Many Requests","Anmeldung vorübergehend gesperrt; nach 30 Sekunden erneut versuchen.");return false;}
    char auth[256]={};unsigned char decoded[160]={};size_t n=0;
    bool ok=header(r,"Authorization",auth,sizeof(auth))&&!strncmp(auth,"Basic ",6)&&mbedtls_base64_decode(decoded,sizeof(decoded)-1,&n,reinterpret_cast<unsigned char*>(auth+6),strlen(auth+6))==0;
    if(ok){decoded[n]=0;ok=n>6&&n<=134&&!memcmp(decoded,"admin:",6)&&strlen(reinterpret_cast<char*>(decoded))==n&&passwordMatches(reinterpret_cast<char*>(decoded)+6);}
    memset(decoded,0,sizeof(decoded));memset(auth,0,sizeof(auth));
    if(!ok){authFailures++;httpd_resp_set_hdr(r,"WWW-Authenticate","Basic realm=\"ELENA Service\", charset=\"UTF-8\"");fail(r,"401 Unauthorized","Weblogin erforderlich.");return false;}
    return true;
}
inline esp_err_t json(httpd_req_t* r,JsonDocument& d){
    if(d.overflowed())return fail(r,"503 Service Unavailable","Antwortpuffer erschöpft.");
    size_t size=measureJson(d);char* out=static_cast<char*>(heap_caps_malloc(size+1,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    if(!out)return fail(r,"503 Service Unavailable","Kein Antwortpuffer.");
    serializeJson(d,out,size+1);httpd_resp_set_type(r,"application/json; charset=utf-8");httpd_resp_set_hdr(r,"Cache-Control","no-store");served.fetch_add(1);auto result=httpd_resp_send(r,out,size);heap_caps_free(out);return result;
}
inline bool exchange(Operation op){
    if(request->box.phase.load()!=Phase::Idle)return false;
    request->op=op;request->ok=false;request->error[0]=0;request->box.phase.store(Phase::Pending);
    uint32_t start=millis();
    while(request->box.phase.load()!=Phase::Done){
        if(millis()-start>2000&&request->box.cancel()){request->box.phase.store(Phase::Idle);return false;}
        // Once Running, storage owns the mailbox until completion. No reuse after timeout.
        vTaskDelay(pdMS_TO_TICKS(5));
    }
    bool ok=request->ok;request->box.phase.store(Phase::Idle);return ok;
}
inline esp_err_t commandResult(httpd_req_t* r,bool ok,bool reboot=false){
    if(!ok)return fail(r,"409 Conflict",request->error[0]?request->error:"Befehl nicht ausgeführt; Dienst beschäftigt.");
    Document d(256);d["ok"]=true;d["requires_reboot"]=reboot;return json(r,d);
}
inline void liveJson(JsonObject o,const Live& s){
    o["sample_ms"]=s.at;o["uptime_ms"]=millis();o["snapshot_age_ms"]=uint32_t(millis()-s.at);o["version"]=device::version();o["board"]=device::boardName();o["busy"]=busy.load();o["utc"]=s.utc;
    auto l=o.createNestedObject("lift_simulator");l["enabled"]=s.enabled;l["time_ready"]=s.timeReady;l["running"]=s.lift.running;l["paused"]=s.lift.paused;l["notruf_hold"]=s.hold;l["notruf_active"]=s.emergency;
    l["state"]=!s.enabled?"DEAKTIVIERT":!s.timeReady?"WARTE AUF UHRZEIT":s.hold?"NOTRUF-HALT":!s.lift.running?"GESTOPPT":s.lift.paused?"PAUSE":lift::name(s.lift.state);
    l["floor"]=s.lift.floor;l["target"]=s.lift.target;l["position_mm"]=int(lroundf(s.lift.pos*1000));l["speed_mm_s"]=s.hold||s.lift.paused?0:int(lroundf(s.lift.vel*1000));l["door_pct"]=int(s.lift.door);l["load_pct"]=s.lift.load;l["calls"]=s.lift.calls;l["fault"]=unsigned(s.lift.fault);l["trips"]=s.lift.trips;l["overruns"]=s.overruns;l["quality"]="simulated";
    auto n=o.createNestedObject("network");bool connected=WiFi.status()==WL_CONNECTED;n["connected"]=connected;n["ip"]=WiFi.localIP().toString();n["ssid"]=WiFi.SSID();n["rssi"]=connected?WiFi.RSSI():0;n["channel"]=WiFi.channel();n["disconnects"]=wifi14::disconnectCount.load();n["last_disconnect_reason"]=wifi14::disconnectReason.load();
    auto diagnosis=n.createNestedObject("diagnostic");diagnosis["phase"]=s.wifiPhase;diagnosis["result"]=s.wifiResult;diagnosis["hint"]=s.wifiHint;diagnosis["running"]=s.wifiScan;
    auto a=o.createNestedObject("service_ap");a["active"]=apReady.load();a["ssid"]=activeSSID;a["configured_ssid"]=settings.ssid;a["ip"]=addressText(apAddress.load());a["clients"]=WiFi.softAPgetStationNum();a["channel"]=WiFi.channel();a["url"]="http://"+addressText(apAddress.load())+":8080";a["requires_reboot"]=needsReboot.load();a["shared_radio"]=true;
    auto h=o.createNestedObject("hardware");h["sd"]=s.sd;h["rtc"]=s.rtc;h["io"]=s.io;h["inputs"]=s.inputs;h["outputs"]=s.outputs;h["log_dropped"]=s.logDropped;
    auto v=o.createNestedObject("voice");v["ready"]=s.voice;v["active_station"]=s.active;v["service_active"]=s.runningService;v["duplex"]=s.full?"full":"half";v["fahrkorb_online"]=s.fahrkorb;v["maschinenraum_online"]=s.maschinenraum;v["rtp_lost"]=s.rtpLost;v["rtp_late"]=s.rtpLate;v["media_frames"]=s.mediaFrames;v["media_max_gap_ms"]=s.mediaGap;v["media_max_work_us"]=s.mediaWork;v["link_auth_errors"]=s.authErrors;
    v["rtp_prefill_ms"]=(media24::VoicePrefill-1)*20;v["rtp_priority"]=s.rtpPriority;v["station_priority"]=s.stationPriority;
    auto e=o.createNestedObject("elena");e["phase"]=s.telemetry;e["call"]=s.call;e["queued"]=s.queued;e["accepted"]=s.accepted;e["errors"]=s.errors;e["dropped"]=s.dropped;e["http_status"]=s.http;
    auto m=o.createNestedObject("memory");m["internal_free"]=s.heap;m["internal_min"]=s.minHeap;m["internal_largest"]=s.largest;m["psram_free"]=s.psramFree;
    auto w=o.createNestedObject("web");w["requests"]=served.load();w["rejected"]=rejected.load();w["max_command_us"]=commandMaxUs.load();w["read_only"]=busy.load();
}
inline esp_err_t get(httpd_req_t* r){
    httpd_resp_set_hdr(r,"X-Content-Type-Options","nosniff");httpd_resp_set_hdr(r,"Referrer-Policy","no-referrer");
    if(!authorize(r))return ESP_OK;
    String path=r->uri;
    if(path=="/api/status"){
        if(!statusBudget.allow(millis(),busy.load())){httpd_resp_set_hdr(r,"Retry-After","1");return fail(r,"429 Too Many Requests","Sprachbetrieb hat Vorrang; Status wird seltener aktualisiert.");}
        Live s;if(!liveQueue||xQueuePeek(liveQueue,&s,0)!=pdTRUE)return fail(r,"503 Service Unavailable","Status wird vorbereitet.");
        Document d(6144);auto o=d.to<JsonObject>();o["ok"]=true;liveJson(o,s);return json(r,d);
    }
    if(busy.load())return fail(r,"503 Service Unavailable","Notruf/Sprachbetrieb hat Vorrang. Status bleibt lesbar.");
    bool known=path=="/api/config";for(const auto& asset:assets)known=known||path==asset.path;
    if(!known)return fail(r,"404 Not Found","Seite nicht gefunden.");
    MemoryLease memory;if(!memory.available())return fail(r,"503 Service Unavailable","Notruf/Sprachbetrieb hat Vorrang. Status bleibt lesbar.");
    if(path=="/api/config"){
        Document d(6144);d["ok"]=true;device::publicConfig(*saved,d.createNestedObject("config"));d["requires_reboot"]=needsReboot.load();return json(r,d);
    }
    for(const auto& asset:assets)if(path==asset.path){
        httpd_resp_set_type(r,asset.mime);httpd_resp_set_hdr(r,"Content-Encoding","gzip");httpd_resp_set_hdr(r,"Cache-Control","no-cache");
        httpd_resp_set_hdr(r,"Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
        for(size_t offset=0;offset<asset.size;offset+=1024){if(busy.load()||internalFree()<MinInternalHeap)return ESP_FAIL;size_t n=std::min(size_t(1024),asset.size-offset);if(httpd_resp_send_chunk(r,reinterpret_cast<const char*>(asset.data+offset),n)!=ESP_OK)return ESP_FAIL;vTaskDelay(1);}
        served.fetch_add(1);return httpd_resp_send_chunk(r,nullptr,0);
    }
    return fail(r,"404 Not Found","Seite nicht gefunden.");
}
inline esp_err_t post(httpd_req_t* r){
    if(!authorize(r))return ESP_OK;
    char marker[8];if(!header(r,"X-ELENA-UI",marker,sizeof(marker))||strcmp(marker,"1"))return fail(r,"403 Forbidden","Lokaler Bedienauftrag erforderlich.");
    if(busy.load())return fail(r,"409 Conflict","Notruf/Sprachbetrieb: Änderungen gesperrt.");
    MemoryLease memory;if(!memory.available())return fail(r,"409 Conflict","Notruf/Sprachbetrieb: Änderungen gesperrt.");
    if(r->content_len==0||r->content_len>BodyLimit)return fail(r,"413 Payload Too Large","Anfrage zu groß oder leer.");
    uint32_t now=millis();if(lastWrite&&now-lastWrite<300)return fail(r,"429 Too Many Requests","Bitte kurz warten.");lastWrite=now;
    char* body=static_cast<char*>(heap_caps_malloc(r->content_len+1,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));if(!body)return fail(r,"503 Service Unavailable","Kein Anfragepuffer.");
    size_t read=0;uint32_t start=millis();bool receiveOK=true;
    while(read<r->content_len){if(busy.load()||millis()-start>2000){receiveOK=false;break;}int n=httpd_req_recv(r,body+read,std::min(size_t(1024),r->content_len-read));if(n<=0){receiveOK=false;break;}read+=n;}
    // Const input forces owned JSON strings before the receive buffer is released.
    body[read]=0;Document d(12288);auto error=receiveOK?deserializeJson(d,static_cast<const char*>(body),read,DeserializationOption::NestingLimit(5)):DeserializationError(DeserializationError::IncompleteInput);heap_caps_free(body);
    if(error||!d.is<JsonObject>())return fail(r,"400 Bad Request","Ungültige JSON-Anfrage.");
    String path=r->uri;
    if(path=="/api/config"){
        if(!d["config"].is<JsonObject>())return fail(r,"400 Bad Request","Konfigurationsobjekt fehlt.");String why;
        if(!device::patch(*saved,d["config"].as<JsonObjectConst>(),request->next,why))return fail(r,"400 Bad Request",why.c_str());
        bool ok=exchange(Operation::Config);if(ok){*saved=request->next;needsReboot=true;}return commandResult(r,ok,true);
    }
    if(path=="/api/command"){
        const char* action=d["action"]|"";
        if(!strcmp(action,"simulator")){if(!d["command"].is<unsigned>()||d["command"].as<unsigned>()>18)return fail(r,"400 Bad Request","Simulatorbefehl 0..18 erforderlich.");request->action=d["command"];return commandResult(r,exchange(Operation::Simulator));}
        if(!strcmp(action,"wifi_diagnose"))return commandResult(r,exchange(Operation::Scan));
        if(!strcmp(action,"reboot"))return commandResult(r,exchange(Operation::Reboot));
        if(!strcmp(action,"time_set")){if(!d["epoch_utc"].is<uint32_t>()||!touch08::Clock::valid(d["epoch_utc"]))return fail(r,"400 Bad Request","Gültige UTC-Zeit erforderlich.");request->epoch=d["epoch_utc"];return commandResult(r,exchange(Operation::Time));}
        return fail(r,"400 Bad Request","Unbekannter Bedienbefehl.");
    }
    if(path=="/api/service-ap/config"||path=="/api/account/password"){
        request->settings=settings;
        if(path=="/api/service-ap/config"){
            if(!d["ssid"].is<const char*>()||!printable(d["ssid"],1,32)||!d["password"].is<const char*>())return fail(r,"400 Bad Request","SSID: 1..32 druckbare ASCII-Zeichen.");
            const char* password=d["password"];if(password[0]&&!printable(password,8,63))return fail(r,"400 Bad Request","WLAN-Passwort: 8..63 druckbare ASCII-Zeichen.");
            strlcpy(request->settings.ssid,d["ssid"],sizeof(settings.ssid));if(password[0])strlcpy(request->settings.apPassword,password,sizeof(settings.apPassword));
        }else{
            if(!d["current_password"].is<const char*>()||!passwordMatches(d["current_password"]))return fail(r,"403 Forbidden","Aktuelles Webpasswort ist falsch.");
            const char* password=d["password"]|"";if(d["reset"].as<bool>())password="elena123";
            if(!printable(password,8,128))return fail(r,"400 Bad Request","Webpasswort: 8..128 druckbare ASCII-Zeichen.");
            esp_fill_random(request->settings.salt,16);hashPassword(password,request->settings.salt,request->settings.passwordHash);
        }
        bool ap=path=="/api/service-ap/config",ok=exchange(Operation::Settings);
        if(ok){settings=request->settings;if(ap)needsReboot=true;}return commandResult(r,ok,ap);
    }
    return fail(r,"404 Not Found","API nicht gefunden.");
}
inline bool apAllowed=true;
inline void networkTick(const device::Config& runtime){
    // Called only by loopTask. Correct an overlapping AP route before using STA;
    // the operating network keeps priority even if a call is already pending.
    // This changes only the AP netif/DHCP address, never STA mode or association.
    if(!ready.load()||!apAllowed)return;
    uint32_t sta=networkNumber(WiFi.localIP()),mask=networkNumber(WiFi.subnetMask());
    if(!sta&&runtime.ip_mode){network10::parse(runtime.static_ip,sta);network10::parse(runtime.netmask,mask);}
    uint32_t selected=serviceAddress(sta,mask);if(!selected||selected==apAddress.load())return;
    if(busy.load()&&!overlap(apAddress.load(),sta,mask))return;
    IPAddress ip(uint8_t(selected>>24),uint8_t(selected>>16),uint8_t(selected>>8),uint8_t(selected));
    bool ok=WiFi.softAPConfig(ip,ip,IPAddress(255,255,255,0));if(ok)apAddress=selected;apReady=ok;
}
inline void begin(const device::Config& c,bool enableAP=true){
    apAllowed=enableAP;loadSettings();
    strlcpy(activeSSID,settings.ssid,sizeof(activeSSID));
    void* memory=heap_caps_malloc(sizeof(Request),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(memory)request=new(memory) Request;
    saved=static_cast<device::Config*>(heap_caps_malloc(sizeof(device::Config),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    liveQueue=xQueueCreate(1,sizeof(Live));
    void* snapshotMemory=heap_caps_malloc(sizeof(Live),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(snapshotMemory)producer=new(snapshotMemory) Live;
    if(!request||!saved||!producer||!liveQueue||internalFree()<MinInternalHeap){if(enableAP)WiFi.softAPdisconnect(true);apReady=false;hardware::event("service_web_unavailable","memory");return;}*saved=c;
    uint32_t selected=0;
    if(enableAP){
    uint32_t sta=0,mask=0;if(c.ip_mode){network10::parse(c.static_ip,sta);network10::parse(c.netmask,mask);}selected=serviceAddress(sta,mask);if(!selected)return;
    // Startup only: preserve the existing STA credentials, IP setup and call sockets.
    if(!WiFi.mode(device::wifiConfigured(c)?WIFI_AP_STA:WIFI_AP))return;
    IPAddress ip(uint8_t(selected>>24),uint8_t(selected>>16),uint8_t(selected>>8),uint8_t(selected));
    bool ap=WiFi.softAPConfig(ip,ip,IPAddress(255,255,255,0))&&WiFi.softAP(settings.ssid,settings.apPassword,6,false,2);apAddress=selected;apReady=ap;
    }else{apAddress=0;apReady=false;}
    httpd_config_t config=HTTPD_DEFAULT_CONFIG();config.server_port=8080;config.task_priority=1;config.core_id=0;config.stack_size=10240;config.task_caps=MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT;config.max_open_sockets=3;config.max_uri_handlers=2;config.lru_purge_enable=true;config.recv_wait_timeout=1;config.send_wait_timeout=1;config.uri_match_fn=httpd_uri_match_wildcard;
    if(httpd_start(&server,&config)!=ESP_OK){if(enableAP)WiFi.softAPdisconnect(true);apReady=false;hardware::event("service_web_unavailable","http");return;}
    httpd_uri_t read={};read.uri="/*";read.method=HTTP_GET;read.handler=get;
    httpd_uri_t write={};write.uri="/*";write.method=HTTP_POST;write.handler=post;
    if(httpd_register_uri_handler(server,&read)!=ESP_OK||httpd_register_uri_handler(server,&write)!=ESP_OK){httpd_stop(server);server=nullptr;return;}
    ready=true;hardware::event("service_web_started",addressText(selected)+":8080");
}
}
