# Aufzugssimulator Pico 2 W

Firmware V1.4.0 | 12. Dezember 2026 | RP2350 / 4 MB Flash | Waveshare Pico-LCD-1.3, ST7789, 240 x 240 Pixel.


Abbildung: LCD_Vorschau.png im Lieferordner.

Die neue Farbfirmware übernimmt fünf Haltestellen, realzeitbasierte Fahr- und Türabläufe, Last, Notrufsignal, neun Fehlerprofile, Start-/Stopp-Menü, RTC, SD-Log und I2C-Slave 0x42. Der umlaufende Rand bleibt auf allen LCD-Seiten exakt einen Pixel schwarz. Schacht und Fahrkorb nutzen die verfügbare Höhe; Türen öffnen mittig, die Last erscheint als grüner bzw. roter Balken.


Wichtig beim Umrüsten: Die SD- und RTC-Leitungen werden neu verdrahtet. Das LCD belegt GP13 für die Hintergrundbeleuchtung sowie GP16/18/19 für Joystick und Taster. Diese Pins dürfen nicht nach dem bisherigen SD-Plan angeschlossen bleiben. Auch die spätere I2C-Verbindung wechselt auf neue Pins.


Firmware: aufzug_sim_pico2_w.uf2. BOOTSEL halten, Pico-2-W-Micro-USB mit dem PC verbinden, BOOTSEL loslassen und diese UF2 auf das BOOTSEL-Laufwerk RP2350/RP2350A kopieren. Die Datei enthält eine RP2350-Arm-Secure-Kennung und wird mit dem offiziellen SDK/picotool erzeugt. Eine RP2040-UF2 gehört auf das bisherige Pico-H-Ziel.


Zum Simulieren den Pico ohne PC-Datenverbindung an einer dauerhaft aktiven Powerbank starten. Das Menü wartet auf STARTEN: A wählt, B bestätigt. BEENDEN setzt den virtuellen Aufzug ins EG zurück; PAUSE erhält den Ablauf. MODUS wählt Normal, Demo oder Manuell. Zur Kartenentnahme SD FREI wählen und die sichtbare Freigabe abwarten.


Neu: freier SD-Speicher auf der Diagnoseseite; SD als USB-Datenträger am PC; Windows-Zeithelfer Aufzug-RTCSync.exe aus der Firmware auf die SD kopiert. Die PC-Verbindung beendet die Simulation automatisch und gibt die Karte exklusiv für Windows frei.


Die Portierung ist gebaut und auf dem Host geprüft. Ein angeschlossener Pico 2 W mit LCD, DS3231 und SD wurde nicht physisch getestet. Farben, Displayausrichtung, Joystick, RTC-Backup und reale Speicher-/I2C-Zugriffe müssen am aufgebauten Gerät abgenommen werden.


# Neue externe Verdrahtung

Die folgende Tabelle nennt GPIO-Nummern (GP), physische Pico-Pins und die linke HAT-Leiste des vorhandenen Pico-To-HAT. Die drei Nummerierungen unterscheiden sich. GP0/GP1 sind am Adapter bestückungsabhängig geroutet: 27/28 oder 16/18. Vor Anschluss Durchgang von Pico-Pin 1/2 messen oder direkt die Pico-Netze benutzen.


| Anschluss | Netz | Pico-Pin | HAT-Pin |
| --- | --- | --- | --- |
| SD MISO / DO | GP4 | 6 | 8 |
| SD CS | GP5 | 7 | 10 |
| SD SCK / CLK | GP6 | 9 | 31 |
| SD MOSI / DI | GP7 | 10 | 26 |
| SD VCC, bekanntes 5-V-Modul | VBUS | 40 | 2 oder 4 |
| SD GND | GND | 38 | 6 |
| RTC SDA / I2C0 | GP0 | 1 | 27 oder 16, messen |
| RTC SCL / I2C0 | GP1 | 2 | 28 oder 18, messen |
| RTC VCC | 3V3 OUT | 36 | 1 oder 17 |
| RTC GND | GND | 38 | 6 |
| Später I2C1-Slave SDA | GP26 | 31 | 37 |
| Später I2C1-Slave SCL | GP27 | 32 | 13 |
| Später I2C-Masse | GND | 38 | 6 |

SD bleibt auf SPI0 mit 1 MHz. Die DS3231 liegt auf I2C0, Adresse 0x68, 100 kHz. Der Simulator ist auf I2C1 ein Slave mit Adresse 0x42; die spätere Notruf-Gegenstelle ist Master. SDA/SCL-Pull-ups ausschließlich nach 3,3 V; etwa 4,7 kOhm unter Berücksichtigung bereits bestückter Widerstände.


Die bekannte 5-V-SD-Modulvariante mit eigenem 3,3-V-Regler/Puffer darf aus VBUS versorgt werden. Ein reines 3,3-V-Breakout entsprechend seinem Datenblatt versorgen. GPIO-Signale bleiben 3,3 V. RTC aus 3V3; Batterie/Ladeschaltung wie bisher prüfen. Vorhandenes MAX3232 und weitere Tiny-Zusatzmodule abstecken, besonders von GP0/GP1.


Nur eine USB-Stromquelle verwenden. Zusatzversorgung am Pico-To-HAT frei lassen. Zum autonomen Betrieb die PC-Verbindung gegen eine dauerhaft aktive Powerbank tauschen; es werden keine Reglerausgänge parallel verbunden.


# LCD und Taster bedienen

| LCD-Funktion | GPIO / physischer Pico-Pin |
| --- | --- |
| ST7789 DC / CS | GP8 / Pin11; GP9 / Pin12 |
| SPI1 SCK / MOSI | GP10 / Pin14; GP11 / Pin15 |
| RESET / Backlight | GP12 / Pin16; GP13 / Pin17 |
| A / B | GP15 / Pin20; GP17 / Pin22 |
| X / Y | GP19 / Pin25; GP21 / Pin27 |
| Joystick oben / unten | GP2 / Pin4; GP18 / Pin24 |
| Joystick links / rechts | GP16 / Pin21; GP20 / Pin26 |
| Joystick drücken | GP3 / Pin5 |

| Bedienung | Wirkung |
| --- | --- |
| A kurz | Menü öffnen bzw. nächsten Eintrag wählen. |
| B kurz | Menü bestätigen; auf Statusseiten Pause / Weiter. |
| Joystick oben / unten / Druck | Vorherige / nächste Auswahl; bestätigen. |
| Joystick links / rechts | Vorherige / nächste Statusseite; Menü wird geschlossen. |
| X | Aktiven Simulationslauf pausieren / fortsetzen. |
| Y bzw. A lang | Menü öffnen / ohne Aktion zurückkehren. |
| B mindestens 1,5 s | Sichere SD-Freigabe anfordern; Diagnose SD FREI abwarten. |

Alle neun Taster-/Joystick-Netze sind aktive LOW-Eingänge mit Pull-ups und 30 ms Entprellung. Aktionen werden beim Loslassen ausgelöst. Ein beim Einschalten gehaltener Taster löst beim ersten Loslassen keine Aktion aus. Das Menü pausiert die Simulation nicht von selbst.


Die drei Statusseiten sind Fahrt, Rufe/Betrieb und Diagnose. UTC bleibt UTC. Die Farbansicht zeigt die volle Zustandsbezeichnung, aktuelle Etage und Richtung, Ziel, Position, Geschwindigkeit, Last und Türöffnung. Ein grüner Punkt bedeutet aktiver Lauf, gelb Pause, grau gestoppt. Überlast wird rot dargestellt.


Das LCD wird über SPI1 mit 32 MHz und 16-Bit-RGB565 angesteuert. Ein statischer 115200-Byte-Bildpuffer wird per TX-DMA übertragen. Der Puffer wird erst nach Ende von DMA und SPI-Übertragung neu gezeichnet. SPI0 und Core 1 bleiben für die SD zuständig. Bildaktualisierung: 5 Hz.


# SD-Erkennung und freier Platz

Abbildung: SD_USB_Vorschau.png im Lieferordner.

Mit Joystick rechts/links zur Diagnose wechseln. Dort stehen freier und gesamter Speicher in MiB, Karten-/Logstatus und RTCSYNC TOOL OK bzw. FEHLT. 1 MiB entspricht 1.048.576 Byte. Die Gesamtkapazität bezeichnet den nutzbaren FAT-Datenbereich; sie ist kleiner als die Herstellerangabe der Karte.


Der freie Platz wird beim Start und alle zehn Sekunden mit FatFs ermittelt. Ein erkannter Datenträger und erfolgreiches Logging werden getrennt behandelt: Eine volle Karte kann erkannt sein, obwohl das Log nicht mehr geschrieben werden kann. Bei ungültiger Kapazität zeigt das Display FREI -- MIB und einen Fehlerstatus.


Im USB-Modus steht FREI CA ... für den Stand direkt vor der Übergabe. Danach greift die Firmware nicht mehr auf das Dateisystem zu; Änderungen am PC sind daher nur im Windows-Explorer aktuell sichtbar. Der Kapazitätswert im Bild ist ein Beispielwert, keine Messung einer angeschlossenen Karte.


FAT32 empfohlen. Es erfolgt keine automatische Formatierung. Eine unformatierte, elektrisch lesbare Karte kann der PC formatieren; danach sicher auswerfen und den Pico neu starten. Bei fehlender Karte meldet USB kein Medium, CDC/RTCSync bleibt erreichbar. Bei voller Karte Dateien am PC sichern und Platz schaffen.


# SD als USB-Datenträger

| Schritt | Bedienung |
| --- | --- |
| 1. Vorbereiten | SD einstecken; neue UF2 flashen. Das Tool wird beim Start aus dem Flash auf die SD installiert. |
| 2. PC verbinden | Datenfähiges USB-Kabel verwenden. Windows erhält einen Wechseldatenträger und eine CDC-COM-Schnittstelle. |
| 3. Übergabe abwarten | LCD zeigt erst SD FREIGABE ..., danach SD: PC-ZUGRIFF. Laufwerkbuchstaben vergibt Windows. |
| 4. Dateien nutzen | CSV-Dateien kopieren; Aufzug-RTCSync.exe im Stammverzeichnis doppelklicken. |
| 5. Beenden | Windows-Funktion Auswerfen verwenden. LCD zeigt SD AUSGEWORFEN. Anschließend USB trennen. |
| 6. Simulieren | Pico an Powerbank neu starten; im Displaymenü STARTEN wählen. |

Bei der USB-Konfiguration beendet die Firmware den Simulationslauf, legt den letzten Stopp-Datensatz in die Warteschlange und leert sie vollständig. Danach synchronisiert und schließt Core 1 die Logdatei und hängt FatFs aus. Erst dann darf USB-MSC auf die SD-Sektoren zugreifen. Schlägt das sichere Schließen fehl, bleibt der Zugriff gesperrt.


Im PC-Modus sind die Simulation und ihre Tasteraktionen gesperrt. Der PC besitzt die Karte exklusiv. Auswerfen, Suspend oder ein USB-Reset erlauben der Firmware keinen erneuten Dateisystemzugriff. Auch nach Auswerfen bleibt der Simulator deshalb bis zum Neustart im PC-Modus. Kein gleichzeitiges SD-Logging und PC-Dateizugriff.


Ein reiner Ladeanschluss bzw. eine Powerbank ohne USB-Datenkonfiguration aktiviert diesen Modus nicht. Der verwendete SD-Adapter bleibt unverändert auf SPI0. USB-MSC gibt dieselbe physische Karte frei, keinen zweiten virtuellen Datenträger. Ein Kartenwechsel unter Spannung wird nicht unterstützt; zuvor sicher freigeben und neu starten.


Die Logdateien L0000001.CSV usw. enthalten Zustandsänderungen und etwa einen Status pro Sekunde; Rotation bei 16 MiB, vorhandene Sitzungen werden nicht überschrieben. Im autonomen Betrieb genügt BEENDEN nicht zur Kartenentnahme: zusätzlich SD FREI wählen und die Freigabe abwarten. Neues Logging benötigt einen Neustart.


# Datum und Uhrzeit mit RTCSync

Abbildung: RTCSync_Fenster.png im Lieferordner.

Auf dem SD-Laufwerk Aufzug-RTCSync.exe doppelklicken. Das Windows-Tool benötigt keine Installation und verwendet die CDC-COM-Schnittstelle des Simulators. Die Verbindung wird anhand USB VID CAFE / PID 4003 und Gerätekennung gefunden. Bei mehreren Simulatoren das gewünschte Gerät auswählen.


Jetzt synchronisieren setzt Datum und Uhrzeit aus der PC-Uhr. Bei aktivierter Automatik geschieht dies beim Erkennen des Gerätes und danach alle 60 Sekunden, solange das Fenster geöffnet ist. Es wird kein Windows-Dienst oder Autostart eingerichtet. PC-Uhr und Windows-Zeitzone müssen korrekt eingestellt sein.


Das Tool überträgt UTC. Die DS3231 speichert UTC; das LCD zeigt Datum und UTC-Zeit ohne Sommerzeitumstellung. Im Dezember entspricht 12:00 Uhr deutscher Ortszeit 11:00 UTC, im Sommer 10:00 UTC. Eine Erfolgsmeldung erscheint erst, wenn die Firmware die RTC erfolgreich geschrieben und zurückgelesen hat. Ohne funktionsfähige DS3231 wird ein Fehler gemeldet.


Die EXE ist in der Firmware eingebettet. Beim Booten wird sie auf die SD kopiert bzw. bei abweichendem Inhalt erneuert; identische Dateien werden nicht neu geschrieben. Temporäre .new- und .bak-Dateien ermöglichen Wiederherstellung nach einer unterbrochenen Installation. Wenn die SD fehlt, voll oder nicht beschreibbar ist, Aufzug-RTCSync.exe direkt aus dem entpackten Lieferpaket starten.


Die Übernahme aus Tiny DLTNG umfasst Geräteerkennung, Protokoll und Selbsttests sowie das Prinzip der Tool-Installation und exklusiven Kartenübergabe. Herkunft und SHA256 der geprüften Quellen stehen unter Quellcode/licenses/Tiny-DLTNG-Reuse.json. Das Tiny-DLTNG-Original wurde nicht verändert.


# Diagnose und Schnittstellen

Der RP2350 verwendet hier keine RP2040-Kalender-RTC. Die DS3231 und ein monotoner Softwareanker liefern UTC. Für FAT-Dateizeitstempel veröffentlicht Core 0 die Zeit atomar an Core 1. Ohne gültige Uhr enthält utc_epoch den Wert 0; nur der FAT-Zeitstempel verwendet ersatzweise 01.01.2000.


```text
python -m pip install pyserial
python Quellcode/tools/console.py --list
python Quellcode/tools/console.py --port COM8 --command SDINFO
python Quellcode/tools/console.py --port COM8 --command STATUS
# Alternative zum Windows-Tool:
python Quellcode/tools/console.py --port COM8 --set-time
```

Im PC-Modus erlaubt die Firmware HELP, STATUS, SDINFO, TIME und das LIFT-TIME-Protokoll. SDINFO liefert Besitzerzustand, freien/gesamten Platz in MiB, Gültigkeit, Cache- und Tool-Status. Besitzer: 0 Initialisierung, 1 Firmware, 2 Übergabe, 3 USB, 4 ausgeworfen, 5 SD frei, 6 Fehler. cached=1 kennzeichnet den eingefrorenen Kapazitätswert.


Das Zeitprotokoll verwendet eine zufällige Nonce: LIFT-TIME? <Nonce>, READY mit Version V1 und dieselbe Nonce beim Setzen. Die Freigabe verfällt nach fünf Sekunden und nach jedem Setzversuch. Ungültiges Datum, falsche Nonce, Wiederholung oder RTC-Schreibfehler erhalten keine OK-Bestätigung. Ein Neustart der CDC-Sitzung verwirft die vorherige Freigabe.


Logformat und I2C-Telegramm bleiben Version 1: 32 Byte, Kennung 0xA5, Länge 32, Little Endian, CRC-8/SMBUS über Bytes 0..30. Register 0 schreiben, dann 32 Byte lesen. Richtung/Geschwindigkeit sind vorzeichenbehaftet; floor 0xFF bedeutet zwischen Etagen. Diagnosebyte 30: Bit 7 PC-Modus, Bit 6 gestoppt, Bit 2 Pause. Externer Bus I2C1: GP26/GP27, Slaveadresse 0x42.


START/STOP, PAUSE/RUN, MODE, CALL, FAULT und ALARM sind im PC-Modus gesperrt; ihre bisherige Implementierung bleibt für das alte Pico-H-Ziel erhalten. Am Pico 2 W die Displaytaster im autonomen Betrieb nutzen. Einstellungen außer der RTC-Zeit werden nicht dauerhaft gespeichert. WLAN/Bluetooth und die CYW43-LED werden nicht initialisiert.


# Bauen und Prüfung

Quellcode befindet sich im Ordner Quellcode. Im Arbeitsprojekt heißt er aus historischen Gründen simulator_rp2040; beide Hardwareziele teilen Simulations- und Menüquellen. Für Windows: Python 3.11+, Git, CMake, Ninja und Arm GNU Toolchain (getestet 14.2) im PATH. Der Zeithelfer wird mit dem C#-Compiler des .NET Framework 4 gebaut und automatisch vor dem Firmwarebuild eingebettet.


```text
python tools/setup_pico2w.py
python tools/build_pico2w.py
python -m pip install ziglang==0.13.0
python tools/test.py --pico2w
python tools/test_storage.py
# Optional: altes Pico-H-Ziel gegenbauen
python tools/build_pico2w.py --board pico
```

Pico SDK 2.2.0, TinyUSB und FatFs sind über dependencies.lock.json fixiert. Das Setup lädt offizielles picotool 2.2.0-a4 und prüft das ZIP gegen den veröffentlichten SHA256. CMake baut mit PICO_BOARD=pico2_w; die UF2 wird durch SDK/picotool einschließlich RP2350-Metadaten erzeugt. Das FatFs-Original bleibt unverändert; nur dessen RP2040-Kalenderadapter wird im neuen Build ersetzt.


| Nachweis | Ergebnis |
| --- | --- |
| Firmware | 202596 Byte BIN; 793 UF2-Blöcke; RP2350 Arm Secure. |
| Host | 24 simulierte Stunden Normalbetrieb, 40 Minuten Demo, alle 20 Zustände und neun Fehlerprofile. |
| LCD / Menü | RGB565, schwarze Außenkante, Tür/Last, Start/Ende, SD-Kapazität und alle USB-Besitzerzustände geprüft. |
| SD / MSC | Tatsächlicher FatFs-Code und MSC-Callbacks mit RAM-Karte: exklusive Übergabe, Teilsektoren, Bereichsgrenzen, Auswerfen, volle/fehlende/unformatierte Karten, I/O-Fehler, Tool-Update und Wiederherstellung. |
| Zeit | DS3231-/FAT-Datumstests; C#-Protokollselbsttest; Nonce, Datum, Ablaufzeit und RTC-Schreibfehler. |
| Altziel | Pico-H-/RP2040-Gegenbuild mit eigener SDK-USB-Konfiguration bestanden. |
| Hardware | Keine physische USB-Enumeration, SD-/RTC-/I2C- oder LCD-Prüfung am Pico erfolgt. |

Nach Flashen am Gerät prüfen: drei Displayseiten, Rot/Grün/Blau und Textausrichtung, alle Taster, SD-Datei und Freigabe, RTC-Backup sowie I2C mit Testmaster. Hostbilder stammen aus dem tatsächlichen C++-Renderer; sie sind keine LCD-Fotos. LCD_Fahrt.gif ist eine 28-Sekunden-Modellfahrt in Echtzeitgeschwindigkeit.


Quellen: Waveshare Pinbelegung und Referenz: https://www.waveshare.com/wiki/Pico-LCD-1.3 sowie https://github.com/waveshare/Pico_code/blob/main/Python/Pico-LCD-1.3/Pico-LCD-1.3.py. Board/SDK: https://www.raspberrypi.com/documentation/microcontrollers/c_sdk.html. FatFs-Treiber: https://github.com/carlk3/no-OS-FatFS-SD-SPI-RPi-Pico.


Dies ist ein Labor-Testdatengenerator. Die Firmware steuert keinen echten Aufzug und keine reale Sicherheitskette.
