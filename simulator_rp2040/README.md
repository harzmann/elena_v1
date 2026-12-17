# Aufzugssimulator V1.6.0 - Pico 2 W mit Personenbetrieb

Neu: **PERSONEN** als vierte Betriebsart. Virtuelle Fahrgäste drücken außen aufwärts/abwärts und wählen erst nach dem Einstieg ihre Zieletage. Richtungssensitive Vollsammelsteuerung, Zwischenhalte innerhalb des Bremswegs, tatsächliche Personenlast, Kapazitätsgrenze und Überlast-Rücktritt. Gebäudeprofile Gemischt/Wohnhaus/Büro, RTC-Tagesverlauf oder Dauerbetrieb, drei Auslastungen. Keine zufälligen Ziel-/Parkfahrten im Personenmodus.

Die vollständige Bedienung, Modellparameter und fachlichen Quellen einschließlich Hitachi-Planungsleitfaden stehen in [docs/PERSONENBETRIEB.md](docs/PERSONENBETRIEB.md). Die Lieferung liegt unter `../output/aufzugssimulator_pico2w_v16`; PDF: `Benutzerhandbuch_Pico2W_V1_6.pdf`. Der integrierte ESP32-/ELENA-Simulator bleibt unverändert.

Firmware 1.5.2 verwendet HTTPS-Verbindungen für mehrere Meldungen und begrenzt das Nachsenden auf maximal fünf Meldungen pro Sekunde. Nach jeder bestätigten Meldung bleibt die dauerhafte SD-Quittierung erhalten. Der tatsächliche Sendecode wird mit Verbindungs- und Antwortfehlern geprüft.

Firmware 1.5.1 korrigiert die fehlende SHA-384-Unterstützung bei der Prüfung der Serverzertifikatskette. Das Startbild zeigt die neue Version. Der native TLS-Test mit derselben Kryptokonfiguration besteht gegen den Pilotserver; falsche Hostnamen und ungültige Zertifikatszeiten werden abgewiesen.

Neu: direkte HTTPS-Telemetrie zur ELENA-Webzentrale ohne Linux-Gateway, Windows-Konfiguration auf dem USB-SD-Datenträger, ELENA-Logo als Programm-Icon und LCD-Startbild. [WLAN-Einrichtung](docs/ELENA_WLAN.md). Die Verdrahtung von V1.4 bleibt gültig. Das Pico-H-Ziel bleibt bei V1.4 ohne WLAN.

Aktuelles Hardwareziel: **Pico 2 W / RP2350 / 4 MB** mit **Waveshare Pico-LCD-1.3 / ST7789 / 240 x 240 RGB565**. Das bisherige Pico-H-/SH1107-Ziel bleibt als getrennte Buildvariante erhalten.

Fünf Haltestellen, autonome Echtzeitfahrten, Türzustände, Rufe, Last, Notrufsignal, neun Fehlerprofile, langsame Inspektions-/Befreiungsfahrt, SD-CSV und I2C-Slave 0x42. Der Simulator wartet nach dem Booten im Start-/Stopp-Menü. A wählt, B bestätigt; Joystick, X und Y sind ebenfalls bedienbar.

## Verdrahtung ändern

LCD und Joystick belegen die alten SD-Pins. Für Pico 2 W ausschließlich dieses Profil verwenden:

| Funktion | GPIO |
| --- | --- |
| SD SPI0 MISO / CS / SCK / MOSI | GP4 / GP5 / GP6 / GP7 |
| DS3231 I2C0 SDA / SCL | GP0 / GP1 |
| Späterer I2C1-Slave SDA / SCL | GP26 / GP27 |
| LCD DC / CS / SCK / MOSI / RST / BL | GP8 / GP9 / GP10 / GP11 / GP12 / GP13 |
| Taster A / B / X / Y | GP15 / GP17 / GP19 / GP21 |
| Joystick oben / unten / links / rechts / Druck | GP2 / GP18 / GP16 / GP20 / GP3 |

Die vollständige Zuordnung zu Pico- und HAT-Pins steht in [docs/PICO2W_LCD.md](docs/PICO2W_LCD.md). Besonders GP0/GP1 am Pico-To-HAT durchmessen: je nach Bestückung HAT27/28 oder HAT16/18. Vorhandenes MAX3232 und weitere Tiny-Zusatzmodule abstecken.

## Pico 2 W bauen

Windows, Python 3.11+, Git, CMake, Ninja und Arm GNU Toolchain (getestet: 14.2) im PATH:

```powershell
python tools/setup_pico2w.py
# Aus dem vollständigen ELENA-Arbeitsbaum:
python ../tools/build_firmware_v11.py --pico2w
python -m pip install ziglang==0.13.0
python tools/test.py --pico2w
python tools/test_storage.py
python tools/test_network.py
python tools/test_tls.py
python tools/test_runtime_network.py
python tools/test_people.py
```

Das Setup fixiert Pico SDK 2.2.0, TinyUSB, FatFs und offizielles picotool 2.2.0-a4. Der Download wird anhand des in dependencies.lock.json festgelegten SHA256 geprüft. Das SDK erzeugt die RP2350-UF2 samt Metadaten und zusätzlichem absoluten Block. Keine manuelle Umbenennung oder Änderung einer RP2040-UF2 verwenden.

Der aktuelle Einstieg baut die PC-Werkzeuge über `../tools/build_windows_v11.py --pico-tools`, prüft native PE-Ressourcen, bettet die EXE-Dateien ein und prüft fertige BIN und UF2. Öffentliche Herkunftskennungen bleiben unverändert, private Belege bleiben extern. Der vollständige ELENA-Arbeitsbaum und seine lokale Prüfkonfiguration werden zum Bauen benötigt. Die Projektquellen im ZIP werden in diesen Arbeitsbaum übernommen; private Prüfdaten sind bewusst nicht enthalten.

Dokumente, Bilder und ZIP neu erzeugen:

```powershell
python -m pip install pillow
python tools/manual_people.py
python tools/release_people.py
```

Zuvor aktuellen Build und Hosttests ausführen. Die älteren Releaseskripte sind keine Freigabeeinstiege für V1.6. Die neue Paketierung führt vor Seiteneffekten die Herkunftsprüfung und die Prüfung aller fertigen Auslieferungsartefakte aus.

## USB und Daten

```powershell
python -m pip install pyserial
python tools/console.py --list
python tools/console.py --port COM8 --set-time --command STATUS
```

Bei USB-Verbindung zu einem PC erscheint die SD als USB-Datenträger, zusätzlich bleibt eine CDC-COM-Schnittstelle für RTCSync/Diagnose verfügbar. Die Simulation endet automatisch; nach Entleeren der Log-Warteschlange werden Dateien synchronisiert, geschlossen und FatFs ausgehängt. Erst danach erhält der PC Blockzugriff. Nach Auswerfen, USB-Reset oder Suspend bleibt die Karte bis zum Neustart dem PC-Modus zugeordnet. Zum Simulieren die PC-Verbindung trennen und den Pico an der Powerbank neu starten.

Die Firmware installiert `Aufzug-RTCSync.exe` aus dem Flash in das Stammverzeichnis der SD. Dort per Doppelklick öffnen; das Tool findet die passende COM-Schnittstelle und synchronisiert die DS3231 mit der PC-Uhr beim Verbinden und alle 60 Sekunden, solange das Fenster geöffnet bleibt. Kein Windows-Autostart oder Dienst. Die SD-Karte benötigt ausreichend freien Platz und ein unterstütztes FAT-Dateisystem (FAT32 empfohlen). Bei fehlender/voller SD kann die EXE aus dem Lieferpaket gestartet werden. PC-Zeit und Zeitzone zuvor korrekt einstellen; die RTC speichert UTC, das LCD zeigt Datum und UTC-Zeit.

Die Diagnoseseite zeigt freien und gesamten SD-Speicher in MiB, Karten-/Logstatus und den Installationsstatus des Tools. Freier Platz wird beim Start und alle zehn Sekunden neu bestimmt. Im PC-Modus steht `CA` für den Stand vor der USB-Freigabe; den aktuellen Wert zeigt der Windows-Explorer. `SDINFO` liefert dieselben Diagnosewerte über CDC. Eine nicht lesbare oder fehlende Karte wird als Fehler/ohne Medium gemeldet; sie wird niemals automatisch formatiert.

Im PC-Modus sind Simulations-Steuerbefehle und Taster gesperrt. HELP, STATUS, SDINFO, TIME und das abgesicherte LIFT-TIME-Protokoll bleiben nutzbar. I2C-Datenformat Version 1 und Zustands-CSV bleiben erhalten; Modusbyte 27 kennt zusätzlich Wert 3 (Personen), Rufbyte 26 ist die Vereinigungsmaske. Diagnosebyte 30 Bit 7 kennzeichnet PC-Modus, Bit 6 gestoppt, Bit 2 Pause. Personenereignisse stehen zusätzlich in P0000001.CSV usw.; `tools/analyze_people.py` wertet Warte-/Beförderungszeiten aus. Vor SD-Entnahme im autonomen Betrieb SD FREI wählen; am PC dessen Auswerfen-Funktion verwenden.

Übernahme aus Tiny DLTNG: Geräteerkennung, Zeitprotokoll und Selbsttests des Windows-Helfers, Installations-/Wiederherstellungsprinzip und exklusive MSC-Übergabe. Herkunft und Hashes stehen in `licenses/Tiny-DLTNG-Reuse.json`; das Originalprojekt bleibt unverändert. Die neuen USB-/RTCSync-Funktionen betreffen das Pico-2-W-Ziel.

## Bisheriges Pico-H-Ziel

```powershell
python tools/build_pico2w.py --board pico
python tools/test.py
```

Der Gegenbuild landet unter tmp/pico2w_port/legacy_build. Die bisherigen Werkzeuge build.py, documents.py und package.py gehören zum Pico-H-/OLED-Lieferprofil und erzeugen keine Pico-2-W-LCD-Lieferung.

## Nachweise

Der gleiche C++-Kern wird für 24 simulierte Stunden Normalbetrieb und 40 Minuten Demo geprüft; zusätzlich drei 24-Stunden-Tagesläufe der Personenprofile. Hinzu kommen verdeckte Ziele, frühe/späte Zwischenrufe, getrennte Richtungsquittierung, Pool-/Kabinenkapazität, Überlast-Rücktritt, RTC/Sommerzeit, LCD, Menüs und I2C. Tatsächlicher FatFs-Code und MSC-Callbacks werden auf einer RAM-Karte einschließlich Personenlog geprüft. WLAN/TLS und der tatsächliche Sender werden auf dem Host mit Verbindungsfehlern geprüft. Bluetooth bleibt unbenutzt.

Keine physische Hardwareabnahme erfolgt. Echte Farben/Ausrichtung, Taster, SD, RTC-Backup und I2C sind am aufgebauten Gerät noch zu prüfen. Das benachbarte Tiny-Projekt und die ESP32-Notruf-Firmware bleiben unverändert.
