"""Render the real firmware draw functions on a host framebuffer.

No ESP32 display is emulated: panel transport/touch/electrical behavior are not
tested. Screens are explicitly documentation previews of injected view states.
The ASCII bitmap font comes from the same pinned Arduino_GFX dependency.
"""
from pathlib import Path
import os,re,sys,subprocess,json,hashlib
from PIL import Image,ImageDraw
ROOT=Path(__file__).absolute().parents[1];TMP=Path(os.environ.get('ELENA_RENDER_TMP',str(ROOT/'tmp/network_elena_ui_render')));TMP.mkdir(parents=True,exist_ok=True)
OUT=Path(os.environ.get('ELENA_RENDER_OUT',str(ROOT/'output/software_handbuch_v10/ui')));OUT.mkdir(parents=True,exist_ok=True)
header=ROOT/'firmware/include/touch_display.h';source=header.read_text(encoding='utf-8')
lib=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV10/firmware/.pio/libdeps/fahrkorb_132/GFX Library for Arduino'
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
#include "elena_logo10.h"
FONT
class Framebuffer {
public:
 int w,h,x=0,y=0,sz=1;uint16_t color=0xffff;std::vector<uint16_t> px;
 Framebuffer(int width,int height):w(width),h(height),px(w*h,0x10e4){}
 void pixel(int a,int b,uint16_t c){if(a>=0&&a<w&&b>=0&&b<h)px[b*w+a]=c;}
 void draw16bitRGBBitmap(int x,int y,uint16_t* data,int w,int h){for(int j=0;j<h;j++)for(int i=0;i<w;i++)pixel(x+i,y+j,data[j*w+i]);}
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
 state.configured=state.wifiConfigured=state.wifi=state.link=state.audio=state.f=state.m=state.pc=state.rtc=state.sd=state.io=state.timeFresh=state.serviceReady=true;
 state.utc=1797073200;state.rssi=-49;state.uptime=321;strcpy(state.ip,NODE_ROLE==0?"192.0.2.20":NODE_ROLE==1?"192.0.2.21":"192.0.2.22");
 strcpy(state.phase,"BEREIT");strcpy(state.message,"WLAN OK F:1 M:1");
 state.elena=true;state.telemetry=touch08::View::Telemetry::Confirmed;state.simulator=state.simRunning=true;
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
 if(mode.find("central_simulator")==0){page=3;state.simulator=state.simRunning=true;state.simFloor=-1;state.simTarget=4;state.simDirection=1;state.simPosition=7800;state.simSpeed=1000;state.simDoor=0;state.simLoad=45;state.simTrips=12;strcpy(state.simState,"FAHRT");}
 if(mode=="central_simulator_hold")state.simEmergency=state.simBlocked=true;
 if(mode=="central_simulator_open"){state.simFloor=state.simTarget=2;state.simDirection=0;state.simPosition=6000;state.simSpeed=0;state.simDoor=100;state.simLoad=115;state.simFault=2;strcpy(state.simState,"UEBERLAST");}
 if(mode=="central_simulator_down"){state.simTarget=0;state.simDirection=-1;state.simSpeed=-1000;}
 if(mode=="central_elena"){page=4;state.elena=state.simulator=true;state.elenaHTTP=200;state.elenaQueued=3;state.elenaAccepted=92;strcpy(state.elenaPhase,"BESTAETIGT");}
 if(mode=="central_ntp"){state.ntpSynced=true;}
 if(mode=="central_simulator_no_time"){state.simClockBlocked=true;state.simRunning=false;state.utc=0;state.rtc=false;state.simFloor=state.simTarget=state.simDirection=state.simPosition=state.simSpeed=state.simDoor=state.simLoad=state.simTrips=0;state.telemetry=touch08::View::Telemetry::Waiting;strcpy(state.simState,"WARTE AUF UHRZEIT");}
 if(mode=="central_elena_no_time"){page=4;state.utc=0;state.rtc=false;state.elenaTimeBlocked=true;state.telemetry=touch08::View::Telemetry::Waiting;state.elenaAccepted=0;strcpy(state.elenaPhase,"ZEIT FEHLT / KEIN VERSAND");}
 if(mode=="central_elena_old_untimed"){page=4;state.elenaStoredUntimed=true;state.telemetry=touch08::View::Telemetry::Fault;strcpy(state.elenaPhase,"PUFFER ZEITFEHLER");}
 if(mode=="central_diagnose")state.staticIP=true;
 if(mode=="central_wifi_off"){state.configured=state.wifiConfigured=state.wifi=false;strcpy(state.ip,"0.0.0.0");}
 if(mode=="central_wifi_connecting"){state.wifi=false;strcpy(state.ip,"0.0.0.0");}
 if(mode=="central_wifi_weak")state.rssi=-85;
 if(!state.wifi)state.telemetry=touch08::View::Telemetry::Waiting;
 if(mode=="central_status_sending")state.telemetry=touch08::View::Telemetry::Sending;
 if(mode=="central_status_fault")state.telemetry=touch08::View::Telemetry::Fault;
 if(mode=="central_status_off"){state.telemetry=touch08::View::Telemetry::Off;state.simulator=false;}
 if(mode=="central_status_stale")state.telemetry=touch08::View::Telemetry::Stale;
 if(mode=="central_status_wait"){state.call=touch08::View::Call::Connecting;state.simEmergency=state.simBlocked=true;state.telemetry=touch08::View::Telemetry::Paused;strcpy(state.phase,"NOTRUF VERBINDUNG");}
 if(mode=="central_status_alarm"){state.call=touch08::View::Call::Emergency;state.active=true;state.simEmergency=state.simBlocked=true;state.telemetry=touch08::View::Telemetry::Paused;strcpy(state.phase,"NOTRUF / SPRACHE");}
 if(mode=="central_status_resume"){state.simEmergency=true;state.telemetry=touch08::View::Telemetry::Confirmed;}
 if(mode=="central_status_pause")state.simPaused=true;
 if(mode=="central_status_stopped")state.simRunning=false;
 if(mode=="central_status_service"){state.call=touch08::View::Call::Service;state.telemetry=touch08::View::Telemetry::Paused;}
 if(mode=="central_status_test")state.call=touch08::View::Call::Test;
 if(mode=="wifi_off"){state.wifi=state.wifiConfigured=state.configured=state.link=state.timeFresh=false;strcpy(state.ip,"0.0.0.0");}
 if(mode=="wifi_connecting"){state.wifi=state.link=state.timeFresh=false;strcpy(state.ip,"0.0.0.0");}
 if(mode=="wifi_weak")state.rssi=-85;
 if(mode=="wifi_unpaired"){state.configured=state.link=false;}
 if(mode=="central_wifi_diagnostic"||mode=="central_wifi_diagnostic_auth"){
  page=5;strcpy(state.wifiSSID,"DEMO-WLAN");state.wifiPasswordSet=true;state.wifiKeySet=false;state.wifiAPFound=true;state.wifiChannel=6;state.wifiScanRSSI=-49;strcpy(state.wifiGateway,"192.0.2.1");strcpy(state.wifiDNS,"192.0.2.1");
  if(mode=="central_wifi_diagnostic_auth"){state.wifi=false;state.wifiReason=202;strcpy(state.wifiDiagPhase,"ANMELDUNG FEHLER");strcpy(state.wifiDiagResult,"WLAN-Anmeldung / Schluesselaustausch fehlgeschlagen.");strcpy(state.wifiDiagHint,"Kennwort und AP-Sicherheitsvorgaben pruefen.");}
  else{state.wifiAssociated=true;strcpy(state.wifiDiagPhase,"WLAN VERBUNDEN");strcpy(state.wifiDiagResult,"Anmeldung und IP-Adresse sind vorhanden.");strcpy(state.wifiDiagHint,"Internet / ELENA damit noch nicht geprueft.");}
 }
 if(NODE_ROLE==0)centralDraw();else stationDraw();frame.save(argv[2]);return 0;
}
'''
code=stub.replace('FONT',font).replace('COLORS',colors).replace('FUNCTIONS','\n'.join(function(n) for n in ('text','button','dateText','wifiHeader','telemetryHeader','callHeader','simulatorStatusLine','centralDraw','stationWifiHeader','stationDraw')))
cpp=TMP/'render.cpp';cpp.write_text(code,encoding='utf-8')
profiles={0:['central_ntp','central_simulator_no_time','central_elena_no_time','central_elena_old_untimed','central_overview','central_status_sending','central_status_fault','central_status_off','central_status_stale','central_status_wait','central_status_alarm','central_status_resume','central_status_pause','central_status_stopped','central_status_service','central_status_test','central_wifi_off','central_wifi_connecting','central_wifi_weak','central_io','central_diagnose','central_wifi_diagnostic','central_wifi_diagnostic_auth','central_simulator','central_simulator_hold','central_simulator_open','central_simulator_down','central_elena'],1:['ready','full','conference','wifi_off','wifi_connecting','wifi_weak','wifi_unpaired'],2:['ready','full','join','wifi_off','wifi_connecting','wifi_weak','wifi_unpaired']};rendered=[]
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
manifest={'kind':'Firmware UI previews, injected example states; not physical display screenshots','source':header.relative_to(ROOT).as_posix(),'source_sha256':hashlib.sha256(header.read_bytes()).hexdigest(),'policy_source':'firmware/include/touch_core.h','policy_sha256':hashlib.sha256((ROOT/'firmware/include/touch_core.h').read_bytes()).hexdigest(),'font':'Arduino_GFX 1.6.9 classic 5x7','files':rendered,'pc_screenshots':'Real Windows/Tk screenshots, documentation fixture, no device connected / no simulator started'}
(OUT/'Bildnachweis.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
