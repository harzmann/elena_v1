# Notruf-Labor V0.8.2 - Touch-Versuchsträger, Service und gemeinsame Zeit

## Verbindungsarten seit 0.8.2

FAHRKORB: Notruf über Zentrale und P100 zum Windows-PC. MASCHINENRAUM:
Techniker-Service direkt zum Fahrkorb, über die Zentrale vermittelt, ohne
PC/SIP/P100. Maschinenraum FAHRKORB ANRUFEN 2 s halten, danach SPRECHEN HALTEN
zum Senden und loslassen zum Hören. Beenden am Maschinenraum oder Zentrale.
Fahrkorb-Notruf bleibt auch im Service bedienbar und beendet den Servicekanal.
Keine automatische Dreierkonferenz im aktuellen Halbduplex-Stand.

Steuerflags im vorhandenen CONTROL-Byte: 0x10 SERVICE, 0x20 TECH_TALK,
0x40 SERVICE_READY, 0x80 BUSY. ACTIVE (0x01) gilt für beide Servicepartner;
das historische PC_TALK-Bit (0x02) bedeutet dabei Empfänger/Audioausgabe.
Bei Techniker-Sprechen empfängt Fahrkorb, sonst Maschinenraum. HMAC-,
Session- und Sequenzprüfung bleiben vor allen Aktionen erhalten.

Heartbeat bleibt 8 Bytes. Byte 4: Bit 0 Touch gedrückt, Bit 1 Service-PTT,
Bit 2 Service-Beenden-Anforderung, Bit 7 neue Service-Fähigkeit. Der
Ruf-Anforderungszähler quittiert auch Beenden zuverlässig. Während Service
100-ms-Heartbeat statt 1 s; Touch-/PTT-Änderungen werden sofort übertragen.
Beide Teilnehmer müssen neue Service-Fähigkeit und Audio-Bereitschaft melden.
Alle drei Boards gemeinsam aktualisieren. Unveränderte PCM16/16-kHz-Frames
werden nur in die freigegebene Richtung vermittelt; kein Mixen mit P100.

Teilnehmer-/Steuerungsausfall nach etwa 1,5 s beendet Service, ebenso die
konfigurierte max_call_s-Dauer (Standard 180 s) oder manueller Abbruch.
Keine automatische Wiederaufnahme. Neue Service-Verbindung bei belegtem
P100-Ruf oder vorgemerktem P100-Test wird abgelehnt. Selbsttests, die erst
während Service angefordert werden, warten bis zum Ende. Die Zeitverteilung
funktioniert weiterhin unabhängig vom gewählten Sprachweg.

Zentrale: Touch Service Fahrkorb starten / Service beenden; USB call mit
type=1, station=2 startet lokalen Service. USB hangup beendet Service oder
Notruf. P100-PC-Steuerung darf im neuen Firmwareprofil nur Fahrkorb wählen;
die frühere PC-Umschaltung auf Maschinenraum ist entfallen. Der Empfänger
bewahrt zur Prüfung älterer Sender die alte Stations-Metadatenannahme.

USB-Status zentral: service.active, service.technician_talking, service.ready.
Stationen: service_active, service_ready, technician_talking. Logger:
service_start und service_end mit Grund. Konfigurationsänderungen sind auch
während Service gesperrt.

Vollduplex/AEC und Docker-Testumfang: VOLLDUPLEX_UND_VIRTUELLE_TESTS.md.

Stand: 12.12.2026. Zentrale: Waveshare ESP32-S3-Touch-LCD-4.3B (16 MB Flash).
Fahrkorb und Maschinenraum: je ESP32-S3-Touch-AMOLED-1.32 (8 MB Flash).
Die V0.7-Einzelmodulverdrahtung gilt für diese Boards nicht.

## Firmware und Flashen

PlatformIO-Profile: `zentrale_43b`, `fahrkorb_132`, `maschinenraum_132`.
Boardprofile N16R8 bzw. N8R8, espressif32 6.12.0, Arduino-ESP32 2.0.17,
IDF 4.4.7, Arduino_GFX 1.5.0, ArduinoJson 6.21.5. Je Rolle eigener Bootloader
und eigene Firmware: 0x0 bootloader.bin, 0x8000 partitions.bin,
0x10000 firmware.bin. Flashgröße Zentrale 16 MB, Sprechstellen 8 MB.
USB-Tool verwendet diese Profile. Kein vollständiges Löschen des NVS.
V0.8 verwendet einen eigenen Konfigurations-Namespace `notruf-v08`.

## Gemeinsame Zeit

Die Zentrale liest jede Sekunde die PCF85063 über I²C (0x51). Oszillator-
Stoppbit, falscher Betriebsmodus, ungültiges BCD oder Kalenderdatum machen
die Zeit ungültig. Bereich 2020-2099, eigene unsigned-UTC-Kalenderumrechnung
auch nach 2038 mit dem älteren SDK. Die RTC enthält stets UTC.

`RTC setzen` im Windows-Tool sendet die aktuelle PC-Zeit als Unixsekunden über
USB an die Zentrale. Die GUI verändert weder Windows-Uhr noch Firmennetz.
Die Zentrale sendet UTC mindestens einmal je Sekunde im authentifizierten
CONTROL-Rahmen an beide Sprechstellen; zusätzlich bei Status-/Rufwechseln und
als Antwort auf Heartbeats. Keine zusätzlichen Leitungen und kein NTP-Zugang.

CONTROL-Nutzdaten (Netzwerkbytefolge): Byte 0 Ruf-Flags, Byte 1-4 quittierte
Ruf-Anforderungsnummer, Byte 5-8 UTC als uint32. Insgesamt 9 Bytes. UTC 0
bedeutet ungültige Zentralenzeit. HMAC-, Quell-IP-, Boot-, Session- und
Sequenzprüfung finden vor der Zeitauswertung statt. Ältere 5-Byte-Rahmen
steuern weiterhin den Ruf, markieren jedoch keine Uhrzeit als synchronisiert.

| USB time_state | Anzeige | Verhalten |
|---|---|---|
| synchronized | Zeit: synchron | gültige Zeit übernommen, Verbindung aktiv, letzte gültige Synchronisation jünger als 10 s |
| holdover | Zeit: lokal / nicht synchron | letzte Zeit lokal weitergezählt; keine Verbindung, Zeitquelle ungültig oder Synchronisation zu alt |
| unknown | Uhrzeit unbekannt / Zeit: unbekannt | seit diesem Neustart keine gültige Zeit übernommen |

Ungültige Zeitwerte löschen eine bekannte Zeit nicht, entziehen ihr aber
sofort den Synchronstatus. Ohne erhaltene Zeit bleibt der Wert 0. Neustart
der Sprechstelle verliert lokale Zeit. Wiederverbindung synchronisiert erneut.
WLAN-Verlust wird unmittelbar, fehlende CONTROL-Pakete spätestens nach 5 s als
Verbindungsverlust behandelt. Eine bekannte Zeit läuft mit dem lokalen MCU-Takt
weiter; Drift ist möglich. Der 32-Bit-millis-Überlauf nach ca. 49,7 Tagen wird
bei regelmäßiger Abfrage berücksichtigt. Synchronalter sättigt bei UINT32_MAX.

Anzeige: deutsche Ortszeit, CET im Winter / CEST im Sommer, Umschaltung letzter
Sonntag März/Oktober um 01:00 UTC. Hinterlegte Regel, kein automatisch
aktualisiertes Zeitzonenpaket. RTC, Übertragung und CSV bleiben UTC. Auflösung
eine Sekunde plus Übertragungs-/Tasklatenz, keine Präzisionszeitverteilung.
Wandzeit darf bei Korrektur springen. Ruf-, Timeout- und Haltezeitsteuerung
verwenden monotone Laufzeit. Unbekannte Uhrzeit sperrt keinen Notruf.

Stations-USB `status`: `epoch_utc`, `time_synced`, `time_state`,
`time_source=central_rtc`, `time_sync_age_ms` (null bei unbekannter Zeit).
Zentrale: `time_source=PCF85063`, `time_state=rtc_valid/unknown`,
`hardware.rtc` und `hardware.epoch_utc` (0 bei ungültiger Zeit).

## Verbindung und P100-Laborprofil

Ports und SIP/RTP-/P100-Profil gegenüber V0.7 unverändert: Zentrale SIP 5070 /
RTP 40000, PC SIP 5080 / RTP 41000, Stations-UDP 42000. WPA2-Personal / 2,4 GHz
und zusätzlicher gemeinsamer 64-Hex-Verbundschlüssel. SIP-Direktruf ohne
Registrar, PCMA/8 kHz/20 ms; zwischen Boards PCM16/16 kHz.
Vollständiges Laborprofil: `SOFTWARE_V07.md`, Abschnitte Ports, Ruf und Sprache,
Stationsverbindung. Deren alte Hardware-, LCD-/I/O-Pins und 8/8-Ausgangsmasken
gelten hier nicht. Keine pauschale Kompatibilitätszusage für fremde Leitstellen.

Touch-Notruf: 2 Sekunden im Rufbereich halten; frühes Loslassen/Verlassen
bricht ab; erneute Auslösung erst nach Loslassen. Station muss konfiguriert,
verbunden und audiofähig sein. Halbduplex ohne AEC: PC-Taste gedrückt = PC
spricht, losgelassen = Station spricht.

## Board-Hardware und I/O

Zentrale: RGB-LCD/GT911, I²C SDA8/SCL9, PCF85063, CH422G, SD_MMC 1-Bit
CLK12/CMD11/D0=13. CH422G IO0/IO5 lesen DI0/DI1, OC0/OC1 steuern DO0/DO1
aktiv-low. Gemeinsame IO-Richtung wird beim Abfragen kurz umgeschaltet und
danach wiederhergestellt; Ausgangslatches bleiben erhalten.

Sprechstelle: CO5300-QSPI, CST820 auf 0x15, ES8311 auf 0x18. I²C SDA47/SCL48.
I²S0 Master, MCLK38/BCLK39/WS41/TX42/RX40, 16 kHz, Stereo-32-Bit-Slots.
Codec EN16, Amp EN46, Powerlatch18. Externer Lautsprecher am MX1.25-2-Pin-
Lautsprecherausgang; beide Lautsprecheradern getrennt von GND.
Touch-Korrektur: Bits 1=XY tauschen, 2=X spiegeln, 4=Y spiegeln;
Standard Zentrale 0, Sprechstellen 6, Auswahl 0..7 über USB.

T1 DI0 gegen GND, T2 DI1 gegen GND, DI COM offen. DO-Ausgänge senken Strom:
+12 V -> 4,7 kOhm / 0,25 W -> LED-Anode -> LED-Kathode -> DO0 bzw. DO1.
Gemeinsamer Minuspol an GND. Zwei Eingänge: offen FF, T1 FE, T2 FD, beide FC.
Ausgangsmaske 0..3. Spiegelmodus folgt Tastern; manuell deaktiviert Spiegeln.

## USB-Kommandos und Logger

Ein JSON-Objekt pro Zeile, 115200 Baud USB-CDC, eindeutige `id`, Antwort mit
gleicher `id` und `ok`. `hello`, `config_get`, `config_set`, `reboot`, `status`
wie bisher. `time_set`, `outputs`, `i2c_scan`, `log_read` an der Zentrale.

```json
{"id":1,"cmd":"time_set","epoch_utc":1797073200}
{"id":2,"cmd":"status"}
{"id":3,"cmd":"outputs","mask":3}
{"id":4,"cmd":"outputs","mirror":true}
```

Zeitbeispiel nicht fest übernehmen; die GUI verwendet aktuelle PC-Zeit.
`time_set`-Fehler bzw. `hardware.rtc=false` beheben, bevor Zeitstempel bewertet
werden. Keine Zeitsetzung direkt an Sprechstellen nötig.
SD CSV: epoch_utc;boot_id;uptime_ms;event;detail. Unbekannte Zentralenzeit = 0.
Rotation bei 8 MiB auf events.1.csv, GUI exportiert aktuelle events.csv.
Sprechstellen besitzen keinen eigenen SD-Logger. PC-JSONL nutzt PC-Zeit.

## Reproduktion und Prüfung

`python tools/run_touch_tests.py`: tatsächlicher portabler C++-Kern und
PC-Simulator, Uhr-/Kalendertests, Ausfall/Neustart/CONTROL-Decoder.
`python tools/build_touch_release.py`: drei Firmwareprofile und Windows-EXE.
`python tools/render_touch_ui.py`: Vorschauen aus echten Firmware-
Zeichenfunktionen; Bildnachweis enthält Quellhash. Keine Hardware-Screenshots.
Physische Flash-/Touch-/RTC-/SD-/Audio- und Netztests bleiben erforderlich.

Hersteller: https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B und
https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.32
