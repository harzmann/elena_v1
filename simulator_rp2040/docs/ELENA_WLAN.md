# Pico 2 W direkt mit ELENA verbinden

Firmware V1.5.2, 14. Dezember 2026. Ziel: Pico 2 W mit Waveshare Pico-LCD-1.3, DS3231 und FAT32-SD-Karte gemäß [Verdrahtung](PICO2W_LCD.md). Direkte ausgehende HTTPS-Verbindung zu `elena.fleeton.info:443`; kein Linux-Gateway, MQTT-Zugang oder WireGuard-Peer erforderlich. WLAN: 2,4 GHz, WPA2-Personal; kein Captive Portal oder Enterprise-WLAN.

## Schnellere Übertragung ab Firmware 1.5.2

Die bisherige Firmware baute für jede Meldung eine neue TLS-Verbindung auf. Auf dem realen Pico wurden dadurch Empfangsabstände von etwa 16 Sekunden beobachtet. Firmware 1.5.2 verwendet eine bereits verifizierte HTTPS-Verbindung für mehrere Meldungen. Pro Verbindung wird weiterhin genau eine Meldung gleichzeitig bearbeitet; erst eine vollständig empfangene positive JSON-Bestätigung gibt die nächste SD-Quittierung frei. Bei Abbrüchen werden dieselbe Ereigniskennung und derselbe Inhalt erneut übertragen.

Das Nachsenden ist auf höchstens fünf Meldungen pro Sekunde begrenzt. Die tatsächliche Rate hängt von WLAN, Server und SD ab. Der erste TLS-Aufbau bleibt erforderlich. Nach 15 Sekunden ohne Anfrage, zwei Minuten Verbindungsdauer oder 512 Anfragen wird die Verbindung regulär geschlossen; danach erfolgt ein neuer geprüfter TLS-Aufbau. Ein vom Server angeforderter Verbindungsabschluss wird berücksichtigt.

Der Test des tatsächlichen Sendecodes bestätigt 100 Anfragen mit 100 Quittierungen über eine TLS-Verbindung. Weitere Fälle prüfen unterbrochene Antworten, verweigerte Bestätigungen, Serverfehler, FIN/RST nach positiver Bestätigung, Leerlauf, HTTP/1.0, begrenzte SD-Quittierungswarteschlangen und USB-Abschaltung. Beleg: `Laufzeit_Netzwerk_Testbericht.json`. Der separate HTTPS-Servertest bestätigt fünf Anfragen auf derselben verifizierten Verbindung; dessen Zeitmessung stammt vom Windows-PC, nicht vom Pico.

## Korrektur in Firmware 1.5.1

Die bisherige TLS-Konfiguration aktivierte SHA-512, aber nicht das in Mbed TLS 3.x getrennt schaltbare SHA-384. Die aktuelle Serverkette verwendet ECDSA mit SHA-384. Mit der bisherigen Konfiguration wurde der Fehler auf dem Host mit derselben Bibliothek reproduziert (`-0x2700`, Zertifikatsprüfung fehlgeschlagen). Firmware 1.5.1 aktiviert SHA-384; Hostname, Zertifikatskette und Gültigkeitszeit werden weiterhin vollständig geprüft. Der korrigierte native Test besteht gegen den laufenden Server mit TLS 1.2 und HTTP 200. Separate Gegenprüfungen müssen falschen Hostnamen, noch nicht gültige und abgelaufene Zertifikate ablehnen.

Zum Aktualisieren die neue UF2 über BOOTSEL kopieren. Das Startbild zeigt **PICO SIMULATOR 1.5.2**; auch `ELENADEV.TXT` und die Telemetrie enthalten die neue Firmwareversion. Die Windows-Programme bleiben bei Version 1.5.0. WLAN- und Gerätezugangsdaten auf der SD müssen nicht neu eingegeben werden. Nach sicherem Auswerfen den Pico vollständig vom PC trennen und autonom neu starten.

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

Grafikstand 14. Dezember 2026: Beide Windows-Programme verwenden die unveränderte ICO-Datei aus `elena-icons-v3.zip` mit den Originalgrößen 16, 32 und 64 Pixel. Im Fenster wird das vollständige Original-Logo mit 1109 × 1418 Pixeln eingebettet und mit hochwertiger Interpolation proportional verkleinert. Ein größerer Kopfbereich und DPI-bewusste Darstellung vermeiden die vorherige kleine, unscharfe Anzeige. Die neuen Programme sind auch in der UF2 eingebettet; nach dem Flashen aktualisiert die Firmware die EXE-Dateien auf der SD beim nächsten Start. Bestehende WLAN-/Geräteeinstellungen werden dabei nicht verändert.

## Daten und Puffer

Zustandswechsel werden mit höchstens zehn Meldungen pro Sekunde erfasst; spätestens alle 60 Sekunden folgt ein vollständiger Status. Übertragen werden unter anderem Haltestelle, Ziel, Position, Geschwindigkeit, Tür, Last, Fahrtzähler und Störung. Quelle und Qualität bleiben als Simulatorwerte markiert. Pausen und gestoppter Betrieb erhalten einen eigenen Zustand und Geschwindigkeit null. Die Daten sind Telemetrie; der Pico ist hier kein SIP-/P100-Sprachendgerät. Für dieses Gerät ist die Kontrollrufüberwachung ausdrücklich deaktiviert. Ein Telemetrie-Heartbeat ersetzt keinen Kontrollruf eines echten Notrufgeräts.

`NETQUEUE.BIN` belegt bei aktivierter gültiger WLAN-Konfiguration rund 10 MiB. Sie hält bis zu 10.000 noch nicht bestätigte Meldungen mit CRC und dauerhaftem Ereignisbezeichner. Nach einer Unterbrechung wird der älteste Eintrag erneut gesendet und erst nach vollständiger positiver Serverantwort entfernt. Der Server erkennt Wiederholungen. Bei vollem Puffer werden neue Meldungen verworfen und als Verlust gezählt; bereits gespeicherte Meldungen bleiben erhalten. SD-CSV wächst unabhängig davon und muss regelmäßig kopiert bzw. bereinigt werden.

WLAN-Passwort und Gerätetoken stehen auf der eigenen SD-Karte, auch in der Sicherungskopie. SD und private Importdatei nicht weitergeben. Firmware und öffentliches ZIP enthalten keine persönlichen WLAN- oder Gerätezugangsdaten. Die HTTPS-Verbindung prüft Zertifikatskette, Hostname und Gültigkeitszeit mit ISRG Root X1. Es gibt keinen unsicheren TLS-Ersatzmodus.

Simulation läuft auf Core 0; SD und Netzwerk auf Core 1. Vor dem USB-Blockzugriff werden WLAN und Dateizugriffe beendet. Die Konfiguration wird beim nächsten autonomen Neustart übernommen. Ein auf eine andere Geräte-ID umgestellter Simulator darf alte Puffermessungen nicht dem neuen Gerät zuordnen; das Tool fragt daher vor deren Löschung ausdrücklich nach.

## Diagnose

Das WLAN-Symbol in der Kopfzeile ist während der Fahrt, auf den weiteren Anzeigeseiten und im Menü sichtbar:

| Symbol | Bedeutung |
| --- | --- |
| Grün | WLAN verbunden, IP-Adresse verfügbar. Dies bestätigt noch keinen Datenempfang am Server. |
| Gelb | WLAN-Verbindung wird aufgebaut. |
| Rot, durchgestrichen | WLAN getrennt oder Verbindungsfehler. |
| Grau, durchgestrichen | WLAN nicht aktiv, zum Beispiel ausgeschaltet, noch nicht eingerichtet oder USB-PC-Modus. |

Die Farbe wird aus dem tatsächlichen WLAN-/IP-Verbindungszustand abgeleitet und auch während HTTPS-Wartezeiten aktualisiert. Sie zeigt keine gemessene Signalstärke an. Auf der vierten LCD-Seite bestätigen **HTTP 200** und ein steigender Zähler **BESTAETIGT** erfolgreiche Übertragungen. Mit Joystick links/rechts zwischen den Seiten wechseln, bis **WLAN / ELENA** erscheint. Der Puffer soll bei funktionierendem Versand wieder gegen null gehen.

In der Webzentrale unter **Anlagenpark → Pico-Fahrstuhlsimulator 01 → Geräte & Diagnose** stehen **Erreichbar** und **Letzte Telemetrie**. Die Erreichbarkeitsanzeige erwartet Daten innerhalb der letzten drei Minuten. Bei laufender Simulation ändern sich unter anderem `state`, `floor` und `trips`. Nach dem Neustart mindestens 60 Sekunden für einen vollständigen Status abwarten; auf dem Windows-PC kann die Seite bei Bedarf neu geladen werden.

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

`python tools/test_tls.py` baut die fixierte Mbed-TLS-Bibliothek mit der unveränderten Firmware-Kryptokonfiguration auf Windows. Die gespeicherte öffentliche Serverkette wird mit festgelegten Zeiten und Hostnamen geprüft; anschließend folgt eine echte HTTPS-Anfrage ohne Gerätetoken. Beleg: `TLS_Testbericht.json`. Der Test verwendet Windows-Sockets und Windows-Zufallszahlen und ersetzt keine Funk-/lwIP-Abnahme auf dem Pico.
