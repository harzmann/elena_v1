/* Copyright (c) 2026 Joerg Harzmann. Observe the actual codec write boundary without changing audio or return codes. */
#include "esp_codec_dev.h"
#include "esp_player_service_playback.h"
#include "esp_console.h"
#include "esp_timer.h"
#include "native_runtime103.h"
#include "esp_board_periph.h"
#include "driver/i2s_common.h"
#include "esp_attr.h"
#include <stdio.h>
#include <stdint.h>
static uint32_t writes,bytes,errors,max_write_us,max_gap_us,buffering,player_errors,last_done;
static uint32_t active,rx_attached,rx_overflows,rx_overflows_voice,rx_last_overflow_us;
#define LOAD(x) __atomic_load_n(&(x),__ATOMIC_RELAXED)
#define ADD(x,n) __atomic_fetch_add(&(x),(n),__ATOMIC_RELAXED)
static void maximum(uint32_t *target,uint32_t value){uint32_t old=LOAD(*target);while(value>old&&!__atomic_compare_exchange_n(target,&old,value,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){} }
void elena_native103_observer_active(int enabled){__atomic_store_n(&active,enabled?1:0,__ATOMIC_RELAXED);if(!enabled)__atomic_store_n(&last_done,0,__ATOMIC_RELAXED);}
int __real_esp_codec_dev_write(esp_codec_dev_handle_t codec,void *data,int len);
int __wrap_esp_codec_dev_write(esp_codec_dev_handle_t codec,void *data,int len)
{
 uint32_t at=(uint32_t)esp_timer_get_time(),audible=LOAD(active);
 int ret=__real_esp_codec_dev_write(codec,data,len);
 uint32_t done=(uint32_t)esp_timer_get_time();
 if(audible&&LOAD(active)){
  ADD(writes,1);if(len>0)ADD(bytes,len);if(ret!=ESP_CODEC_DEV_OK)ADD(errors,1);
  maximum(&max_write_us,done-at);uint32_t previous=__atomic_exchange_n(&last_done,done,__ATOMIC_RELAXED);
  if(previous)maximum(&max_gap_us,at-previous);
 }
 return ret;
}
static esp_err_t player_event(const esp_player_service_event_msg_t *event,void *ctx)
{
 (void)ctx;if(event&&LOAD(active)){if(event->type==ESP_PLAYER_SERVICE_EVENT_BUFFERING)ADD(buffering,1);if(event->type==ESP_PLAYER_SERVICE_EVENT_ERROR)ADD(player_errors,1);}return ESP_OK;
}
int elena_native103_observer_bind(void *player){return esp_player_service_set_event_cb(player,player_event,NULL);}
static int report(int argc,char **argv)
{
 (void)argc;(void)argv;printf("MEDIA103 {\"codec_writes\":%lu,\"codec_pcm_bytes\":%lu,\"codec_write_errors\":%lu,\"codec_write_max_us\":%lu,\"codec_gap_max_us\":%lu,\"player_buffering_events\":%lu,\"player_errors\":%lu,\"voice_enabled\":%lu,\"i2s_rx_observer_attached\":%lu,\"i2s_rx_overflows_total\":%lu,\"i2s_rx_overflows_voice\":%lu,\"i2s_last_voice_overflow_us\":%lu}\n",(unsigned long)LOAD(writes),(unsigned long)LOAD(bytes),(unsigned long)LOAD(errors),(unsigned long)LOAD(max_write_us),(unsigned long)LOAD(max_gap_us),(unsigned long)LOAD(buffering),(unsigned long)LOAD(player_errors),(unsigned long)LOAD(active),(unsigned long)LOAD(rx_attached),(unsigned long)LOAD(rx_overflows),(unsigned long)LOAD(rx_overflows_voice),(unsigned long)LOAD(rx_last_overflow_us));return 0;
}
static bool IRAM_ATTR rx_overflow103(i2s_chan_handle_t channel,i2s_event_data_t *event,void *ctx)
{
 (void)channel;(void)event;(void)ctx;ADD(rx_overflows,1);
 if(LOAD(active)){ADD(rx_overflows_voice,1);__atomic_store_n(&rx_last_overflow_us,(uint32_t)esp_timer_get_time(),__ATOMIC_RELAXED);}return false;
}
void elena_native103_attach_rx(i2s_chan_handle_t rx)
{
 if(rx){i2s_event_callbacks_t callbacks={.on_recv_q_ovf=rx_overflow103};
  __atomic_store_n(&rx_attached,i2s_channel_register_event_callback(rx,&callbacks,NULL)==ESP_OK,__ATOMIC_RELAXED);}
}
void elena_native103_observer_init(void){
const esp_console_cmd_t cmd={.command="mediastats",.help="Codec write boundary and SDK buffering events; no acoustic gap inference",.func=report};ESP_ERROR_CHECK(esp_console_cmd_register(&cmd));}
