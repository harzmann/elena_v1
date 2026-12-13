# Notruf-Labor 0.9.0 – Betriebsarten und Inbetriebnahme

Die Version unterstützt die 4.3B-Zentrale (16 MB Flash / 8 MB OPI-PSRAM) und
zwei AMOLED-1.32-Sprechstellen (je 8 MB Flash / 8 MB OPI-PSRAM).
Alle drei Geräte gemeinsam aktualisieren. Das authentifizierte Stationsformat
V09 ist mit V08 nicht kompatibel. Die bisherigen V08-Lieferpakete bleiben erhalten.

## Bedienung

* Standard `half`: Fahrkorb spricht, solange niemand PTT hält. Techniker hält
  die große Touchfläche im Service bzw. in der Konferenz. PC hält „PC spricht“.
  In einer Konferenz gilt PC vor Techniker vor Fahrkorb. Wechsel quittieren die
  Teilnehmer; eine kurze stumme Umschaltpause ist vorgesehen.
* `full`: gleichzeitig aufnehmen und wiedergeben. Beide beteiligten Stationen
  müssen AEC-bereit sein. Am PC echtes Headset verwenden und im Simulator
  „Headset angeschlossen“ aktivieren. PortAudio enthält keinen PC-AEC.
* Maschinenraum „FAHRKORB ANRUFEN“ 2 Sekunden halten: lokaler Service über die
  Zentrale, ohne PC/P100. „Beenden“ schließt Service bzw. entfernt den Techniker
  aus einer Konferenz. Ein Fahrkorb-Notruf verdrängt den lokalen Service.
* Nach positiv quittiertem Fahrkorb-Notruf „Konferenz +MR“ im Simulator oder
  auf der Zentrale wählen. Alternativ im Maschinenraum „KONFERENZ BEITRETEN“
  2 Sekunden halten. Kein automatischer Beitritt. „Konferenz aus“ lässt den
  Fahrkorb-PC-Notruf weiterlaufen. Auch Halbduplex-Konferenz ist möglich.
* Betriebsart per USB an der Zentrale einstellen, speichern und neu starten.
  Konfigurationsänderungen sind während eines Gesprächs gesperrt.

## SDK und Audio

Festgeschrieben: pioarduino 6.1.19, Plattform 55.03.311, Arduino-ESP32 3.3.11,
ESP-IDF 5.5.5, GFX 1.6.9, ArduinoJson 6.21.5. Installation getrennt von V08.
Build mit Python 3.12 und `tools/requirements_build_v09.txt`, danach
`python tools/build_duplex_release.py`. Kein Erase-Flash im GUI-Flashvorgang.
Gültige V08-Konfigurationen werden nach Prüfung von Rolle, Länge und CRC
übernommen; neue Parameter starten mit Halbduplex, AEC ein und 20 ms Vorlauf.
Die Übernahme wird erst beim Speichern in `notruf-v09` persistiert.

Neue IDF5-I²S-Kanäle: I2S0 Master mit gemeinsamem TX/RX-Takt, 16 kHz, stereo
32 Bit, 320 Abtastungen / 20 ms, 6 DMA-Deskriptoren, MCLK 4,096 MHz.
ES8311 bleibt auf I²C 0x18; sein Transport verwendet denselben Wire-/IDF5-Bus
wie Touch. Kein paralleler Legacy-I²C-Treiber.

`aec_backend09.h` ruft tatsächlich Espressif `AEC_MODE_FD_LOW_COST` auf.
Chunkgröße kommt aus `aec_get_chunksize`; Ein-/Ausgangspuffer sind 16-Byte-
ausgerichtet. Rohmikrofon → AEC → digitale Mikrofonverstärkung → Netz.
Empfangsmischung → Lautsprecherpegel/Clipping → I²S-DAC; der TX-DMA-Abschluss
liefert die Referenz inklusive ausgegebener Nullen. Verstärker-Aus bedeutet
Referenzstille. Keine Netzwerkpakete als ungeprüfter Ersatz für DAC-Referenz.

`aec_ref_lead_ms`: 0/20/40/60/80 ms, Startwert 20. Der Mikrofonblock wartet auf
die tatsächlich abgeschlossene Referenz an seinem Sampleindex plus Vorlauf.
Damit erhält der AEC einen kausalen Filterbereich für RX/TX-Phasenversatz und
akustischen Weg. Der richtige Wert muss am gelieferten Aufbau gemessen werden.
Referenzring 8192 Samples; fehlende/überschriebene Referenz oder RX/TX-/DMA-
Fehler entziehen AEC-Bereitschaft bis Neustart. Vollduplex sendet niemals
unbearbeitete Mikrofonframes, wenn AEC nicht bereit ist. Halbduplex bleibt als
Rückfall möglich. AEC meldet Bereitschaft erst nach 20 verarbeiteten Chunks.
Dies ist eine Laufbereitschaft, keine gemessene Echoqualitätsfreigabe.

## Routing und Umschaltung

`duplex_core.h` ist die gemeinsame, auf dem Host getestete Mediensteuerung.
Lokaler Service = F+M; Notruf = F+PC; ausdrücklicher Beitritt = F+M+PC.
Vollduplex-Mix-minus: F hört (M+PC)/2, M hört (F+PC)/2, PC hört (F+M)/2.
Bei nur zwei Teilnehmern Einheitsverstärkung; fehlende Frames zählen als
Stille, damit die Verstärkung nicht springt. Der eigene Eingang wird ausgeschlossen.

Topologie, Betriebsart oder Halbduplex-Sprecherwechsel erhöhen eine 16-Bit-
Audiogeneration (0 reserviert). Softwarequeues und Resampler werden verworfen.
Stationen quittieren erst nach 160 ms Verstärkerstille zum Entleeren alter
TX-DMA-Daten. Die Zentrale gibt Audio erst nach allen benötigten ACKs frei.
Full-Aushandlung ohne ACK nach 1,5 s: Halbduplex für die Sitzung verriegelt.
Ohne Audiobereitschaft nach weiteren maximal 4 s: Verbindung beenden.
Fehlende AEC bzw. PC-Fähigkeit erzeugt ebenfalls einen sichtbaren Rückfall.
Rückfallgründe: 1 Fahrkorb-AEC, 2 Maschinenraum-AEC, 4 PC, 8 Aushandlung;
Bits sind kombinierbar. Ein fehlender Maschinenraum entfernt nur dessen Beitritt.
P100-Töne und Sprachwege bleiben getrennt; Sprachfreigabe erst nach positiver
P100-Quittung. Lokaler Service startet ohne P100.

## Protokolle und USB

Stations-UDP standardmäßig 42000, HMAC-SHA256 mit 32-Byte-Verbundschlüssel,
128-Bit-Tag, Magic `N9A1`, Wire-Version 2. Header 24 Byte, Audio 642 Byte:
2 Byte Generation + 320 PCM-Samples, alle Mehrbytewerte in Netzwerkreihenfolge.
Boot-ID, Sitzung und fortlaufende Sequenz schützen gegen verspätete/replizierte
Frames. Heartbeat 12 Byte / 100 ms mit AEC-Status und quittierter Generation;
Control 13 Byte enthält Flags, Request-ID, UTC, Features, Generation, Sollmodus.
HMAC authentifiziert, verschlüsselt jedoch nicht.

SIP direkt zur festgelegten PC-IP: UDP 5070→5080; RTP PCMA 8 kHz / 20 ms,
Zentrale 40000, PC 41000. Simulator signalisiert in INVITE-200
`X-Notruf-Features: duplex-v09` und `X-Notruf-Full-Duplex: 0|1`.
Zentrale sendet INFO `application/x-notruf-media` mit `media_epoch`,
`duplex_mode`, `conference`; PC bestätigt Bereitschaft erst in Sprachphase.
PC→Zentrale INFO enthält PTT, Fähigkeiten und ggf. `conference_request`.
SIP-INFO wird wiederholt, veraltete CSeq werden verworfen. Ein alter PC ohne
Erweiterung bleibt auf Halbduplex. Kein Registrar, NAT, Provider, TLS oder SRTP.

USB-JSON, je Zeile ein Objekt, 115200 Baud:

```json
{"id":1,"cmd":"config_set","config":{"duplex_mode":"full"}}
{"id":2,"cmd":"config_set","config":{"aec_enabled":true,"aec_ref_lead_ms":20}}
{"id":3,"cmd":"conference","enabled":true}
{"id":4,"cmd":"conference","enabled":false}
{"id":5,"cmd":"status"}
```

Erste Zeile nur Zentrale, zweite nur sinnvoll an Sprechstellen. Danach jeweils
`reboot`. Weitere Befehle wie V08: hello, config_get, call, hangup, outputs,
time_set, i2c_scan, log_read, corrupt_next. GUI hält gespeicherte Geheimnisse
bei leeren Passwortfeldern bei. Zentralenstatus: duplex_requested/actual,
media_ready, media_epoch, fallback_reason, conference. Stationsstatus: aec_ready,
aec_fault, aec_frames und media_features. Fehlercodes AEC: 1 Init, 2 RX, 3 TX,
4 Referenz, 5 DMA. Ereignisse media_mode, media_fallback, conference_join/leave
werden im SD-Logger erfasst. Keine automatische Sprachaufzeichnung.

RTC und SD/I/O bleiben erhalten: UTC von PC zur Zentralen-PCF85063; alle
Stationen übernehmen die Zeit. Anzeige CET/CEST; bekannte Zeit läuft bei Ausfall
lokal weiter. Ohne gültige Quelle unbekannt. Zeitfehler sperrt keinen Notruf.

## Prüfung

`python tools/run_duplex_tests.py`: native C++-Bibliothek und Python-Tests.
`docker compose -p pico-notruf-v09-test -f docker/compose_v09.yaml up
--build --abort-on-container-exit --exit-code-from tests`: Linux-SIL plus
P100-Rufe über echte UDP-Sockets in getrennten Containern, ohne veröffentlichte Ports.
Diese Prüfung emuliert weder die komplette Firmware noch WLAN/I²S/Touch.

`aec_selftest` baut ein echtes S3-Binary mit demselben AEC-Backend. Espressif
QEMU mit 8 MB Octal-PSRAM startet es, scheitert im Bibliothekscode an
`recip0.s` (`div_rvf_rvf_rvf_728`). Deshalb kein bestandener AEC-Zahlentest
und keine ERLE-Behauptung. Logs und Disassemblierungsbefund liegen unter
`output/virtual_tests_v09/aec`. Am Board sind AEC-Doppelsprechen, Echo,
Referenzlage, Latenz, CPU/Heap, Touch, USB, RTC, SD, WLAN und Versorgung zu prüfen.
