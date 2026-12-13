# Aufzugssimulator RP2040 V1.2

Eigenständige Firmware für den vorhandenen Tiny-DLTNG-Aufbau: Raspberry Pi Pico H / RP2040 / 2 MB, Pico-To-HAT, Waveshare Pico-OLED-1.3 (SH1107/SPI), DS3231 und SPI-microSD.

Fünf Haltestellen (EG bis 4. OG), autonome Echtzeitfahrten, Türzustände, Rufe, Last, Notrufsignal, neun Fehlerprofile, langsame Inspektions-/Befreiungsfahrt, SD-CSV und lesender I2C-Slave 0x42 auf GP4/GP5. Die Gegenstelle ist eine spätere Integration.

Im Arbeitsprojekt liegt die Lieferung unter `../output/aufzugssimulator_v01/START_AUFZUGSSIMULATOR.html`. Im entpackten Lieferpaket befindet sich die Startseite eine Ebene über diesem Quellcodeordner. Das Handbuch enthält Pinbelegung, Inbetriebnahme, USB-Befehle und das versionierte 32-Byte-I2C-Protokoll.

## Bauen

Python 3.11+, Git, CMake, Ninja und Arm GNU Toolchain (getestet: 14.2) im PATH:

```powershell
python tools/setup.py
python tools/build.py
python -m pip install ziglang==0.13.0
python tools/test.py
```

Der SDK-Cache liegt unter `%USERPROFILE%/.cache/aufzug-sim/`. Der Build erzeugt ELF, BIN und eine RP2040-Familien-UF2. `dependencies.lock.json` fixiert SDK, TinyUSB und FatFs. Das FatFs-Original ist unter `vendor/fatfs` enthalten; der SHA256-Manifest prüft dessen Inhalte auch ohne Git-Metadaten.

Für die Dokumente: `python -m pip install reportlab pillow pypdf`; Poppler (`pdftoppm`) im PATH; danach `python tools/documents.py`. Zuvor Build und Hosttests ausführen. `python tools/package.py` kopiert Quellen/Lizenzen und erzeugt ZIP und Prüfsummen im Arbeitsprojekt.

## USB

```powershell
python -m pip install pyserial
python tools/console.py --list
python tools/console.py --port COM8 --set-time --command STATUS
```

Keine USB-MSC-Funktion. SD vor Entnahme mit KEY1-Langdruck oder `SDSTOP` freigeben, auf `SD FREI` warten. Keine automatische Formatierung oder Loglöschung.

## Nachweise und Grenzen

Hosttests führen denselben C++-Kern aus, prüfen 24 simulierte Stunden Normalbetrieb, 40 Minuten Demo, alle Zustände/Fehler, Bewegungsinvarianten und die RTC mit Mock-I2C. Die Displaybilder sind dessen tatsächlicher 64x128-Bildpuffer, keine Hardwarefotos. Elektrik, echtes Zeitverhalten, RTC-Backup, SD und I2C müssen am aufgebauten Gerät noch geprüft werden. Dies ist ein Testdatengenerator, keine Aufzugssteuerung.

Das benachbarte Tiny-DLTNG-Projekt und die bestehende ESP32-Notruf-Firmware bleiben unverändert.

Die Fahransicht nutzt das Hochformat (64 x 128), einen umlaufenden schwarzen Rand von einem Pixel und den Schacht über die gesamte innere Höhe und einen Fahrkorb mit zwei Türbalken, Lastbalken und Überlastmarkierung. `Displayablauf_Hochformat.gif` zeigt eine Modellfahrt bei 5 Hz.

Nach dem Einschalten wartet das Tastermenü auf STARTEN. KEY0 wählt, KEY1 bestätigt. BEENDEN setzt die Simulation ins EG zurück; PAUSE erhält den aktuellen Ablauf. MODUS, ANZEIGE und SD FREI stehen im selben Menü. START/STOP funktionieren zusätzlich über USB; I2C-Diagnosebit 6 markiert die gestoppte Simulation.
