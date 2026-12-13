#pragma once
#include <stdio.h>
#include <string.h>
#include "sim.h"
#include "ui.h"
#include "font.h"
namespace lift {
struct Canvas {
 static constexpr int width=64,height=128,stride=8;
 uint8_t pixels[1024]{}; // Portrait MONO_HMSB. SPI conversion rotates 90 degrees.
 bool lit(int x,int y)const{return x>=0&&x<width&&y>=0&&y<height&&(pixels[y*stride+x/8]&(128>>(x%8)));}
 void pixel(int x,int y){if(x>=0&&x<width&&y>=0&&y<height)pixels[y*stride+x/8]|=128>>(x%8);}
 void line(int x,int y,int w){for(int i=0;i<w;i++)pixel(x+i,y);}
 void fill(int x,int y,int w,int h){for(int r=0;r<h;r++)line(x,y+r,w);}
 void rect(int x,int y,int w,int h){line(x,y,w);line(x,y+h-1,w);for(int i=0;i<h;i++){pixel(x,y+i);pixel(x+w-1,y+i);}}
 void text(int x,int y,const char*t,int scale=1){while(*t){unsigned c=(unsigned char)*t++;if(c<32||c>95)c=63;for(int col=0;col<5;col++)for(int row=0;row<7;row++)if(font[c-32][col]&(1<<row))for(int a=0;a<scale;a++)for(int b=0;b<scale;b++)pixel(x+col*scale+a,y+row*scale+b);x+=6*scale;}}
 // Keep the proven Waveshare 128x64 transport, rotating (x,y) to (127-y,x).
 void native_row(int row,uint8_t out[16])const{
  memset(out,0,16);for(int x=0;x<128;x++)if(lit(row,127-x))out[x/8]|=128>>(x%8);
 }
 // Draw in a 62x126 content area, then place it one pixel inside the panel.
 void frame(){
  // Bottom-up in-place shift avoids a second 1 KiB framebuffer on the MCU stack.
  for(int y=126;y>=1;y--){for(int i=7;i>=0;i--){uint8_t v=pixels[(y-1)*8+i];uint8_t prev=i?pixels[(y-1)*8+i-1]:0;pixels[y*8+i]=uint8_t((v>>1)|(prev<<7));}pixels[y*8]&=0x7f;pixels[y*8+7]&=0xfe;}
  memset(pixels,0,8);memset(pixels+127*8,0,8);
 }
};
inline int car_y(float pos){return int(lroundf((1.f-std::max(0.f,std::min(12.f,pos))/12.f)*106.f));}
inline void shaft(Canvas&c,const Snapshot&s){
 c.rect(40,0,22,126);
 const int y=car_y(s.pos),left=45,inside=13;
 for(int f=0;f<5;f++){int fy=car_y(f*3.f)+10;char label[2]={char('0'+f),0};
  // Floor numbers live inside the shaft, clear of the six-character text column.
  // The moving cabin covers a nearby label; its floor is already shown at left.
  if(fy+3<y || fy-3>y+19)c.text(49,fy-3,label);
  c.line(41,fy,3);c.line(59,fy,2);
 }
 c.rect(44,y,15,20);
 // Two door leaves retract to the sides; the opening grows in the middle.
 int gap=std::max(0,std::min(inside,int(lroundf(s.door*inside/100.f))));
 int l=(inside-gap)/2,r=inside-gap-l;
 c.fill(left,y+2,l,7);c.fill(left+inside-r,y+2,r,7);
 c.line(left,y+10,inside);
 // Lower compartment: load 0..100%, saturated and marked at overload.
 int load=std::max(0,std::min(inside,int(lroundf(s.load*inside/100.f))));
 c.fill(left,y+13,load,4);
 if(s.load>100){c.pixel(42,y+12);c.pixel(42,y+13);c.pixel(42,y+14);c.pixel(42,y+17);}
}
inline void clock_header(Canvas&c,uint32_t epoch){
 char b[20];c.text(0,0,"UTC");
 if(epoch){snprintf(b,sizeof b,"%02lu:%02lu:%02lu",(unsigned long)(epoch/3600%24),(unsigned long)(epoch/60%60),(unsigned long)(epoch%60));c.text(0,9,b);}
 else c.text(0,9,"UNBEKANNT");
 c.line(0,19,64);
}
inline Canvas render(const Snapshot&s,unsigned page,uint32_t epoch,uint8_t health,uint32_t dropped){
 Canvas c;char b[40];
 if(page==0){
  c.text(0,0,"UTC");if(s.paused)c.text(30,0,"P");
  if(epoch){snprintf(b,sizeof b,"%02lu:%02lu",(unsigned long)(epoch/3600%24),(unsigned long)(epoch/60%60));c.text(0,9,b);snprintf(b,sizeof b,"SS %02lu",(unsigned long)(epoch%60));c.text(0,18,b);}
  else {c.text(0,9,"FEHLT");c.text(0,18,"--:--");}
  c.line(0,27,35);
  static const char* labels[20][2]={{"START",""},{"BEREIT",""},{"TUER","ZU"},{"VERRIE","GELN"},{"ANFAHR","EN"},{"FAHRT",""},{"BREMS","EN"},{"BUEND","IG"},{"TUER","AUF"},{"OFFEN",""},{"LICHT","SCHR."},{"UEBER","LAST"},{"NOT","HALT"},{"NETZ","AUSF."},{"BEFREI","UNG"},{"BRAND","FAHRT"},{"INSPEK","TION"},{"WART","UNG"},{"TUER","FEHLER"},{"SICHER","HEIT"}};
  c.text(0,33,s.running?labels[unsigned(s.state)][0]:"STOPP");c.text(0,42,s.running?labels[unsigned(s.state)][1]:"");
  const char* floor=s.floor<0?"--":s.floor==0?"EG":s.floor==1?"1":s.floor==2?"2":s.floor==3?"3":"4";
  c.text(0,56,floor,2);
  if(s.dir){int tip=s.dir>0?57:65;int d=s.dir>0?1:-1;c.pixel(32,tip);c.line(31,tip+d,3);c.line(30,tip+2*d,5);for(int k=3;k<8;k++)c.pixel(32,tip+k*d);}
  snprintf(b,sizeof b,"ZIEL %d",s.target);c.text(0,77,b);
  c.text(0,89,"V MM/S");snprintf(b,sizeof b,"%d",int(lroundf(s.vel*1000)));c.text(0,98,b);
  snprintf(b,sizeof b,"L %03u%%",s.load);c.text(0,110,b);
  snprintf(b,sizeof b,"T %03d%%",int(s.door));c.text(0,119,b);
  shaft(c,s);
 }else if(page==1){
  clock_header(c,epoch);c.text(0,25,s.mode==Mode::Demo?"DEMO":s.mode==Mode::Manual?"MANUELL":"NORMAL");
  c.text(0,39,"RUFE");snprintf(b,sizeof b,"%c%c%c%c%c",s.calls&1?'0':'-',s.calls&2?'1':'-',s.calls&4?'2':'-',s.calls&8?'3':'-',s.calls&16?'4':'-');c.text(0,49,b);
  c.text(0,63,"FAHRTEN");snprintf(b,sizeof b,"%lu",(unsigned long)s.trips);c.text(0,73,b);
  c.text(0,87,"FEHLER");snprintf(b,sizeof b,"%u",unsigned(s.fault));c.text(0,97,b);
  c.text(0,110,"FLAGS");snprintf(b,sizeof b,"%04X",flags(s));c.text(0,119,b);
 }else{
  clock_header(c,epoch);c.text(0,25,(health&1)?"RTC OK":"RTC FEHLT");c.text(0,36,(health&1)?"UTC GUELT.":"UTC UNBEK.");
  c.text(0,50,(health&2)?"SD AKTIV":(health&32)?"SD FREI":"SD FEHLER");
  c.text(0,64,"VERLUST");snprintf(b,sizeof b,"%lu",(unsigned long)dropped);c.text(0,74,b);
  c.text(0,88,"I2C 0X42");c.text(0,98,"100 KHZ");c.text(0,114,(health&16)?"ZEITFEHLER":"TIMING OK");
 }
 c.frame();return c;
}
inline Canvas render_menu(const Snapshot&s,unsigned selected){
 Canvas c;c.text(0,0,"SIMULATOR");c.text(0,10,!s.running?"STOPP":s.paused?"PAUSE":"LAEUFT");
 c.text(0,20,s.mode==Mode::Normal?"NORMAL":s.mode==Mode::Demo?"DEMO":"MANUELL");c.line(0,30,62);
 for(unsigned i=0;i<6;i++){int y=36+i*13;if(i==selected)c.text(0,y,">");c.text(8,y,Menu::label(s,i));}
 c.text(0,118,"K0 > K1 OK");c.frame();return c;
}
}
