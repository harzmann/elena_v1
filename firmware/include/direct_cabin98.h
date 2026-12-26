#pragma once
// Copyright (c) 2026 Joerg Harzmann. Direct pilot media; Pi provides IP routing and bounded management only.
#include <esp_http_server.h>
#include <mbedtls/base64.h>
extern "C" {
#include <mbedtls/constant_time.h>
}
#include <sys/socket.h>
#include "direct_core98.h"
#include "elena_voice11.h"
#include "direct_clock98.h"
#include "usb_json37.h"
void statusJson(JsonObject);
namespace direct98 {
inline Central* core=nullptr;
inline uint32_t generation=0,nextMedia=0,rxRtp=0,txRtp=0,missed=0,micEmpty=0,lastCompleted=0;
inline unsigned pendingType=0,attempts=0,currentType=0;
inline uint32_t pendingAt=0,retryAt=0;
inline bool reconnectPending=false;
inline playback31::Reserve micReserve;inline uint32_t micPrefillWait=0,micPrefillStarts=0,micPrefillMaxUs=0;
inline constexpr unsigned MicPrefillFrames=3;
inline bool busy(){return pendingType||requestOutstanding||(core&&(core->started||core->closing||core->sip.state!=lab::SipState::Idle));}
inline bool request(unsigned type){
    if(type!=1&&type!=3)return false;
    if(type==3&&(busy()||!core||!cloud11::io.ready.load()))return false;
    if(type==1&&currentType==1&&busy())return true;
    if(type==1&&core&&currentType==3)core->end(true);
    pendingType=type;pendingAt=millis();retryAt=0;attempts=0;hardware::event("direct_call_queued",String(type));
    if(type==1){requestId++;requestOutstanding=true;}return true;
}
inline void metrics(JsonObject o){
    o["architecture"]="direct_cabin";o["cloud_connected"]=cloud11::io.ready.load();
    o["generation"]=generation;o["cloud_phase"]=cloud11::phase.load();o["cloud_rtp_rx"]=rxRtp;o["cloud_rtp_tx"]=txRtp;
    o["cloud_media_sent"]=cloud11::io.txMediaSent.load();o["cloud_media_expired"]=cloud11::io.txMediaExpired.load();o["cloud_write_errors"]=cloud11::io.writeErrors.load();o["cloud_queue_drops"]=cloud11::io.drops.load();o["media_schedule_missed"]=missed;o["mic_empty"]=micEmpty;o["pending"]=bool(pendingType);o["busy"]=busy();
    o["mic_prefill_frames"]=MicPrefillFrames;o["mic_prefill_wait_frames"]=micPrefillWait;o["mic_prefill_starts"]=micPrefillStarts;o["mic_prefill_max_us"]=micPrefillMaxUs;
    o["p100_id"]=cfg.p100_id;o["device_id"]=cfg.elena_device_id;o["host"]=cfg.elena_host;
    const char* names[]={"sip_state","p100_state","speaking","media_epoch","media_ready","full_duplex","fallback_reason","rtp_lost","rtp_late","rtp_overflow","rtp_resync","rtp_queued","rtp_port","calls_completed","call_failed","call_success","last_options_ms","operator_connected","mic_enabled","p100_attempts"};
    auto call=o.createNestedObject("call");for(unsigned i=0;i<20;i++)call[names[i]]=core?central_metric(core,i):0;
    if(core){call["rtp_rx_sequence_gaps"]=core->jitter.rxGaps;call["rtp_rx_old"]=core->jitter.rxOld;call["rtp_rx_duplicates"]=core->jitter.rxDuplicates;call["rtp_prefill_frames"]=core->jitter.prefillFrames();call["rtp_wait_count"]=core->jitter.waitCount;call["rtp_wait_avg_us"]=core->jitter.waitCount?core->jitter.waitTotalUs/core->jitter.waitCount:0;}
}
struct Job {uint32_t id;char body[1536];};
inline QueueHandle_t jobs=nullptr;inline SemaphoreHandle_t snapshotMutex=nullptr;
inline Job* jobStorage=nullptr;inline device::Config* configurationStorage=nullptr;
inline char* snapshot=nullptr;inline char* httpCopy=nullptr;inline uint32_t snapshotAt=0,jobId=0,jobDone=0;
inline bool managementStarted=false;inline uint32_t managementAttemptAt=0;
inline bool jobOkay=false,requiresReboot=false;inline char jobError[96]={};
inline bool authorize(httpd_req_t* req){
    sockaddr_storage peer={};socklen_t n=sizeof(peer);IPAddress manager;manager.fromString(cfg.central_ip);
    const uint8_t* address=nullptr;
    if(getpeername(httpd_req_to_sockfd(req),(sockaddr*)&peer,&n)==0){
        if(peer.ss_family==AF_INET)address=(const uint8_t*)&((sockaddr_in*)&peer)->sin_addr;
        else if(peer.ss_family==AF_INET6){auto* v=(sockaddr_in6*)&peer;const uint8_t prefix[12]={0,0,0,0,0,0,0,0,0,0,255,255};if(memcmp(v->sin6_addr.s6_addr,prefix,12)==0)address=v->sin6_addr.s6_addr+12;}
    }
    bool allowed=address;for(unsigned i=0;allowed&&i<4;i++)allowed=address[i]==manager[i];
    if(!allowed){httpd_resp_send_err(req,HTTPD_403_FORBIDDEN,"Pi management interface required");return false;}
    char actual[128]={},expected[65]={};unsigned char credentials[80]={};size_t size=0;
    bool ok=httpd_req_get_hdr_value_str(req,"Authorization",actual,sizeof(actual))==ESP_OK&&memcmp(actual,"Basic ",6)==0;
    ok=ok&&mbedtls_base64_decode(credentials,sizeof(credentials),&size,(const unsigned char*)actual+6,strlen(actual)-6)==0&&size==70&&memcmp(credentials,"elena:",6)==0;
    if(ok){for(unsigned i=0;i<64;i++){expected[i]=tolower((unsigned char)cfg.link_key[i]);credentials[i+6]=tolower(credentials[i+6]);}ok=mbedtls_ct_memcmp(credentials+6,expected,64)==0;}
    if(!ok){httpd_resp_set_hdr(req,"WWW-Authenticate","Basic realm=\"ELENA Pi management\"");httpd_resp_send_err(req,HTTPD_401_UNAUTHORIZED,"Authentication required");return false;}return true;
}
inline esp_err_t unavailable(httpd_req_t* req,const char* why){httpd_resp_set_status(req,"503 Service Unavailable");return httpd_resp_send(req,why,HTTPD_RESP_USE_STRLEN);}
inline esp_err_t getStatus(httpd_req_t* req){
    if(!authorize(req))return ESP_OK;
    if(!snapshot||!snapshotMutex||xSemaphoreTake(snapshotMutex,pdMS_TO_TICKS(5))!=pdTRUE)return unavailable(req,"Snapshot unavailable");
    memcpy(httpCopy,snapshot,12288);xSemaphoreGive(snapshotMutex);
    if(httpCopy[0]!='{')return unavailable(req,"Starting");
    httpd_resp_set_type(req,"application/json");httpd_resp_set_hdr(req,"Cache-Control","no-store");return httpd_resp_send(req,httpCopy,HTTPD_RESP_USE_STRLEN);
}
inline esp_err_t postCommand(httpd_req_t* req){
    if(!authorize(req))return ESP_OK;
    if(req->content_len<=0||req->content_len>=sizeof(Job::body))return httpd_resp_send_err(req,HTTPD_413_CONTENT_TOO_LARGE,"Command exceeds bound");
    Job job={};job.id=++jobId;size_t at=0;uint32_t started=millis();
    while(at<req->content_len&&millis()-started<2000){int n=httpd_req_recv(req,job.body+at,req->content_len-at);if(n<=0)return ESP_FAIL;at+=n;}
    if(at!=req->content_len)return ESP_FAIL;
    if(!jobs||xQueueSend(jobs,&job,0)!=pdTRUE)return unavailable(req,"Management queue full");
    char body[48];snprintf(body,sizeof(body),"{\"job\":%lu}",(unsigned long)job.id);httpd_resp_set_status(req,"202 Accepted");httpd_resp_set_type(req,"application/json");return httpd_resp_send(req,body,HTTPD_RESP_USE_STRLEN);
}
inline bool startManagement(){
    httpd_config_t config=HTTPD_DEFAULT_CONFIG();config.server_port=80;config.task_priority=1;config.core_id=0;config.stack_size=8192;config.max_open_sockets=2;config.backlog_conn=2;config.recv_wait_timeout=1;config.send_wait_timeout=1;
    httpd_handle_t server=nullptr;if(httpd_start(&server,&config)!=ESP_OK)return false;
    httpd_uri_t get={};get.uri="/api/direct/status";get.method=HTTP_GET;get.handler=getStatus;
    httpd_uri_t post={};post.uri="/api/direct/command";post.method=HTTP_POST;post.handler=postCommand;
    httpd_register_uri_handler(server,&get);httpd_register_uri_handler(server,&post);return true;
}
inline void begin(){
    clock18::begin();cloud11::begin(cfg);
    jobs=xQueueCreate(2,sizeof(Job));snapshotMutex=xSemaphoreCreateMutex();
    jobStorage=(Job*)heap_caps_calloc(1,sizeof(Job),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);configurationStorage=(device::Config*)heap_caps_malloc(sizeof(device::Config),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    snapshot=(char*)heap_caps_calloc(1,12288,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);httpCopy=(char*)heap_caps_calloc(1,12288,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    // The TCP/IP stack is initialized by WiFi setup afterwards. Start HTTP only after an IP is present.
}
inline void management(uint32_t now){
    if(jobs&&jobStorage&&xQueueReceive(jobs,jobStorage,0)==pdTRUE){
        const Job& job=*jobStorage;
        usb37::Document d(3072);bool ok=!deserializeJson(d,job.body);String command=d["action"]|"";String error;
        // The audio/control owner arbitrates again after the physical alarm input.
        if(!ok)error="Invalid command";
        else if(command=="check_call"){if(!request(3))error="Notruf or voice active";}
        else if(command=="configure"){
            if(!configurationStorage){jobDone=job.id;jobOkay=false;strlcpy(jobError,"Configuration storage unavailable",sizeof(jobError));return;}
            device::Config& next=*configurationStorage;
            if(busy())error="Notruf or voice active";
            else if(requiresReboot)error="Restart before another settings write";
            else if(!d["settings"].is<JsonObject>())error="Settings object required";
            else if(!device::patch(cfg,d["settings"].as<JsonObjectConst>(),next,error)){}
            else if(!device::save(next))error="NVS save failed";
            else requiresReboot=true;
        }else if(command=="reboot"){if(busy())error="Notruf or voice active";else rebootAt=now+500;}
        else error="Unknown command";
        jobDone=job.id;jobOkay=error.isEmpty();strlcpy(jobError,error.c_str(),sizeof(jobError));
    }
    if(now-snapshotAt<500)return;snapshotAt=now;
    usb37::Document d(16384);statusJson(d.to<JsonObject>());device::publicConfig(cfg,d.createNestedObject("configuration"));
    auto jobResult=d.createNestedObject("management");jobResult["completed_job"]=jobDone;jobResult["ok"]=jobOkay;jobResult["error"]=jobError;jobResult["requires_reboot"]=requiresReboot;
    if(d.overflowed()||measureJson(d)>=12288||!snapshot||!snapshotMutex||xSemaphoreTake(snapshotMutex,0)!=pdTRUE)return;
    serializeJson(d,snapshot,12288);xSemaphoreGive(snapshotMutex);
}
inline void tick(){
    uint32_t now=millis();clock18::tick(hardware::snapshot(),networkUp,now);
    if(networkUp&&!managementStarted&&!busy()&&jobs&&snapshotMutex&&snapshot&&httpCopy&&now-managementAttemptAt>=1000){managementAttemptAt=now;managementStarted=startManagement();}
    bool connected=cloud11::io.ready.load();
    if(core&&(!connected||generation!=cloud11::io.generation.load())){
        if(currentType==1&&busy()&&!pendingType){pendingType=1;retryAt=now+5000;}
        central_delete(core);core=nullptr;audio07::enable(false);controlFlags=mediaFeatures=0;
    }
    if(connected&&!core){
        generation=cloud11::io.generation.load();core=(Central*)central_new("172.30.88.20","172.30.88.10",cloud11::localSip,cloud11::localRtp,esp_random(),cfg.p100_id,cfg.duplex_mode,cfg.max_call_s);
        nextMedia=now;lastCompleted=0;
    }
    if(core){
        central_peer(core,networkUp,audio07::ready,audio07::aecReady(),audio07::contextReady()?mediaEpoch:0);
        for(unsigned n=0;n<8;n++){
            auto* p=cloud11::io.take(cloud11::io.rxSip);if(!p)break;
            if(p->kind==3){StaticJsonDocument<512>d;if(!deserializeJson(d,p->data,p->size))central_operator(core,d["sip_call_id"]|"",d["sequence"]|0u,d["state"]|"");}
            else central_sip_rx(core,(char*)p->data,p->size,now);free(p);
        }
        for(unsigned n=0;n<12;n++){auto*p=cloud11::io.take(cloud11::io.rxRtp);if(!p)break;if(p->port==core->sip.remoteRtp){central_rtp_rx(core,p->data,p->size,now);rxRtp++;}free(p);}
        central_tick(core,now);
        if(core->incoming&&core->started)currentType=1;
        if(core->completed!=lastCompleted){
            lastCompleted=core->completed;hardware::event(core->failed?"direct_call_failed":"direct_call_finished",String(currentType));
            if(currentType==1&&core->failed&&attempts<2&&!pendingType){pendingType=1;retryAt=now+5000;}
            else if(!pendingType)requestOutstanding=false;
        }
        if(pendingType&&core->sip.state==lab::SipState::Idle&&!core->started&&!core->closing&&int32_t(now-retryAt)>=0&&core->sip.lastOptionsOk&&now-core->sip.lastOptionsOk<15000){
            if(central_request(core,pendingType,now)){currentType=pendingType;pendingType=0;attempts++;hardware::event("direct_call_started",String(currentType));}
        }
        uint8_t c[13];central_control(core,c,requestId,pendingType,clock18::utc());
        controlFlags=c[0];mediaFeatures=c[9];mediaEpoch=lab::get16(c+10);lastControl=now;session=1;acknowledgedRequest=requestId;
        centralSpeaking=(c[12]&2)!=0;waitingOperator=(c[12]&4)&&!(c[0]&1);audio07::setContext(mediaFeatures&duplex09::Full,mediaEpoch);
        const unsigned due=direct98FramesDue(now,nextMedia,missed);
        for(unsigned frame=0;frame<due;frame++){
            static AudioFrame mic,speaker;static uint8_t packet[172];memset(mic.data,0,640);
            bool enabled=core->media.tx(duplex09::F)&&audio07::contextReady();bool got=false;
            const bool takeMic=micReserve.consume(enabled,mediaEpoch,audio07::micQueue?uxQueueMessagesWaiting(audio07::micQueue):0,MicPrefillFrames,micros());
            if(micReserve.started){micPrefillStarts++;if(micReserve.delayUs>micPrefillMaxUs)micPrefillMaxUs=micReserve.delayUs;}
            if(enabled&&takeMic){got=audio07::micQueue&&xQueueReceive(audio07::micQueue,&mic,0)==pdTRUE&&mic.epoch==mediaEpoch;if(!got)micEmpty++;}
            else if(enabled)micPrefillWait++;
            else if(audio07::micQueue){AudioFrame discard;for(int n=0;n<5&&xQueueReceive(audio07::micQueue,&discard,0)==pdTRUE;n++){}}
            if(!got)memset(mic.data,0,640);
            int flags=central_media(core,packet,mic.data,speaker.data,now);
            if(flags&1){if(cloud11::io.send(2,core->sip.remoteRtp,packet,172))txRtp++;}
            if(flags&2){speaker.epoch=mediaEpoch;audio07::push(speaker);lastAudio=now;}
        }
        for(unsigned n=0;n<8;n++){auto s=core->sip.pop();if(s.empty())break;cloud11::io.send(1,5060,s.data(),s.size());}
        for(unsigned n=0;n<4&&core->sip.gotInfo;n++){
            auto body=core->sip.infoBody;core->sip.gotInfo=false;StaticJsonDocument<512>d;
            if(!deserializeJson(d,body.c_str(),body.size()))central_remote_control(core,d["talk"].is<bool>()&&d["station"]==1?int(d["talk"].as<bool>()):-1,d["duplex_capable"].is<bool>()?int(d["duplex_capable"].as<bool>()):-1,d["media_ready"]==true?(d["media_epoch"]|0u):0u,now);
        }
    }else{session=0;controlFlags=pendingType?link07::PENDING:0;mediaFeatures=0;}
    audio07::enable(core&&core->media.ready()&&(controlFlags&link07::PC_TALK));management(now);
}
}
