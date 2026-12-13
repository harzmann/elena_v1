#pragma once
#include <Arduino_GFX_Library.h>
#include <time.h>
#include "touch_board.h"
#include "device_config.h"
#include "service_intercom.h"
namespace display08 {
inline Arduino_ESP32QSPI* qspiBus=nullptr;

inline Arduino_GFX* gfx=nullptr;inline QueueHandle_t views=nullptr,actions=nullptr;
inline volatile bool ready=false,touchReady=false;inline uint32_t touchErrors=0;inline touch08::Point lastPoint;
inline volatile bool servicePressed=false;
inline device::Config cfg;inline touch08::View state;inline touch08::Hold hold;
inline uint8_t page=0;inline bool wasDown=false;inline int previous=-1;
constexpr uint16_t UI_BG=0x10e4,UI_NAVY=0x1949,UI_WHITE=0xffff,UI_BLUE=0x0497,UI_GREEN=0x05ac,UI_RED=0xda28,UI_YELLOW=0xfd40,UI_MUTED=0x9d56;
inline void action(touch08::Action a){if(actions)xQueueSend(actions,&a,0);}
inline void publish(const touch08::View& v){if(views)xQueueOverwrite(views,&v);}
inline void text(int x,int y,const char* s,int size=2,uint16_t color=UI_WHITE){gfx->setTextSize(size);gfx->setTextColor(color);gfx->setCursor(x,y);gfx->print(s);}
inline void button(int x,int y,int w,int h,const char* s,uint16_t color=UI_BLUE){gfx->fillRoundRect(x,y,w,h,10,color);text(x+12,y+(h-16)/2,s,2);}
inline void dateText(char* out,size_t n){
    if(!state.utc){snprintf(out,n,"Uhrzeit unbekannt");return;}
    auto t=touch08::calendar(state.utc);
    int offset=touch08::berlinOffset(t.month,t.day,t.weekday,t.hour);
    t=touch08::calendar(state.utc+offset);
    snprintf(out,n,"%02d.%02d.%04d %02d:%02d:%02d %s",t.day,t.month,t.year,t.hour,t.minute,t.second,offset==7200?"CEST":"CET");
}
inline bool begin(const device::Config& c){
    cfg=c;views=xQueueCreate(1,sizeof(touch08::View));actions=xQueueCreate(8,sizeof(touch08::Action));
#if NODE_ROLE == 0
    auto panel=new Arduino_ESP32RGBPanel(5,3,46,7,1,2,42,41,40,39,0,45,48,47,21,14,38,18,17,10,0,8,4,8,0,16,4,16,1,16000000);
    gfx=new Arduino_RGB_Display(800,480,panel,0,true);
#else
    auto bus=new Arduino_ESP32QSPI(10,11,12,13,14,15);qspiBus=bus;
#ifdef LAB_DUPLEX_V09
    gfx=new Arduino_CO5300(bus,8,0,466,466,6,0,6,0);
#else
    gfx=new Arduino_CO5300(bus,8,0,false,466,466,6,0,6,0);
#endif
#endif
    ready=gfx->begin(NODE_ROLE==0?GFX_NOT_DEFINED:40000000);
    if(ready){gfx->fillScreen(UI_BG);gfx->setTextWrap(false);
#if NODE_ROLE != 0
        static_cast<Arduino_CO5300*>(gfx)->setBrightness(150);
#endif
    }
    return ready;
}
inline void centralDraw(){
    gfx->fillRect(0,0,800,420,UI_BG);gfx->fillRect(0,0,800,58,UI_NAVY);text(20,18,"NOTRUF-LABOR V0.9.0",3);
    if(page==0){
        text(24,78,state.wifi?"WLAN verbunden":"WLAN getrennt",2,state.wifi?UI_GREEN:UI_YELLOW);text(465,78,state.ip);
        text(24,120,state.f?"Fahrkorb: ONLINE":"Fahrkorb: OFFLINE",2,state.f?UI_GREEN:UI_YELLOW);
        text(420,120,state.m?"Maschinenraum: ONLINE":"Maschinenraum: OFFLINE",2,state.m?UI_GREEN:UI_YELLOW);
        text(24,165,state.phase,3,state.active?UI_GREEN:UI_WHITE);text(24,209,state.message,2);
        button(25,285,225,65,"Notruf Fahrkorb");button(285,285,230,65,state.service?"Service beenden":"Service Fahrkorb");button(550,285,225,65,"P100-Selbsttest");
        char date[48];dateText(date,sizeof(date));text(25,370,date,2,UI_MUTED);
        text(25,396,state.utc?"Zeitquelle: RTC der Zentrale":"Zeit ueber USB am PC setzen",1,UI_MUTED);
#ifdef LAB_DUPLEX_V09
        text(25,250,state.fallback?"HALBDUPLEX / RUECKFALL":state.full?(state.mediaReady?"VOLLDUPLEX / AEC":"VOLLDUPLEX / WARTET"):"HALBDUPLEX",2,state.fallback?UI_YELLOW:UI_GREEN);
        if(state.joinReady||state.conference)button(285,285,230,65,state.conference?"Konferenz aus":"Konferenz +MR");
#endif
    }else if(page==1){
        text(24,78,"Zwei reale Eingangs- und Ausgangskanaele",2);
        for(int i=0;i<2;i++){char b[40];snprintf(b,sizeof(b),"DI%d: %s",i,(state.inputs&(1<<i))?"OFFEN":"GEDRUECKT");text(30,135+i*65,b,3,(state.inputs&(1<<i))?UI_WHITE:UI_YELLOW);
            snprintf(b,sizeof(b),"DO%d: %s",i,(state.outputs&(1<<i))?"AN":"AUS");button(420,117+i*80,320,65,b,(state.outputs&(1<<i))?UI_GREEN:UI_BLUE);}
        button(30,300,330,65,state.mirror?"Spiegeln: EIN":"Spiegeln: AUS",state.mirror?UI_GREEN:UI_BLUE);
        text(30,380,"Ausgang antippen = manuell, Spiegeln wird AUS",2,UI_MUTED);
    }else{
        char b[96];snprintf(b,sizeof(b),"PC: %s  RTC: %s  SD: %s  IO: %s",state.pc?"OK":"FEHLT",state.rtc?"OK":"FEHLT",state.sd?"OK":"FEHLT",state.io?"OK":"FEHLT");text(25,90,b,2);
        snprintf(b,sizeof(b),"IP %s   RSSI %d dBm",state.ip,state.rssi);text(25,140,b,2);
        snprintf(b,sizeof(b),"RTP-Verlust %lu   Auth-Fehler %lu",(unsigned long)state.lost,(unsigned long)state.auth);text(25,190,b,2);
        snprintf(b,sizeof(b),"Laufzeit %lu s",(unsigned long)state.uptime);text(25,230,b,2);
        button(25,290,245,65,"Stoerung 200",UI_YELLOW);button(310,290,245,65,"Gespraech beenden",UI_RED);
        text(25,375,"WLAN / IP / Schluessel ueber USB konfigurieren",2,UI_MUTED);
    }
    button(10,420,245,50,"Uebersicht",page==0?UI_GREEN:UI_NAVY);button(275,420,245,50,"I/O-Demo",page==1?UI_GREEN:UI_NAVY);button(540,420,245,50,"Diagnose",page==2?UI_GREEN:UI_NAVY);
}
inline void stationDraw(){
    gfx->fillScreen(UI_BG);
    text(NODE_ROLE==1?161:107,75,NODE_ROLE==1?"FAHRKORB":"MASCHINENRAUM",3);
    bool available=state.configured&&state.wifi&&state.link&&state.audio&&touchReady;
#if NODE_ROLE == 2
    bool active=(state.service||state.conference)&&available,waiting=state.pending;
    uint16_t color=active?UI_GREEN:waiting?UI_YELLOW:available&&(state.serviceReady||state.joinReady)?UI_BLUE:UI_NAVY;
    gfx->fillRoundRect(90,150,286,180,28,color);
    if(active&&state.full){text(143,195,"FREI",3);text(143,246,"SPRECHEN",3);}
    else if(active){text(161,195,"SPRECHEN",3);text(179,246,"HALTEN",3);}
    else if(waiting){text(121,195,"RUF WIRD",3);text(137,246,"AUFGEBAUT",3);}
    else{text(state.joinReady?143:161,174,state.joinReady?"KONFERENZ":"FAHRKORB",3);text(170,219,state.joinReady?"BEITRETEN":"ANRUFEN",3);text(134,267,"2 SEK HALTEN",3);}
    gfx->fillRoundRect(115,308,236,10,3,UI_BG);gfx->fillRoundRect(115,308,236*hold.progress/1000,10,3,UI_WHITE);
    if(active){
        const char* direction=state.full?"Vollduplex / AEC":state.technicianTalking?"Techniker spricht":"Fahrkorb spricht";
        text((466-int(strlen(direction))*12)/2,118,direction,2,UI_GREEN);
        button(140,340,186,32,"Beenden",UI_RED);
    }else{
        const char* footer=!state.configured?"USB konfigurieren":!state.wifi?"WLAN getrennt":!state.link?"Zentrale fehlt":!state.audio?"Audiofehler":state.joinReady?"Konferenz verfuegbar":state.serviceBusy?"Notruf / Test belegt":!state.serviceReady?"Fahrkorb nicht bereit":state.failed?"Service fehlgeschlagen":waiting?"Bitte warten":"Service bereit";
        text((466-int(strlen(footer))*12)/2,352,footer,2,state.failed||state.serviceBusy?UI_YELLOW:UI_WHITE);
    }
#else
    bool waiting=state.pending,active=state.active;uint16_t color=active?UI_GREEN:waiting?UI_YELLOW:available?UI_RED:UI_NAVY;
    if(state.service){active=false;color=available?UI_RED:UI_NAVY;text(119,118,"SERVICE VERBUNDEN",2,UI_GREEN);}
    gfx->fillRoundRect(90,150,286,180,28,color);
    text(active?125:waiting?121:145,195,active?(state.full?"FREI":state.talking?"LEITSTELLE":"BITTE") :waiting?"RUF WIRD":"NOTRUF",3);
    text(active?145:waiting?137:124,246,active?(state.full?"SPRECHEN":state.talking?"SPRICHT":"SPRECHEN"):waiting?"AUFGEBAUT":"2 SEK HALTEN",3);
    gfx->fillRoundRect(115,308,236,10,3,UI_BG);gfx->fillRoundRect(115,308,236*hold.progress/1000,10,3,UI_WHITE);
    const char* footer=!state.configured?"USB konfigurieren":!state.wifi?"WLAN getrennt":!state.link?"Zentrale fehlt":!state.audio?"Audiofehler":state.service?(state.technicianTalking?"Techniker spricht":"Bitte sprechen"):state.failed?"Ruf fehlgeschlagen":active?"P100 bestaetigt":waiting?"Bitte warten":"Bereit";
    int x=(466-int(strlen(footer))*12)/2;text(x,352,footer,2,state.failed?UI_YELLOW:UI_WHITE);
#endif
#ifdef LAB_DUPLEX_V09
    if(state.active||state.service){const char* s=!state.mediaReady?"Audio wird synchronisiert":state.fallback?"Halbduplex / Rueckfall":state.conference?"Dreierkonferenz":state.full?"Vollduplex / AEC":"Halbduplex";text((466-int(strlen(s))*6)/2,103,s,1,state.fallback?UI_YELLOW:UI_MUTED);}
#endif
    char date[48];dateText(date,sizeof(date));
    text((466-int(strlen(date))*12)/2,383,date,2,UI_MUTED);
    const char* clockStatus=!state.utc?"Zeit: unbekannt":state.timeFresh?"Zeit: synchron":"Zeit: lokal / nicht synchron";
    text((466-int(strlen(clockStatus))*6)/2,410,clockStatus,1,state.timeFresh?UI_MUTED:UI_YELLOW);
    text((466-int(strlen(state.ip))*6)/2,429,state.ip,1,UI_MUTED);
}
inline void tap(touch08::Point p){
    if(p.y>=420){page=p.x<265?0:p.x<530?1:2;previous=-1;return;}
    if(page==0&&p.y>=285&&p.y<350){action(p.x<270?touch08::CallF:p.x<535?(state.conference?touch08::ConferenceLeave:state.joinReady?touch08::ConferenceJoin:touch08::CallM):touch08::Selftest);}
    else if(page==1){if(p.x>=420&&p.x<740){if(p.y>=117&&p.y<182)action(touch08::Output0);if(p.y>=197&&p.y<262)action(touch08::Output1);}if(p.x>=30&&p.x<360&&p.y>=300&&p.y<365)action(touch08::Mirror);}
    else if(page==2&&p.y>=290&&p.y<355){if(p.x<270)action(touch08::Fault);else if(p.x>=310&&p.x<555)action(touch08::Hangup);}
}
inline void tick(){
    if(views)xQueuePeek(views,&state,0);touch08::Point p;bool ok=board08::point(p);touchReady=ok;if(!ok)touchErrors++;
    p=touch08::transform(p,NODE_ROLE==0?800:466,NODE_ROLE==0?480:466,cfg.touch_transform);lastPoint=p;
#if NODE_ROLE == 0
    if(p.down&&!wasDown)tap(p);wasDown=p.down;
#else
    bool available=state.configured&&state.wifi&&state.link&&state.audio&&ok;
#if NODE_ROLE == 2
    servicePressed=available&&(state.service||state.conference)&&!state.full&&touch08::alarmArea.contains(p);
    touch08::Rect end={140,340,186,32};if(p.down&&!wasDown&&(state.service||state.conference)&&end.contains(p))action(touch08::ServiceEnd);wasDown=p.down;
    if(hold.update(millis(),p,available&&!state.pending&&!state.active&&(state.joinReady||state.serviceReady)))action(state.joinReady?touch08::ConferenceJoin:touch08::Alarm);
#else
    if(hold.update(millis(),p,touch08::canRequest(NODE_ROLE,available,state.pending,state.active,state.service,state.serviceReady)))action(touch08::Alarm);
#endif
#endif
    static uint32_t lastDraw=0;if(ready&&millis()-lastDraw>=250){lastDraw=millis();
#if NODE_ROLE == 0
        centralDraw();
#else
        stationDraw();
#endif
    }
}
}
