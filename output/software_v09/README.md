ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

# Notruf-Labor V0.9.0 � Touch-Versuchstr�ger

Aktuell: **Halbduplex / Vollduplex mit Stations-AEC und zuschaltbarer Dreierkonferenz**.
Zentrale: Waveshare ESP32-S3-Touch-LCD-4.3B; Stationen: zwei AMOLED-1.32.
Zwei Taster und zwei LEDs an Zentralenklemmen. WLAN WPA2-Personal, PC-Simulator
im vorhandenen Netz. RTC-Zeit von der Zentrale an beide Stationen, SD-Ereignislogger.

[Startseite V09](output/START_SOFTWARE_V09.html) � [Technische Dokumentation](docs/SOFTWARE_V09.md).
Firmware/Windows-App: output/software_v09. Aufbau: output/aufbau_touch_v09.
Handbuch: output/software_handbuch_v09. Konzept: output/kundenkonzept_touch_v09.

Alle drei Boards V09 gemeinsam flashen. Standard half; Full �ber USB an der
Zentrale w�hlen. Beide Stationen AEC ein; PC-Headset f�r Full verwenden.
Maschinenraum baut lokalen Service zum Fahrkorb auf. Notruf verdr�ngt Service.
Konferenzbeitritt erst nach P100-ACK ausdr�cklich w�hlen; kein automatisches Mith�ren.

Virtuell gepr�ft: gemeinsame C++-Medien-/Protokollkerne und Windows/Linux-Simulator.
Vollst�ndige Board-Firmware und akustische AEC-Wirkung sind damit nicht gepr�ft.
Der echte S3-AEC-QEMU-Test ist an einer nicht emulierten recip0.s-Instruktion
blockiert. Reales Flashen, AEC/Doppelsprechen, Treiber und Peripherie bleiben offen.
Genauer Umfang und Befunde: output/virtual_tests_v09 und docs/SOFTWARE_V09.md.

Originalkonzept V0.2 und V08-Lieferpakete bleiben erhalten. Serienziel:
eigene Zweidraht-Platinen, USV, 12/24-V-8/8-Erweiterung, 4G/5G.
Keine Serien- oder Notruffreigabe durch den WLAN-Versuch.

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

## Eigenständiger RP2040-Aufzugssimulator V1.2

Für die vorhandene Tiny-DLTNG-Testhardware: Pico H, Pico-To-HAT, Waveshare SH1107-SPI-OLED, DS3231 und SPI-microSD. Simuliert autonom fünf Haltestellen mit Fahrprofil, Türen, Last, Notrufsignal und neun Fehlerprofilen. Schreibt CSV auf SD und stellt aktuelle Daten als I2C-Slave 0x42 auf GP4/GP5 bereit.

[Startseite und Lieferung](output/aufzugssimulator_v01/START_AUFZUGSSIMULATOR.html) · [Benutzerhandbuch](output/aufzugssimulator_v01/Benutzerhandbuch.pdf) · [Quellprojekt](simulator_rp2040/README.md) · [Komplettpaket](output/Aufzugssimulator_RP2040_V1_komplett.zip).

RP2040-UF2 gebaut; Hosttests mit 24 simulierten Stunden Normalbetrieb, allen 20 Zuständen und neun Fehlerprofilen bestanden. Reale Hardwareabnahme offen. Displayansichten stammen aus dem C++-Bildpuffer. Die spätere I2C-Empfängerintegration ist dokumentiert; bestehende ESP32-Firmware und Tiny-DLTNG-Quellen bleiben unverändert.
