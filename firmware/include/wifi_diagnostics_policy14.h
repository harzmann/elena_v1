#pragma once
#include <stdint.h>
namespace wifi14 {
struct Finding {const char* phase;const char* result;const char* hint;};
inline Finding evaluate(bool ssid,bool password,bool applied,bool associated,bool ip,bool running,bool scanned,bool found,bool enterprise,int reason,bool timedOut,bool scanFailed){
    if(!ssid)return {"KONFIGURATION","WLAN-Name fehlt.","SSID und Kennwort ueber USB speichern."};
    if(!password)return {"KONFIGURATION","WLAN-Kennwort fehlt.","WPA2-Kennwort ueber USB speichern."};
    if(!applied)return {"INITIALISIERUNG","WLAN-/IP-Konfiguration nicht gestartet.","Neustart; bei fester IP Netzparameter pruefen."};
    if(ip)return {"WLAN VERBUNDEN","Anmeldung und IP-Adresse sind vorhanden.","Internet / ELENA damit noch nicht geprueft."};
    if(associated)return {timedOut?"IP FEHLT":"IP WIRD BEZOGEN","Am Accesspoint angemeldet, noch keine IP.","DHCP-Server / VLAN bzw. feste IP pruefen."};
    if(scanned&&found&&enterprise)return {"WLAN-SICHERHEIT","SSID verwendet WPA2-Enterprise.","Dieses Profil braucht WLAN mit gemeinsamem Schluessel."};
    if(reason==15||reason==202||reason==204)return {"ANMELDUNG FEHLER","WLAN-Anmeldung / Schluesselaustausch fehlgeschlagen.","Kennwort und AP-Sicherheitsvorgaben pruefen."};
    if(reason==210||reason==211)return {"WLAN-SICHERHEIT","Kein AP mit passender Sicherheitsart.","WPA2-Personal / PSK und AP-Vorgaben pruefen."};
    if(scanned&&!found)return {"SSID NICHT GEFUNDEN","Konfiguriertes WLAN im Scan nicht gefunden.","2,4 GHz, SSID-Schreibweise und Empfang pruefen."};
    if(reason==200||reason==212)return {"EMPFANG / ABRISS","WLAN-Signal verloren oder Empfang zu schwach.","Antenne, Abstand und Accesspoint pruefen."};
    if(running)return {"PRUEFUNG LAEUFT",found?"SSID gefunden; Verbindungsaufbau wird beobachtet.":"Suche nach konfigurierter SSID / Anmeldung.","Anzeige aktualisiert sich ohne Wartebildschirm."};
    if(scanFailed)return {"SCAN NICHT VERFUEGBAR","Funkmodul war beim Scan beschaeftigt.","Nach laufendem Verbindungsversuch erneut pruefen."};
    return {"NICHT VERBUNDEN",timedOut?"In der Pruefzeit keine Verbindung mit IP.":"Noch keine WLAN-Verbindung mit IP-Adresse.","WLAN-Diagnose starten; Ereignisgrund beobachten."};
}
}
