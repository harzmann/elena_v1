# Aufzugssimulator V1.3 - Pico 2 W und Pico-LCD-1.3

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
python tools/build_pico2w.py
python -m pip install ziglang==0.13.0
python tools/test.py --pico2w
```

Das Setup fixiert Pico SDK 2.2.0, TinyUSB, FatFs und offizielles picotool 2.2.0-a4. Der Download wird anhand des in dependencies.lock.json festgelegten SHA256 geprüft. Das SDK erzeugt die RP2350-UF2 samt Metadaten und zusätzlichem absoluten Block. Keine manuelle Umbenennung oder Änderung einer RP2040-UF2 verwenden.

Lieferung im Arbeitsprojekt: `../output/aufzugssimulator_pico2w_v13/START_PICO2W.html`. UF2: `aufzug_sim_pico2_w.uf2`. Im entpackten Paket liegt die Startseite eine Ebene über Quellcode.

Dokumente, Bilder und ZIP neu erzeugen:

```powershell
python -m pip install reportlab pillow pypdf
python tools/release_pico2w.py
```

Poppler / pdftoppm muss im PATH stehen. Zuvor Build und Hosttests ausführen.

## USB und Daten

```powershell
python -m pip install pyserial
python tools/console.py --list
python tools/console.py --port COM8 --set-time --command STATUS
```

START / STOP, PAUSE / RUN und die bisherigen Steuerbefehle bleiben verfügbar. I2C-Datenformat Version 1 und CSV bleiben kompatibel; die Bus-Pins ändern sich wie oben. Vor SD-Entnahme SD FREI im Menü wählen. Es gibt keinen USB-MSC-Modus.

## Bisheriges Pico-H-Ziel

```powershell
python tools/build_pico2w.py --board pico
python tools/test.py
```

Der Gegenbuild landet unter tmp/pico2w_port/legacy_build. Die bisherigen Werkzeuge build.py, documents.py und package.py gehören zum Pico-H-/OLED-Lieferprofil und erzeugen keine Pico-2-W-LCD-Lieferung.

## Nachweise

Der gleiche C++-Kern wird für 24 simulierte Stunden Normalbetrieb und 40 Minuten Demo geprüft. Hinzu kommen RTC/FAT-Datum, Farbansicht, Rand, Tür-/Lastbereiche, Menü und unabhängige Paket-/CSV-Prüfung. Das LCD nutzt einen statischen Bildpuffer und nicht blockierende SPI-DMA. Die Pico-2-W-CYW43-LED sowie WLAN/Bluetooth werden nicht initialisiert; GP25 wird nicht als LED angesteuert.

Keine physische Hardwareabnahme erfolgt. Echte Farben/Ausrichtung, Taster, SD, RTC-Backup und I2C sind am aufgebauten Gerät noch zu prüfen. Das benachbarte Tiny-Projekt und die ESP32-Notruf-Firmware bleiben unverändert.
