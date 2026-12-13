# Software V0.7 – technischer Stand

## Ports und Profil

| Richtung | Transport | Standard |
|---|---|---|
| Zentrale ↔ PC, SIP | UDP | 5070 ↔ 5080 |
| Zentrale ↔ PC, RTP/PCMA | UDP | 40000 ↔ 41000 |
| Zentrale ↔ jede Sprechstelle | UDP, authentifiziert | 42000 |
| PC ↔ einzelner ESP32 | native USB-CDC | COM, 115200 |

Die Firmware nutzt je einen RTP-Port innerhalb der in V0.7 vorgesehenen Bereiche; keine automatische Bereichswahl. Gegenseitige Erreichbarkeit im Firmennetz ist erforderlich. Das Tool verändert keine Firewall-/AP-Einstellungen.

## Ruf und Sprache

SIP-Direktruf ohne Registrar: INVITE/100/200/ACK, danach RTP/AVP Payload Type 8. OPTIONS prüft die Software-Erreichbarkeit, BYE beendet den Dialog; UDP-Wiederholungen für die wesentlichen Transaktionen. CANCEL/200-Rennen werden mit ACK/BYE behandelt. Unterstützt wird nur dieses direkte Laborprofil, kein vollständiger SIP-Stack.

Der Simulator beginnt nach ACK mit D. Ein P100-Telegramm enthält Typ, Längennibble, 0–15 Datennibbles und zwei Summennibbles. A quittiert; C fordert Wiederholung. Nibblewerte 14/15 entsprechen DTMF */#, nicht E/F. Steuertöne im Nutzdaten-/Prüfsummenfeld werden anhand der Länge als Daten behandelt. Typ 1/3 tragen eine achtstellige ID; Typ 2 zusätzlich einen dreistelligen Fehlercode. Unbekannte numerische Fehlercodes werden als Daten ausgewiesen.

Standard Ton/Pause 100/100 ms; über USB 60–140 ms in 10-ms-Schritten. Startwartezeit 8 s, Quittungswartezeit 3,5 s, maximal drei Telegrammversuche pro Ruf. Höchstens zwei vollständige Rufversuche mit 5 s Abstand. Standard maximale Sprachphase 180 s. Typ 2/3 legen nach erfolgreicher Quittung auf. Zwei gleichzeitige Anfragen werden gehalten; im freien Zustand hat Fahrkorb Vorrang vor Maschinenraum, dann folgt ein Systemtest.

`X-Notruf-Station` im INVITE kennzeichnet für den eigenen Simulator die auslösende Sprechstelle. Dies ist eine Laborerweiterung, kein P100-Feld. Im Sprachdialog sendet der PC SIP INFO `application/x-notruf-control` mit `{"talk":true,"station":1}`. Der Talk-Zustand wird einmal pro Sekunde erneuert, verfällt an der Zentrale nach 2,5 s. Während PC spricht, wird der Stations-Rückkanal unterdrückt. Eine AEC ist nicht implementiert.

## Stationsverbindung

Eigener, versionierter UDP-Rahmen: Magic N7A1, Version/Typ/Rolle, Bootkennung, Sitzungskennung, Sequenznummer, Nutzdatenlänge und 16-Byte-HMAC-Tag. Integer im Netzwerkformat. 32-Byte-Schlüssel (64 Hex-Zeichen) über USB auf alle drei Geräte provisionieren. HELLO/WELCOME handelt eine zufällige Sitzungskennung aus. Danach werden passende Sender-, Sitzungs- und fortschreitende Sequenznummern verlangt. Heartbeat und Taster-Anforderungszähler werden einmal pro Sekunde übertragen; Offline nach 5 s. AUDIO enthält 320 vorzeichenbehaftete 16-Bit-PCM-Werte in Big-Endian, 16 kHz / 20 ms.

## USB-API (JSON pro Zeile)

Jede Anfrage enthält eine positive eindeutige `id`; Antworten wiederholen die ID und enthalten `ok`. Der Client sendet jeweils nur eine Anfrage, bevor er die Antwort abwartet. Einstellungen gelten erst nach Neustart. Keine Anfrage oder Antwort mit Geheimnissen ins Testprotokoll schreiben.

```json
{"id":1,"cmd":"hello"}
{"id":2,"cmd":"config_get"}
{"id":3,"cmd":"config_set","config":{"pc_ip":"192.168.10.50","p100_id":"12345678"}}
{"id":4,"cmd":"reboot"}
{"id":5,"cmd":"status"}
{"id":6,"cmd":"i2c_scan"}
{"id":7,"cmd":"time_set","epoch_utc":1797033600}
{"id":8,"cmd":"outputs","mask":129}
{"id":9,"cmd":"outputs","mirror":true}
{"id":10,"cmd":"call","station":1,"type":1}
{"id":11,"cmd":"call","station":0,"type":3}
{"id":12,"cmd":"call","station":0,"type":2,"failure_code":"200"}
{"id":13,"cmd":"corrupt_next"}
{"id":14,"cmd":"hangup"}
{"id":15,"cmd":"log_read","offset":0,"limit":1024}
```

Die Beispiel-IP und Uhrzeit sind keine Vorgabe für das Firmennetz. GUI „RTC setzen“ verwendet die aktuelle PC-Zeit in UTC. Rollen sind durch die Firmware festgelegt. `config_get` liefert statt Schlüsseln `wifi_password_set`/`link_key_set`. Ausgelassene Geheimnisfelder werden beibehalten; eine erneute Konfiguration benötigt zum Ändern den ursprünglichen Wert nicht. Während eines Gesprächs wird `config_set` abgelehnt.

`log_read` liefert `data_b64`, `total`, `next_offset`, `eof`; Limit maximal 1024 Bytes. Export bezieht sich auf die aktuelle events.csv. CSV-Spalten: epoch_utc;boot_id;uptime_ms;event;detail. Rotation bei 8 MiB auf events.1.csv; aktuelle Datei per USB exportierbar. Fehlende/volle/defekte SD darf den Netzwerk-/Audiotask nicht blockieren. Vollständigkeit nach Stromunterbrechung ist im Labor ohne USV nicht garantiert.

## Hardwarekonfiguration

- Zentrale I²C0 SDA7/SCL8 → DS3231 0x68 und MCP23017 0x20, 3,3 V.
- LCD I²C1 SDA9/SCL10 → bidirektionaler Wandler → 5-V-LCD 0x27. Übliche PCF8574-Belegung RS=P0, RW=P1, E=P2, BL=P3, D4–D7=P4–P7. Abweichender Backpack benötigt Treiberanpassung.
- SD SPI SCK14/MOSI15/MISO16/CS17; vorhandenes Tiny-Modul elektrisch prüfen.
- Station I²S BCLK4/WS5/TX6/RX18. TX I²S0 Master, RX I²S1 Slave, 16 kHz / Stereo-32-Bit-Slots; Mikrofonslot 0 voreingestellt, 1 per Konfiguration testbar. Beide Ausgabeslots gleich. Amp SD15, Taster16, gelb17, grün21.
- MCP-Taster GPA0–6 + GPB0; LED-Ausgänge GPA7 + GPB1–7. IODIRA=0x7F, IODIRB=0x01. Input aktiv-low, LED aktiv-high.

## Grundlagen

- [2N P100-Beschreibung](https://www.2n.com/pl-PL/faqs/Functionality-of-the-P100-Protocol-in-2N-Lift-Products-kA05x000000XjzICAS): Daten-/Tonformat; zusätzliche Timing- und Startregeln hier als eigenes Laborprofil gekennzeichnet.
- [RFC 3261](https://www.rfc-editor.org/rfc/rfc3261): SIP-Dialoge und UDP-Transaktionen.
- [RFC 3550](https://www.rfc-editor.org/rfc/rfc3550), [RFC 3551](https://www.rfc-editor.org/rfc/rfc3551): RTP und PCMA.
- [Espressif I²S / IDF 4.4.7](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/i2s.html).
- [PlatformIO espressif32 6.12.0](https://github.com/platformio/platform-espressif32/releases/tag/v6.12.0), Arduino-ESP32 2.0.17 / IDF 4.4.7; bewusst festgeschrieben für diesen reproduzierbaren Laborstand, keine Aussage „neuester SDK“.

Der Prüfbericht unterscheidet Host-/Netzwerktests, Buildprüfungen und noch ausstehende Hardwareprüfungen. Kein Nachweis einer EN-81-28-konformen oder serienfreigegebenen Notrufanlage.
