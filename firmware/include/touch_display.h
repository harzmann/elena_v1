#pragma once
#include <Arduino_GFX_Library.h>
#include <esp_heap_caps.h>
#include <atomic>
#include <time.h>
#include "touch_board.h"
#include "device_config.h"
#include "service_intercom.h"
#if NODE_ROLE == 0
#include "central_features76.h"
#include "elena_logo10.h"
#if !CONFIG_SPIRAM_XIP_FROM_PSRAM || !CONFIG_LCD_RGB_ISR_IRAM_SAFE || CONFIG_ESP32S3_DATA_CACHE_LINE_SIZE != 64
#error "Central RGB display requires rebuilt SDK: PSRAM XIP, IRAM-safe RGB ISR and 64-byte data-cache lines (custom_sdkconfig)."
#endif
#include "central_rgb19.h"
#endif
namespace display08 {
inline Arduino_ESP32QSPI* qspiBus=nullptr;

inline Arduino_GFX* gfx=nullptr;inline QueueHandle_t views=nullptr,actions=nullptr;
inline volatile bool ready=false,touchReady=false;inline uint32_t touchErrors=0;inline touch08::Point lastPoint;
inline volatile uint32_t renderedFrames=0;
inline std::atomic<bool> bufferedReady{false};
inline std::atomic<bool> freezeRendering{false};
#if NODE_ROLE == 0
inline display19::CentralCanvas* centralCanvas=nullptr;
#else
inline Arduino_CO5300* stationPanel=nullptr;
// Compose in PSRAM, then transfer one complete RGB565 bitmap to panel GRAM.
// Never expose the fillScreen/individual drawing operations on the AMOLED.
class BufferedStationCanvas : public Arduino_Canvas {
public:
    explicit BufferedStationCanvas(Arduino_G* output):Arduino_Canvas(466,466,output){}
    bool begin(int32_t speed=GFX_NOT_DEFINED) override {
        constexpr size_t bytes=(466u*466u*2u+63u)&~size_t(63u);
        if(!_framebuffer)_framebuffer=static_cast<uint16_t*>(heap_caps_aligned_alloc(64,bytes,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        return _framebuffer&&Arduino_Canvas::begin(speed);
    }
};
#endif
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
    cfg=c;
#if NODE_ROLE == 0
    if(!features76::display())return false;
#endif
    views=xQueueCreate(1,sizeof(touch08::View));actions=xQueueCreate(8,sizeof(touch08::Action));
#if NODE_ROLE == 0
    centralCanvas=new display19::CentralCanvas();gfx=centralCanvas;
#else
    auto bus=new Arduino_ESP32QSPI(10,11,12,13,14,15);qspiBus=bus;
#ifdef LAB_DUPLEX_V09
    stationPanel=new Arduino_CO5300(bus,8,0,466,466,6,0,6,0);
#else
    stationPanel=new Arduino_CO5300(bus,8,0,false,466,466,6,0,6,0);
#endif
    gfx=new BufferedStationCanvas(stationPanel);
#endif
    ready=gfx->begin(NODE_ROLE==0?GFX_NOT_DEFINED:40000000);
    bufferedReady.store(ready);
    if(ready){gfx->fillScreen(UI_BG);gfx->setTextWrap(false);
        gfx->flush();
#if NODE_ROLE != 0
        stationPanel->setBrightness(150);
#endif
    }
    return ready;
}
inline void wifiHeader(){
    const uint16_t color=state.wifi?UI_GREEN:state.wifiConfigured?UI_YELLOW:UI_MUTED;
    const int level=state.wifi?(state.rssi>=-60?3:state.rssi>=-75?2:1):3;
    // Three recognisable Wi-Fi arcs; inactive signal levels remain dimmed.
    for(int band=0;band<3;band++){
        int radius=5+band*5,outer=radius+2;
        uint16_t ink=band<level?color:UI_MUTED;
        for(int y=-outer;y<0;y++)for(int x=-outer;x<=outer;x++){
            int square=x*x+y*y,ax=x<0?-x:x;
            if(-y*5>=ax*4&&square>=radius*radius&&square<=outer*outer)gfx->fillRect(500+x,38+y,1,1,ink);
        }
    }
    gfx->fillRoundRect(498,38,5,5,2,color);
    text(522,13,"WLAN",1,color);
    char label[32];if(state.wifi)snprintf(label,sizeof(label),"%d dBm",state.rssi);
    else snprintf(label,sizeof(label),"%s",state.wifiConfigured?"WARTET":"AUS");
    text(522,31,label,1,color);
}
inline void telemetryHeader(){
    using T=touch08::View::Telemetry;auto s=state.telemetry;
    uint16_t color=s==T::Off?UI_MUTED:s==T::Confirmed?UI_GREEN:s==T::Fault?UI_RED:(s==T::Checking||s==T::Sending)?UI_BLUE:UI_YELLOW;
    // Cloud outline with an upload arrow; no fonts or external icon assets.
    gfx->fillRoundRect(591,23,31,16,7,color);gfx->fillRoundRect(598,13,18,23,8,color);
    gfx->fillRoundRect(594,26,25,10,5,UI_NAVY);gfx->fillRoundRect(601,16,12,18,5,UI_NAVY);
    for(int row=0;row<6;row++)gfx->fillRect(607-row,22+row,2*row+1,1,color);
    gfx->fillRect(606,27,3,13,color);
    text(628,13,"TELEM.",1,color);text(628,31,touch08::telemetryLabel(s),1,color);
}
inline void callHeader(){
    using C=touch08::View::Call;auto s=state.call;
    uint16_t color=s==C::Emergency?UI_RED:s==C::Connecting?UI_YELLOW:s==C::Idle?UI_MUTED:UI_BLUE;
    // Alarm bell with exclamation mark; service/test calls use their own label.
    gfx->fillRoundRect(699,14,20,22,9,color);gfx->fillRect(699,24,20,12,color);
    gfx->fillRoundRect(702,17,14,16,6,UI_NAVY);gfx->fillRect(702,25,14,11,UI_NAVY);
    gfx->fillRect(696,37,26,3,color);gfx->fillRoundRect(706,42,6,3,2,color);
    gfx->fillRect(708,22,3,7,color);gfx->fillRect(708,31,3,3,color);
    text(730,13,"NOTRUF",1,color);text(730,31,touch08::callLabel(s),1,color);
}
inline void simulatorStatusLine(){
    const char* label=touch08::simulatorLabel(state);
    uint16_t color=!state.simulator?UI_MUTED:state.simBlocked?UI_RED:state.simEmergency||state.simClockBlocked||state.simTimeHold?UI_YELLOW:!state.simRunning?UI_MUTED:state.simPaused?UI_YELLOW:state.simFault?UI_RED:UI_GREEN;
    // Match the date's baseline and keep a fixed right edge.
    text(775-int(strlen(label))*12,370,label,2,color);
}
inline void centralDraw(){
    // Both alternating buffers need a complete background, including the
    // navigation gaps and rounded corners below y=420.
    gfx->fillScreen(UI_BG);gfx->fillRect(0,0,800,58,UI_NAVY);
#if NODE_ROLE == 0
    gfx->draw16bitRGBBitmap(8,3,const_cast<uint16_t*>(logo10::pixels),40,52);
#endif
    text(64,18,"ELENA ZENTRALE V0.11.9",3);wifiHeader();telemetryHeader();callHeader();
    if(page==0){
        text(24,78,state.wifi?"WLAN verbunden":"WLAN getrennt",2,state.wifi?UI_GREEN:UI_YELLOW);text(465,78,state.ip);
        text(24,120,state.f?"Fahrkorb: ONLINE":"Fahrkorb: OFFLINE",2,state.f?UI_GREEN:UI_YELLOW);
        text(420,120,state.m?"Maschinenraum: ONLINE":"Maschinenraum: OFFLINE",2,state.m?UI_GREEN:UI_YELLOW);
        text(24,165,state.phase,3,state.active?UI_GREEN:UI_WHITE);text(24,209,state.message,2);
        button(25,285,225,65,"Notruf Fahrkorb");button(285,285,230,65,state.service?"Service beenden":"Service Fahrkorb");button(550,285,225,65,"P100-Selbsttest");
        char date[48];dateText(date,sizeof(date));text(25,370,date,2,UI_MUTED);
        simulatorStatusLine();
        text(25,396,state.ntpTimeOnly?"Zeitquelle: NTP / RTC FEHLER":state.ntpSynced?"Zeitquelle: RTC (NTP abgeglichen)":state.utc?"Zeitquelle: RTC der Zentrale":"Warte auf NTP oder Zeit ueber USB setzen",1,state.ntpTimeOnly?UI_YELLOW:UI_MUTED);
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
    }else if(page==2){
        char b[96];snprintf(b,sizeof(b),"PC: %s  RTC: %s  SD: %s  IO: %s",state.pc?"OK":"FEHLT",state.rtc?"OK":"FEHLT",state.sd?"OK":"FEHLT",state.io?"OK":"FEHLT");text(25,90,b,2);
        snprintf(b,sizeof(b),"IP %s   RSSI %d dBm",state.ip,state.rssi);text(25,140,b,2);
        snprintf(b,sizeof(b),"RTP-Verlust %lu   Auth-Fehler %lu",(unsigned long)state.lost,(unsigned long)state.auth);text(25,190,b,2);
        snprintf(b,sizeof(b),"Laufzeit %lu s",(unsigned long)state.uptime);text(25,230,b,2);
        button(25,290,245,65,"Stoerung 200",UI_YELLOW);button(310,290,245,65,"Gespraech beenden",UI_RED);
        button(590,290,185,65,"WLAN Diagnose",UI_BLUE);
        text(25,375,"WLAN / IP / Schluessel ueber USB konfigurieren",2,UI_MUTED);
        text(25,260,state.staticIP?"IP-Modus: FEST":"IP-Modus: DHCP",2,UI_MUTED);
    }else if(page==3){
        text(25,72,"PICO-FAHRSTUHLMODELL / SIMULATION",1,UI_YELLOW);
        if(!state.simulator)text(25,115,"Simulator per USB aktivieren und neu starten",2,UI_YELLOW);
        else{
            // Shaft and car are drawn exclusively from the same model snapshot.
            gfx->fillRect(68,92,144,302,UI_MUTED);gfx->fillRect(72,96,136,294,UI_BG);
            for(int floor=0;floor<5;floor++){int y=360-floor*60;char f[4];snprintf(f,sizeof(f),"%d",floor);text(35,y-7,f,2,floor==state.simTarget?UI_GREEN:UI_MUTED);gfx->fillRect(72,y+26,136,2,UI_MUTED);}
            int position=std::max(0,std::min(12000,int(state.simPosition)));int cy=360-position*240/12000;
            gfx->fillRect(91,cy-26,98,52,state.simEmergency?UI_YELLOW:UI_WHITE);gfx->fillRect(95,cy-22,90,44,UI_NAVY);
            int door=std::max(0,std::min(100,int(state.simDoor))),gap=72*door/100,width=(72-gap)/2;
            gfx->fillRect(104,cy-20,72,32,UI_BG);if(width){gfx->fillRect(104,cy-20,width,32,UI_BLUE);gfx->fillRect(176-width,cy-20,width,32,UI_BLUE);if(!gap)gfx->fillRect(139,cy-20,2,32,UI_BG);}
            // Full-width load indicator directly below the two door panels.
            gfx->fillRect(100,cy+15,80,6,UI_BG);gfx->fillRect(100,cy+15,80*std::min(125,int(state.simLoad))/125,6,state.simLoad>100?UI_RED:UI_GREEN);gfx->fillRect(164,cy+15,1,6,UI_WHITE);
            text(95,397,"FAHRKORB",1,UI_MUTED);
            // Elevator-style floor indicator: current landing or last passed floor.
            gfx->fillRoundRect(640,72,150,92,10,UI_NAVY);text(652,82,"ETAGE",1,UI_MUTED);
            int floor=touch08::liftIndicatorFloor(state.simPosition,state.simFloor,state.simDirection);char floorText[8];if(floor<0)strcpy(floorText,"--");else snprintf(floorText,sizeof(floorText),"%d",floor);text(652,102,floorText,4);
            uint16_t arrow=state.simEmergency?UI_YELLOW:UI_GREEN;
            if(state.simDirection>0){for(int row=0;row<14;row++)gfx->fillRect(757-row,94+row,2*row+1,1,arrow);gfx->fillRect(753,108,8,28,arrow);}
            else if(state.simDirection<0){gfx->fillRect(753,94,8,28,arrow);for(int row=0;row<14;row++)gfx->fillRect(744+row,122+row,27-2*row,1,arrow);}
            else gfx->fillRect(751,112,12,4,UI_MUTED);
            char b[80];snprintf(b,sizeof(b),"Ziel %d",state.simTarget);text(652,147,b,1,UI_MUTED);text(245,93,state.simState,2);
            snprintf(b,sizeof(b),"Position %ld mm | %s %ld mm/s",long(state.simPosition),state.simEmergency?"Tempo beim Halt":"Tempo",long(state.simSpeed));text(245,126,b,1,UI_MUTED);
            text(245,154,"TUER",2,UI_MUTED);gfx->fillRect(245,172,270,24,UI_NAVY);gfx->fillRect(245,172,270*door/100,24,door>=99?UI_GREEN:UI_BLUE);
            snprintf(b,sizeof(b),"%u%% %s",state.simDoor,door==0?"ZU":door>=99?"OFFEN":"TEILOFFEN");text(530,177,b,2);
            text(245,208,"LAST / 100% MARKE",2,UI_MUTED);gfx->fillRect(245,226,270,24,UI_NAVY);gfx->fillRect(245,226,270*std::min(125,int(state.simLoad))/125,24,state.simLoad>100?UI_RED:UI_GREEN);gfx->fillRect(461,224,2,28,UI_WHITE);
            snprintf(b,sizeof(b),"%u%%",state.simLoad);text(530,231,b,2,state.simLoad>100?UI_RED:UI_WHITE);
            snprintf(b,sizeof(b),"Fahrten %lu | Fehler %u",(unsigned long)state.simTrips,state.simFault);text(245,263,b,1,UI_MUTED);
            if(state.simClockBlocked)text(245,282,"Start gesperrt: RTC/NTP-Zeit fehlt",1,UI_YELLOW);
            else if(state.simTimeHold)text(245,282,"Zeit wieder da: Fortsetzen erforderlich",1,UI_YELLOW);
            else if(state.simEmergency)text(245,282,state.simBlocked?"NOTRUF: ZUSTAND EINGEFROREN":"NOTRUF ENDE: FORTSETZEN MOEGLICH",1,UI_YELLOW);
            uint16_t color=state.simBlocked||state.simClockBlocked?UI_NAVY:UI_BLUE;
            button(245,305,120,42,state.simRunning?"Stoppen":"Starten",color);button(375,305,140,42,state.simPaused||state.simEmergency?"Fortsetzen":"Pause",color);button(525,305,120,42,"Loeschen",state.simEmergency?UI_NAVY:color);button(655,305,120,42,"Nothalt",state.simEmergency?UI_NAVY:UI_RED);
            for(int i=0;i<5;i++){char b[12];snprintf(b,sizeof(b),"Etage %d",i);button(245+i*107,363,100,42,b,state.simEmergency?UI_NAVY:color);}
        }
    }else if(page==5){
        text(25,78,"WLAN-DIAGNOSE",3);
        char b[112];snprintf(b,sizeof(b),"SSID: %s",state.wifiSSID[0]?state.wifiSSID:"nicht gesetzt");text(25,121,b,2);
        snprintf(b,sizeof(b),"Kennwort: %s | Verbundschluessel: %s",state.wifiPasswordSet?"GESETZT":"FEHLT",state.wifiKeySet?"OK":"FEHLT");text(25,151,b,1,UI_MUTED);
        text(25,179,state.wifiDiagPhase,2,state.wifi?UI_GREEN:state.wifiDiagRunning?UI_YELLOW:UI_WHITE);
        text(25,213,state.wifiDiagResult,2);text(25,246,state.wifiDiagHint,1,UI_YELLOW);
        snprintf(b,sizeof(b),"IP %s | Gateway %s | DNS %s",state.ip,state.wifiGateway,state.wifiDNS);text(25,278,b,1,UI_MUTED);
        snprintf(b,sizeof(b),"AP angemeldet: %s | SSID im Scan: %s | Kanal %d | Signal %d dBm | Grund %u",state.wifiAssociated?"JA":"NEIN",state.wifiAPFound?"JA":"NEIN",state.wifiChannel,state.wifi?state.rssi:state.wifiScanRSSI,state.wifiReason);text(25,305,b,1,UI_MUTED);
        button(25,345,300,55,"Erneut pruefen",UI_BLUE);button(400,345,300,55,"Zur Diagnose",UI_BLUE);
        text(25,405,"WLAN und Sprechstellen-Verbund werden getrennt geprueft.",1,UI_MUTED);
    }else{
        text(25,80,"ELENA-WEBZENTRALE / HTTPS",3);
        text(25,130,state.elenaPhase,2,(!strcmp(state.elenaPhase,"BESTAETIGT")||!strcmp(state.elenaPhase,"VERBUNDEN"))?UI_GREEN:UI_YELLOW);
        char b[80];if(state.elenaQueued==UINT32_MAX)snprintf(b,sizeof(b),"HTTP %d  Puffer nicht bereit",state.elenaHTTP);else snprintf(b,sizeof(b),"HTTP %d  Puffer %lu/512",state.elenaHTTP,(unsigned long)state.elenaQueued);text(25,180,b,2);
        snprintf(b,sizeof(b),"Bestaetigte Meldungen: %lu",(unsigned long)state.elenaAccepted);text(25,225,b,2);
        if(state.elenaTimeBlocked)text(25,255,"Keine gueltige Uhrzeit: keine Erfassung / kein Versand",2,UI_YELLOW);
        else if(state.elenaStoredUntimed)text(25,255,"Alt-Datensatz ohne Zeit: Versand gesperrt",2,UI_RED);
        text(25,285,state.simulator?"Quelle: Simulator / simulierte Messwerte":"Quelle: Zentrale / gemessene Eingaenge",2,UI_MUTED);
        text(25,325,"Geraetezugang und HTTPS-Ziel ueber USB setzen",2,UI_MUTED);
        text(25,365,"Telemetrie ersetzt keinen P100-Kontrollruf",2,UI_YELLOW);
    }
    const char* tabs[]={"Status","I/O","Diagnose","Simulator","ELENA"};for(int i=0;i<5;i++)button(5+160*i,420,150,50,tabs[i],(page==i||(page==5&&i==2))?UI_GREEN:UI_NAVY);
}
inline void stationWifiHeader(){
    uint16_t color=state.wifi?UI_GREEN:state.wifiConfigured?UI_YELLOW:UI_MUTED;
    int level=state.wifi?(state.rssi>=-60?3:state.rssi>=-75?2:1):3;
    // Inside the circular panel's visible area, above either station title.
    for(int band=0;band<3;band++){
        int radius=5+band*5,outer=radius+2;
        uint16_t ink=band<level?color:UI_MUTED;
        for(int y=-outer;y<0;y++)for(int x=-outer;x<=outer;x++){
            int square=x*x+y*y,ax=x<0?-x:x;
            if(-y*5>=ax*4&&square>=radius*radius&&square<=outer*outer)gfx->fillRect(224+x,48+y,1,1,ink);
        }
    }
    gfx->fillRoundRect(222,48,5,5,2,color);text(160,43,"WLAN",1,color);
    char label[16];if(state.wifi)snprintf(label,sizeof(label),"%d dBm",state.rssi);else snprintf(label,sizeof(label),"%s",state.wifiConfigured?"VERBIND.":"AUS");
    text(248,43,label,1,color);
}
inline void remoteSpeaker(){
    // Large, steady speaker symbol; activity comes from the central audio path.
    for(int radius:{28,40,52})gfx->drawCircle(218,205,radius,UI_WHITE);
    gfx->fillRect(163,151,56,108,UI_BLUE);
    gfx->fillRect(171,193,21,24,UI_WHITE);
    gfx->fillTriangle(192,193,218,176,218,234,UI_WHITE);
    gfx->fillTriangle(192,193,218,234,192,217,UI_WHITE);
    text(149,262,"NOTRUFZENTRALE",2);text(170,285,"SPRICHT",3);
}
inline void stationDraw(){
    gfx->fillScreen(UI_BG);
    stationWifiHeader();
    text(NODE_ROLE==1?161:107,75,NODE_ROLE==1?"FAHRKORB":"MASCHINENRAUM",3);
    bool available=state.configured&&state.wifi&&state.link&&state.audio&&touchReady;
#if NODE_ROLE == 2
    bool active=(state.service||state.conference)&&available,waiting=state.pending;
    uint16_t color=active?UI_GREEN:waiting?UI_YELLOW:available&&(state.serviceReady||state.joinReady)?UI_BLUE:UI_NAVY;
    bool remote=active&&state.mediaReady&&state.remoteSpeaking;if(remote)color=UI_BLUE;
    gfx->fillRoundRect(90,150,286,180,28,color);
    if(remote)remoteSpeaker();
    else if(active&&state.full){text(143,195,"FREI",3);text(143,246,"SPRECHEN",3);}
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
    bool remote=active&&available&&state.mediaReady&&state.remoteSpeaking;if(remote)color=UI_BLUE;
    if(state.service){active=false;color=available?UI_RED:UI_NAVY;text(119,118,"SERVICE VERBUNDEN",2,UI_GREEN);}
    gfx->fillRoundRect(90,150,286,180,28,color);
    if(remote)remoteSpeaker();else{
        text(active?125:waiting?121:145,195,active?(state.full?"FREI":state.talking?"LEITSTELLE":"BITTE") :waiting?(state.waitingOperator?"WARTE AUF":"RUF WIRD"):"NOTRUF",3);
        text(active?145:waiting?137:124,246,active?(state.full?"SPRECHEN":state.talking?"SPRICHT":"SPRECHEN"):waiting?(state.waitingOperator?"ZENTRALE":"AUFGEBAUT"):"2 SEK HALTEN",3);
    }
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
    if(p.y>=420){page=std::min(4,int(p.x)/160);previous=-1;return;}
    if(page==0&&p.y>=285&&p.y<350){action(p.x<270?touch08::CallF:p.x<535?(state.conference?touch08::ConferenceLeave:state.joinReady?touch08::ConferenceJoin:touch08::CallM):touch08::Selftest);}
    else if(page==1){if(p.x>=420&&p.x<740){if(p.y>=117&&p.y<182)action(touch08::Output0);if(p.y>=197&&p.y<262)action(touch08::Output1);}if(p.x>=30&&p.x<360&&p.y>=300&&p.y<365)action(touch08::Mirror);}
    else if(page==2&&p.y>=290&&p.y<355){if(p.x<270)action(touch08::Fault);else if(p.x>=310&&p.x<555)action(touch08::Hangup);else if(p.x>=590&&p.x<775){page=5;action(touch08::WiFiDiagnostic);}}
    else if(page==5&&p.y>=345&&p.y<400){if(p.x>=25&&p.x<325)action(touch08::WiFiDiagnostic);else if(p.x>=400&&p.x<700)page=2;}
    else if(page==3&&state.simulator){
        if(state.simBlocked)return;
        if(state.simClockBlocked){if(state.simRunning&&p.y>=305&&p.y<347&&p.x>=245&&p.x<365)action(touch08::SimStop);return;}
        if(p.y>=305&&p.y<347){if(p.x>=245&&p.x<365)action(state.simRunning?touch08::SimStop:touch08::SimStart);else if(p.x>=375&&p.x<515)action(state.simPaused||state.simEmergency?touch08::SimResume:touch08::SimPause);else if(!state.simEmergency&&p.x>=525&&p.x<645)action(touch08::SimClear);else if(!state.simEmergency&&p.x>=655&&p.x<775)action(touch08::SimFault3);}
        if(!state.simEmergency&&p.y>=363&&p.y<405&&p.x>=245&&p.x<780)action(touch08::Action(unsigned(touch08::SimFloor0)+(p.x-245)/107));
    }
}
inline void tick(){
#if NODE_ROLE == 0
    if(!features76::display())return;
#endif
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
    static uint32_t lastDraw=0;if(ready&&!freezeRendering.load()&&millis()-lastDraw>=250){lastDraw=millis();
#if NODE_ROLE == 0
        if(!centralCanvas->prepare())return;
        centralDraw();gfx->flush();renderedFrames++;
        if(!centralCanvas->healthy()){ready=false;bufferedReady.store(false);}
#else
        stationDraw();gfx->flush();renderedFrames++;
#endif
    }
}
}
