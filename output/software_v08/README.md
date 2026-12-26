ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

# Notruf-Labor V0.8.2 - aktueller Touch-Versuchsträger

Zentrale: **Waveshare ESP32-S3-Touch-LCD-4.3B / 16 MB**.
Fahrkorb und Maschinenraum: je **ESP32-S3-Touch-AMOLED-1.32 / 8 MB**.
Zwei Taster und zwei LEDs direkt an den Zentralenklemmen, Firmen-WLAN WPA2-Personal.

Startseite: [V0.8 öffnen](output/START_SOFTWARE_V08.html).
Aktuelle Firmware und Windows-Tool: `output/software_v08`.
Aufbauanleitung: `output/aufbau_touch_v08`.
Benutzerhandbuch mit Windows-Screenshots und gekennzeichneten Firmware-UI-Vorschauen:
`output/software_handbuch_v08`.

Zentrale über USB verbinden, **RTC setzen**. Uhrzeit beider Sprechstellen wird
automatisch über WLAN übernommen; kein NTP und keine Stations-RTC nötig.
Zeit intern UTC, Anzeige CET/CEST. Verbindungsverlust: bekannte Zeit läuft lokal
weiter, sichtbar nicht synchron. Neustart ohne gültige Zentrale: Uhrzeit unbekannt.
Ein Zeitfehler sperrt die Notrufauslösung nicht.

Technische Details: [SOFTWARE_V08.md](docs/SOFTWARE_V08.md).
Original-Kundenkonzept V0.2 bleibt unverändert. Zweidraht, USV und 12/24-V-
8/8-Erweiterung bleiben das separate Serienziel. Physische Hardwaretests stehen aus.

## Servicefunktion seit 0.8.2

Maschinenraum: FAHRKORB ANRUFEN 2 s halten, SPRECHEN halten zum Senden,
loslassen zum Hören. Lokale Verbindung über die Zentrale ohne PC/P100.
Beenden am Maschinenraum oder an der Zentrale. Fahrkorb-Notruf hat Vorrang.
Vollduplex-Dreierkonferenz/AEC ist noch nicht implementiert.
Virtuelle Docker-SIL-Prüfung: docs/VOLLDUPLEX_UND_VIRTUELLE_TESTS.md.

## Historischer Einzelmodulaufbau V0.7

Die folgenden Angaben gelten ausschließlich für die ursprünglichen Einzelmodule,
nicht für die neuen Touchboards. V0.7-Dateien und Lieferpakete bleiben erhalten.

Firmware für drei ESP32-S3 N16R8 und Windows-Anwendung für den WLAN-Versuchsaufbau der Aufbauanleitung V0.7. Das ursprüngliche Kundenkonzept V0.2 bleibt unverändert. Die Serienplanung mit Zweidraht, USV und 12/24-V-I/O bleibt ein separates Entwicklungsziel.

## Bedienung

Das vollständige Lieferpaket wird unter `output/software_v07` erstellt. `NotrufLabor/NotrufLabor.exe` startet den P100-Simulator und das USB-Konfigurationstool. Den gesamten Ordner mit `_internal` entpacken; die EXE braucht keine separat installierte Python-Umgebung.

Zum Weitergeben: `output/Notruf_Labor_V07_komplett.zip` vollständig entpacken und `output/START_SOFTWARE_V07.html` öffnen. Das Paket enthält die drei Firmware-Varianten, Windows-Anwendung, Quellcode, Prüfberichte sowie Aufbau- und Softwareanleitungen. `output/Notruf_Labor_V07_Quellcode.zip` enthält das separate Quellpaket.

Die ergänzende I/O-Zeichnung in `output/breadboard_io_v07` verwendet **genau ein Steckbrett** mit 63 Reihen, acht Tastern und acht LEDs. Die SVG-Gesamtansicht lässt sich verlustfrei vergrößern; PDF und CSV enthalten Bauteilpositionen und alle Drahtendpunkte. Das Softwarehandbuch liegt in `output/software_handbuch_v07`.

1. Jeweils genau das gewünschte ESP32-S3-Board mit einem USB-Datenkabel an den PC anschließen. Externe 5 V trennen. Die native ESP32-USB-Buchse verwenden.
2. Unter **USB-Konfiguration** COM-Port und Firmware-Rolle wählen und flashen. Passende Rollen: `zentrale`, `fahrkorb`, `maschinenraum`.
3. Verbinden, SSID/WPA2-Schlüssel konfigurieren. Einen zufälligen **Verbundschlüssel** erzeugen und denselben 64-stelligen Hex-Wert auf allen drei Geräten speichern.
4. Zentrale: PC-IP, P100-ID; Sprechstellen: Zentralen-IP eintragen. Speichern und neu starten. Leere Geheimnisfelder behalten vorhandene Werte. Gespeicherte Schlüssel werden nicht zurückgelesen.
5. Zentrale: RTC setzen, I²C-Scan, SD-Log und I/O-Simulation prüfen. LCD 0x27 an eigenem I²C1, GPIO9/10, über 3,3/5-V-Pegelwandler.
6. Im Simulator konkrete lokale PC-IP und erlaubte Zentralen-IP wählen, SIP 5080 und RTP 41000. Starten. Mit stummer P100-Prüfung beginnen; danach Headset-Audio aktivieren.
7. Typ 3 prüft P100 ohne anschließendes Gespräch. Typ 1 verbindet die auslösende Sprechstelle. **PC spricht** gedrückt halten, zum Hören loslassen.

## Funktionen

- Zentrale: SIP/UDP zum PC, G.711 A-law/8 kHz/20 ms, P100-Meldungen 1/2/3 mit vollständigem Nibble-/Prüfsummenformat, DTMF A–D/*/#, Quittung/Wiederholung, begrenzte Wiederholungen und Ersatzversuche.
- Zwei Sprechstellen: INMP441 + MAX98357A an I²S, 16-kHz-PCM, Rufentprellung und Status-LEDs. Getrennte I²S-Controller mit gemeinsamem Taktpaar, wie V0.7 verdrahtet.
- Interne UDP-Verbindung mit HMAC-SHA256 (128-Bit-Tag), Sitzungskennung und Sequenzprüfung. Der zusätzliche Verbundschlüssel ist unabhängig vom WLAN-Passwort.
- USB-Konfiguration: validierte Einstellungen als NVS-Blob mit CRC; Diagnose, I²C-Scan, RTC-Setzen, LED-Test, Rufsimulation, SD-Export. Kein Mitschreiben der WLAN-/Verbundschlüssel.
- LCD 16×2 an I²C1, DS3231/MCP23017 an I²C0, SD auf eigenem SPI-Bus. Datenlogger in eigenem Task; fehlende SD blockiert den Rufpfad nicht.
- Windows-Simulator: echte SIP-/RTP-Gegenstelle, DTMF-Decoder, P100-Prüfung, normale Quittung sowie NACK, ausbleibende/verzögerte Quittung, Abbruch und Besetzt. JSONL-Protokolle und Headsetbetrieb.

## Grenzen des Laborprofils

Direkte IPv4-Verbindung zu einem konfigurierten PC, ein Gespräch zur Zeit; keine SIP-Registrierung, Digest-Anmeldung, TLS/SRTP, RTCP-Auswertung oder Internet-/NAT-Funktion. Interne Stationsdaten sind authentifiziert, nicht zusätzlich verschlüsselt. WLAN-PSK und Verbundschlüssel liegen in der Laborfirmware unverschlüsselt in NVS; eine Produktions-Härtung ist nicht enthalten.

Die Start-Richtung und Timeoutwerte sind ein dokumentiertes Testprofil: PC sendet D, Gerät sendet Telegramm, PC antwortet A oder C. Optional startet der Sender mit D. Die öffentlich zugängliche 2N-P100-Beschreibung definiert das Datenformat und die Steuertöne, aber keinen vollständigen herstellerübergreifenden Ablauf aller Leitstellen. Echte Leitstellenkompatibilität bleibt unabhängig zu prüfen.

Gesteuerter Halbduplex ersetzt in dieser Lieferung eine AEC. Akustik, konkretes I²S-Slotlayout des gelieferten Moduls, Pegelwandler, RTC/SD, USB-Stromversorgung und Firmennetz müssen am aufgebauten Gerät verifiziert werden. Es wurde ohne angeschlossene ESP32-Boards entwickelt; keine Notruf-/Serienfreigabe.

## Zusatzteil LCD

Ein passender Pegelwandler ist **Adafruit 757, BSS138, 4 Kanäle**, bei [Reichelt](https://www.reichelt.de/de/de/shop/produkt/entwicklerboards_-_bidirektionaler_logikpegelkonverter_4-kanal_-235503). Ein Modul genügt. Es gehörte nicht zum ursprünglichen Warenkorb. LCD VCC und Wandler HV an den **5-V-Sternpunkt**, LV an ESP32-3V3, gemeinsame Masse. Der Breakout-5V-Pin ist bei derselben geregelten Versorgung ebenfalls nutzbar. USB und externe 5 V nicht unentkoppelt gleichzeitig einspeisen.

## Entwicklerstart

Python 3.12 unter Windows (für den unabhängigen A-law-Test wird dessen `audioop` verwendet):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r pc/requirements.txt
.venv\Scripts\python -m pip install platformio==6.1.18 ziglang==0.13.0 pyinstaller==6.16.0
.venv\Scripts\python -m platformio run --project-dir firmware
.venv\Scripts\python tools/run_software_tests.py
.venv\Scripts\python pc/launch.py
```

Tests kompilieren denselben portablen C++-Kern als Windows-DLL und prüfen ihn unabhängig gegen Python sowie über lokale SIP-/RTP-Verbindungen. Ergebnisse liegen in `tmp/software_v07_tests/report.json`. Die DLL gehört nur zu den Tests, nicht zur ESP32-Firmware.

`docs/SOFTWARE_V07.md` beschreibt Protokoll und USB-Befehle. Das Benutzerhandbuch im Lieferpaket führt Schritt für Schritt durch die Bedienung.

Für reproduzierbare Builds einschließlich Windows-Paket und Zeichnungen: `python -m pip install -r tools/requirements_build.txt`. Danach `python tools/build_software_release.py`. Dokumente entstehen mit `python tools/build_software_manual.py` und `python tools/build_breadboard_v07.py`; hierfür muss Popplers `pdftoppm` im PATH stehen. `python tools/package_software_v07.py` prüft und verpackt die fertig gebauten Ergebnisse.

## Eigenständiger RP2040-Aufzugssimulator V1.0

Für die vorhandene Tiny-DLTNG-Testhardware: Pico H, Pico-To-HAT, Waveshare SH1107-SPI-OLED, DS3231 und SPI-microSD. Simuliert autonom fünf Haltestellen mit Fahrprofil, Türen, Last, Notrufsignal und neun Fehlerprofilen. Schreibt CSV auf SD und stellt aktuelle Daten als I2C-Slave 0x42 auf GP4/GP5 bereit.

[Startseite und Lieferung](output/aufzugssimulator_v01/START_AUFZUGSSIMULATOR.html) · [Benutzerhandbuch](output/aufzugssimulator_v01/Benutzerhandbuch.pdf) · [Quellprojekt](simulator_rp2040/README.md) · [Komplettpaket](output/Aufzugssimulator_RP2040_V1_komplett.zip).

RP2040-UF2 gebaut; Hosttests mit 24 simulierten Stunden Normalbetrieb, allen 20 Zuständen und neun Fehlerprofilen bestanden. Reale Hardwareabnahme offen. Displayansichten stammen aus dem C++-Bildpuffer. Die spätere I2C-Empfängerintegration ist dokumentiert; bestehende ESP32-Firmware und Tiny-DLTNG-Quellen bleiben unverändert.
