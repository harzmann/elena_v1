/* Copyright (c) 2026 Joerg Harzmann. Private NVS provisioning and idle-only native SIP recovery. */
#include "esp_console.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "nvs.h"
#include "sip_example.h"
#include "sip_session.h"
#include "esp_capture_types.h"
#include "native_runtime103.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <stdatomic.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
static uint32_t attempted, unregistered_since;
static atomic_bool profile_loaded;
static StaticSemaphore_t profile_storage;
static SemaphoreHandle_t profile_mutex;
typedef struct {uint32_t version;char ssid[33],wifi[65],user[32],password[48];} profile_t;
static profile_t profile;
static int read_profile(void)
{
 nvs_handle_t nvs;if(nvs_open("elena_sip103",NVS_READONLY,&nvs)!=ESP_OK)return 0;
 size_t n=sizeof(profile);esp_err_t ret=nvs_get_blob(nvs,"profile_v1",&profile,&n);nvs_close(nvs);
 profile_loaded=ret==ESP_OK&&n==sizeof(profile)&&profile.version==1&&
   memchr(profile.ssid,0,sizeof(profile.ssid))&&memchr(profile.wifi,0,sizeof(profile.wifi))&&
   memchr(profile.user,0,sizeof(profile.user))&&memchr(profile.password,0,sizeof(profile.password))&&
   profile.ssid[0]&&profile.user[0]&&profile.password[0];return profile_loaded;
}
static int provision_unlocked(int argc,char **argv)
{
 if(argc!=5||!argv[1][0]||strlen(argv[1])>32||strlen(argv[2])>63||!argv[3][0]||strlen(argv[3])>31||strlen(argv[4])<16||strlen(argv[4])>47||!elena_native103_can_configure())return 1;
 profile_t value={.version=1};strcpy(value.ssid,argv[1]);strcpy(value.wifi,argv[2]);strcpy(value.user,argv[3]);strcpy(value.password,argv[4]);
 nvs_handle_t nvs;if(nvs_open("elena_sip103",NVS_READWRITE,&nvs)!=ESP_OK)return 1;
 esp_err_t ret=nvs_set_blob(nvs,"profile_v1",&value,sizeof(value));
 if(ret==ESP_OK)ret=nvs_commit(nvs);nvs_close(nvs);memset(&value,0,sizeof(value));
 if(ret!=ESP_OK)return 1;read_profile();attempted=0;printf("Private native profile stored.\n");return 0;
}
static int provision(int argc,char **argv)
{
 if(!profile_mutex)return 1;xSemaphoreTake(profile_mutex,portMAX_DELAY);
 int ret=provision_unlocked(argc,argv);xSemaphoreGive(profile_mutex);return ret;
}
static int reboot_idle(int argc,char **argv)
{
 (void)argc;(void)argv;if(!elena_native103_can_configure())return 1;esp_restart();return 0;
}
void elena_native103_provision_init(void)
{
 profile_mutex=xSemaphoreCreateMutexStatic(&profile_storage);configASSERT(profile_mutex);
 const esp_console_cmd_t cmd={.command="native-provision",.help="USB-only private provisioning: <ssid> <wifi-password> <sip-user> <sip-password>",.func=provision};
 ESP_ERROR_CHECK(esp_console_cmd_register(&cmd));
 const esp_console_cmd_t reboot={.command="native-reboot",.help="Restart only when no emergency or call is pending",.func=reboot_idle};
 ESP_ERROR_CHECK(esp_console_cmd_register(&reboot));xSemaphoreTake(profile_mutex,portMAX_DELAY);read_profile();xSemaphoreGive(profile_mutex);
}
void elena_native103_recovery_tick(uint32_t now)
{
 if(!profile_loaded||!elena_native103_can_recover())return;
 unsigned state=elena_native103_connection_state();
 wifi_ap_record_t ap={0};bool connected=esp_wifi_sta_get_ap_info(&ap)==ESP_OK;
 if(state==2&&connected){unregistered_since=0;return;}
 if(state&&!connected){(void)sip_session_stop();state=0;unregistered_since=0;}
 if(state==1){
  if(!unregistered_since)unregistered_since=now;
  if((uint32_t)(now-unregistered_since)<45000)return;
  (void)sip_session_stop();unregistered_since=0;
 }
 if(attempted&&(uint32_t)(now-attempted)<5000)return;attempted=now;
 profile_t copy;xSemaphoreTake(profile_mutex,portMAX_DELAY);copy=profile;xSemaphoreGive(profile_mutex);
 if((!connected||time(NULL)<1735689600)&&sip_example_wifi_connect(copy.ssid,copy.wifi)!=ESP_OK)return;
 if(esp_wifi_set_ps(WIFI_PS_NONE)!=ESP_OK){memset(&copy,0,sizeof(copy));return;}
 sip_session_opts_t opts;sip_session_opts_default(&opts);
 opts.user=copy.user;opts.password=copy.password;opts.server="elena.fleeton.info";opts.server_port=15084;
 opts.transport="tls";opts.srtp_mode=ESP_RTC_SRTP_REQUIRED;opts.p2p_mode=false;
 opts.audio_codec=ESP_CAPTURE_FMT_ID_G711A;opts.sample_rate=8000;opts.video_codec=0;
 (void)sip_session_start(&opts);memset(&copy,0,sizeof(copy));
}

int elena_native103_persist_alarm(int active)
{
 nvs_handle_t nvs;if(nvs_open("elena_sip103",NVS_READWRITE,&nvs)!=ESP_OK)return -1;
 esp_err_t ret=nvs_set_u8(nvs,"alarm_pending",active?1:0);if(ret==ESP_OK)ret=nvs_commit(nvs);nvs_close(nvs);return ret;
}

int elena_native103_control_credentials(char *user,size_t user_size,char *password,size_t password_size)
{
 if(!profile_loaded||!profile_mutex||user_size<sizeof(profile.user)||password_size<sizeof(profile.password))return 0;
 xSemaphoreTake(profile_mutex,portMAX_DELAY);
 memcpy(user,profile.user,sizeof(profile.user));memcpy(password,profile.password,sizeof(profile.password));
 xSemaphoreGive(profile_mutex);return 1;
}
