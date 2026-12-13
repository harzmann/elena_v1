# Vollduplex und virtuelle Tests - Stand 0.8.2

## Aktueller implementierter Stand

Der Fahrkorb löst den P100-Notruf zum PC aus. Der Maschinenraum ist die lokale
Techniker-Sprechstelle zum Fahrkorb. Die Zentrale vermittelt deren PCM-Sprache
ohne PC/SIP/P100. Halbduplex: Maschinenraum hält SPRECHEN zum Senden und lässt
zum Hören los. Beenden am Maschinenraum oder an der Zentrale. Notruf vom
Fahrkorb beendet den lokalen Servicekanal und hat Vorrang. Kein automatischer
Beitritt des Maschinenraums zu einem Notrufgespräch.

## Mögliches Vollduplex-Serien-/Folgekonzept (noch nicht implementiert)

Die vorhandene ES8311-/I²S-Hardware kann parallel aufnehmen und wiedergeben.
Für eine freisprechende Dreierkonferenz müssen zusätzlich erfüllt werden:

| Empfänger | Sendemischung der Zentrale |
|---|---|
| Fahrkorb | Maschinenraum + Notrufzentrale |
| Maschinenraum | Fahrkorb + Notrufzentrale |
| Notrufzentrale | Fahrkorb + Maschinenraum |

Dies ist Mix-minus: Kein Teilnehmer erhält sein eigenes Mikrofon zurück.
Pro Station ist AEC mit dem tatsächlich abgespielten Signal als Referenz nötig;
auch Jitterpuffer, DAC-Pegel, Echoverzögerung, Clipping und Doppelsprechen
müssen berücksichtigt werden. Ein digitaler Mischer allein verhindert keine
akustische Rückkopplung. Der PC verwendet vorzugsweise ein Headset.

P100-Telegramm und Quittung laufen zunächst im isolierten Protokollpfad.
Erst nach positiver Quittung wird der Sprach-/Konferenzpfad freigegeben.
Der Techniker tritt ausdrücklich bei. Notrufpriorität und Fehlermeldungen
müssen bei Beitritt/Verlassen und Verbindungsfehlern erhalten bleiben.

Espressif ESP-SR bietet dafür AEC/AFE-Bausteine. Die zum Recherchezeitpunkt
aktuelle ESP-SR-Version 2.6.2 verlangt ESP-IDF >=5.0. Unser festgeschriebener
Versuch läuft Arduino-ESP32 2.0.17 / IDF 4.4.7. Für diese aktuelle AEC-Basis
ist daher eine SDK-/Treiberumstellung samt CPU-/Speicher- und Akustiktest zu
planen. Dieses Paket enthält weder diese Migration noch eine freigegebene AEC.

## Was lässt sich virtuell prüfen?

| Testart | Leistet | Leistet nicht |
|---|---|---|
| ESP32-S3-Firmware-Build | Übersetzung, Linken, Flashprofil | Ausführung auf Xtensa oder Hardware |
| Windows-Nativtests | Tatsächlicher portabler C++-Kern mit Python-Simulator | FreeRTOS, Wi-Fi-Treiber, Boardperipherie |
| Docker-SIL | Derselbe C++-Kern unter Linux; echte SIP/RTP/DTMF-Pakete zwischen Containern | ESP32-CPU-/Peripherieemulation, Boardlatenz, Lautsprecher-Akustik |
| QEMU für ESP32-S3 | CPU und ausgewählte Peripherie | Laut aktueller Übersicht kein Wi-Fi/I²C/I²S/USB; keine komplette Waveshare-Boardemulation |
| Wokwi ESP32-S3 | Viele MCU-/Wi-Fi-/I²C-Funktionen | Laut Funktionsübersicht kein S3-I²S; keine vollständige Audioprüfung dieser Boards |
| Reale Boards | GPIO/RTC/SD, Touch, USB, WLAN, Codec, Verstärker, Akustik | Muss zusätzlich zur SIL-Prüfung durchgeführt werden |

## Docker-Test wiederholen

Docker Desktop mit Linux-Engine verwenden. Keine veröffentlichten Ports,
keine Änderung von Firewall/AP, keine Cloud-Simulation und kein Upload der
Firmware an einen Emulatoranbieter. Beim Build werden Python-/Debian-Pakete
heruntergeladen. Laufzeitkommunikation bleibt im privaten Docker-Netz.

```powershell
docker compose -p pico-notruf-v082-test -f docker/compose.yaml build simulator
docker compose -p pico-notruf-v082-test -f docker/compose.yaml up --abort-on-container-exit --exit-code-from tests
docker compose -p pico-notruf-v082-test -f docker/compose.yaml cp tests:/lab/reports/. output/virtual_tests_v082/tests
docker compose -p pico-notruf-v082-test -f docker/compose.yaml cp simulator:/lab/reports/. output/virtual_tests_v082/simulator
docker compose -p pico-notruf-v082-test -f docker/compose.yaml down
```

Zwei Container: `simulator` führt den echten Python-P100-Empfänger ohne GUI aus.
`tests` übersetzt den portablen Firmwarekern als Linux-Bibliothek, führt die
Hosttests aus und sendet P100-Typ 1/2/3 über echtes UDP zum anderen Container.
Für den lokalen Service werden die tatsächliche C++-Richtungssteuerung,
unveränderte PCM-Weiterleitung, Notrufpriorität und Abbruchfälle geprüft.
Zeitübernahme/Wiederanlauf werden mit zwei separaten Stations-Uhrzuständen
getestet. Das sind keine drei virtuellen ESP32, und nicht die vollständige
main.cpp einschließlich Treiber-/FreeRTOS-Ablaufsteuerung.

Ein bestandener Test weist ausdrücklich keine funktionierende AEC,
WLAN-Funkreichweite oder akustische Qualität nach. Ausführungsberichte stehen
unter output/virtual_tests_v082; Versions-/Imageinformationen zur Reproduktion
werden mitgeliefert. Im Repository liegen die Docker-Definitionen unter docker/.

## Nachgeschlagene Primärquellen (12.12.2026)

- ESP-SR AFE/AEC: https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/audio_front_end/README.html
- ESP-SR SDK-Anforderung: https://github.com/espressif/esp-sr/blob/master/idf_component.yml
- Espressif QEMU Funktionsmatrix: https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/README.md
- Wokwi S3 Funktionsmatrix: https://docs.wokwi.com/guides/esp32
