# Prüfstand 0.9.0, 12.12.2026

## Bestanden

70 unterschiedliche automatisierte Tests unter Windows; dieselben 70 Tests
unter Linux/Docker. Ergänzend drei echte UDP-P100-Rufe zwischen getrennten
Containern: Typ 1 Notruf, Typ 2 Störung, Typ 3 Test. SIP nach Auflegen jeweils Idle.
Die genaue Laufzeit und Einzelergebnisse liegen in den JSON-/Textberichten.

Ausgeführt werden der gemeinsame produktive C++-Kern und der tatsächliche
Python-Simulator. Geprüft sind:

* P100-Kodierung, Prüfsummen, Semantik und Inband-DTMF über PCMA/RTP;
  Wiederholung, falsche Prüfsumme, fehlende/verzögerte ACKs, Besetzt und Abbruch.
* SIP-Parsergrenzen, Transaktionen, INVITE-ACK nach INFO-CSeq-Erhöhung,
  Betriebsart-/Konferenz-INFO, Generation-ACK, veraltete und ungültige INFOs.
* Lokaler Service, Notrufverdrängung, Ende, Dauerlimit und Ausfallregeln.
* Halbduplex-PTT einschließlich PC-vor-Techniker-vor-Fahrkorb; Full gleichzeitig;
  explizite Konferenz-Topologie und deren Verlassen bei weiterlaufendem Notruf.
* Mix-minus, Pegelreserve und konstante Mischverstärkung bei fehlenden Quellen.
  Sperre bis zu allen Generation-ACKs, Zeitüberschreitung und Half-Rückfall;
  Millis-Wrap und Verlust der AEC-/PC-Fähigkeit.
* Der im ISR verwendete Referenzring: abgeschlossene DAC-Blöcke, Nullreferenz
  bei stummem Verstärker, Warten auf Vorlauf, Überlauf und Samplezähler-Wrap.
* Tatsächlicher V09-Paketcodec mit Python-HMAC-Callback: unabhängige Header-
  Referenz, jedes einzelne Byte manipuliert, Länge und Replay-/Session-/Boot-Sperre.
  Dies prüft das Framing, nicht die MCU-Ausführung des mbedTLS-Primitivs.
* Tatsächlicher PC-Audiopfad mit injizierter Audioquelle/-senke: Full gleichzeitig
  senden/hören, Half-PTT, Sperre des Sprachpfads vor der P100-Sprachphase.
* Zeitübernahme, Holdover, unbekannte Uhrzeit, CET/CEST und UI-Entscheidungen.
* USB-Request-ID/Fragmentierung, Logexport und GUI-Konfigurationslogik mit Mocks;
  Flashkommando enthält die passenden Offsets und keinen Erase-Flash.

Die Lieferung enthält drei für die konkrete Boardrolle erzeugte ESP32-S3-
Firmwareimages und eine Windows-App. Build- und GUI-/EXE-Startprotokolle
sind zusätzlich zu den Hosttests enthalten. Das Prüfpaket vergleicht Quellhashes,
rollenabhängige Flashgrößen, eingebettete Flashdateien und ZIP-Integrität.

## Versuch eines tatsächlichen ESP32-S3-AEC-Zahlentests

Ein zusätzliches S3-Binary nutzt exakt `aec_backend09.h` und die Espressif-
Bibliothek. Es enthält synthetisches lineares Echo, Nahsignal und RFC4231-HMAC-
Vektor. Es wurde in Espressif QEMU esp-develop-9.2.2-20261109 mit 8 MB Octal-
PSRAM gestartet. In `aec_process` tritt ein IllegalInstruction-Abbruch auf:
`div_rvf_rvf_rvf_728` bei `recip0.s` (PC 0x4202e424 im geprüften ELF).

Damit gibt es **keinen bestandenen AEC-Zahlentest**, keine ERLE-Zusage und
keinen CPU-/Echtzeitnachweis. Das erste QEMU-Setup ohne Octal-PSRAM-Flag ist
als Fehlversuch erhalten; es ist keine Aussage über die reale Platine. Der
Initialisierungspfad verweigert AEC nun kontrolliert, wenn PSRAM fehlt bzw.
der notwendige freie Speicher nicht vorhanden ist. Kein Ersatz-AEC wird als
Espressif-AEC ausgegeben. Logs, Adresse und Disassemblierungsbefund sind beigefügt.

## Nur am realen Versuchsaufbau nachweisbar

Keine Ausführung der vollständigen Firmware mit drei emulierten WLAN-/I²S-
Boards. Nicht geprüft: physisches Flashen, USB-CDC und NVS-Migration am Board,
ES8311-/I²S-Takte und DMA, Referenzversatz, Codec-Kanal, AEC/Doppelsprechen/
Rückkopplung, echte WLAN-Latenz und Roaming/Ausfall, Touchorientierung/Display-
Timing, RTC-Pufferung/Drift, SD-Karte, echte DI/DO sowie Versorgung/Dauerlauf.

Ein sichtbares `aec_ready` bestätigt laufende Verarbeitung, keine gemessene
Echoqualität. Vor Full-Demo leise anfangen, Referenzvorlauf prüfen und alle
Teilnehmer gleichzeitig sprechen lassen. PC ausschließlich mit Headset im Full-
Test. Bei Fehler Half verwenden. Zweidraht, USV, 8/8 und Mobilfunk gehören zur
späteren eigenen Hardware. Keine Norm-/Serienfreigabe und kein vollständiger
P100-Interoperabilitätsnachweis mit einer unabhängigen echten Leitstelle.

## Reproduzieren

Python 3.12, `pip install -r tools/requirements_build_v09.txt` in eigener venv.
Windows: `python tools/run_duplex_tests.py`.
Linux: `docker compose -p pico-notruf-v09-test -f docker/compose_v09.yaml up
--build --abort-on-container-exit --exit-code-from tests`.
Firmware: `python tools/build_duplex_release.py --skip-exe`.
PC: `python tools/build_windows_v09.py`.
UI: `python tools/render_duplex_ui.py`; echte PC-Screenshots mit der separaten
Dokumentationsansicht aufnehmen. PDF: `python tools/build_duplex_documents.py`.
Danach `python tools/package_duplex_v09.py`.
