/* Copyright (c) 2026 Joerg Harzmann. Test-only Wi-Fi join observations; never prints account material. */
#include "synthetic104.h"
#include "native_runtime103.h"
#include "esp_console.h"
#include "esp_event.h"
#include "esp_wifi.h"
#include <stdio.h>
#include <string.h>
static uint32_t joins,disconnects,addresses,last_reason,scans,scan_matches;
static int32_t last_rssi=-127,scan_rssi=-127,scan_status;
static uint32_t scan_channel,scan_auth;
#define LOAD(v) __atomic_load_n(&(v),__ATOMIC_RELAXED)
#define STORE(v,n) __atomic_store_n(&(v),(n),__ATOMIC_RELAXED)
#define ADD(v) __atomic_fetch_add(&(v),1,__ATOMIC_RELAXED)
static void observed(void*arg,esp_event_base_t base,int32_t id,void*data){
 (void)arg;
 if(base==WIFI_EVENT&&id==WIFI_EVENT_STA_CONNECTED)ADD(joins);
 else if(base==WIFI_EVENT&&id==WIFI_EVENT_STA_DISCONNECTED&&data){
  const wifi_event_sta_disconnected_t*e=data;ADD(disconnects);STORE(last_reason,e->reason);STORE(last_rssi,e->rssi);
 }else if(base==IP_EVENT&&id==IP_EVENT_STA_GOT_IP)ADD(addresses);
}
static int diagnostic(int argc,char**argv){
 if(argc>2||(argc==2&&strcmp(argv[1],"scan")))return 1;
 if(argc==2){
  /* Scanning is forbidden once SIP is bound, or an alarm/check is pending. */
  if(elena_native103_connection_state()!=0||!elena_native103_can_configure())return 1;
  wifi_config_t config={0};char target[33]={0};esp_err_t ret=esp_wifi_get_config(WIFI_IF_STA,&config);
  if(ret==ESP_OK)memcpy(target,config.sta.ssid,32);memset(&config,0,sizeof(config));
  ADD(scans);STORE(scan_matches,0);STORE(scan_rssi,-127);STORE(scan_channel,0);STORE(scan_auth,0);
  if(ret==ESP_OK&&!target[0])ret=ESP_ERR_INVALID_ARG;
  if(ret==ESP_OK){wifi_scan_config_t request={.ssid=(uint8_t*)target,.show_hidden=true};ret=esp_wifi_scan_start(&request,true);}
  if(ret==ESP_OK){uint16_t found=0;ret=esp_wifi_scan_get_ap_num(&found);STORE(scan_matches,found);
   if(ret==ESP_OK&&found){wifi_ap_record_t best={0};uint16_t count=1;ret=esp_wifi_scan_get_ap_records(&count,&best);
    if(ret==ESP_OK&&count){STORE(scan_rssi,best.rssi);STORE(scan_channel,best.primary);STORE(scan_auth,best.authmode);}
   }
   (void)esp_wifi_clear_ap_list();
  }
  STORE(scan_status,ret);
 }
 wifi_ap_record_t ap={0};wifi_mode_t mode=WIFI_MODE_NULL;int connected=esp_wifi_sta_get_ap_info(&ap)==ESP_OK;(void)esp_wifi_get_mode(&mode);
 printf("WIFI104 {\"joins\":%lu,\"disconnects\":%lu,\"got_ip\":%lu,\"last_disconnect_reason\":%lu,\"last_disconnect_rssi\":%ld,\"associated\":%d,\"mode\":%d,\"scan_runs\":%lu,\"scan_status\":%ld,\"target_matches\":%lu,\"target_rssi\":%ld,\"target_channel\":%lu,\"target_auth_mode\":%lu}\n",(unsigned long)LOAD(joins),(unsigned long)LOAD(disconnects),(unsigned long)LOAD(addresses),(unsigned long)LOAD(last_reason),(long)LOAD(last_rssi),connected,(int)mode,(unsigned long)LOAD(scans),(long)LOAD(scan_status),(unsigned long)LOAD(scan_matches),(long)LOAD(scan_rssi),(unsigned long)LOAD(scan_channel),(unsigned long)LOAD(scan_auth));
 return 0;
}
void elena_synthetic104_wifi_init(void){
 esp_event_handler_instance_t wifi,ip;
 ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT,ESP_EVENT_ANY_ID,observed,NULL,&wifi));
 ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT,IP_EVENT_STA_GOT_IP,observed,NULL,&ip));
 const esp_console_cmd_t command={.command="synthetic-wifi",.help="Test-only join counters; scan only the configured SSID before SIP starts",.func=diagnostic};
 ESP_ERROR_CHECK(esp_console_cmd_register(&command));
}
