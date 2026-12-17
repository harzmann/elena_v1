#pragma once
#include "elena_runtime.h"
#include "elena_splash.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <algorithm>
#include "sim.h"
#include "ui.h"
#include "font.h"
#include "calendar.h"
#include "storage_status.h"
namespace lift {
struct LcdCanvas {
 static constexpr int width=240,height=240;
 static constexpr uint16_t Black=0,Background=0x0841,White=0xffff,Muted=0x9cf3,Cyan=0x07ff,Green=0x07e0,Red=0xf800,Amber=0xfd20;
 uint16_t pixels[width*height]{}; // Native RGB565 words; DMA sends 16-bit MSB first.
 void pixel(int x,int y,uint16_t color){if(x>0&&x<239&&y>0&&y<239)pixels[y*width+x]=color;}
 void fill(int x,int y,int w,int h,uint16_t color){for(int row=y;row<y+h;row++)for(int col=x;col<x+w;col++)pixel(col,row,color);}
 void clear(){memset(pixels,0,sizeof pixels);fill(1,1,238,238,Background);}
 void rect(int x,int y,int w,int h,uint16_t color){fill(x,y,w,1,color);fill(x,y+h-1,w,1,color);fill(x,y,1,h,color);fill(x+w-1,y,1,h,color);}
 void text(int x,int y,const char*t,int scale=2,uint16_t color=White){while(*t){unsigned c=(unsigned char)*t++;if(c<32||c>95)c=63;for(int col=0;col<5;col++)for(int row=0;row<7;row++)if(font[c-32][col]&(1<<row))fill(x+col*scale,y+row*scale,scale,scale,color);x+=6*scale;}}
};
inline int lcd_car_y(float pos){return 5+int(lroundf((1.f-std::max(0.f,std::min(12.f,pos))/12.f)*196.f));}
inline void lcd_splash(LcdCanvas&c){elena_logo_draw(c.pixels);c.text(60,225,"PICO SIMULATOR 1.6.0",1,0x0107);}
inline void lcd_wifi_icon(LcdCanvas&c,WifiStatus status,int x,int y){
 uint16_t color=status==WifiStatus::Connected?LcdCanvas::Green:status==WifiStatus::Connecting?LcdCanvas::Amber:status==WifiStatus::Disconnected?LcdCanvas::Red:LcdCanvas::Muted;
 c.fill(x,y,23,16,LcdCanvas::Background);
 int cx=x+11,cy=y+14;
 for(int row=y;row<y+14;row++)for(int col=x;col<x+23;col++){
  int dx=col-cx,dy=cy-row,d=dx*dx+dy*dy;
  if(dy>=std::abs(dx)&&((d>=144&&d<=169)||(d>=64&&d<=81)||(d>=16&&d<=25)))c.pixel(col,row,color);
 }
 c.fill(cx-1,cy-1,3,3,color);
 if(status==WifiStatus::Off||status==WifiStatus::Disconnected)for(int i=0;i<15;i++)c.fill(x+4+i,y+3+i*11/14,1,2,color);
}
inline void lcd_storage(LcdCanvas&c,const StorageView&s,uint32_t epoch,uint8_t health,uint32_t lost,bool pc,WifiStatus wifi=WifiStatus::Off){
 c.clear();char b[64];
 if(pc){c.text(7,9,"USB / PC",2,LcdCanvas::Cyan);const char*state=s.owner==StorageOwner::Usb?"SD: PC-ZUGRIFF":s.owner==StorageOwner::Ejected?"SD AUSGEWORFEN":s.owner==StorageOwner::Error?"SD FEHLER":"SD FREIGABE ...";c.text(7,36,state,2,LcdCanvas::Amber);}
 else c.text(7,9,(health&1)?"RTC OK / UTC":"RTC UNGUELTIG",2,(health&1)?LcdCanvas::Green:LcdCanvas::Amber);
 if(epoch){auto t=calendar(epoch);snprintf(b,sizeof b,"%04d-%02d-%02d %02d:%02d:%02d",t.y,t.m,t.d,t.h,t.mi,t.se);}else snprintf(b,sizeof b,"UTC UNBEKANNT");c.text(7,pc?64:32,b,2);
 if(!pc)c.text(7,60,(health&2)?"SD AKTIV":(health&32)?"SD FREI":s.owner==StorageOwner::Initializing?"SD PRUEFEN":"SD FEHLER",2,(health&2)?LcdCanvas::Green:LcdCanvas::Amber);
 if(s.space_valid)snprintf(b,sizeof b,"FREI %s%lu MIB",s.cached?"CA ":"",(unsigned long)s.free_mib);else snprintf(b,sizeof b,"FREI -- MIB");c.text(7,pc?92:88,b,2,LcdCanvas::Green);
 if(s.space_valid)snprintf(b,sizeof b,"GES %lu MIB",(unsigned long)s.total_mib);else snprintf(b,sizeof b,"GES -- MIB");c.text(7,pc?115:111,b,2);
 if(pc){
  c.text(7,141,s.tool_ready?"SETUP AUF SD":"SETUP: AUS ZIP",2,s.tool_ready?LcdCanvas::Green:LcdCanvas::Amber);
  c.text(7,165,"AUFZUG-KONFIGURATION.EXE",1,LcdCanvas::Cyan);c.text(7,188,"IM EXPLORER STARTEN",1,LcdCanvas::Muted);
  c.text(7,205,"CA: STAND VOR USB-FREIGABE",1,LcdCanvas::Muted);c.text(7,220,"NACH USB: STROM NEU VERBINDEN",1,LcdCanvas::Muted);
 }else{
  if(s.space_valid&&s.total_mib){unsigned free=unsigned(uint64_t(s.free_mib)*226/s.total_mib);if(free>226)free=226;c.fill(7,133,226,5,LcdCanvas::Muted);c.fill(7,133,free,5,LcdCanvas::Green);}
  c.text(7,153,s.tool_ready?"SETUP + RTC TOOL OK":"SETUP TOOL FEHLT",1,LcdCanvas::Muted);
  snprintf(b,sizeof b,"LOGVERLUST %lu",(unsigned long)lost);c.text(7,172,b,1,LcdCanvas::Muted);
  c.text(7,190,"I2C1:0X42 SDA26 SCL27",1,LcdCanvas::Cyan);c.text(7,209,(health&16)?"TIMING FEHLER":"TIMING OK",1,LcdCanvas::Muted);c.text(7,228,"A: MENUE  B: PAUSE",1,LcdCanvas::Muted);
 }
 lcd_wifi_icon(c,wifi,208,7);
}
inline void lcd_shaft(LcdCanvas&c,const Snapshot&s){
 c.rect(164,1,75,238,LcdCanvas::Muted);int y=lcd_car_y(s.pos);
 for(int f=0;f<5;f++){int fy=lcd_car_y(f*3.f)+17;char label[2]={char('0'+f),0};c.text(169,fy-7,label,2,LcdCanvas::Muted);c.fill(180,fy,5,1,LcdCanvas::Muted);}
 uint16_t color=s.fault!=Fault::None?LcdCanvas::Amber:s.paused?LcdCanvas::Amber:LcdCanvas::Cyan;
 if(overloaded(s))color=LcdCanvas::Red;
 c.rect(185,y,49,34,color);
 int gap=std::max(0,std::min(45,int(lroundf(s.door*45.f/100.f))));int l=(45-gap)/2,r=45-gap-l;
 c.fill(187,y+4,l,13,color);c.fill(232-r,y+4,r,13,color);c.fill(187,y+20,45,1,LcdCanvas::Muted);
 int load=std::max(0,std::min(45,int(lroundf(s.load*45.f/100.f))));c.fill(187,y+25,load,5,overloaded(s)?LcdCanvas::Red:LcdCanvas::Green);
 if(overloaded(s))c.text(223,y+24,"!",1,LcdCanvas::White);
 if(s.mode==Mode::People){
  for(int f=0;f<5;f++){int fy=lcd_car_y(f*3.f)+17;uint8_t bit=uint8_t(1u<<f);
   if(s.traffic.up&bit){for(int n=0;n<3;n++)c.fill(182-n,fy-13+n,1+2*n,1,LcdCanvas::Green);c.fill(182,fy-10,1,5,LcdCanvas::Green);}
   if(s.traffic.down&bit){c.fill(182,fy,1,5,LcdCanvas::Amber);for(int n=0;n<3;n++)c.fill(180+n,fy+4+n,5-2*n,1,LcdCanvas::Amber);}
   if(s.traffic.car&bit)c.fill(235,fy-2,3,5,LcdCanvas::Cyan);
   if(s.traffic.waiting[f]){char n[5];snprintf(n,sizeof n,"%u",s.traffic.waiting[f]);c.text(166,fy+10,n,1,LcdCanvas::White);}
  }
  // Occupants remain visible without covering the animated door leaves.
  for(unsigned i=0;i<s.traffic.onboard;i++)c.fill(188+i*5,y+18,3,2,LcdCanvas::White);
 }
}
inline void lcd_render(LcdCanvas&c,const Snapshot&s,unsigned page,uint32_t epoch,uint8_t health,uint32_t lost,WifiStatus wifi=WifiStatus::Off){
 c.clear();char b[48];
 c.text(7,8,"UTC",1,LcdCanvas::Muted);
 if(epoch)snprintf(b,sizeof b,"%02lu:%02lu:%02lu",(unsigned long)(epoch/3600%24),(unsigned long)(epoch/60%60),(unsigned long)(epoch%60));else snprintf(b,sizeof b,"UNBEKANNT");
 c.text(7,21,b);c.fill(7,41,page==0?148:226,1,LcdCanvas::Muted);
 if(page==0){
  c.fill(149,8,5,5,!s.running?LcdCanvas::Muted:s.paused?LcdCanvas::Amber:LcdCanvas::Green);
  c.text(7,51,!s.running?"STOPP":s.paused?"PAUSE":name(s.state),2,s.fault==Fault::None?LcdCanvas::White:LcdCanvas::Amber);
  if(s.mode==Mode::People&&s.traffic.clock_wait)c.text(7,69,"WARTE AUF UHRZEIT",1,LcdCanvas::Amber);
  const char* f=s.floor<0?"--":s.floor==0?"EG":s.floor==1?"1":s.floor==2?"2":s.floor==3?"3":"4";c.text(7,80,f,4);
  if(s.dir){int tip=s.dir>0?82:104,d=s.dir>0?1:-1;c.fill(131,s.dir>0?82:86,3,19,LcdCanvas::Cyan);for(int i=0;i<5;i++)c.fill(132-i,tip+i*d,2*i+1,2,LcdCanvas::Cyan);}
  snprintf(b,sizeof b,"ZIEL %d",s.target);c.text(7,119,b);
  snprintf(b,sizeof b,"V %d",int(lroundf(s.vel*1000)));c.text(7,146,b);c.text(7,164,"MM/S",1,LcdCanvas::Muted);
  snprintf(b,sizeof b,"P %d MM",int(lroundf(s.pos*1000)));c.text(7,174,b,1,LcdCanvas::Muted);
  snprintf(b,sizeof b,"LAST %u%%",s.load);c.text(7,194,b,2,overloaded(s)?LcdCanvas::Red:LcdCanvas::Green);
  snprintf(b,sizeof b,"TUER %d%%",int(s.door));c.text(7,219,b);lcd_shaft(c,s);
 }else if(page==1&&s.mode==Mode::People){
  const auto&t=s.traffic;c.text(7,48,"PERSONEN",2,LcdCanvas::Cyan);c.text(7,69,profile_name(t.settings.profile),2);
  c.text(7,91,t.settings.clock==TrafficClock::Daily?"TAGESVERLAUF":"DAUERBETRIEB",1,LcdCanvas::Muted);c.text(143,91,intensity_name(t.settings.intensity),1,LcdCanvas::Muted);
  snprintf(b,sizeof b,"AUF %02X AB %02X",t.up,t.down);c.text(7,111,b,2,LcdCanvas::Green);
  snprintf(b,sizeof b,"ZIELE %02X",t.car);c.text(7,134,b,2,LcdCanvas::Cyan);
  snprintf(b,sizeof b,"EG:%u 1:%u 2:%u",t.waiting[0],t.waiting[1],t.waiting[2]);c.text(7,158,b,1);
  snprintf(b,sizeof b,"3:%u 4:%u WARTEN",t.waiting[3],t.waiting[4]);c.text(7,173,b,1);
  snprintf(b,sizeof b,"KORB %u/8 %uKG",t.onboard,t.kg);c.text(7,192,b,2,t.kg>630?LcdCanvas::Red:LcdCanvas::Green);
  snprintf(b,sizeof b,"FERTIG %lu AUSGELASSEN %lu",(unsigned long)t.completed,(unsigned long)t.suppressed);c.text(7,218,b,1,LcdCanvas::Muted);
  if(t.clock_wait)c.text(7,232,"WARTE AUF UHRZEIT",1,LcdCanvas::Amber);
 }else if(page==1){
  c.text(7,51,mode_name(s.mode),2,LcdCanvas::Cyan);
  snprintf(b,sizeof b,"RUFE %c%c%c%c%c",s.calls&1?'0':'-',s.calls&2?'1':'-',s.calls&4?'2':'-',s.calls&8?'3':'-',s.calls&16?'4':'-');c.text(7,80,b);
  c.text(7,110,"FAHRTEN",1,LcdCanvas::Muted);snprintf(b,sizeof b,"%lu",(unsigned long)s.trips);c.text(7,125,b,3);
  snprintf(b,sizeof b,"FEHLER %u",unsigned(s.fault));c.text(7,161,b);snprintf(b,sizeof b,"FLAGS %04X",flags(s));c.text(7,187,b);
  c.text(7,219,!s.running?"GESTOPPT":s.paused?"PAUSE":"LAEUFT",2,LcdCanvas::Green);
 }else{
  c.text(7,51,(health&1)?"RTC OK / UTC":"RTC UNGUELTIG",2,(health&1)?LcdCanvas::Green:LcdCanvas::Amber);
  c.text(7,79,(health&2)?"SD AKTIV":(health&32)?"SD FREI":"SD FEHLER",2,(health&2)?LcdCanvas::Green:LcdCanvas::Amber);
  c.text(7,108,"LOGVERLUST",1,LcdCanvas::Muted);snprintf(b,sizeof b,"%lu",(unsigned long)lost);c.text(7,123,b);
  c.text(7,153,"I2C1 0X42 / 100KHZ",2,LcdCanvas::Cyan);c.text(7,176,"SDA26 SCL27",2);
  c.text(7,205,(health&16)?"TIMING FEHLER":"TIMING OK",2,(health&16)?LcdCanvas::Red:LcdCanvas::Green);
  c.text(7,228,"A: MENUE  B: PAUSE",1,LcdCanvas::Muted);
 }
 lcd_wifi_icon(c,wifi,120,7);
}
inline void lcd_network(LcdCanvas&c,const ElenaView&s){
 c.clear();char b[48];c.text(7,10,"WLAN / ELENA",2,LcdCanvas::Cyan);c.fill(7,35,226,1,LcdCanvas::Muted);
 c.text(7,52,elena_state_name(s.state),2,s.state==11?LcdCanvas::Green:s.state==4||s.state==5?LcdCanvas::Cyan:LcdCanvas::Amber);
 snprintf(b,sizeof b,"HTTP %d",s.http);c.text(7,83,b);
 c.text(7,113,"PUFFER / MAX 10000",1,LcdCanvas::Muted);snprintf(b,sizeof b,"%lu",(unsigned long)s.pending);c.text(7,130,b,3);
 snprintf(b,sizeof b,"BESTAETIGT %lu",(unsigned long)s.confirmed);c.text(7,174,b);
 snprintf(b,sizeof b,"VERLUSTE %lu",(unsigned long)s.lost);c.text(7,202,b,1,s.lost?LcdCanvas::Amber:LcdCanvas::Muted);
 c.text(7,228,"SETUP PER USB-DATENTRAEGER",1,LcdCanvas::Muted);
 lcd_wifi_icon(c,s.wifi,208,7);
}
inline void lcd_render_menu(LcdCanvas&c,const Snapshot&s,unsigned selected,WifiStatus wifi=WifiStatus::Off,bool people_menu=false,bool blocked=false){
 c.clear();c.text(7,9,"SIMULATOR",2,LcdCanvas::Cyan);c.text(165,10,!s.running?"STOPP":s.paused?"PAUSE":"LAUF",2,s.paused?LcdCanvas::Amber:LcdCanvas::Green);
 c.text(7,33,blocked?"ERST BEENDEN":people_menu?"PERSONEN SETUP":mode_name(s.mode),2,blocked?LcdCanvas::Amber:LcdCanvas::Muted);
 if(people_menu){const char*names[]={"PROFIL","ZEITBASIS","AUSLASTUNG","ZURUECK"};for(unsigned i=0;i<4;i++){int y=61+i*36;if(i==selected)c.fill(5,y-3,230,31,LcdCanvas::Cyan);auto color=i==selected?LcdCanvas::Black:LcdCanvas::White;c.text(12,y,names[i],2,color);
   if(i<3)c.text(12,y+17,i==0?profile_name(s.traffic.settings.profile):i==1?(s.traffic.settings.clock==TrafficClock::Daily?"TAGESVERLAUF":"DAUERBETRIEB"):intensity_name(s.traffic.settings.intensity),1,color);}}
 else for(unsigned i=0;i<7;i++){int y=61+i*22;if(i==selected)c.fill(5,y-3,230,20,LcdCanvas::Cyan);c.text(12,y,Menu::label(s,i),2,i==selected?LcdCanvas::Black:LcdCanvas::White);}
 c.text(7,219,"A: WAHL  B: OK",1,LcdCanvas::Muted);c.text(7,231,"X: PAUSE  Y: MENUE",1,LcdCanvas::Muted);
 lcd_wifi_icon(c,wifi,120,7);
}
}
