#pragma once
#include "sim.h"
enum class WifiStatus : uint8_t {Off,Connecting,Connected,Disconnected};
struct ElenaView {unsigned state=0;int http=0;uint32_t pending=0,lost=0,confirmed=0,last_success=0;WifiStatus wifi=WifiStatus::Off;};
inline const char*elena_state_name(unsigned state){
 static const char*names[]={"NICHT EINGERICHTET","AUS","RTC ZEIT PRUEFEN","WLAN VERBINDEN","BEREIT","HTTPS SENDEN","SERVER FEHLER","TLS / NETZ FEHLER","SD PUFFER FEHLER","USB PC-MODUS","KONFIG FEHLER","BESTAETIGT"};
 return state<sizeof(names)/sizeof(*names)?names[state]:"FEHLER";
}
// Core 0: sampling/RTC handoff only; no Wi-Fi or TLS work on the simulation core.
void elena_runtime_update(const lift::Snapshot&s,uint32_t epoch,uint32_t lost,bool suspended);
ElenaView elena_runtime_view();
void elena_runtime_note();
// Core 1: nonblocking lwIP, TLS and SD service on the same core.
void elena_runtime_worker();
void elena_runtime_stop(bool permanent=false);
