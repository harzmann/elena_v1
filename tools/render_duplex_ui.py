"""Render the real firmware draw functions on a host framebuffer.

No ESP32 display is emulated: panel transport/touch/electrical behavior are not
tested. Screens are explicitly documentation previews of injected view states.
The ASCII bitmap font comes from the same pinned Arduino_GFX dependency.
"""
from pathlib import Path
import os,re,sys,subprocess,json,hashlib
from PIL import Image,ImageDraw
ROOT=Path(__file__).absolute().parents[1];TMP=ROOT/'tmp/duplex_ui_render';TMP.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'output/software_handbuch_v09/ui';OUT.mkdir(parents=True,exist_ok=True)
header=ROOT/'firmware/include/touch_display.h';source=header.read_text(encoding='utf-8')
lib=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV09/firmware/.pio/libdeps/fahrkorb_132/GFX Library for Arduino'
font=(lib/'src/font/glcdfont.h').read_text(encoding='utf-8')
font=font[font.index('static const unsigned char font[]'):];font=font[:font.index('};')+2].replace(' PROGMEM','')
def function(name):
    start=source.index('inline void '+name+'(');brace=source.index('{',start);depth=1;end=brace+1
    while depth:
        if source[end]=='{':depth+=1
        elif source[end]=='}':depth-=1
        end+=1
    return source[start:end]
colors=re.search(r'constexpr uint16_t UI_BG=.*?;',source).group(0)
stub=r'''
#include <stdint.h>
#include <cstring>
#include <cstdio>
#include <cmath>
#include <vector>
#include <string>
#include "touch_core.h"
FONT
class Framebuffer {
public:
 int w,h,x=0,y=0,sz=1;uint16_t color=0xffff;std::vector<uint16_t> px;
 Framebuffer(int width,int height):w(width),h(height),px(w*h,0x10e4){}
 void pixel(int a,int b,uint16_t c){if(a>=0&&a<w&&b>=0&&b<h)px[b*w+a]=c;}
 void setTextSize(int n){sz=n;}void setTextColor(uint16_t c){color=c;}void setCursor(int a,int b){x=a;y=b;}
 void fillRect(int a,int b,int width,int height,uint16_t c){for(int j=0;j<height;j++)for(int i=0;i<width;i++)pixel(a+i,b+j,c);}
 void fillScreen(uint16_t c){fillRect(0,0,w,h,c);}
 void fillRoundRect(int a,int b,int width,int height,int r,uint16_t c){
  if(width<=0||height<=0)return;r=std::min(r,std::min(width,height)/2);
  for(int j=0;j<height;j++)for(int i=0;i<width;i++){
   int dx=i<r?r-i:i>=width-r?i-(width-r-1):0,dy=j<r?r-j:j>=height-r?j-(height-r-1):0;
   if(dx*dx+dy*dy<=r*r)pixel(a+i,b+j,c);
  }
 }
 void print(const char* s){for(;*s;s++){
  if(x+6*sz>w||y+8*sz>h)fprintf(stderr,"Clipped text at %d,%d: %s\n",x,y,s);
  unsigned char ch=*s;for(int i=0;i<5;i++){unsigned char bits=font[ch*5+i];for(int j=0;j<8;j++)if(bits&(1<<j))fillRect(x+i*sz,y+j*sz,sz,sz,color);}x+=6*sz;
 }}
 void save(const char* path){FILE* f=fopen(path,"wb");fprintf(f,"P6\n%d %d\n255\n",w,h);for(auto p:px){unsigned char rgb[]={uint8_t(((p>>11)&31)*255/31),uint8_t(((p>>5)&63)*255/63),uint8_t((p&31)*255/31)};fwrite(rgb,1,3,f);}fclose(f);}
};
namespace display08 {
Framebuffer *gfx;touch08::View state;touch08::Hold hold;bool touchReady=true;uint8_t page=0;
COLORS
FUNCTIONS
}
int main(int argc,char** argv){
 using namespace display08;Framebuffer frame(NODE_ROLE==0?800:466,NODE_ROLE==0?480:466);gfx=&frame;
 state.configured=state.wifi=state.link=state.audio=state.f=state.m=state.pc=state.rtc=state.sd=state.io=state.timeFresh=state.serviceReady=true;
 state.utc=1797073200;state.rssi=-49;state.uptime=321;strcpy(state.ip,NODE_ROLE==0?"192.0.2.20":NODE_ROLE==1?"192.0.2.21":"192.0.2.22");
 strcpy(state.phase,"BEREIT");strcpy(state.message,"WLAN OK F:1 M:1");
 std::string mode=argv[1];
 if(mode=="full"||mode=="conference"||mode=="fallback"||mode=="negotiating"){state.active=true;state.full=mode!="fallback";state.mediaReady=mode!="negotiating";state.conference=mode=="conference";state.fallback=mode=="fallback";if(NODE_ROLE==2)state.service=mode!="conference";strcpy(state.phase,"SPRACHE / P100 OK");strcpy(state.message,"Fahrkorb <-> PC / Headset");}
 if(mode=="join"){state.joinReady=true;state.serviceBusy=true;state.serviceReady=false;}
 if(mode=="central_io"){page=1;state.inputs=254;state.outputs=1;}
 if(mode=="central_diagnose")page=2;
 if(mode=="central_unknown"){state.utc=0;state.rtc=false;}
 if(mode=="central_service"){state.service=true;strcpy(state.phase,"SERVICE FAHRKORB");strcpy(state.message,"TECHNIKER SPRICHT");}
 if(mode=="service_listen"){state.service=state.active=true;state.talking=NODE_ROLE==2;}
 if(mode=="service_talk"){state.service=state.active=state.technicianTalking=true;state.talking=NODE_ROLE==1;}
 if(mode=="service_busy"){state.serviceReady=false;state.serviceBusy=true;}
 if(mode=="hold"){hold.update(0,{true,200,200},true);hold.update(1200,{true,200,200},true);}
 if(mode=="waiting")state.pending=true;
 if(mode=="voice"){state.active=true;}
 if(mode=="pc_talk"){state.active=state.talking=true;}
 if(mode=="unknown")state.utc=0;
 if(mode=="holdover"){state.link=false;state.timeFresh=false;state.utc+=60;}
 if(mode=="error"){state.failed=true;}
 if(NODE_ROLE==0)centralDraw();else stationDraw();frame.save(argv[2]);return 0;
}
'''
code=stub.replace('FONT',font).replace('COLORS',colors).replace('FUNCTIONS','\n'.join(function(n) for n in ('text','button','dateText','centralDraw','stationDraw')))
cpp=TMP/'render.cpp';cpp.write_text(code,encoding='utf-8')
profiles={0:['full','conference','fallback','negotiating','join','central_overview','central_io','central_diagnose','central_unknown','central_service'],1:['full','conference','fallback','negotiating','ready','hold','waiting','voice','pc_talk','unknown','holdover','error','service_listen','service_talk'],2:['full','conference','fallback','join','ready','service_listen','service_talk','service_busy']};rendered=[]
for role,modes in profiles.items():
    exe=TMP/f'render-{role}.exe'
    result=subprocess.run([sys.executable,'-m','ziglang','c++','-std=c++17','-O2',f'-DNODE_ROLE={role}','-DLAB_DUPLEX_V09=1','-I',str(ROOT/'firmware/include'),str(cpp),'-o',str(exe)],cwd=Path(sys.executable).parent,capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stderr)
    for mode in modes:
        name=('zentrale_' if role==0 else 'fahrkorb_' if role==1 else 'maschinenraum_')+mode;ppm=TMP/(name+'.ppm')
        result=subprocess.run([str(exe),mode,str(ppm)],capture_output=True,text=True);assert result.returncode==0 and not result.stderr,(mode,result.stderr)
        im=Image.open(ppm).convert('RGBA')
        if role:
            alpha=Image.new('L',im.size,0);ImageDraw.Draw(alpha).ellipse((0,0,465,465),fill=255);im.putalpha(alpha)
        im.save(OUT/(name+'.png'));rendered.append(name+'.png')
manifest={'kind':'Firmware UI previews, injected example states; not physical display screenshots','source':header.relative_to(ROOT).as_posix(),'source_sha256':hashlib.sha256(header.read_bytes()).hexdigest(),'font':'Arduino_GFX 1.6.9 classic 5x7','files':rendered,'pc_screenshots':'Real Windows/Tk screenshots, documentation fixture, no device connected / no simulator started'}
(OUT/'Bildnachweis.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
