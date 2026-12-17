#include "sim.h"
#include "display.h"
#include "clock.h"
#ifdef SIM_PICO2W_LCD
#include <atomic>
#include "ff.h"
#include "lcd_view.h"
static lift::LcdCanvas lcd_test;
std::atomic<uint32_t> fat_epoch{0};
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <set>
#include <string>
using namespace lift;
unsigned checks=0;
void check(bool b){++checks;if(!b){fprintf(stderr,"FAILED check %u\n",checks);abort();}}
void invariant(const Simulator& a){
 const auto&s=a.s;check(s.pos>=-.001f&&s.pos<=12.001f);check(fabsf(s.vel)<=1.001f);check(s.door>=0&&s.door<=100);
 if(a.moving()){check(s.door==0);check(s.locked);}
 if(s.door>0)check(s.floor>=0);
}
void ticks(Simulator&a,int n){for(int i=0;i<n;i++){a.tick();invariant(a);}}
void pbm(const char*path,const Canvas&c){FILE*f=fopen(path,"wb");assert(f);fprintf(f,"P4\n%d %d\n",Canvas::width,Canvas::height);fwrite(c.pixels,1,1024,f);fclose(f);}
#ifdef SIM_PICO2W_LCD
void ppm(const std::string&path,const LcdCanvas&c){static uint8_t rgb[240*240*3];unsigned i=0;for(uint16_t p:c.pixels){rgb[i++]=uint8_t(((p>>11)&31)*255/31);rgb[i++]=uint8_t(((p>>5)&63)*255/63);rgb[i++]=uint8_t((p&31)*255/31);}FILE*f=fopen(path.c_str(),"wb");assert(f);fprintf(f,"P6\n240 240\n255\n");fwrite(rgb,1,sizeof rgb,f);fclose(f);}
#endif
int main(int argc,char**argv){
 check(argc==2);std::string out=argv[1];
#ifdef SIM_PICO2W_LCD
 {check(SIM_SD_MISO==4&&SIM_SD_CS==5&&SIM_SD_SCK==6&&SIM_SD_MOSI==7);check(SIM_RTC_I2C==i2c0&&SIM_LINK_I2C==i2c1);check(SIM_RTC_SDA==0&&SIM_RTC_SCL==1&&SIM_LINK_SDA==26&&SIM_LINK_SCL==27);
  fat_epoch.store(0);check(get_fattime()==((20u<<25)|(1u<<21)|(1u<<16)));fat_epoch.store(1709210096);check(get_fattime()==((44u<<25)|(2u<<21)|(29u<<16)|(12u<<11)|(34u<<5)|28u));
  for(int state=0;state<20;state++)for(int floor=0;floor<5;floor++)for(unsigned page=0;page<3;page++){Snapshot s;s.state=State(state);s.pos=floor*3;s.load=115;s.door=100;s.floor=floor;lcd_render(lcd_test,s,page,1797076800,3,0xffffffff);for(int x=0;x<240;x++)check(lcd_test.pixels[x]==0&&lcd_test.pixels[239*240+x]==0);for(int y=0;y<240;y++)check(lcd_test.pixels[y*240]==0&&lcd_test.pixels[y*240+239]==0);}
  Snapshot s;s.pos=6;int cy=lcd_car_y(s.pos),previous=100;
  for(int door=0;door<=100;door++){s.door=door;lcd_test.clear();lcd_shaft(lcd_test,s);int count=0;for(int x=187;x<232;x++)count+=lcd_test.pixels[(cy+10)*240+x]!=LcdCanvas::Background;check(count<=previous);previous=count;if(!door)check(count==45);if(door==100)check(count==0);}
  previous=-1;for(int load=0;load<=115;load++){s.load=load;lcd_test.clear();lcd_shaft(lcd_test,s);int count=0;for(int x=187;x<232;x++)count+=lcd_test.pixels[(cy+27)*240+x]!=LcdCanvas::Background;check(count>=previous);previous=count;if(!load)check(count==0);if(load>=100)check(count==45);}
  for(bool running:{false,true})for(unsigned selected=0;selected<6;selected++){s.running=running;lcd_render_menu(lcd_test,s,selected);for(int x=0;x<240;x++)check(lcd_test.pixels[x]==0&&lcd_test.pixels[239*240+x]==0);}
  puts("PASS Pico 2 W LCD: collision-free profile, 240x240 RGB565, black border, door/load ranges and menu");
  for(auto owner:{StorageOwner::Initializing,StorageOwner::Firmware,StorageOwner::UsbPending,StorageOwner::Usb,StorageOwner::Ejected,StorageOwner::Released,StorageOwner::Error})for(bool valid:{false,true})for(bool pc:{false,true}){
   StorageView v;v.owner=owner;v.space_valid=valid;v.free_mib=12345;v.total_mib=30000;v.cached=pc;v.tool_ready=valid;lcd_storage(lcd_test,v,1797076800,3,17,pc);
   for(int x=0;x<240;x++)check(!lcd_test.pixels[x]&&!lcd_test.pixels[239*240+x]);for(int y=0;y<240;y++)check(!lcd_test.pixels[y*240]&&!lcd_test.pixels[y*240+239]);
  }
  puts("PASS SD capacity / USB-PC status views retain black border in all ownership/error states");
 }
#endif
 {Canvas c;c.pixel(0,0);c.pixel(63,0);c.pixel(0,127);c.pixel(63,127);c.pixel(17,91);uint8_t row[16];
  for(int y=0;y<64;y++){c.native_row(y,row);for(int x=0;x<128;x++)check(bool(row[x/8]&(128>>(x%8)))==c.lit(y,127-x));}
  for(int f=0;f<5;f++){Snapshot s;s.pos=f*3.f;Canvas pic;shaft(pic,s);int y=car_y(s.pos);check(y>=0&&y+19<126);check(pic.lit(40,0)&&pic.lit(40,125)&&pic.lit(61,0)&&pic.lit(61,125));check(pic.lit(44,y)&&pic.lit(58,y+19));}
  Snapshot s;s.pos=6;s.load=0;int y=car_y(s.pos);int previous=1000;
  for(int door=0;door<=100;door++){s.door=door;Canvas pic;shaft(pic,s);int on=0;for(int x=45;x<58;x++)on+=pic.lit(x,y+5);check(on<=previous);previous=on;if(door==0)check(on==13);if(door==100)check(on==0);}
  s.door=100;int previous_load=-1;
  for(int load=0;load<=115;load++){s.load=load;Canvas pic;shaft(pic,s);int on=0;for(int x=45;x<58;x++)on+=pic.lit(x,y+14);check(on>=previous_load);previous_load=on;check(pic.lit(42,y+12)==(load>100));if(load==0)check(on==0);if(load>=100)check(on==13);}
  puts("PASS portrait 64x128 rotation, full-height shaft, all landings, monotonic door gap, load gauge and overload marker");
 }
 {for(unsigned page=0;page<3;page++){for(int state=0;state<20;state++){for(int floor=0;floor<5;floor++){
   Snapshot s;s.state=State(state);s.pos=floor*3.f;s.floor=floor;s.load=115;s.door=100;s.paused=true;
   auto c=render(s,page,1797076800,63,0xffffffff);
   for(int x=0;x<64;x++)check(!c.lit(x,0)&&!c.lit(x,127));
   for(int y=0;y<128;y++)check(!c.lit(0,y)&&!c.lit(63,y));
   if(page==0)check(c.lit(41,1)&&c.lit(41,126)&&c.lit(62,1)&&c.lit(62,126));
  }}}puts("PASS one-pixel black border on every page, state and landing; shaft remains complete inside border");}
 {Simulator s;s.end_run();Menu m;check(m.open&&!s.s.running);auto seq=s.s.seq;uint8_t b[32];packet(s.s,1,0,0,b);check(b[30]&64);
  ticks(s,500);check(s.s.sim_ms==0&&s.s.calls==0);s.call(4);check(s.s.calls==0);
  m.key1(s);check(!m.open&&s.s.running&&s.s.seq>seq);packet(s.s,2,0,0,b);check(!(b[30]&64));
  s.call(4);while(!s.moving())s.tick();m.key0();m.key0();m.key1(s);check(s.s.paused&&!m.open);auto time=s.s.sim_ms;ticks(s,100);check(s.s.sim_ms==time);m.key1(s);check(!s.s.paused);
  m.key0();seq=s.s.seq;m.key1(s);check(m.open&&!s.s.running&&s.s.vel==0&&s.s.pos==0&&s.s.calls==0&&s.s.trips==0&&s.s.seq>seq);
  m.key0();m.key0();m.key1(s);check(s.s.mode==Mode::Demo&&m.open);m.selected=0;m.key1(s);check(s.s.running&&s.s.mode==Mode::Demo);
  m.key0();m.selected=3;m.key1(s);check(!m.open&&m.page==1);m.key0();m.selected=m.count()-1;m.key1(s);check(!m.open&&s.s.running);
  m.key0();m.selected=4;check(m.key1(s)==UiAction::SdStop&&m.page==2&&!m.open);
  for(bool running:{false,true})for(unsigned selected=0;selected<6;selected++){s.s.running=running;auto c=render_menu(s.s,selected);for(int x=0;x<64;x++)check(!c.lit(x,0)&&!c.lit(x,127));for(int y=0;y<128;y++)check(!c.lit(0,y)&&!c.lit(63,y));}
  puts("PASS button menu: stopped boot, start, pause/resume, end/reset, mode, pages, SD release, I2C stopped flag and black menu border");
 }
 {check(to_epoch({2000,1,1,0,0,0})==946684800);check(to_epoch({2024,2,29,12,34,56})==1709210096);
  for(int y=2000;y<=2099;y++)for(int m=1;m<=12;m++)for(int d=1;d<=mdays(y,m);d++){Calendar c{y,m,d,23,59,59};auto b=calendar(to_epoch(c));check(c.y==b.y&&c.m==b.m&&c.d==b.d&&c.h==b.h&&c.mi==b.mi&&c.se==b.se);}
  check(!valid({2026,2,29,0,0,0}));check(!valid({2100,1,1,0,0,0}));
  Ds3231 rtc;fake_regs[0x0f]=128;rtc.init();check(!rtc.ok&&rtc.epoch()==0);
  check(fake_last_bus==SIM_RTC_I2C);
  check(rtc.set(1797076800));check(rtc.ok&&rtc.epoch()==1797076800);check(!(fake_regs[0x0f]&128));
  fake_us+=2000000;check(rtc.epoch()==1797076802);
  fake_regs[2]=0x72;check(rtc.refresh());check(calendar(rtc.epoch()).h==12);
  fake_regs[2]=0x52;check(rtc.refresh());check(calendar(rtc.epoch()).h==0);
  fake_regs[0]=0x6a;check(!rtc.refresh()&&rtc.epoch()==0);
  fake_present=false;check(!rtc.set(1797076800)&&!rtc.refresh());fake_present=true;
  check(rtc.set(1797076800));fake_regs[0x0f]|=128;check(!rtc.refresh());
  puts("PASS RTC driver with mock I2C: all 2000..2099 dates, leap years, 12h/24h, BCD, OSF, missing RTC, write verification and monotonic anchor");}
 {Simulator a;a.mode(Mode::Manual);ticks(a,101);check(a.s.state==State::Idle);a.call(4);bool acc=false,cruise=false,brake=false,level=false;
  for(int i=0;i<2000&&a.s.trips==0;i++){a.tick();invariant(a);acc|=a.s.state==State::Accelerating;cruise|=a.s.state==State::Cruising;brake|=a.s.state==State::Braking;level|=a.s.state==State::Leveling;}
  check(acc&&cruise&&brake&&level);check(a.s.floor==4);check(a.s.trips==1);check(a.s.sim_ms>=16000&&a.s.sim_ms<19000);
  ticks(a,400);a.call(0);ticks(a,1600);check(a.s.floor==0);check(a.s.trips==2);puts("PASS real-time trajectory up/down, 5 floors and door interlocks");}
 {Simulator a;a.mode(Mode::Manual);ticks(a,150);a.call(0);ticks(a,800);check(a.s.trips==0);check(a.s.floor==0);puts("PASS same-floor calls do not create journeys");}
 {Simulator a;ticks(a,501);auto before=a.s;a.s.paused=true;ticks(a,5000);check(a.s.pos==before.pos&&a.s.sim_ms==before.sim_ms);a.s.paused=false;ticks(a,10);check(a.s.sim_ms==before.sim_ms+200);puts("PASS pause and resume");}
 for(Fault f:{Fault::Obstruction,Fault::Overload,Fault::Door,Fault::Inspection,Fault::Maintenance}){Simulator a;a.mode(Mode::Manual);ticks(a,101);a.inject(f);ticks(a,500);check(a.s.fault==f);check(!a.moving());a.clear();ticks(a,500);check(a.s.fault==Fault::None);}puts("PASS landing-only faults, persistent holds and manual reset");
 {Simulator a;a.mode(Mode::Manual);ticks(a,101);a.inject(Fault::Inspection);a.call(1);ticks(a,700);check(a.s.floor==1&&a.s.trips==1&&!a.moving());a.s.alarm=true;a.call(0);ticks(a,700);check(a.s.floor==0&&a.s.alarm);puts("PASS inspection travel at 0.3m/s and independent alarm signal");}
 for(Fault f:{Fault::Emergency,Fault::Power,Fault::Safety}){Simulator a;a.mode(Mode::Manual);ticks(a,101);a.call(4);while(a.s.state!=State::Cruising)a.tick();a.inject(f);ticks(a,100);check(!a.moving());check(a.s.floor==-1);float stopped=a.s.pos;ticks(a,100);check(a.s.pos==stopped);a.clear();check(a.s.state==State::Rescue);ticks(a,3000);check(a.s.floor>=0&&a.s.fault==Fault::None);}puts("PASS emergency brake, power loss, safety chain and slow rescue");
 {Simulator a;a.mode(Mode::Manual);ticks(a,101);a.call(4);while(a.s.state!=State::Cruising)a.tick();a.inject(Fault::Door);check(a.s.fault==Fault::None);check(a.moving());puts("PASS door injection rejected while moving");}
 {Simulator a;a.mode(Mode::Manual);ticks(a,101);a.call(4);while(a.s.state!=State::Cruising)a.tick();a.inject(Fault::Power,true);a.inject(Fault::Door);check(a.s.fault==Fault::Power&&!a.s.power);a.clear();check(a.s.fault==Fault::Power&&a.auto_clear);ticks(a,4000);check(a.s.fault==Fault::None&&a.s.floor>=0);puts("PASS rejected fault replacement/reset preserves active fault and demo recovery");}
 {Simulator a;a.mode(Mode::Manual);ticks(a,101);a.call(4);ticks(a,1200);a.inject(Fault::Fire);ticks(a,1600);check(a.s.floor==0&&a.s.door==100&&a.s.fault==Fault::Fire);puts("PASS fire recall to ground floor and open hold");}
 {uint8_t b[32];Simulator a;a.s.floor=-1;a.s.vel=-.75f;a.s.pos=4.25f;a.s.trips=65537;a.s.seq=65539;packet(a.s,0x12345678,1797076800,3,b);check(b[0]==0xa5&&b[1]==1&&b[2]==32);check(b[14]==255);check(b[22]==0x12&&b[23]==0xfd);check(b[4]==3&&b[5]==0&&b[28]==1);check(b[20]==0x9a&&b[21]==0x10);check(b[6]==0x78&&b[9]==0x12);check(crc8((const uint8_t*)"123456789",9)==0xf4);check(b[31]==crc8(b,31));FILE*f=fopen((out+"/i2c_fixture.bin").c_str(),"wb");fwrite(b,1,32,f);fclose(f);puts("PASS I2C bytes, signed velocity, little endian, wrap and CRC-8 vector");}
 // Capture actual renderer output from states reached by the model.
 Simulator a;a.mode(Mode::Demo);std::set<int> seen,faults;
 FILE* log=fopen((out+"/Beispiellog.csv").c_str(),"wb");check(log!=nullptr);
 fprintf(log,"uptime_ms,utc_epoch,sim_ms,seq,state,floor,target,position_mm,speed_mm_s,door_pct,load_pct,calls,flags,fault,mode,trips,health,log_dropped,timing_overruns\r\n");
 uint32_t previous=~0u;
 for(unsigned i=0;i<120000;i++){a.tick();invariant(a);faults.insert(int(a.s.fault));
  if(seen.insert(int(a.s.state)).second){std::string p=out+"/screen_"+std::to_string(int(a.s.state))+".pbm";pbm(p.c_str(),render(a.s,0,1797076800+a.s.sim_ms/1000,3,0));
#ifdef SIM_PICO2W_LCD
   lcd_render(lcd_test,a.s,0,1797076800+a.s.sim_ms/1000,3,0);ppm(out+"/raw_lcd/state_"+std::to_string(int(a.s.state))+".ppm",lcd_test);
#endif
  }
  if(i%50==0||a.s.seq!=previous){const auto&s=a.s;fprintf(log,"%llu,%lu,%llu,%lu,%s,%d,%d,%d,%d,%d,%u,%u,%u,%u,%u,%lu,3,0,0\r\n",(unsigned long long)s.sim_ms,(unsigned long)(1797076800+s.sim_ms/1000),(unsigned long long)s.sim_ms,(unsigned long)s.seq,name(s.state),s.floor,s.target,int(lroundf(s.pos*1000)),int(lroundf(s.vel*1000)),int(s.door),s.load,s.calls,flags(s),unsigned(s.fault),unsigned(s.mode),(unsigned long)s.trips);previous=s.seq;}
 }
 fclose(log);check(seen.size()==20);check(faults.size()==10);check(a.s.trips>50);puts("PASS 40-minute demo covers all 20 states and all 9 fault scenarios");
 pbm((out+"/screen_diagnose.pbm").c_str(),render(a.s,2,1797079200,3,0));
 pbm((out+"/screen_ohne_sd_rtc.pbm").c_str(),render(a.s,2,0,0,0));
 pbm((out+"/screen_rufe.pbm").c_str(),render(a.s,1,1797079200,3,0));
 {Simulator s;s.end_run();pbm((out+"/screen_menue_start.pbm").c_str(),render_menu(s.s,0));s.begin_run();pbm((out+"/screen_menue_ende.pbm").c_str(),render_menu(s.s,0));s.s.paused=true;pbm((out+"/screen_menue_pause.pbm").c_str(),render_menu(s.s,1));}
#ifdef SIM_PICO2W_LCD
 {Simulator p;p.end_run();check(p.mode(Mode::People));Menu m;m.selected=5;m.key1(p);check(m.people_menu);m.selected=0;m.key1(p);check(p.people.settings.profile==TrafficProfile::Residential);m.selected=1;m.key1(p);check(p.people.settings.clock==TrafficClock::Continuous);m.selected=2;m.key1(p);check(p.people.settings.intensity==TrafficIntensity::Busy);
  lcd_render_menu(lcd_test,p.s,0,WifiStatus::Off,true);ppm(out+"/raw_lcd/people_setup.ppm",lcd_test);
  p.people.generate=false;p.begin_run();auto settings=p.people.settings;m.key1(p);check(m.blocked&&p.people.settings.intensity==settings.intensity);check(!p.mode(Mode::Normal));
  for(int i=0;i<4;i++)p.people.add(0,4,75,p.s.sim_ms);p.people.add(2,0,80,p.s.sim_ms);bool board=false,ride=false;PersonEvent event;
  for(unsigned i=0;i<15000;i++){p.tick();while(p.people.pop(event)){};if(!board&&p.s.traffic.onboard>=2&&p.s.door==100){lcd_render(lcd_test,p.s,0,1797332400,3,0);ppm(out+"/raw_lcd/people_boarding.ppm",lcd_test);board=true;}
   if(!ride&&p.moving()&&p.s.pos>3){lcd_render(lcd_test,p.s,0,1797332400,3,0);ppm(out+"/raw_lcd/people_ride.ppm",lcd_test);lcd_render(lcd_test,p.s,1,1797332400,3,0);ppm(out+"/raw_lcd/people_calls.ppm",lcd_test);ride=true;}}
  check(board&&ride);uint8_t packet_bytes[32];packet(p.s,1,0,0,packet_bytes);check(packet_bytes[27]==3&&packet_bytes[26]==p.s.calls&&packet_bytes[31]==crc8(packet_bytes,31));
  for(unsigned page=0;page<4;page++){lcd_render(lcd_test,p.s,page,0,0,0);for(int x=0;x<240;x++)check(lcd_test.pixels[x]==0&&lcd_test.pixels[239*240+x]==0);for(int y=0;y<240;y++)check(lcd_test.pixels[y*240]==0&&lcd_test.pixels[y*240+239]==0);}
  p.end_run();p.begin_run();for(int i=0;i<8;i++)p.people.add(0,4,95,0);bool overloaded=false;
  for(int i=0;i<3000;i++){p.tick();while(p.people.pop(event)){};if(p.s.state==State::Overload){lcd_render(lcd_test,p.s,0,1797332400,3,0);ppm(out+"/raw_lcd/people_overload.ppm",lcd_test);overloaded=true;break;}}check(overloaded);
  puts("PASS people mode/menu/profile settings, actual boarding/ride/overload LCD, black border and I2C mode 3");
 }
 {Simulator s;s.end_run();lcd_render_menu(lcd_test,s.s,0);ppm(out+"/raw_lcd/menu_start.ppm",lcd_test);s.begin_run();lcd_render_menu(lcd_test,s.s,0);ppm(out+"/raw_lcd/menu_end.ppm",lcd_test);lcd_render(lcd_test,s.s,2,1797076800,3,0);ppm(out+"/raw_lcd/diagnose.ppm",lcd_test);s.s.fault=Fault::Overload;s.s.state=State::Overload;s.s.pos=6;s.s.floor=2;s.s.target=2;s.s.load=115;s.s.door=100;lcd_render(lcd_test,s.s,0,1797076800,3,0);ppm(out+"/raw_lcd/overload.ppm",lcd_test);}
 {lcd_splash(lcd_test);ppm(out+"/raw_lcd/elena_splash.ppm",lcd_test);ElenaView v;v.state=11;v.http=200;v.confirmed=12;v.wifi=WifiStatus::Connected;lcd_network(lcd_test,v);ppm(out+"/raw_lcd/elena_network.ppm",lcd_test);}
 {Simulator demo;demo.begin_run();demo.s.state=State::Open;demo.s.floor=2;demo.s.target=2;demo.s.pos=6;demo.s.door=100;demo.s.load=45;
  for(auto wifi:{WifiStatus::Off,WifiStatus::Connecting,WifiStatus::Connected,WifiStatus::Disconnected}){
   lcd_render(lcd_test,demo.s,0,1797076800,3,0,wifi);ppm(out+"/raw_lcd/wifi_"+std::to_string(unsigned(wifi))+".ppm",lcd_test);
  }
 }
 {StorageView v;v.owner=StorageOwner::Firmware;v.space_valid=true;v.free_mib=14312;v.total_mib=15200;v.tool_ready=true;lcd_storage(lcd_test,v,1797076800,3,0,false);ppm(out+"/raw_lcd/sd_space.ppm",lcd_test);v.owner=StorageOwner::Usb;v.cached=true;lcd_storage(lcd_test,v,1797076800,193,0,true);ppm(out+"/raw_lcd/usb_pc.ppm",lcd_test);v.owner=StorageOwner::Ejected;lcd_storage(lcd_test,v,1797076800,193,0,true);ppm(out+"/raw_lcd/usb_ejected.ppm",lcd_test);}
#endif
 // UI fixtures make door and load ranges comparable at the same landing.
 for(int i=0;i<5;i++){Snapshot s;s.state=i==0?State::Closing:i==1?State::Opening:i==4?State::Overload:State::Open;s.pos=6;s.floor=2;s.target=2;s.door=i==0?0:i==1?50:100;s.load=i==0?0:i==1?25:i==2?50:i==3?100:115;s.fault=i==4?Fault::Overload:Fault::None;pbm((out+"/preview_"+std::to_string(i)+".pbm").c_str(),render(s,0,1797076800,3,0));}
 // Capture real model transitions at the same 5 Hz as the OLED for a live preview.
 Simulator anim;anim.mode(Mode::Manual);anim.call(1);
 for(int i=0;i<1400;i++){anim.tick();if(i%10==0){pbm((out+"/anim_"+std::to_string(i/10)+".pbm").c_str(),render(anim.s,0,1797076800+anim.s.sim_ms/1000,3,0));
#ifdef SIM_PICO2W_LCD
  lcd_render(lcd_test,anim.s,0,1797076800+anim.s.sim_ms/1000,3,0);ppm(out+"/raw_lcd/anim_"+std::to_string(i/10)+".ppm",lcd_test);
#endif
 }}
 {Simulator n;for(unsigned i=0;i<4320000;i++){n.tick();invariant(n);}check(n.s.trips>2000);check(n.s.fault==Fault::None);puts("PASS 24-hour normal operation, >2000 trips and continuous invariants");}
 printf("SUCCESS %u assertions\n",checks);
}
