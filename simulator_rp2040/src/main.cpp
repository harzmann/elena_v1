#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <atomic>
#include "pico/stdlib.h"
#include "pico/multicore.h"
#include "pico/util/queue.h"
#include "pico/i2c_slave.h"
#include "hardware/spi.h"
#include "hardware/sync.h"
#include "ff.h"
#include "sd_card.h"
#include "clock.h"
#include "storage_record.h"
#ifdef SIM_PICO2W_LCD
#include "lcd_view.h"
#include "lcd_st7789.h"
#include "usb_device.h"
#include "storage_service.h"
#include "time_protocol.h"
#include "elena_storage.h"
#include "elena_runtime.h"
#include "pico/rand.h"
lift::LcdCanvas lcd_frame; // Static 115200-byte buffer; never allocate it on either stack.
std::atomic<uint32_t> fat_epoch{0};
LiftTimeProtocol time_protocol;
#else
#include "display.h"
#endif

using namespace lift;
Simulator sim; Ds3231 clockchip;
queue_t logqueue;
std::atomic<uint32_t> sd_health{0};std::atomic<bool> stop_sd{false};
std::atomic<uint32_t> storage_lost{0};
uint32_t dropped=0,lag=0;uint8_t published[32]{},latched[32]{};uint8_t reg=0;bool expecting=true,reading=false;
void i2c_handler(i2c_inst_t*i,i2c_slave_event_t e){
 if(e==I2C_SLAVE_RECEIVE){uint8_t b=i2c_read_byte_raw(i);if(expecting){reg=b&31;expecting=false;}}
 if(e==I2C_SLAVE_REQUEST){if(!reading){memcpy(latched,published,32);reading=true;}i2c_write_byte_raw(i,latched[reg]);reg=(reg+1)&31;}
 if(e==I2C_SLAVE_FINISH){expecting=true;reading=false;}
}
#ifndef SIM_PICO2W_LCD
void cmd(uint8_t c){gpio_put(8,0);gpio_put(9,0);spi_write_blocking(spi1,&c,1);gpio_put(9,1);}
void oled_init(){for(int p:{8,9,12}){gpio_init(p);gpio_set_dir(p,GPIO_OUT);gpio_put(p,1);}spi_init(spi1,2000000);gpio_set_function(10,GPIO_FUNC_SPI);gpio_set_function(11,GPIO_FUNC_SPI);
 gpio_put(12,0);sleep_ms(10);gpio_put(12,1);sleep_ms(10);
 const uint8_t init[]={0xae,0x00,0x10,0xb0,0xdc,0x00,0x81,0x6f,0x21,0xa0,0xc0,0xa4,0xa6,0xa8,0x3f,0xd3,0x60,0xd5,0x41,0xd9,0x22,0xdb,0x35,0xad,0x8a,0xaf};for(auto b:init)cmd(b);
}
void oled_show(const Canvas&c){cmd(0xb0);for(int row=0;row<64;row++){uint8_t data[16];c.native_row(row,data);int column=63-row;cmd(column&15);cmd(0x10|(column>>4));gpio_put(8,1);gpio_put(9,0);spi_write_blocking(spi1,data,16);gpio_put(9,1);}}
#endif
// Legacy Pico-H logger. The Pico-2-W service also handles exclusive USB handover.
#ifndef SIM_PICO2W_LCD
void logger(){
 FATFS fs;FIL file;bool active=false,finished=false;unsigned index=0;uint64_t sync_at=0;
 auto create=[&](){char path[32];FRESULT r;do{snprintf(path,sizeof path,"0:/L%07u.CSV",++index);r=f_open(&file,path,FA_WRITE|FA_CREATE_NEW);}while(r==FR_EXIST&&index<9999999);
  if(r!=FR_OK)return false;const char*h="uptime_ms,utc_epoch,sim_ms,seq,state,floor,target,position_mm,speed_mm_s,door_pct,load_pct,calls,flags,fault,mode,trips,health,log_dropped,timing_overruns\r\n";UINT n;
  if(f_write(&file,h,strlen(h),&n)!=FR_OK||n!=strlen(h)||f_sync(&file)!=FR_OK){f_close(&file);return false;}return true;};
 if(sd_init_driver()&&f_mount(&fs,"0:",1)==FR_OK)active=create();sd_health.store(active?2:0);
 while(true){
  Record r;
  if(queue_try_remove(&logqueue,&r)){
   if(active){char line[384];int len=snprintf(line,sizeof line,"%llu,%lu,%llu,%lu,%s,%d,%d,%d,%d,%d,%u,%u,%u,%u,%u,%lu,%u,%lu,%lu\r\n",(unsigned long long)r.uptime_ms,(unsigned long)r.epoch,(unsigned long long)r.s.sim_ms,(unsigned long)r.s.seq,name(r.s.state),r.s.floor,r.s.target,int(lroundf(r.s.pos*1000)),int(lroundf(r.s.vel*1000)),int(r.s.door),r.s.load,r.s.calls,flags(r.s),unsigned(r.s.fault),unsigned(r.s.mode),(unsigned long)r.s.trips,r.health,(unsigned long)r.dropped,(unsigned long)r.lag);UINT n;
    if(len<0||len>=int(sizeof line)||f_write(&file,line,len,&n)!=FR_OK||n!=unsigned(len)){storage_lost.fetch_add(1);f_close(&file);active=false;sd_health.store(0);}
   }
   else if(!finished)storage_lost.fetch_add(1);
  }else sleep_ms(1);
  uint64_t now=time_us_64();
  if(active && now>=sync_at){sync_at=now+1000000;if(f_sync(&file)!=FR_OK){f_close(&file);active=false;sd_health.store(0);}}
  if(active && f_size(&file)>=16*1024*1024){if(f_close(&file)!=FR_OK)active=false;else active=create();sd_health.store(active?2:0);}
  if(stop_sd.load()&&!finished&&queue_is_empty(&logqueue)){bool ok=true;if(active){ok=f_sync(&file)==FR_OK;ok=(f_close(&file)==FR_OK)&&ok;}active=false;f_mount(nullptr,"0:",0);finished=true;sd_health.store(ok?32:0);}
 }
}
#endif
struct Button {int pin;bool raw=false,stable=false,armed=false;uint64_t changed=0,down=0;
 int poll(uint64_t ms){bool b=!gpio_get(pin);if(b!=raw){raw=b;changed=ms;}if(ms-changed>=30&&stable!=raw){stable=raw;if(!stable&&!armed){armed=true;return 0;}if(stable){down=ms;}else if(armed)return ms-down>=1500?2:1;}if(!b&&!stable)armed=true;return 0;}
};
Menu menu;
#ifdef SIM_PICO2W_LCD
bool drain_people(){
 PersonEvent e;for(unsigned i=0;i<128&&sim.people.peek(e);i++){Record r{};r.person_event=true;r.event=e;r.epoch=clockchip.epoch();r.uptime_ms=time_us_64()/1000;
  if(!queue_try_add(&logqueue,&r))return false;sim.people.pop(e);
 }return true;
}
#endif
void command(const char*s){
#ifdef SIM_PICO2W_LCD
 char answer[96];if(time_protocol.process(s,time_us_64()/1000,answer,sizeof answer,[](uint32_t t){return clockchip.set(t);})){puts(answer);return;}
 if(!strcmp(s,"SDINFO")){auto v=storage_view();printf("SD owner=%u free_mib=%lu total_mib=%lu valid=%d cached=%d tool=%d\n",unsigned(v.owner),(unsigned long)v.free_mib,(unsigned long)v.total_mib,v.space_valid,v.cached,v.tool_ready);return;}
 if(usb_pc_connected()&&strcmp(s,"STATUS")&&strcmp(s,"HELP")&&strncmp(s,"TIME ",5)){puts("ERROR PC / USB-DISK: eject on PC, then reconnect power to simulate");return;}
#endif
 unsigned n;char tail;
 if(strcmp(s,"HELP")==0)printf("START | STOP | STATUS | SDINFO | CALL 0..4 | MODE NORMAL/DEMO/MANUAL | FAULT 0..9 | ALARM 0/1 | PAUSE | RUN | TIME <UTC epoch> | SDSTOP\n");
 else if(strcmp(s,"STATUS")==0)printf("%s running=%d paused=%d pos=%d floor=%d target=%d fault=%u rtc=%d sd=%lu dropped=%lu lag=%lu\n",name(sim.s.state),sim.s.running,sim.s.paused,int(sim.s.pos*1000),sim.s.floor,sim.s.target,unsigned(sim.s.fault),clockchip.ok,(unsigned long)sd_health.load(),(unsigned long)(dropped+storage_lost.load()),(unsigned long)lag);
 else if(strcmp(s,"START")==0){if(sim.s.running)puts("ERROR already running");else {sim.begin_run();menu.open=false;menu.page=0;puts("OK START");}}
 else if(strcmp(s,"STOP")==0){sim.end_run();menu.open=true;menu.selected=0;puts("OK STOP");}
 else if(!sim.s.running&&(strncmp(s,"CALL ",5)==0||strncmp(s,"FAULT ",6)==0||strncmp(s,"ALARM ",6)==0||strcmp(s,"PAUSE")==0)){puts("ERROR simulation stopped; START first");}
 else if(sscanf(s,"CALL %u %c",&n,&tail)==1&&n<5){sim.call(n);puts("OK");}
 else if(sscanf(s,"FAULT %u %c",&n,&tail)==1&&n<=9){sim.inject(Fault(n));puts(unsigned(sim.s.fault)==n?"OK":"REJECTED: active fault / moving / not at landing");}
 else if(sscanf(s,"ALARM %u %c",&n,&tail)==1&&n<=1){sim.s.alarm=n;++sim.s.seq;puts("OK");}
 else if(sscanf(s,"TIME %u %c",&n,&tail)==1){puts(clockchip.set(n)?"OK RTC UTC":"ERROR RTC / epoch (2000..2099)");}
 else if(strcmp(s,"MODE NORMAL")==0){sim.mode(Mode::Normal);puts("OK");}
 else if(strcmp(s,"MODE DEMO")==0){sim.mode(Mode::Demo);sim.next_demo=sim.s.sim_ms+90000;puts("OK");}
 else if(strcmp(s,"MODE MANUAL")==0){sim.mode(Mode::Manual);sim.s.calls=0;puts("OK");}
 else if(strcmp(s,"PAUSE")==0){sim.s.paused=true;++sim.s.seq;puts("OK");}
 else if(strcmp(s,"RUN")==0){if(!sim.s.running)sim.begin_run();else {sim.s.paused=false;++sim.s.seq;}menu.open=false;menu.page=0;puts("OK");}
 else if(strcmp(s,"SDSTOP")==0){stop_sd.store(true);puts("SD draining; wait for display SD FREI");}
 else puts("ERROR; HELP");
}
int main(){
 stdio_init_all();
#ifdef SIM_PICO2W_LCD
 lcd_init();
 lcd_splash(lcd_frame);lcd_show(lcd_frame.pixels);uint64_t splash_until=time_us_64()+1500000;
#else
 oled_init();
#endif
 clockchip.init();sim.end_run();
#ifdef SIM_PICO2W_LCD
 fat_epoch.store(clockchip.epoch());
 sim.generation=(uint64_t(get_rand_32())<<32)|get_rand_32();
 for(int pin:{2,3,16,18,19,20,21}){gpio_init(pin);gpio_set_dir(pin,GPIO_IN);gpio_pull_up(pin);}
#endif
 for(int pin:{15,17}){gpio_init(pin);gpio_set_dir(pin,GPIO_IN);gpio_pull_up(pin);}
#ifndef SIM_PICO2W_LCD
 gpio_init(25);gpio_set_dir(25,GPIO_OUT);
#endif
 i2c_init(SIM_LINK_I2C,100000);gpio_set_function(SIM_LINK_SDA,GPIO_FUNC_I2C);gpio_set_function(SIM_LINK_SCL,GPIO_FUNC_I2C);gpio_pull_up(SIM_LINK_SDA);gpio_pull_up(SIM_LINK_SCL);
 queue_init(&logqueue,sizeof(Record),256);
#ifdef SIM_PICO2W_LCD
 elena_storage_prepare();usb_device_init();multicore_launch_core1(storage_task);
#else
 multicore_launch_core1(logger);
#endif
 packet(sim.s,0,clockchip.epoch(),clockchip.ok?1:0,published);i2c_slave_init(SIM_LINK_I2C,0x42,i2c_handler);
 Button key0{15},key1{17};uint64_t next_tick=time_us_64()+20000,display_at=0,log_at=0,rtc_at=0;uint32_t oldseq=~0u;uint8_t oldhealth=255;char input[96];unsigned used=0;bool overflow=false;
#ifdef SIM_PICO2W_LCD
 Button up{2},down{18},left{16},right{20},press{3},keyx{19},keyy{21};uint32_t cdc_session=0;
#endif
 while(true){
#ifdef SIM_PICO2W_LCD
  usb_device_poll();bool pc=usb_pc_connected();
  if(cdc_session!=usb_cdc_session()){cdc_session=usb_cdc_session();used=0;overflow=false;time_protocol.reset();}
  if(pc&&!storage_usb_requested()){
   elena_runtime_note();
   sim.end_run();Record end{sim.s,time_us_64()/1000,clockchip.epoch(),dropped,lag,uint8_t(192|(clockchip.ok?1:0))};
   if(drain_people()&&queue_try_add(&logqueue,&end))storage_request_usb();
  }
  if(pc){menu.open=false;menu.page=2;}
  static bool settings_applied=false;lift::net::Config boot_config;unsigned config_state=elena_storage_config(boot_config);
  if(!settings_applied&&config_state){
   settings_applied=true;
   if(config_state==2){sim.initial_seed=sim.rng=boot_config.seed;sim.traffic(boot_config.traffic);sim.mode(Mode(boot_config.mode));if(boot_config.autostart&&!pc){sim.begin_run();menu.open=false;}}
  }
#else
  bool pc=false;
#endif
  uint64_t now=time_us_64();
#ifdef SIM_PICO2W_LCD
  sim.traffic_clock(clockchip.epoch());
#endif
  unsigned catchup=0;while(now>=next_tick&&catchup++<5){sim.tick();next_tick+=20000;}if(now>=next_tick){++lag;next_tick=now+20000;}
  int a=key0.poll(now/1000),b=key1.poll(now/1000);if(a&&!pc)menu.key0(a==2);
  if(b&&!pc&&menu.key1(sim,b==2)==UiAction::SdStop)stop_sd.store(true);
#ifdef SIM_PICO2W_LCD
  if(up.poll(now/1000)&&!pc)menu.previous();
  if(down.poll(now/1000)&&!pc)menu.key0();
  if(press.poll(now/1000)&&!pc&&menu.key1(sim)==UiAction::SdStop)stop_sd.store(true);
  if(keyx.poll(now/1000)&&!pc&&sim.s.running){sim.s.paused=!sim.s.paused;++sim.s.seq;}
  if(keyy.poll(now/1000)&&!pc)menu.key0(true);
  if(left.poll(now/1000)&&!pc){menu.page=(menu.page+3)%4;menu.open=false;}
  if(right.poll(now/1000)&&!pc){menu.page=(menu.page+1)%4;menu.open=false;}
  lcd_busy();fat_epoch.store(clockchip.epoch());
#endif
  // Bounded console processing prevents a busy USB host starving simulation.
  for(int count=0;count<32;count++){int ch=getchar_timeout_us(0);if(ch==PICO_ERROR_TIMEOUT)break;if(ch=='\n'||ch=='\r'){if(overflow)puts("ERROR line too long");else if(used){input[used]=0;command(input);}used=0;overflow=false;}else if(ch>=32&&ch<127){if(used<sizeof(input)-1)input[used++]=char(ch);else overflow=true;}}
  if(now>=rtc_at){rtc_at=now+10000000;clockchip.refresh();}
  uint32_t lost=dropped+storage_lost.load();
#ifdef SIM_PICO2W_LCD
  lost+=sim.people.lost_events();
  if(!pc&&!stop_sd.load())drain_people();
  elena_runtime_update(sim.s,clockchip.epoch(),lost,pc||stop_sd.load());
#endif
  uint8_t health=uint8_t(sd_health.load())|(clockchip.ok?1:0)|(sim.s.paused?4:0)|(lost?8:0)|(lag?16:0)|(!sim.s.running?64:0)|(pc?128:0);
  uint8_t p[32];packet(sim.s,now/1000000,clockchip.epoch(),health,p);uint32_t irq=save_and_disable_interrupts();memcpy(published,p,32);restore_interrupts(irq);
  if((now>=log_at||sim.s.seq!=oldseq||health!=oldhealth)&&!stop_sd.load()&&!pc){
   Record r{sim.s,now/1000,clockchip.epoch(),lost,lag,health};if(!queue_try_add(&logqueue,&r))++dropped;
   oldseq=sim.s.seq;oldhealth=health;log_at=now+1000000;
  }
#ifdef SIM_PICO2W_LCD
  if(now>=splash_until&&now>=display_at&&!lcd_busy()){
   display_at=now+200000;auto network=elena_runtime_view();
   if(pc||(!menu.open&&menu.page==2))lcd_storage(lcd_frame,storage_view(),clockchip.epoch(),health,lost,pc,network.wifi);
   else if(menu.open)lcd_render_menu(lcd_frame,sim.s,menu.selected,network.wifi,menu.people_menu,menu.blocked);
   else if(menu.page==3)lcd_network(lcd_frame,network);
   else lcd_render(lcd_frame,sim.s,menu.page,clockchip.epoch(),health,lost,network.wifi);
   lcd_show(lcd_frame.pixels);
  }
#else
  if(now>=display_at){display_at=now+200000;if(menu.open)oled_show(render_menu(sim.s,menu.selected));else oled_show(render(sim.s,menu.page,clockchip.epoch(),health,lost));}
  gpio_put(25,(now/500000)&1);
#endif
  sleep_us(200);
 }
}
