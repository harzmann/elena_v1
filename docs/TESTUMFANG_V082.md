# Tatsächlich ausgeführte Tests und offene Prüfungen - V0.8.2

## Ergebnis

40 automatisierte Testfälle unter Windows und dieselben 40 unter Linux im
Docker-Container bestanden. Das sind 40 verschiedene Fälle auf zwei
Betriebssystemen, nicht 80 unterschiedliche Funktionsnachweise.
Zusätzlich drei erfolgreiche P100-Rufe (Typ 1/2/3) über echte SIP-/RTP-UDP-
Pakete zwischen getrennten Docker-Containern, jeweils sauberer SIP-Abbau.
Drei ESP32-S3-Rollen erfolgreich übersetzt/gelinkt. Windows-EXE auf GUI-Start
und lokalen Headless-Serverstart geprüft. Keine echten Boards geflasht.

Nachweise: output/software_v08/Testbericht.json, Testprotokoll.txt,
Firmware_Build.log, GUI_Starttest.json und EXE_Loopbacktest.json;
output/virtual_tests_v082/run_02/tests/report.json und
output/virtual_tests_v082/run_02/simulator/simulator.json.

Der erste Container-Integrationsversuch ist als Fehlversuch erhalten: Der neue
Testrufgenerator verwendete eine driftende Audiotaktung. Nach Umstellung auf
das feste 20-ms-Raster bestand run_02. Das war eine Korrektur des Testadapters,
keine nachträglich als bestanden deklarierte fehlgeschlagene Messung.

## Was genau wurde ausgeführt?

| Bereich | Tatsächlich geprüft | Grenzen |
|---|---|---|
| P100/DTMF | Format/Prüfsumme, alle 16 Töne, Typ 1/2/3, bekannte Vektoren, Wiederholung, falsche Prüfsumme, keine Quittung, Abbruch, Besetzt und Senderstartprofil | Eigener C++-Sender gegen eigenen Python-Empfänger; keine unabhängige echte Leitstelle |
| SIP/RTP/Codec | SIP-Parsergrenzen und Dialoge über UDP, RTP-Erweiterungen/Padding/Sequenzüberlauf, G.711 A-law-Werte, Resampling; drei zusätzliche Rufe über Docker-Brücke | Nicht der ESP32-WLAN-/UDP-Treiber oder reale Netzüberlastung |
| Service Maschinenraum-Fahrkorb | Tatsächliche C++-Richtungssteuerung, bytegleiche 640-Byte-PCM-Weiterleitung in beide Halbduplex-Richtungen, falsche Quelle/Länge verworfen, Notrufpriorität, Ende/Timeout/Linkverlust, Timerüberlauf | Native Aufrufe des Intercom-Kerns, kein komplettes Stationsnetz aus drei emulierten ESP32 |
| Zeit | Tatsächlicher C++-CONTROL-Zeitdecoder und zwei Uhrzustände, regelmäßige Übernahme, unbekannt/holdover/synchron, ungültige Zentralenzeit, alte/trunkierte Nutzdaten, Wiederkehr, mehrere millis-Überläufe, Schaltjahr/2038/2099, CET/CEST-Grenzen | Keine physische PCF85063 oder über Funk ausgeführte komplette Zeitverteilung |
| Touch-/I/O-Entscheidungen | 2-s-Haltezeit, Loslassen/Verlassen, einmalige Auslösung, Notruf bleibt im Service erlaubt; Kanalbits und aktive-low-Ausgangsmaske | Keine Touchsensor-/Displaymessung und kein elektrischer I/O-Nachweis |
| PC-Konfiguration/Export | Fragmentierte serielle Antworten, Anfrage-IDs, Rollensperren, Erhalt von Leerzeichen, SD-Exportblöcke; Flashbefehle/16- bzw. 8-MB-Profil | Serielle Gegenstelle und esptool-Aufruf simuliert; keine echte USB-, NVS-, Flash- oder SD-Prüfung |
| Builds/GUI | Drei richtige Boardprofile kompilieren/linken, Binärheader und Paket-Hashes stimmen, Windows-App mit 4 Reitern/18 Feldern startet | Kompilieren ist keine Ausführung der vollständigen Firmware; GUI-Start ist kein kompletter Bedienablauf |

Die portable C++-Bibliothek verwendet dieselben Firmwaredateien für P100,
SIP, DSP-Grundfunktionen, Intercom, Zeit und Touchentscheidungen. Die
vollständige main.cpp mit Arduino-/FreeRTOS-, Treiber- und Interruptabläufen
wurde nur gebaut, nicht in einem ESP32-CPU-Emulator ausgeführt. HMAC-/Boot-/
Session-/Sequenzschutz des Stations-Transports ist implementiert, wurde in
dieser Testreihe aber nicht vollständig über die gesamte Stationsstrecke
ausgeführt. Das bleibt ein offener Integrations-/Negativtest und ist nicht
allein durch die erfolgreichen P100-UDP-Tests bewiesen.

## Offene Software-/Integrationsprüfungen (auch virtuell erweiterbar)

- Vollständiger Stations-Handshake und HMAC-/Replay-Negativtests über Netzwerk.
- Verlorene/doppelte/verspätete Stations-Steuer- und Audiopakete über den
  kompletten Anwendungsablauf, parallele Rufanforderungen und Neustartrennen.
- USB-Kommandos gegen den vollständig laufenden Geräte-Stack, Konfigurations-
  Persistenz und Logrotation mit Dateisystemfehlern.
- End-to-end-Test der verpackten Windows-EXE mit einer angeschlossenen Zentrale.

## Was zwingend am realen Versuchsaufbau geprüft werden muss

1. Je Rolle Flashen, USB-C/COM-Erkennung, Stromversorgung, Boot/Reset und
   Erhalt der Konfiguration nach Neustart/Spannungsverlust.
2. RGB-/AMOLED-Display, Touchkoordinaten, 2-s-Bedienung, PTT und Beenden
   direkt am Maschinenraum; Anzeigen und reale Zustandswechsel müssen passen.
3. I²S/ES8311/Mikrofon/Verstärker/Lautsprecher: hörbare Verständlichkeit,
   Pegel, Verzerrung, Latenz und Rückkopplung in beiden Sprachrichtungen.
4. Wirklicher Service-Ruf ohne laufenden PC, Beenden an beiden Bedienorten,
   Ausfall einer Station und Vorrang des Fahrkorb-Notrufs während Service.
5. PCF85063-Schreiben/Lesen und Kaltstart, Zeitübernahme an beiden Stationen
   über WLAN und Verhalten bei realer Verbindungsunterbrechung.
6. microSD/FAT32, Schreiben/Rotation/USB-Export und fehlende/volle/entfernte
   Karte; kontrollierte Spannungsunterbrechung und Dateiverlust bewerten.
7. DI0/DI1-Taster, DO0/DO1-LEDs, Polarität, Vorwiderstände und störungsfreier
   Parallelbetrieb mit Display/Touch; keine Freigabe einer 24-V-8/8-Karte.
8. Firmen-WLAN: Reichweite/Abschattung, Jitter, Aussetzer, AP-Neustart und
   gegenseitige Erreichbarkeit; Dauer-/Lasttest mit UI, SD, Audio und Reconnect.

## Noch keine Bestandteile des gelieferten Funktionsstands

Vollduplex-Dreierkonferenz und AEC sind nicht implementiert/getestet.
Die Software besitzt derzeit bewusst Halbduplex. Für Freisprechen sind
SDK-/AEC-Integration, Mix-minus und reale Akustik-/Doppelsprechtests nötig.
Zweidraht, überwachte USV, 4G/5G und 12/24-V-8/8-Erweiterung bleiben
Serienentwicklungen und brauchen zusätzliche Hardware. Für Notruf-Freigabe
sind darüber hinaus eine unabhängige echte P100-Gegenstelle und die
erforderlichen Produkt-/Normenprüfungen notwendig; der kleine Laboraufbau
kann diese nicht allein ersetzen.
