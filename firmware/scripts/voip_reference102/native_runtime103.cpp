// Copyright (c) 2026 Joerg Harzmann. Emergency-first application owner for the Espressif SIP reference.
#include "native_runtime103.h"
#include "call_policy103.h"
#include "aec_source103.h"

#include "esp_console.h"
#include "esp_timer.h"
#include "esp_random.h"
#include "nvs.h"
#include "esp_board_periph.h"
#include "driver/i2c_master.h"
#include "driver/gpio.h"
#include "cJSON.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace {
native103::Policy policy;
SemaphoreHandle_t mutex=nullptr,lifecycle=nullptr;
void *service=nullptr;
std::atomic<bool> registered{false},bound{false},touchReady{false},alarmPending{false},checking{false},cancel{false},rejectedIncoming{false};
std::atomic<uint32_t> txContention{0},rxContention{0},invalidMessages{0},micGated{0},calls{0},success{0},failures{0},latchErrors{0},touchEvents{0};
std::atomic<uint32_t> messageReceived{0},messageFormatRejects{0},messageParseRejects{0},messageStateRejects{0};
std::atomic<uint32_t> policyHoldMaxUs{0},policyWaitMaxUs{0},rxDspMaxUs{0};
void maximum(std::atomic<uint32_t>& counter,uint32_t value){uint32_t old=counter.load();while(value>old&&!counter.compare_exchange_weak(old,value)){} }
TaskHandle_t ownerTask=nullptr;
char p100Id[9]={},peer[65]="leitstelle";unsigned limit=180,attempts=0;uint32_t retryAt=0;bool live=false,wasVoice=false;
uint32_t now(){return uint32_t(esp_timer_get_time()/1000);}
struct Lock {SemaphoreHandle_t m;bool ok;uint32_t taken=0;
 Lock(SemaphoreHandle_t v,TickType_t wait=portMAX_DELAY):m(v),ok(false){uint32_t at=uint32_t(esp_timer_get_time());ok=v&&xSemaphoreTake(v,wait)==pdTRUE;taken=uint32_t(esp_timer_get_time());if(v==mutex)maximum(policyWaitMaxUs,taken-at);}
 ~Lock(){if(ok){if(m==mutex)maximum(policyHoldMaxUs,uint32_t(esp_timer_get_time())-taken);xSemaphoreGive(m);}}
};
// One tick can expire almost immediately; retain at least10ms while keeping DSP outside the shared lock.
TickType_t audioWait(){return pdMS_TO_TICKS(10)+1;}
void nonce(char out[33]){uint8_t v[16];esp_fill_random(v,sizeof(v));for(unsigned i=0;i<16;i++)sprintf(out+i*2,"%02x",v[i]);}
void touch(void*){
 // Same CST816 I2C address/registers and reset pin as the measured Waveshare firmware.
 gpio_config_t io={};io.pin_bit_mask=(1ULL<<7)|(1ULL<<18);io.mode=GPIO_MODE_OUTPUT;gpio_config(&io);gpio_set_level(GPIO_NUM_18,1);
 gpio_set_level(GPIO_NUM_7,1);vTaskDelay(pdMS_TO_TICKS(10));gpio_set_level(GPIO_NUM_7,0);vTaskDelay(pdMS_TO_TICKS(20));gpio_set_level(GPIO_NUM_7,1);vTaskDelay(pdMS_TO_TICKS(100));
 i2c_master_bus_handle_t bus=nullptr;i2c_master_dev_handle_t dev=nullptr;
 if(esp_board_periph_get_handle("i2c_master",reinterpret_cast<void**>(&bus))!=ESP_OK){vTaskDelete(nullptr);return;}
 i2c_device_config_t cfg={};cfg.dev_addr_length=I2C_ADDR_BIT_LEN_7;cfg.device_address=0x15;cfg.scl_speed_hz=100000;
 if(i2c_master_bus_add_device(bus,&cfg,&dev)!=ESP_OK){vTaskDelete(nullptr);return;}
 uint8_t awake[]={0xfe,1};i2c_master_transmit(dev,awake,2,10);uint32_t downAt=0;bool latched=false;
 for(;;){uint8_t reg=2,data[5]={};bool pressed=false;
   bool ok=i2c_master_transmit_receive(dev,&reg,1,data,5,10)==ESP_OK;touchReady=ok;
   if(ok)pressed=(data[0]&15)==1&&((data[1]>>6)!=1);
   if(pressed){if(!downAt)downAt=now();if(!latched&&uint32_t(now()-downAt)>=1000){elena_native103_request(1);touchEvents++;latched=true;}}
   else{downAt=0;latched=false;}
   vTaskDelay(pdMS_TO_TICKS(25));
 }
}
void task(void*){
 for(;;){
  {Lock life(lifecycle);auto*sip=service;
   bool end=false,start=false;unsigned type=0;char token[33]={};
   {Lock lock(mutex);uint32_t t=now();
    if(live){
      if(!elena_aec103_ready())policy.fail();policy.tick(t);if(policy.voice())wasVoice=true;elena_native103_observer_active(policy.voice());
      if(alarmPending&&policy.type()==3)policy.end();
      if(cancel.exchange(false))policy.end();
      if(policy.finished())end=true;
    }
    if(!live&&sip&&registered&&elena_aec103_ready()&&native103::Policy::validId(p100Id)&&int32_t(t-retryAt)>=0){
      type=alarmPending?1:(checking.exchange(false)?3:0);
      if(type){nonce(token);start=policy.begin(type,p100Id,token,t,limit);if(start){live=true;wasVoice=false;attempts++;calls++;}}
    }
   }
   if(sip&&rejectedIncoming.exchange(false))(void)elena_native103_bye(sip);
   if(end){
     if(sip)(void)elena_native103_bye(sip);
     Lock lock(mutex);bool failed=policy.failed();unsigned type=policy.type();
     if(failed)failures++;else success++;
     // Preserve an unacknowledged alarmPending across network/re-registration failures.
     if(type==1&&wasVoice&&!failed)alarmPending=false;
     if(type==1&&alarmPending){retryAt=now()+5000;}else{attempts=0;retryAt=0;}
     policy.reset();live=false;
   }
   if(end&&!alarmPending&&elena_native103_persist_alarm(0)!=ESP_OK)latchErrors++;
   if(start&&sip){
     if(type==1&&elena_native103_persist_alarm(1)!=ESP_OK)latchErrors++;
     if(elena_native103_call(sip,peer,token)!=ESP_OK){Lock lock(mutex);policy.fail();}
   }
  }
  elena_native103_recovery_tick(now());
  vTaskDelay(pdMS_TO_TICKS(10));
 }
}
int command(int argc,char **argv){
 if(argc==2&&strcmp(argv[1],"alarm")==0)return elena_native103_request(1)?0:1;
 if(argc==2&&strcmp(argv[1],"check")==0)return elena_native103_request(3)?0:1;
 if(argc==2&&strcmp(argv[1],"hangup")==0){cancel=true;return 0;}
 if(argc==2&&strcmp(argv[1],"status")==0){
  uint32_t v[26];
  {Lock lock(mutex);
   v[0]=registered;v[1]=live;v[2]=alarmPending;v[3]=policy.phase();v[4]=policy.attempts();v[5]=policy.voice();
   v[6]=calls;v[7]=success;v[8]=failures;v[9]=txContention;v[10]=rxContention;v[11]=invalidMessages;v[12]=micGated;v[13]=limit;
   v[14]=registered&&elena_aec103_ready()&&native103::Policy::validId(p100Id)&&touchReady&&elena_native103_control_initialized()&&elena_native103_control_healthy();v[15]=touchReady;v[16]=touchEvents;v[17]=policyHoldMaxUs;v[18]=policyWaitMaxUs;v[19]=rxDspMaxUs;v[20]=messageReceived;v[21]=messageFormatRejects;v[22]=messageParseRejects;v[23]=messageStateRejects;v[24]=policy.operatorConnected();v[25]=policy.operatorSequence();
  }
  // UART output and stack scanning must never hold the audio-state mutex.
  unsigned watermark=ownerTask?unsigned(uxTaskGetStackHighWaterMark(ownerTask)):0;
  printf("NATIVE103 {\"registered\":%d,\"busy\":%d,\"alarm_pending\":%d,\"p100_state\":%u,\"p100_attempts\":%u,\"voice\":%d,\"calls\":%lu,\"success\":%lu,\"failures\":%lu,\"tx_contention\":%lu,\"rx_contention\":%lu,\"invalid_messages\":%lu,\"mic_gated\":%lu,\"limit_s\":%u,\"ready\":%d,\"call_stack_watermark\":%u,\"touch_ready\":%d,\"touch_alarm_events\":%lu,\"policy_hold_max_us\":%lu,\"policy_wait_max_us\":%lu,\"rx_dsp_max_us\":%lu,\"messages_received\":%lu,\"message_format_rejects\":%lu,\"message_parse_rejects\":%lu,\"message_state_rejects\":%lu,\"operator_connected\":%lu,\"operator_sequence\":%lu}\n",int(v[0]),int(v[1]),int(v[2]),unsigned(v[3]),unsigned(v[4]),int(v[5]),(unsigned long)v[6],(unsigned long)v[7],(unsigned long)v[8],(unsigned long)v[9],(unsigned long)v[10],(unsigned long)v[11],(unsigned long)v[12],unsigned(v[13]),int(v[14]),watermark,int(v[15]),(unsigned long)v[16],(unsigned long)v[17],(unsigned long)v[18],(unsigned long)v[19],(unsigned long)v[20],(unsigned long)v[21],(unsigned long)v[22],(unsigned long)v[23],(unsigned long)v[24],(unsigned long)v[25]);
  elena_aec103_report();return 0;
 }
 if(argc==5&&strcmp(argv[1],"config")==0){
  char *tail=nullptr;unsigned long seconds=strtoul(argv[4],&tail,10);
  if(!native103::Policy::validId(argv[2])||strlen(argv[3])>64||strspn(argv[3],"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")!=strlen(argv[3])||!argv[3][0]||!tail||*tail||seconds<30||seconds>600)return 1;
  Lock life(lifecycle);{Lock lock(mutex);if(live||alarmPending||checking)return 1;}
  nvs_handle_t nvs;if(nvs_open("elena_sip103",NVS_READWRITE,&nvs)!=ESP_OK)return 1;
  esp_err_t ret=nvs_set_str(nvs,"p100",argv[2]);if(ret==ESP_OK)ret=nvs_set_str(nvs,"peer",argv[3]);if(ret==ESP_OK)ret=nvs_set_u32(nvs,"limit",seconds);if(ret==ESP_OK)ret=nvs_commit(nvs);nvs_close(nvs);
  if(ret!=ESP_OK)return 1;{Lock lock(mutex);strcpy(p100Id,argv[2]);strcpy(peer,argv[3]);limit=seconds;}return 0;
 }
 printf("elena alarm | check | hangup | status | config <8-digit-id> <peer> <30..600 seconds>\n");return 1;
}
}
extern "C" int elena_native103_request(unsigned type){
 if(type==1){alarmPending=true;return 1;}
 if(type!=3)return 0;Lock lock(mutex);if(live||alarmPending||!registered||!elena_aec103_ready())return 0;checking=true;return 1;
}
extern "C" void elena_native103_bind(void *sip){
 Lock life(lifecycle);Lock lock(mutex);elena_native103_observer_active(0);service=sip;bound=sip!=nullptr;registered=false;if(!sip&&live)policy.fail();
}
extern "C" void elena_native103_update(unsigned event,int secure,const char *body,size_t bytes,const char *contentType,int truncated){
 if(!mutex)return;
 if(event==108){
  messageReceived++;
  if(!body||truncated||!contentType||strcmp(contentType,"application/json")||!bytes||bytes>=1024){invalidMessages++;messageFormatRejects++;return;}
  cJSON*j=cJSON_ParseWithLength(body,bytes);auto*n=cJSON_GetObjectItemCaseSensitive(j,"session");auto*q=cJSON_GetObjectItemCaseSensitive(j,"sequence");auto*v=cJSON_GetObjectItemCaseSensitive(j,"state");
  bool valid=cJSON_IsString(n)&&cJSON_IsNumber(q)&&q->valuedouble>=1&&q->valuedouble<=4294967295.0&&q->valuedouble==uint32_t(q->valuedouble)&&cJSON_IsString(v);
  {Lock lock(mutex);if(!valid){invalidMessages++;messageParseRejects++;}else if(!policy.state(n->valuestring,uint32_t(q->valuedouble),v->valuestring,now())){invalidMessages++;messageStateRejects++;}}cJSON_Delete(j);return;
 }
 Lock lock(mutex);uint32_t t=now();
 switch(event){
 case 101:registered=true;break;
 case 102:registered=false;if(live)policy.fail();break;
 case 103:rejectedIncoming=true;break;
 case 105:if(live)policy.answer(secure&&elena_aec103_ready(),t);else rejectedIncoming=true;break;
 case 106:if(live){if(wasVoice||policy.phase()==unsigned(lab::PState::Done))policy.end();else policy.fail();}break;
 case 107:if(live)policy.fail();break;
 default:break;
 }
}
extern "C" void elena_native103_tx(uint8_t *data,size_t bytes){
 Lock lock(mutex,audioWait());if(!lock.ok){memset(data,0xd5,bytes);txContention++;return;}
 if(!elena_aec103_ready())policy.fail();if(!policy.voice())micGated++;policy.transmit(data,bytes,now());elena_native103_observer_active(policy.voice());
}
extern "C" void elena_native103_rx(uint8_t *data,size_t bytes){
 // The service has one serialized downlink worker. Only that worker owns this detector.
 static lab::Dtmf detector;static uint32_t detectorEpoch=UINT32_MAX;
 uint32_t epoch;bool decode;
 {Lock lock(mutex,audioWait());if(!lock.ok){memset(data,0xd5,bytes);rxContention++;return;}epoch=calls;decode=policy.needsDigits();}
 uint32_t at=uint32_t(esp_timer_get_time());char digits[4];size_t count=0;
 if(epoch!=detectorEpoch){detector.reset();detectorEpoch=epoch;}
 if(decode)for(size_t i=0;i<bytes;i++){char digit=detector.sample(lab::unalaw(data[i]));if(digit&&count<sizeof(digits))digits[count++]=digit;}
 maximum(rxDspMaxUs,uint32_t(esp_timer_get_time())-at);
 {Lock lock(mutex,audioWait());if(!lock.ok){memset(data,0xd5,bytes);rxContention++;return;}
  if(epoch!=calls){memset(data,0xd5,bytes);return;}
  policy.receiveDigits(digits,count,now());elena_native103_observer_active(policy.voice());if(!policy.voice())memset(data,0xd5,bytes);}

}
extern "C" void elena_native103_init(){
 ESP_ERROR_CHECK(elena_native103_audio_scheduler());
 elena_native103_observer_init();
 mutex=xSemaphoreCreateMutex();lifecycle=xSemaphoreCreateMutex();configASSERT(mutex&&lifecycle);
 nvs_handle_t nvs;if(nvs_open("elena_sip103",NVS_READONLY,&nvs)==ESP_OK){size_t n=sizeof(p100Id);(void)nvs_get_str(nvs,"p100",p100Id,&n);n=sizeof(peer);(void)nvs_get_str(nvs,"peer",peer,&n);uint32_t v=180;if(nvs_get_u32(nvs,"limit",&v)==ESP_OK&&v>=30&&v<=600)limit=v;uint8_t pending=0;if(nvs_get_u8(nvs,"alarm_pending",&pending)==ESP_OK&&pending==1)alarmPending=true;nvs_close(nvs);}
 const esp_console_cmd_t cmd={.command="elena",.help="Emergency-priority native SIP application",.hint=nullptr,.func=command,.argtable=nullptr};ESP_ERROR_CHECK(esp_console_cmd_register(&cmd));
 BaseType_t owner_created=xTaskCreatePinnedToCore(task,"elena_call",6144,nullptr,5,&ownerTask,1);
 ESP_ERROR_CHECK(owner_created==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
 BaseType_t touch_created=xTaskCreatePinnedToCore(touch,"elena_touch",3072,nullptr,2,nullptr,1);
 ESP_ERROR_CHECK(touch_created==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
 elena_native103_provision_init();
 elena_native103_https_init();
}

extern "C" int elena_native103_can_configure(){Lock lock(mutex);return !live&&!alarmPending&&!checking;}
extern "C" int elena_native103_can_recover(){Lock lock(mutex);return !live;}
extern "C" unsigned elena_native103_connection_state(){return !bound?0:(registered?2:1);}
extern "C" int elena_native103_control_snapshot(char nonce[33]){
 Lock lock(mutex);
 if(!live||policy.type()!=1||policy.phase()!=unsigned(lab::PState::Voice)||!registered||!elena_aec103_ready())return 0;
 strcpy(nonce,policy.session());return 1;
}
extern "C" int elena_native103_control_can_warm(){Lock lock(mutex);return registered&&!live&&!alarmPending&&!checking&&elena_aec103_ready();}
