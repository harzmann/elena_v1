# Pico 2 W direkt mit ELENA verbinden

Firmware V1.5.0, 13. Dezember 2026. Ziel: Pico 2 W mit Waveshare Pico-LCD-1.3, DS3231 und FAT32-SD-Karte gemäß [Verdrahtung](PICO2W_LCD.md). Direkte ausgehende HTTPS-Verbindung zu `elena.fleeton.info:443`; kein Linux-Gateway, MQTT-Zugang oder WireGuard-Peer erforderlich. WLAN: 2,4 GHz, WPA2-Personal; kein Captive Portal oder Enterprise-WLAN.

## Einrichten unter Windows

1. Das vollständige V1.5-ZIP in einen lokalen Ordner entpacken. BOOTSEL am Pico halten, mit einem USB-Datenkabel verbinden, BOOTSEL loslassen. `aufzug_sim_pico2_w.uf2` auf das RP2350-BOOTSEL-Laufwerk kopieren. Die bestehende SD wird nicht formatiert.
2. Pico normal per USB am Windows-PC anschließen. Nach dem Neustart erscheint die SD als USB-Datenträger. Die Firmware legt `ELENADEV.TXT`, `Aufzug-Konfiguration.exe` und `Aufzug-RTCSync.exe` darauf an. Im USB-Modus bleibt die Simulation gestoppt. Bei fehlender EXE das Programm aus dem entpackten Paket starten und den erkannten Pico-Datenträger wählen.
3. `Aufzug-Konfiguration.exe` vom Datenträger öffnen. Unter **Simulator** Betriebsart, Startverhalten und optional den Zufallsstartwert wählen. Standard: Normalbetrieb, manueller Start.
4. Unter **WLAN & ELENA** die Übertragung aktivieren, SSID und WPA2-Passwort eingeben. **Gerätezugang importieren** öffnet die separat bereitgestellte JSON-Datei mit Geräte-ID und individuellem Gerätetoken. Der Token ist kein Benutzerpasswort.
5. **Zugang vom PC prüfen** bestätigt die Zuordnung gegen die Webzentrale über die Internetverbindung des Windows-PCs. Diese Prüfung prüft noch nicht den WLAN-Empfang des Pico.
6. **Auf Pico speichern** schreibt `ELENA.CFG` mit Wiederherstellungskopie `ELENA.BAK`. Unter **Zeit & Diagnose → RTCSync öffnen** die DS3231 mit der korrekten PC-Uhr synchronisieren. Die RTC speichert UTC; eine gültige Uhr ist für die TLS-Zertifikatsprüfung erforderlich.
7. Beide Programme schließen, SD-Datenträger in Windows sicher auswerfen, Pico vollständig von USB trennen und an einem Netzteil oder einer dauerhaft aktiven Powerbank starten. Eine PC-Datenverbindung aktiviert erneut den USB-Modus.
8. Das ELENA-Logo erscheint etwa 1,5 Sekunden. Falls Autostart aus ist, **STARTEN** wählen (A wählt, B bestätigt). Auf der vierten LCD-Seite den Netzwerkstatus prüfen. Eine bestätigte Anfrage mit HTTP 200 zeigt eine Übertragung an. Im Anlagenpark der [Webzentrale](https://elena.fleeton.info) das Gerät öffnen; nach kurzer Zeit erscheinen als Simulation gekennzeichnete Zustandsdaten.

Der erste Pilotzugang ist für **ELENA Testlabor → Pico-Fahrstuhlsimulator 01 → Pico 2 W LCD 01** registriert. Die private Importdatei liegt beim Betreiber, außerhalb dieses öffentlichen Firmwarepakets. Weitere Geräte werden in der Webzentrale mit Typ **Pico** angelegt; den einmalig angezeigten Zugang als JSON herunterladen. Kunden- und Anlagenzuordnung bestimmt ausschließlich die registrierte Geräteidentität auf dem Server.

Windows 10/11 mit aktiviertem .NET Framework 4.x genügt; keine Installation und kein Dienst nötig. Die EXE ist noch nicht mit einem Herausgeberzertifikat signiert. Windows kann daher einen Hinweis zum unbekannten Herausgeber anzeigen. Das ELENA-Icon ist sowohl im EXE-Dateiicon als auch im Programmfenster eingebettet.

## Daten und Puffer

Zustandswechsel werden mit höchstens zehn Meldungen pro Sekunde erfasst; spätestens alle 60 Sekunden folgt ein vollständiger Status. Übertragen werden unter anderem Haltestelle, Ziel, Position, Geschwindigkeit, Tür, Last, Fahrtzähler und Störung. Quelle und Qualität bleiben als Simulatorwerte markiert. Pausen und gestoppter Betrieb erhalten einen eigenen Zustand und Geschwindigkeit null. Die Daten sind Telemetrie; der Pico ist hier kein SIP-/P100-Sprachendgerät. Für dieses Gerät ist die Kontrollrufüberwachung ausdrücklich deaktiviert. Ein Telemetrie-Heartbeat ersetzt keinen Kontrollruf eines echten Notrufgeräts.

`NETQUEUE.BIN` belegt bei aktivierter gültiger WLAN-Konfiguration rund 10 MiB. Sie hält bis zu 10.000 noch nicht bestätigte Meldungen mit CRC und dauerhaftem Ereignisbezeichner. Nach einer Unterbrechung wird der älteste Eintrag erneut gesendet und erst nach vollständiger positiver Serverantwort entfernt. Der Server erkennt Wiederholungen. Bei vollem Puffer werden neue Meldungen verworfen und als Verlust gezählt; bereits gespeicherte Meldungen bleiben erhalten. SD-CSV wächst unabhängig davon und muss regelmäßig kopiert bzw. bereinigt werden.

WLAN-Passwort und Gerätetoken stehen auf der eigenen SD-Karte, auch in der Sicherungskopie. SD und private Importdatei nicht weitergeben. Firmware und öffentliches ZIP enthalten keine persönlichen WLAN- oder Gerätezugangsdaten. Die HTTPS-Verbindung prüft Zertifikatskette, Hostname und Gültigkeitszeit mit ISRG Root X1. Es gibt keinen unsicheren TLS-Ersatzmodus.

Simulation läuft auf Core 0; SD und Netzwerk auf Core 1. Vor dem USB-Blockzugriff werden WLAN und Dateizugriffe beendet. Die Konfiguration wird beim nächsten autonomen Neustart übernommen. Ein auf eine andere Geräte-ID umgestellter Simulator darf alte Puffermessungen nicht dem neuen Gerät zuordnen; das Tool fragt daher vor deren Löschung ausdrücklich nach.

## Diagnose

| Anzeige / Verhalten | Prüfung |
| --- | --- |
| Kein Pico-Datenträger | USB-Datenkabel, SD, FAT-Dateisystem und neue Firmware prüfen. BOOTSEL ist ein anderes Laufwerk. |
| Konfiguration ungültig | Einstellungen im Tool laden und erneut speichern; unbekannte oder doppelte Schlüssel werden abgewiesen. |
| WLAN getrennt | 2,4-GHz-SSID, WPA2-Passwort und Empfang prüfen. Wiederholungen erfolgen mit begrenzter Wartezeit bis 60 Sekunden. |
| Uhrzeit fehlt / TLS-Fehler | RTC mit RTCSync stellen; Internetzugang, DNS und Routerfreigaben für HTTPS prüfen. |
| HTTP 401/403 | Gerätezugang erneut importieren und vom PC prüfen; Token und Geräte-ID müssen zusammengehören. |
| SD-/Pufferfehler | Karte sichern und prüfen. Ein beschädigter oder fremder Puffer wird nicht automatisch überschrieben. Im Tool nur bei bewusstem Datenverzicht löschen. |
| Keine neuen Fahrten | PC-Datenkabel trennen, neu einschalten und Simulation starten. |

`ELENAST.TXT` zeigt beim nächsten USB-Anschluss den zuletzt vor der USB-Freigabe gespeicherten Netzwerkstatus. Die Windows-Diagnose ist keine Live-Verbindung zum autonomen Pico. **Bestätigte Anfragen** zählt Serverantworten; nach Wiederholungen kann die Zahl von eindeutigen Ereignissen abweichen.

## Prüfstand und Grenzen

Die RP2350-Firmware ist gebaut; Konfiguration, HTTP-Bestätigung, persistente Warteschlange einschließlich Wiederanlauf-/Schreibfehlerfällen sowie reale FatFs-/MSC-Implementierungen werden am Host getestet. Simulator und LCD-Framebuffer bestehen den 24-Stunden-Modelltest und eine 40-Minuten-Demonstration. Der Legacy-Pico-Build bleibt getrennt.

Die Windows-Zugangsprüfung gegen den laufenden Pilotserver besteht. Logo und Icon sind in den erzeugten Programmvorschauen und die Splash-Grafik im tatsächlichen LCD-Framebuffer geprüft. Funkverbindung, TLS auf dem Mikrocontroller, reale SD-Stromausfälle und LCD-Ausgabe am aufgebauten Gerät sind noch nicht physisch abgenommen. Die mitgelieferten JSON-Nachweise benennen den jeweiligen Prüfumfang.
