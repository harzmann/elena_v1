# Aufzugssimulator Pico 2 W

Portierung V1.3.0 | 12. Dezember 2026 | RP2350 / 4 MB Flash | Waveshare Pico-LCD-1.3, ST7789, 240 x 240 Pixel.


Vorschau: LCD_Vorschau.png im Lieferordner.

Die neue Farbfirmware übernimmt fünf Haltestellen, realzeitbasierte Fahr- und Türabläufe, Last, Notrufsignal, neun Fehlerprofile, Start-/Stopp-Menü, RTC, SD-Log und I2C-Slave 0x42. Der umlaufende Rand bleibt auf allen LCD-Seiten exakt einen Pixel schwarz. Schacht und Fahrkorb nutzen die verfügbare Höhe; Türen öffnen mittig, die Last erscheint als grüner bzw. roter Balken.


Wichtig beim Umrüsten: Die SD- und RTC-Leitungen werden neu verdrahtet. Das LCD belegt GP13 für die Hintergrundbeleuchtung sowie GP16/18/19 für Joystick und Taster. Diese Pins dürfen nicht nach dem bisherigen SD-Plan angeschlossen bleiben. Auch die spätere I2C-Verbindung wechselt auf neue Pins.


Firmware: aufzug_sim_pico2_w.uf2. BOOTSEL halten, Pico-2-W-Micro-USB mit dem PC verbinden, BOOTSEL loslassen und diese UF2 auf das BOOTSEL-Laufwerk RP2350/RP2350A kopieren. Die Datei enthält eine RP2350-Arm-Secure-Kennung und wird mit dem offiziellen SDK/picotool erzeugt. Eine RP2040-UF2 gehört auf das bisherige Pico-H-Ziel.


Nach dem Neustart wartet das Menü auf STARTEN. A wählt den nächsten Eintrag, B bestätigt. BEENDEN setzt den virtuellen Aufzug ins EG zurück; PAUSE erhält den aktuellen Ablauf. MODUS wählt Normal, Demo oder Manuell. Zur Kartenentnahme SD FREI wählen und die sichtbare Freigabe abwarten.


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


# Zeit, Log und Schnittstellen

Der RP2350 verwendet hier keine RP2040-Kalender-RTC. Die DS3231 und ein monotoner Softwareanker liefern UTC. Für FAT-Dateizeitstempel veröffentlicht Core 0 die Zeit atomar an Core 1. Ohne gültige Uhr enthält utc_epoch den Wert 0; nur der FAT-Zeitstempel verwendet ersatzweise 01.01.2000.


```text
python -m pip install pyserial
python Quellcode/tools/console.py --list
python Quellcode/tools/console.py --port COM8 --set-time
python Quellcode/tools/console.py --port COM8 --command START
python Quellcode/tools/console.py --port COM8 --command STOP
```

USB unterstützt HELP, STATUS, START, STOP, PAUSE, RUN, MODE NORMAL/DEMO/MANUAL, CALL 0..4, FAULT 0..9, ALARM 0/1, TIME <UTC-Unixsekunden> und SDSTOP. Einstellungen außer der RTC-Zeit werden nicht dauerhaft gespeichert. FAULT: 1 Lichtschranke, 2 Überlast, 3 Nothalt, 4 Netz, 5 Brand, 6 Inspektion, 7 Wartung, 8 Türfehler, 9 Sicherheitskette; 0 setzt zurück. Erst aktiven Fehler zurücksetzen, dann anderen auslösen.


Logformat und I2C-Telegramm bleiben kompatibel mit V1.2: 32 Byte, Kennung 0xA5, Version 1, Länge 32, Little Endian, CRC-8/SMBUS über Bytes 0..30. Register 0 schreiben, dann 32 Byte lesen. Richtung/Geschwindigkeit sind vorzeichenbehaftet; floor 0xFF bedeutet zwischen Etagen. Diagnosebyte 30 Bit 6 markiert die gestoppte Simulation, Bit 2 die Pause. Der I2C-Bus und seine Anschluss-Pins ändern sich wie oben dokumentiert.


Die SD schreibt CSV mit Zustandsänderungen und etwa einem Status pro Sekunde, rotiert bei 16 MiB und überschreibt keine vorhandenen Sitzungen. BEENDEN hält nur die Simulation an; zur Entnahme zusätzlich SD FREI nutzen. Die UF2 stellt keinen USB-Datenträger bereit. Nach SD-Freigabe ist ein Neustart für neues Logging erforderlich.


WLAN/Bluetooth und die CYW43-LED werden nicht initialisiert. Insbesondere wird GP25 auf dem Pico 2 W nicht als normale LED angesteuert. Die Hardwarevariante W benötigt für diesen eigenständigen Simulator keine Funkverbindung.


# Bauen und Prüfung

Quellcode befindet sich im Ordner Quellcode. Im Arbeitsprojekt heißt er aus historischen Gründen simulator_rp2040; beide Hardwareziele werden aus denselben Simulations- und Menüquellen gebaut. Für Windows: Python 3.11+, Git, CMake, Ninja und Arm GNU Toolchain (getestet 14.2) im PATH.


```text
python tools/setup_pico2w.py
python tools/build_pico2w.py
python -m pip install ziglang==0.13.0
python tools/test.py --pico2w
# Optional: altes Pico-H-Ziel gegenbauen
python tools/build_pico2w.py --board pico
```

Pico SDK 2.2.0, TinyUSB und FatFs sind über dependencies.lock.json fixiert. Das Setup lädt offizielles picotool 2.2.0-a4 und prüft das ZIP gegen den veröffentlichten SHA256. CMake baut mit PICO_BOARD=pico2_w; die UF2 wird durch SDK/picotool einschließlich RP2350-Metadaten erzeugt. Das FatFs-Original bleibt unverändert; nur dessen RP2040-Kalenderadapter wird im neuen Build ersetzt.


| Nachweis | Ergebnis |
| --- | --- |
| Firmware | 164456 Byte BIN; 644 UF2-Blöcke; RP2350 Arm Secure. |
| Host | 24 simulierte Stunden Normalbetrieb, 40 Minuten Demo, alle 20 Zustände und neun Fehlerprofile. |
| LCD / Menü | RGB565, schwarze Außenkante, Tür-/Lastbereiche, Start/Ende, Pause, Auswahl, Modus und SD-Freigabe geprüft. |
| Zeit | DS3231-Mocktests auf I2C0; Kalender, OSF, 12/24 h, Schreiben und FAT-Datumsadapter geprüft. |
| Altziel | Pico H / RP2040 mit ursprünglicher Pinbelegung weiterhin als getrenntes Buildziel. |
| Hardware | Physische Prüfung von Pico 2 W, LCD, RTC, SD und I2C noch offen. |

Nach Flashen am Gerät prüfen: drei Displayseiten, Rot/Grün/Blau und Textausrichtung, alle Taster, SD-Datei und Freigabe, RTC-Backup sowie I2C mit Testmaster. Hostbilder stammen aus dem tatsächlichen C++-Renderer; sie sind keine LCD-Fotos. LCD_Fahrt.gif ist eine 28-Sekunden-Modellfahrt in Echtzeitgeschwindigkeit.


Quellen: Waveshare Pinbelegung und Referenz: https://www.waveshare.com/wiki/Pico-LCD-1.3 sowie https://github.com/waveshare/Pico_code/blob/main/Python/Pico-LCD-1.3/Pico-LCD-1.3.py. Board/SDK: https://www.raspberrypi.com/documentation/microcontrollers/c_sdk.html. FatFs-Treiber: https://github.com/carlk3/no-OS-FatFS-SD-SPI-RPi-Pico.


Dies ist ein Labor-Testdatengenerator. Die Firmware steuert keinen echten Aufzug und keine reale Sicherheitskette.
