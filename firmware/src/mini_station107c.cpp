// Copyright (c) 2026 Joerg Harzmann. Synthetic headless Pi107b comparison fixture.
// Test endpoint only: no physical alarm input, I2S, codec, speaker or microphone.
#ifdef ELENA_SYNTHETIC107C
#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoJson.h>
#include <esp_wifi.h>
#include <esp_system.h>
#include <esp_heap_caps.h>
#include <freertos/queue.h>
#include <atomic>
#include "device_config.h"
#include "station_link.h"
#include "duplex_core.h"
#include "service_intercom.h"
#include "playback_gate94.h"
#include "playback_timing27.h"
#include "playback_reserve88.h"
#include "media_qos24.h"
#include "audio_timeline106.h"

namespace synthetic107c {
constexpr const char* Version="0.13.1-synthetic107c";
constexpr unsigned Capacity=32,Prefill=17;
struct Item {link07::AudioFrame frame;uint32_t queuedUs;};
device::Config cfg;
link07::Socket socket;
station83::Codec codec;
timeline106::Buffer* timeline=nullptr;portMUX_TYPE timelineMux=portMUX_INITIALIZER_UNLOCKED;
uint32_t maxPlcUs=0;
QueueHandle_t micQueue=nullptr,playQueue=nullptr;
StaticQueue_t playControl;
playback27::Timing timing;
portMUX_TYPE timingMux=portMUX_INITIALIZER_UNLOCKED;
std::atomic<uint16_t> contextEpoch{0};
std::atomic<bool> fullContext{false},speakerEnabled{false};
std::atomic<uint32_t> muteUntil{0},generated{0},missedSlots{0},micDrops{0},playDrops{0},sampleChecksum{0};
bool sourceReady=false,networkUp=false,networkConfigOK=false,requestOutstanding=false;
IPAddress centralIP;
uint32_t centralBoot=0,session=0,rxSeq=0,lastControl=0,welcomedAt=0,lastHello=0,lastBeat=0,lastAudio=0,requestId=0;
uint32_t sequenceRejects=0,audioSequenceRejects=0,audioGateRejects=0,rebootAt=0,lastReconnect=0,acknowledgedRequest=0;
uint8_t controlFlags=0,mediaFeatures=0;
uint16_t mediaEpoch=0;
int stationPriority=-1;
struct RadioEvent {uint32_t at,kind,reason;};
RadioEvent radioEvents[32]={};uint32_t radioCount=0;portMUX_TYPE radioMux=portMUX_INITIALIZER_UNLOCKED;
String serialLine;
bool discardLine=false;
bool contextReady(){return int32_t(millis()-muteUntil.load())>=0;}
bool idle(){return !requestOutstanding&&!(controlFlags&(link07::ACTIVE|link07::PENDING|service08::SERVICE));}
void setContext(bool full,uint16_t epoch){
    if(contextEpoch==epoch&&fullContext==full)return;
    speakerEnabled=false;muteUntil=millis()+160;contextEpoch=epoch;fullContext=full;
    xQueueReset(micQueue);xQueueReset(playQueue);
    portENTER_CRITICAL(&timelineMux);if(timeline)timeline->reset();portEXIT_CRITICAL(&timelineMux);
    portENTER_CRITICAL(&timingMux);timing.context(epoch);portEXIT_CRITICAL(&timingMux);
}
void clockTask(void*){
    // Absolute 20-ms schedule; skipped deadlines are counted, never filled by a burst.
    playback88::Reserve reserve;uint32_t next=micros();uint32_t sourceSlot=0;
    lab::Resampler timelineUp;uint16_t lastTimelineEpoch=0;
    static constexpr int16_t sine[20]={0,2531,4815,6627,7791,8192,7791,6627,4815,2531,0,-2531,-4815,-6627,-7791,-8192,-7791,-6627,-4815,-2531};
    for(;;){
        uint32_t now=micros();int32_t delay=int32_t(next-now);
        if(delay>0){vTaskDelay(pdMS_TO_TICKS(1));continue;}
        uint32_t skipped=uint32_t(now-next)/20000u;missedSlots+=skipped;sourceSlot+=skipped;next+=(skipped+1)*20000u;
        link07::AudioFrame f={};f.epoch=contextEpoch;f.audioFrame=sourceSlot;f.audioStamp=sourceSlot*160u;
        for(unsigned n=0;n<320;n++)f.data[n]=sourceSlot%50<45?sine[n%20]:0;
        ++sourceSlot;++generated;
        if(xQueueSend(micQueue,&f,0)!=pdTRUE){link07::AudioFrame old;xQueueReceive(micQueue,&old,0);xQueueSend(micQueue,&f,0);++micDrops;}
        bool enabled=speakerEnabled&&contextReady();uint8_t target=fullContext?Prefill:0;
        int16_t narrow[160]={};uint32_t at=micros();portENTER_CRITICAL(&timelineMux);uint8_t queued=timeline->queued();
        bool take=reserve.consume(enabled,contextEpoch,queued,target,at),prefilling=enabled&&!take;
        bool received=false;if(enabled&&take)received=timeline->take(narrow,at);uint32_t residence=timeline->lastResidenceUs;portEXIT_CRITICAL(&timelineMux);
        uint32_t work=micros()-at;if(work>maxPlcUs)maxPlcUs=work;
        if(lastTimelineEpoch!=contextEpoch){timelineUp.reset();lastTimelineEpoch=contextEpoch;}
        bool epochOK=enabled&&take;if(epochOK)timelineUp.up(narrow,f.data);
        portENTER_CRITICAL(&timingMux);
        if(reserve.started)timing.prefillStart(at,target,reserve.delayUs);
        timing.codec(at,queued,enabled,received,true,prefilling);if(received)timing.residence(residence);
        portEXIT_CRITICAL(&timingMux);
        if(epochOK){uint32_t sum=sampleChecksum;for(auto v:f.data)sum=sum*33u+uint16_t(v);sampleChecksum=sum;}

    }
}
void pushEncoded(const uint8_t* b){
    if(!timeline||!contextReady())return;
    uint32_t frame=lab::get32(b+2),stamp=lab::get32(b+6),at=micros();
    portENTER_CRITICAL(&timelineMux);bool ok=timeline->push(frame,stamp,b+10,at);unsigned queued=timeline->queued();portEXIT_CRITICAL(&timelineMux);
    portENTER_CRITICAL(&timingMux);timing.arrival(at,queued,!ok);portEXIT_CRITICAL(&timingMux);
}
void stationNetwork(){
    // Same acceptance, sequencing, media epoch and bounded transmission policy as Pi107b.
    uint32_t now=millis();
    if(now-lastHello>=1000&&(!session||now-lastControl>3000)){lastHello=now;socket.send(link07::HELLO,1,centralIP,0);}
    link07::Packet p;IPAddress ip;
    for(int count=0;count<12&&socket.receive(p,ip);count++){
        if(ip!=centralIP||p.role!=0)continue;
        if(p.type==link07::WELCOME&&p.size==4&&lab::get32(p.data)==socket.boot()){
            if(p.boot==centralBoot&&int32_t(p.seq-rxSeq)<=0)continue;
            if(p.boot!=centralBoot&&lastControl&&now-lastControl<3000)continue;
            if(centralBoot!=p.boot||session!=p.session){socket.cancelPending();welcomedAt=now;codec.reset();}
            centralBoot=p.boot;session=p.session;rxSeq=p.seq;lastBeat=now-1000;continue;
        }
        if(!wire09::accept(p.boot,p.session,p.seq,centralBoot,session,rxSeq)){++sequenceRejects;if(p.type==link07::AUDIO)++audioSequenceRejects;continue;}
        if(p.type==link07::CONTROL&&p.size==13){
            if(lab::get16(p.data+10)!=mediaEpoch||((controlFlags^p.data[0])&(link07::ACTIVE|link07::PC_TALK)))socket.cancelPending();
            controlFlags=p.data[0];lastControl=now;acknowledgedRequest=lab::get32(p.data+1);
            if(acknowledgedRequest==requestId&&!(controlFlags&(link07::ACTIVE|link07::PENDING)))requestOutstanding=false;
            mediaFeatures=p.data[9];mediaEpoch=lab::get16(p.data+10);setContext(mediaFeatures&duplex09::Full,mediaEpoch);
        }else if(p.type==link07::AUDIO&&p.size==station83::PayloadBytes&&(controlFlags&link07::ACTIVE)&&(controlFlags&link07::PC_TALK)&&(mediaFeatures&duplex09::MediaReady)&&lab::get16(p.data)==mediaEpoch){
            pushEncoded(p.data);lastAudio=now;
        }else if(p.type==link07::AUDIO)++audioGateRejects;
    }
    if(session&&now-lastBeat>=100){
        lastBeat=now;uint8_t b[12];lab::put32(b,requestId);
        b[4]=service08::CAPABLE|wire09::RequestState|(requestOutstanding?wire09::RequestPending:0);
        b[5]=sourceReady;lab::put16(b+6,sourceReady?5792:0);
        // Legacy full-duplex capability bits mean safe echo-free test source HERE.
        // No acoustic coupling exists. This is explicitly NOT a measured AEC status.
        // Never use this fixture with a physical microphone or speaker.
        b[8]=sourceReady?3:0;b[9]=9;lab::put16(b+10,contextReady()?mediaEpoch:0);
        socket.send(link07::HEARTBEAT,1,centralIP,session,b,sizeof(b));
    }
    if(wire09::controlExpired(now,lastControl,welcomedAt)){controlFlags=0;mediaFeatures=0;session=0;}
    speakerEnabled=playback94::demanded(controlFlags&link07::ACTIVE,controlFlags&link07::PC_TALK,mediaFeatures&duplex09::Full,now-lastControl,now-lastAudio)&&sourceReady&&contextReady();
    link07::AudioFrame f;
    for(int count=0;count<5&&xQueueReceive(micQueue,&f,0)==pdTRUE;count++){
        if(session&&(controlFlags&link07::ACTIVE)&&(mediaFeatures&duplex09::MediaReady)&&f.epoch==mediaEpoch&&(!(controlFlags&link07::PC_TALK)||(mediaFeatures&duplex09::Full))&&sourceReady){
            uint8_t b[station83::PayloadBytes];lab::put16(b,mediaEpoch);lab::put32(b+2,f.audioFrame);lab::put32(b+6,f.audioStamp);codec.encode(f.data,mediaEpoch,b+10);socket.send(link07::AUDIO,1,centralIP,session,b,sizeof(b));
        }
    }
}
void timingJson(JsonObject o){
    portENTER_CRITICAL(&timelineMux);
    auto missing=timeline->missing,late=timeline->late,duplicate=timeline->duplicate,overflow=timeline->overflow,invalid=timeline->invalid,concealed=timeline->plc.concealed,muted=timeline->plc.muted;
    auto resync=timeline->resync,lateResync=timeline->lateResyncs,stale=timeline->staleRejected,maxShift=timeline->maxTotalLateShiftFrames;
    portEXIT_CRITICAL(&timelineMux);
    o["timeline_missing"]=missing;o["timeline_late"]=late;o["timeline_duplicate"]=duplicate;o["timeline_overflow"]=overflow;o["timeline_invalid"]=invalid;o["plc_frames"]=concealed;o["plc_muted_frames"]=muted;
    o["timeline_resyncs"]=resync;o["timeline_late_resyncs"]=lateResync;o["timeline_stale_rejected"]=stale;o["timeline_max_total_late_shift_frames"]=maxShift;o["plc_max_work_us"]=maxPlcUs;

    portENTER_CRITICAL(&timingMux);auto s=timing.s;portEXIT_CRITICAL(&timingMux);
    o["synthetic_playout"]=true;o["physical_audio_measured"]=false;o["queued"]=timeline?timeline->queued():0;o["capacity_frames"]=Capacity;o["prefill_frames"]=Prefill;
    o["received"]=s.received;o["played"]=s.played;o["empty"]=s.empty;o["epoch_discarded"]=s.discardedEpoch;o["max_arrival_gap_us"]=s.maxArrivalGapUs;o["max_codec_gap_us"]=s.maxCodecGapUs;
    o["prefill_starts"]=s.prefillStarts;o["prefill_wait_frames"]=s.prefillWaitFrames;o["max_prefill_us"]=s.maxPrefillUs;o["max_queued"]=s.maxQueued;o["events"]=s.events;
    o["wait_count"]=s.waitCount;o["wait_avg_us"]=s.waitCount?uint32_t(s.waitTotalUs/s.waitCount):0;o["wait_min_us"]=s.waitCount?s.waitMinUs:0;o["wait_max_us"]=s.waitMaxUs;
}
void status(JsonObject o){
    o["version"]=Version;o["board"]="ESP32-S3FH4R2 Mini synthetic";o["role"]="fahrkorb";o["synthetic"]=true;o["physical_alarm_input"]=false;
    o["aec_enabled"]=false;o["aec_ready"]=false;o["physical_audio_measured"]=false;o["full_duplex_source_ready"]=sourceReady;o["wire_aec_compatibility"]=true;
    o["configured"]=device::configured(cfg);o["wifi_connected"]=networkUp;o["ip"]=WiFi.localIP().toString();o["rssi"]=networkUp?WiFi.RSSI():0;o["uptime_ms"]=millis();o["reset_reason"]=esp_reset_reason();
    o["free_heap"]=ESP.getFreeHeap();o["minimum_free_heap"]=ESP.getMinFreeHeap();o["internal_free"]=heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);o["internal_largest"]=heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);o["psram_bytes"]=ESP.getPsramSize();
    o["central_link"]=session!=0&&!wire09::controlExpired(millis(),lastControl,welcomedAt);o["station_codec"]=station83::CodecName;o["station_bitrate"]=64000;o["station_protocol_version"]=wire09::Version;o["station_audio_bytes"]=station83::AudioBytes;o["flags"]=controlFlags;o["media_features"]=mediaFeatures;o["media_epoch"]=mediaEpoch;o["session"]=session;
    o["request_outstanding"]=requestOutstanding;o["service_active"]=bool(controlFlags&service08::SERVICE);o["link_auth_errors"]=socket.authErrors;o["bad_packets"]=socket.badPackets;
    o["sequence_rejects"]=sequenceRejects;o["audio_sequence_rejects"]=audioSequenceRejects;o["audio_gate_rejects"]=audioGateRejects;o["mic_dropped"]=micDrops.load();o["play_dropped"]=playDrops.load();o["mic_drops"]=micDrops.load();o["play_drops"]=playDrops.load();o["link_sequence_rejects"]=sequenceRejects;o["link_audio_sequence_rejects"]=audioSequenceRejects;o["link_audio_gate_rejects"]=audioGateRejects;
    o["generated_frames"]=generated.load();o["source_missed_slots"]=missedSlots.load();o["decoded_checksum"]=sampleChecksum.load();o["loop_stack_min_free_bytes"]=uxTaskGetStackHighWaterMark(nullptr);o["loop_priority"]=uxTaskPriorityGet(nullptr);
    o["wlan_associated"]=WiFi.status()==WL_CONNECTED;o["driver_status"]=int(WiFi.status());
    auto radio=o.createNestedObject("radio_events");RadioEvent events[32];uint32_t count;
    portENTER_CRITICAL(&radioMux);count=radioCount;for(unsigned n=0;n<32;n++)events[n]=radioEvents[n];portEXIT_CRITICAL(&radioMux);
    radio["total"]=count;auto rows=radio.createNestedArray("events");unsigned size=std::min<uint32_t>(count,32u);for(unsigned n=0;n<size;n++){auto& e=events[(count-size+n)%32];auto row=rows.createNestedArray();row.add(e.at);row.add(e.kind);row.add(e.reason);}
    auto w=o.createNestedObject("wifi_diagnostics");uint8_t protocols=0;esp_wifi_get_protocol(WIFI_IF_STA,&protocols);w["protocols"]=protocols;w["channel"]=WiFi.channel();w["bssid"]=WiFi.BSSIDstr();w["power_save"]=0;w["internal_free"]=heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);w["internal_minimum"]=heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);w["internal_largest"]=heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
    unsigned disconnected=0;for(unsigned n=0;n<size;n++)if(events[(count-size+n)%32].reason)++disconnected;w["disconnects"]=disconnected;
    auto t=o.createNestedObject("station_tx");auto& a=socket.tx;t["requested"]=a.requested;t["submitted"]=a.submitted;t["unavailable"]=a.unavailable;t["encode_errors"]=a.encodeErrors;t["submit_errors"]=a.submitErrors;t["audio_requested"]=a.audioRequested;t["audio_submitted"]=a.audioSubmitted;t["audio_rejected"]=a.audioRejected;t["last_submit_errno"]=a.lastSubmitErrno;
    socket.ingressStatus(o.createNestedObject("station_rx"));socket.egressStatus(o.createNestedObject("station_egress"));timingJson(o.createNestedObject("playback_timing"));
}
void usb(){
    for(unsigned n=0;n<256&&Serial.available();n++){
        char ch=Serial.read();if(ch=='\r')continue;
        if(ch!='\n'){if(!discardLine){if(serialLine.length()<6144)serialLine+=ch;else{discardLine=true;serialLine="";}}continue;}
        if(discardLine){discardLine=false;serialLine="";continue;}
        DynamicJsonDocument req(8192),res(16384);if(deserializeJson(req,serialLine)){serialLine="";continue;}serialLine="";
        res["id"]=req["id"];res["ok"]=true;String cmd=req["cmd"]|"";
        if(cmd=="hello"||cmd=="status")status(res.createNestedObject("status"));
        else if(cmd=="config_get"){auto c=res.createNestedObject("config");device::publicConfig(cfg,c);c["version"]=Version;c["board"]="ESP32-S3FH4R2 Mini synthetic";c["aec_enabled"]=false;}
        else if(cmd=="sequence_audit")socket.sequenceAudit(res.createNestedObject("sequence_audit"),req["first"]|0u,req["count"]|0u);
        else if(cmd=="reboot"&&idle())rebootAt=millis()+300;
        else if(cmd=="config_set"&&idle()){
            // Provision only while idle. Authentication and anti-replay remain unchanged.
            auto next=static_cast<device::Config*>(heap_caps_malloc(sizeof(device::Config),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));String error;
            if(!next||!device::patch(cfg,req["config"].as<JsonObjectConst>(),*next,error)){res["ok"]=false;res["error"]=next?error:"configuration allocation";}
            else{next->aec_enabled=0;next->crc=lab::crc32(next,offsetof(device::Config,crc));Preferences p;bool ok=p.begin("elena-syn107c",false)&&p.putBytes("config",next,sizeof(*next))==sizeof(*next);p.end();if(ok){cfg=*next;rebootAt=millis()+300;}else{res["ok"]=false;res["error"]="configuration persistence";}}
            if(next)heap_caps_free(next);
        }else if(cmd=="call"&&idle()){++requestId;requestOutstanding=true;}
        else{res["ok"]=false;res["error"]="unsupported command or active call";}
        serializeJson(res,Serial);Serial.println();
    }
}
void begin(){
    Serial.begin(115200);Serial.setRxBufferSize(8192);serialLine.reserve(6144);cfg=device::defaults();cfg.aec_enabled=0;
    WiFi.onEvent([](arduino_event_id_t event,arduino_event_info_t info){
        if(event!=ARDUINO_EVENT_WIFI_STA_CONNECTED&&event!=ARDUINO_EVENT_WIFI_STA_DISCONNECTED&&event!=ARDUINO_EVENT_WIFI_STA_GOT_IP)return;
        RadioEvent e{millis(),uint32_t(event),event==ARDUINO_EVENT_WIFI_STA_DISCONNECTED?uint32_t(info.wifi_sta_disconnected.reason):0};
        portENTER_CRITICAL(&radioMux);radioEvents[radioCount++%32]=e;portEXIT_CRITICAL(&radioMux);
    });
    Preferences p;if(p.begin("elena-syn107c",true)){if(p.getBytesLength("config")==sizeof(cfg)){static device::Config loaded;p.getBytes("config",&loaded,sizeof(loaded));if(loaded.magic==cfg.magic&&loaded.role==1&&loaded.crc==lab::crc32(&loaded,offsetof(device::Config,crc)))cfg=loaded;}p.end();}cfg.aec_enabled=0;
    void* memory=heap_caps_malloc(sizeof(timeline106::Buffer),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(memory){timeline=new(memory) timeline106::Buffer;timeline->reset();}
    micQueue=xQueueCreate(5,sizeof(link07::AudioFrame));auto storage=static_cast<uint8_t*>(heap_caps_malloc(Capacity*sizeof(Item),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    if(storage)playQueue=xQueueCreateStatic(Capacity,sizeof(Item),storage,&playControl);
    sourceReady=micQueue&&playQueue&&timeline;if(sourceReady)sourceReady=xTaskCreatePinnedToCore(clockTask,"synthetic_clock",6144,nullptr,5,nullptr,1)==pdPASS;
    centralIP.fromString(cfg.central_ip);
    if(device::wifiConfigured(cfg)){
        WiFi.persistent(false);WiFi.mode(WIFI_STA);WiFi.setSleep(false);WiFi.setAutoReconnect(true);WiFi.setScanMethod(WIFI_ALL_CHANNEL_SCAN);WiFi.setSortMethod(WIFI_CONNECT_AP_BY_SIGNAL);
        IPAddress local,gateway,mask,dns;bool ok=true;
        if(cfg.ip_mode){local.fromString(cfg.static_ip);gateway.fromString(cfg.gateway);mask.fromString(cfg.netmask);dns.fromString(cfg.dns);ok=WiFi.STA.begin()&&WiFi.STA.config(local,gateway,mask,dns);}
        else ok=WiFi.STA.begin()&&WiFi.STA.config(IPAddress(uint32_t(0)),IPAddress(uint32_t(0)),IPAddress(uint32_t(0)));
        networkConfigOK=ok;if(ok){networkConfigOK=esp_wifi_set_protocol(WIFI_IF_STA,WIFI_PROTOCOL_11B|WIFI_PROTOCOL_11G|WIFI_PROTOCOL_11N)==ESP_OK;WiFi.begin(cfg.ssid,cfg.wifi_password);}
    }
    vTaskPrioritySet(nullptr,4);
}
void tick(){
    usb();if(rebootAt&&int32_t(millis()-rebootAt)>=0&&idle())ESP.restart();
    bool up=WiFi.status()==WL_CONNECTED&&device::configured(cfg);
    if(up&&!networkUp){networkUp=true;socket.begin(cfg.link_key,cfg.station_port);stationPriority=media24::prioritizeDatagramPort(cfg.station_port,media24::StationTos);session=0;centralBoot=0;rxSeq=0;lastHello=millis()-1000;lastControl=0;welcomedAt=0;}
    if(!up&&networkUp){networkUp=false;session=0;controlFlags=0;mediaFeatures=0;speakerEnabled=false;socket.cancelPending();}
    if(networkUp&&sourceReady){socket.poll();stationNetwork();}
    if(device::wifiConfigured(cfg)&&WiFi.status()!=WL_CONNECTED&&millis()-lastReconnect>20000){lastReconnect=millis();WiFi.reconnect();}
    vTaskDelay(1);
}
}
void setup(){synthetic107c::begin();}
void loop(){synthetic107c::tick();}
#endif
