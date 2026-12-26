#pragma once
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_heap_caps.h>
#include <atomic>
#include "device_config.h"
#include "wifi_diagnostics_policy14.h"

namespace wifi14 {
inline std::atomic<int> disconnectReason{0};
inline std::atomic<uint32_t> disconnectCount{0};
inline std::atomic<bool> associated{false};
inline bool running=false,scanPending=false,scanned=false,found=false,scanFailed=false,enterprise=false,timedOut=false;
inline uint32_t startedAt=0;inline int channel=0,scanRSSI=0;inline bool blocked=false;
inline void begin(){
    WiFi.onEvent([](arduino_event_id_t event,arduino_event_info_t info){
        if(event==ARDUINO_EVENT_WIFI_STA_CONNECTED){associated=true;disconnectReason=0;}
        else if(event==ARDUINO_EVENT_WIFI_STA_DISCONNECTED){associated=false;disconnectReason=info.wifi_sta_disconnected.reason;disconnectCount.fetch_add(1);}
        else if(event==ARDUINO_EVENT_WIFI_STA_STOP)associated=false;
    });
}
inline void scanResult(const device::Config& c,int count){
    scanned=true;found=false;scanRSSI=-127;channel=0;enterprise=false;
    for(int i=0;i<count;i++)if(WiFi.SSID(i)==c.ssid&&(!found||WiFi.RSSI(i)>scanRSSI)){
        found=true;scanRSSI=WiFi.RSSI(i);channel=WiFi.channel(i);enterprise=WiFi.encryptionType(i)==WIFI_AUTH_WPA2_ENTERPRISE;
    }
    WiFi.scanDelete();scanPending=false;
}
inline bool start(const device::Config& c,bool applied,bool busy){
    if(busy){blocked=true;return false;}
    blocked=false;if(running)return true;
    scanned=found=scanFailed=enterprise=timedOut=false;channel=0;scanRSSI=0;startedAt=millis();
    if(!device::wifiConfigured(c)||!applied)return true;
    running=true;WiFi.scanDelete();
    // Asynchronous passive scan: no main-loop wait and no credential changes.
    int result=WiFi.scanNetworks(true,true,true,200,0,c.ssid);
    if(result==WIFI_SCAN_RUNNING)scanPending=true;
    else if(result>=0)scanResult(c,result);
    else{scanPending=false;scanFailed=true;}
    return true;
}
inline void tick(const device::Config& c,bool busy,uint32_t now){
    if(!running)return;
    if(busy){
        if(scanPending){esp_wifi_scan_stop();WiFi.scanDelete();scanPending=false;}
        running=false;blocked=true;return;
    }
    if(scanPending){int count=WiFi.scanComplete();if(count>=0)scanResult(c,count);else if(count==WIFI_SCAN_FAILED){scanPending=false;scanFailed=true;}}
    if(!scanPending&&WiFi.status()==WL_CONNECTED&&uint32_t(WiFi.localIP())!=0){running=false;return;}
    if(now-startedAt>=18000){
        if(scanPending){esp_wifi_scan_stop();WiFi.scanDelete();scanPending=false;scanFailed=true;}
        running=false;timedOut=true;
    }
}
inline Finding finding(const device::Config& c,bool applied){
    if(blocked)return {"RUF HAT VORRANG","Keine Funkdiagnose waehrend eines Gespraechs.","Nach Gespraechsende erneut pruefen."};
    bool ip=WiFi.status()==WL_CONNECTED&&uint32_t(WiFi.localIP())!=0;
    return evaluate(c.ssid[0],c.wifi_password[0],applied,associated.load(),ip,running,scanned,found,enterprise,disconnectReason.load(),timedOut,scanFailed);
}
inline void publish(touch08::View& v,const device::Config& c,bool applied){
    auto f=finding(c,applied);v.wifiConfigured=device::wifiConfigured(c);v.wifiDiagRunning=running;v.wifiReason=disconnectReason.load();
    v.wifiPasswordSet=c.wifi_password[0];v.wifiKeySet=device::hexKey(c.link_key);v.wifiAssociated=associated.load();v.wifiAPFound=found;
    strlcpy(v.wifiSSID,c.ssid,sizeof(v.wifiSSID));strlcpy(v.wifiDiagPhase,f.phase,sizeof(v.wifiDiagPhase));strlcpy(v.wifiDiagResult,f.result,sizeof(v.wifiDiagResult));strlcpy(v.wifiDiagHint,f.hint,sizeof(v.wifiDiagHint));
    strlcpy(v.wifiGateway,WiFi.gatewayIP().toString().c_str(),sizeof(v.wifiGateway));strlcpy(v.wifiDNS,WiFi.dnsIP().toString().c_str(),sizeof(v.wifiDNS));v.wifiScanRSSI=scanRSSI;v.wifiChannel=channel;
}
inline void json(JsonObject o,const device::Config& c,bool applied){
    uint8_t protocols=0;bool protocolsKnown=esp_wifi_get_protocol(WIFI_IF_STA,&protocols)==ESP_OK;o["protocols"]=protocolsKnown?int(protocols):-1;o["internal_free"]=heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);o["internal_largest"]=heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);o["internal_minimum"]=heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);wifi_ps_type_t ps;bool powerKnown=esp_wifi_get_ps(&ps)==ESP_OK;o["power_save"]=powerKnown?int(ps):-1;
    auto f=finding(c,applied);o["phase"]=f.phase;o["result"]=f.result;o["hint"]=f.hint;o["running"]=running;o["ssid"]=c.ssid;o["ssid_set"]=bool(c.ssid[0]);o["password_set"]=bool(c.wifi_password[0]);o["link_key_set"]=device::hexKey(c.link_key);
    o["wifi_configured"]=device::wifiConfigured(c);o["network_applied"]=applied;o["associated"]=associated.load();o["driver_status"]=int(WiFi.status());o["last_disconnect_reason"]=disconnectReason.load();o["disconnects"]=disconnectCount.load();
    o["scan_completed"]=scanned;o["scan_failed"]=scanFailed;o["ssid_found"]=found;o["channel"]=channel;o["scan_rssi"]=scanRSSI;o["enterprise"]=enterprise;o["ip"]=WiFi.localIP().toString();o["gateway"]=WiFi.gatewayIP().toString();o["dns"]=WiFi.dnsIP().toString();
}
}
