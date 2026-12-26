#pragma once
// Copyright (c) 2026 Joerg Harzmann. Idle-only diagnostic boot profiles never disable emergency handling.
#include <ArduinoJson.h>
#include <Preferences.h>
namespace features76 {
inline uint8_t active=0,requested=0;
inline void begin(){Preferences p;if(p.begin("elena-diag78",true)){active=p.getUChar("ui_mask",0);p.end();}if(active>7)active=0;requested=active;}
inline bool display(){return !(active&1);}
inline bool web(){return !(active&4);}
inline bool ap(){return web()&&!(active&2);}
inline bool select(unsigned mask){if(mask>7)return false;Preferences p;if(!p.begin("elena-diag78",false))return false;bool ok=p.putUChar("ui_mask",uint8_t(mask))==1;p.end();if(ok)requested=mask;return ok;}
inline void json(JsonObject o){o["active_mask"]=active;o["requested_mask"]=requested;o["display_enabled"]=display();o["web_enabled"]=web();o["ap_enabled"]=ap();o["emergency_enabled"]=true;o["requires_reboot"]=active!=requested;}
}
