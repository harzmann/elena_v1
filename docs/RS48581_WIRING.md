# RS485-Test: bestehende Zentrale mit RTC und SD, AMOLED-Fahrkorb

**Status: Verdrahtungsentwurf nach Schaltplan- und Quellcodeprüfung; nicht elektrisch erprobt. Keine Firmware geändert oder aufgespielt.**

Der Aufbau verwendet die bisherige **Waveshare ESP32-S3-Touch-LCD-4.3B-Zentrale** und die bisherige **ESP32-S3-Touch-AMOLED-1.32-Fahrkorbsprechstelle**. RTC, SD-Karte, Display und Touch der Zentrale bleiben angeschlossen und aktiv. Das zweite AMOLED-Board wird hierfür nicht benötigt. Dieser Plan ersetzt für den gewünschten Test die Variante mit zwei AMOLED-Boards aus ETHERNET80.

Beide Geräte behalten ihre eigene bisherige Versorgung. Über die Verbindung laufen **A, B und eine Signalmasse**, keine Versorgungsspannung. Eine Signalmasse ist trotz getrennter Versorgung erforderlich; sie ist keine Fernspeisung. Der Entwurf gilt zunächst für einen kurzen Laboraufbau von etwa 1 m mit zwei Teilnehmern, nicht für die spätere Schachtleitung.

## 1. Aufbau

```mermaid
flowchart LR
    H["Hetzner-Pilotzentrale"] <-->|"bisheriger Internetpfad"| Z["4.3B-Zentrale: RTC + SD + Display"]
    Z <-->|"vorhandener Transceiver, A/B + GND"| M["Waveshare RS485 Board 3.3V, SKU 4777"]
    M <-->|"UART1 + Richtung, 3.3V-Logik"| F["AMOLED-Fahrkorb: Audio + Display"]
```

RS485 ersetzt hier nur den lokalen Transport Zentrale–Fahrkorb. Der Internetweg der Zentrale bleibt für einen Vergleich gleich. Die beiden ESP32 bleiben zunächst separat per USB für Diagnose erreichbar. Andere RS485-Teilnehmer und USB-RS485-Sender werden nicht parallel angeschlossen.

## 2. Konkrete Stückliste

| Anzahl | Teil | Festlegung |
|---:|---|---|
| 1 | Bestehende Waveshare ESP32-S3-Touch-LCD-4.3B | Zentrale einschließlich RTC, SD und Display; vorhanden |
| 1 | Bestehende Waveshare ESP32-S3-Touch-AMOLED-1.32 N8R8 | Fahrkorb einschließlich Mikrofon und Lautsprecher; vorhanden |
| 1 | **Waveshare RS485 Board (3.3V), SKU 4777, SP3485** | Exakt die 3,3-V-Ausführung mit VCC/GND/RO/DI/RSE; kein 5-V-MAX485-Modul und kein langsames Automatikmodul |
| 1 | Passendes **SH1.0-12P-Kabel** für AMOLED-J1, offene Enden oder Breakout | Vorhandenes Zubehör nutzbar; mechanische Kodierung und Pin 1 am Board prüfen |
| 1 | Kleine Adapter-/Lochrasterplatine mit Zugentlastung | Modul direkt neben dem Fahrkorbboard; UART-Leitungen möglichst unter 10 cm |
| 1 | 5-poliges Verbindungskabel / passende 2,54-mm-Buchsenkontakte | AMOLED-Breakout zum fünfpoligen Modulanschluss |
| 1 m | RS485-Kabel, z. B. **Belden 9842**, zwei verdrillte Paare, Wellenwiderstand 120 Ω | Ein Paar A/B, beide Adern des zweiten Paares parallel als Signalmasse; Schirm nicht als alleinigen Masseleiter verwenden |
| 2 | **270 Ω, 1 %, 0,25 W** | Einmal A nach Fahrkorb-3,3 V und einmal B nach GND: Bus-Vorspannung an genau einer Stelle |
| 1 | **10 kΩ, 1 %, 0,25 W** | RSE am Fahrkorbmodul nach GND: Sender bei Reset sicher aus |
| 1 | **100 nF, X7R, mindestens 10 V** | Direkt zwischen Modul-VCC und GND |
| 1 | **10 µF, mindestens 6,3 V** | Zusätzlich direkt an der Modulversorgung; Polarität bei Elko beachten |
| 1 | **120 Ω, 1 %, 0,25 W**, Reserve | Nur einsetzen, wenn ein vorgesehener Abschluss tatsächlich fehlt; nicht als dritter Abschluss |
| nach Bedarf | Klemmen/Aderendhülsen passend zum vorhandenen Zentralenstecker und Modul | Keine offenen verdrillten Drahtverbindungen; vorhandene Zentralen-Steckklemme nutzbar |
| 2 | Bisherige USB-Datenkabel und geeignete Versorgungen | Vorhanden; keine Verbindung von VIN, VSYS oder 3,3-V-Versorgungen zwischen den Geräten |
| 1 | Multimeter, vorhanden oder leihweise | Für Masse, Abschlusswiderstand, Versorgung und Bus-Ruhepegel |
| 1 | Oszilloskop mit zwei Kanälen oder Differenztastkopf, leihweise genügt | Für A/B, Flanken und automatische Zentralen-Umschaltung bei der Zielbaudrate; ein Logikanalysator an RO allein reicht dafür nicht |

Kauf- und Bestandspositionen stehen zusätzlich in [RS48581_BOM.csv](RS48581_BOM.csv). Preise und Verfügbarkeit sind nicht festgeschrieben. Ein Ethernet-Switch oder zweites Zentralenboard ist nicht erforderlich.

## 3. Pinbelegung am Fahrkorb

**F-J1** bezeichnet den zwölfpoligen Anschluss am AMOLED-Board. **M-J1** ist der fünfpolige Logikanschluss am zusätzlichen RS485-Modul. Die Zahlen beziehen sich auf die Schaltpläne, nicht auf eine aus Aderfarben vermutete Steckeransicht.

| Funktion | Fahrkorb F-J1 | ESP32-GPIO | Waveshare-RS485-Modul |
|---|---|---:|---|
| UART TX | **11**, U0TXD | **43** | **M-J1/4 DI** |
| UART RX | **12**, U0RXD | **44** | **M-J1/3 RO** |
| Senderichtung / RTS | **6**, GP2 | **2** | **M-J1/5 RSE**, zusätzlich 10 kΩ nach GND |
| Modulversorgung, lokal | **3**, VCC3V3 | – | **M-J1/1 VCC**, nur 3,3 V |
| Lokale Masse | **1**, GND | – | **M-J1/2 GND**, zugleich Signalmasse zum Zentralen-GND |

RSE verbindet am Modul DE und /RE: **LOW = Empfang, HIGH = Senden**. Den 10-kΩ-Pull-down direkt am Modul vorsehen. Nach dem letzten Stopbit und tatsächlichem UART-TX-Ende wieder auf Empfang schalten, nicht schon nach dem Befüllen des Sendepuffers. GPIO0/BOOT und GPIO1 bleiben frei. F-J1/2 ist VSYS und wird nicht verwendet.

Die Beschriftung U0TXD/U0RXD legt nur die herausgeführten GPIOs fest. Für den Test wird **UART1 über die GPIO-Matrix** auf TX43/RX44/RTS2 gelegt; UART0 wird nicht als zusätzlicher Pin-Logger genutzt. USB Serial/JTAG bleibt auf GPIO19/20. Ein externer UART-Adapter darf nicht zugleich auf GPIO43/44 treiben.

## 4. Pinbelegung an der bestehenden Zentrale und Buskabel

Der vorhandene Transceiver wird über die beschrifteten Zentralenklemmen benutzt; es sind keine Lötleitungen an ESP32-Pads erforderlich.

| Verbindung | Zentrale, Stecker **Z-P1** laut Schaltplan | Zusatzmodul am Fahrkorb |
|---|---|---|
| RS485 A / positiv | **P1/10 RS485_TX+** | **A**, nicht nach Schraubklemmenposition raten |
| RS485 B / negativ | **P1/9 RS485_TX−** | **B** |
| Signalmasse | **P1/14 GND**, alternativ ein anderer eindeutig beschrifteter Zentralen-GND | **M-J1/2 GND** |
| Busversorgung | **Keine Verbindung** | Kein VIN, VSYS, VCC oder 3,3 V von der Zentrale |

P1 bezeichnet den gesamten 16-poligen Klemmenblock im Schaltplan. Vor dem Stecken die gedruckten Signalnamen und die Pin-1-Lage am realen Board abgleichen; die obigen Nummern sind keine Zusicherung einer Blickrichtung auf einen abgezogenen Gegenstecker. A/B liegen gemeinsam in einem verdrillten Paar. Die zwei Adern des zweiten Paares bilden gemeinsam die GND-Verbindung. Nicht über Ethernet-/PoE-Buchsen oder eine Telefonanlage anschließen.

**Interne Zentralen-UART-Belegung:** UART1 **TX = GPIO44**, **RX = GPIO43**. Diese Reihenfolge ist gegenüber dem Fahrkorb vertauscht: Der Zentralen-Schaltplan führt GPIO43 zu RS485_RXD und GPIO44 zu RS485_TXD. Es gibt an diesem Anschluss **keinen separaten ESP32-DE-Pin**. UART1 deshalb hier im normalen UART-Betrieb mit externer automatischer Richtung verwenden, keine frei erfundene RTS-Leitung anschließen.

Die gesamte Zuordnung steht in [RS48581_PINOUT.csv](RS48581_PINOUT.csv).

## 5. Abschluss und notwendige Vorspannung

Am Zentralen-Schaltplan schaltet **SW2, Strecke 2–3**, den Widerstand **R15 = 120 Ω** zwischen A1/B1 zu. Die andere Strecke 1–4 gehört zum **CAN-Abschluss** und wird nicht verändert. Nach Beschriftung und Durchgangsmessung einstellen, nicht nach pauschalem „beide Schalter ein“.

Das ausgewählte Fahrkorbmodul hat laut Schaltplan bereits **485.R1 = 120 Ω** zwischen A/B. Beide Enden brauchen jeweils genau einen Abschluss; insgesamt also zwei. Einen zusätzlichen 120-Ω-Widerstand nicht parallel auf ein bereits abgeschlossenes Modul setzen. Bevor die Vorspannung angebracht wird, sind zwischen A/B am unversorgten verbundenen Kabel ungefähr **60 Ω** zu erwarten. Bestückung und eventuelle abweichende Modulrevision durch Messung prüfen.

Die Zentrale verwendet eine Besonderheit: DI ihres Transceivers ist fest LOW; ein Transistor schaltet DE und /RE aus dem TX-Signal. LOW wird aktiv getrieben, HIGH entsteht durch Freigabe der Leitung und Bus-Vorspannung. Die eingebauten **10-kΩ-Pull-up/Pull-down-Widerstände sind mit zwei 120-Ω-Abschlüssen zu schwach**, um allein einen garantierten HIGH-Pegel zu erzeugen. Das ist für diesen Aufbau unmittelbar relevant.

Deshalb genau am Fahrkorbmodul ergänzen:

```text
Fahrkorb 3,3 V ---- 270 Ohm ---- A ================== Zentrale RS485_TX+
                               |                       |
                          120 Ohm                  120 Ohm über SW2/R15
                               |                       |
Fahrkorb GND ------ 270 Ohm ---- B ================== Zentrale RS485_TX-

Fahrkorb GND --------------------------------------- Zentrale GND

Fahrkorb GP2 ------ RSE
                    |
                  10 kOhm
                    |
                   GND
```

Die Widerstände erzeugen bei 3,3 V und idealen zweimal 120 Ω rechnerisch etwa **+0,33 V zwischen A und B** im Ruhezustand; der zusätzliche Vorspannungsstrom beträgt rund 5,5 mA. Das ist eine Auslegung, kein Messergebnis. Die vorhandenen schwachen Zentralenwiderstände und reale Empfänger-/Kabelbelastung sind zusätzlich zu berücksichtigen. Vor Freigabe Ruhepegel positiv und mit Reserve über +0,2 V sowie Flanken und Pegel während beider Senderichtungen prüfen. Die Vorspannung gehört nur an eine Stelle. Kabelbruch/Stromausfall werden weiterhin durch das Protokoll erkannt, nicht durch einen Ruhepegel allein.

## 6. Elektrische Unstimmigkeit im Zentralen-Schaltplan

Der veröffentlichte Schaltplan bezeichnet U7 als **SP3485EN**, verbindet dessen VCC aber mit **5 V**. Das SP3485-Datenblatt spezifiziert den regulären Betrieb bei **3,3 V ±5 %**. Ein absoluter Grenzwert von 6 V ist keine Betriebsfreigabe. Daraus lässt sich ohne Kontrolle des realen Boards weder eine korrekte Bestückung noch ein tatsächlicher Defekt ableiten.

Vor dem ersten Hochgeschwindigkeitstest deshalb reale U7-Beschriftung und Versorgung an U7/C63 prüfen. Falls tatsächlich ein SP3485 an 5 V betrieben wird, muss diese Kombination vor einer Zuverlässigkeitsbewertung technisch geklärt beziehungsweise passend korrigiert werden. Nicht eigenmächtig Leiterbahnen auftrennen oder allein aufgrund der PDF den Bestand umbauen. Auch den zentralen RX-Pegel auf GPIO43 gegen die zulässigen ESP32-Pegel prüfen. Am neu gekauften Fahrkorbmodul ist die Versorgung eindeutig **3,3 V**.

Der gesamte Laborbus ist ohne zusätzliche Isolatoren **nicht galvanisch getrennt**. Der Plan setzt einen gemeinsamen Labor-Massebezug ohne relevante Potentialdifferenz voraus. Ein Aufzugseinbau mit langen Leitungen benötigt eine eigene Schutz-, Erdungs- und gegebenenfalls Isolationsauslegung. Über den Kabelschirm wird hier keine Versorgungs- oder Signalmasse ersetzt; für den kurzen Laborversuch bleibt er isoliert.

## 7. Konfliktprüfung: RTC, SD und Sprache erhalten

| Funktion | Vorhandene Ressourcen | Ergebnis |
|---|---|---|
| Zentralen-RTC PCF85063, Touch und CH422G | I2C GPIO8/9 | Unberührt; RTC weiter lesen und SD-Ereignisse mit RTC-Zeit prüfen |
| Zentralen-SD | SD_MMC CLK12, CMD11, D0=13; bestehende Auswahl über CH422G | Unberührt; Logger weiter aktiv, keine Umstellung auf SPI nötig |
| Zentralen-RGB-Display | Bestehende RGB-Pins und Treiber | Unberührt; keine Pins herauslösen oder Display abstecken |
| Zentralen-RS485 | RX43 / TX44, vorhandener U7 mit automatischer Richtung | Vorgesehene Nutzung, keine zusätzliche DE-Leitung |
| Fahrkorb-Audio | I2S0 GPIO38–42, Codec-I2C47/48, Steuerung16/46/18 | Unberührt; AEC und bisheriges Audioformat beibehalten |
| Fahrkorb-AMOLED und Touch | QSPI10–15, Steuerung8/9, Touch6/7, I2C47/48 | Unberührt; kein SPI-Hostwechsel nötig |
| Fahrkorb-BOOT | GPIO0 | Unberührt; nicht als RSE verwenden |
| USB an beiden Geräten | GPIO19/20 | Unberührt; Diagnose weiter über USB |
| Externe UART-Pins Fahrkorb | GPIO43/44 | Für den Test belegt; dort kein paralleler UART-Adapter |

Diese Prüfung betrifft die Ressourcenbelegung. Sie beweist noch nicht, dass die Task-Last und Puffer unter Sprache fehlerfrei bleiben.

## 8. Erforderliche Firmware und Datenrate

Die aktuelle Firmware überträgt lokal über UDP. **Mit den bestehenden Images entsteht durch die Verdrahtung noch kein RS485-Sprachweg.** Der Firmwaretransport ist ein anschließender Entwicklungsschritt und nicht Bestandteil dieser Stücklistenänderung.

- Bestehendes Paketformat, Authentisierung, Sitzungs-/Neustartkennung, Audio und Sequenznummern beibehalten. Seriellen Rahmen mit eindeutiger Abgrenzung/Länge und Übertragungsfehlererkennung ergänzen; beschädigte Rahmen begrenzt verwerfen und neu synchronisieren.
- UART1 an beiden Seiten, **8N1**, zunächst niedrige Baudrate für Funktionsprüfung, Ziel **1.000.000 Baud** für den PCM-Vergleich. Die zentrale Automatikschaltung und das reale Modul müssen diesen Wert erst bestehen. Die 10-Mbit/s-Angabe des Transceiverchips ist keine Zusicherung für die gesamte Platine.
- Der aktuelle lokale Audiopfad hat 320 16-Bit-Samples je 20 ms, also 640 Audio-Bytes. Mit Epochendaten und bestehender Pakethülle sind es 682 Bytes je Richtung und 20 ms. Für beide Richtungen mit 8N1: **682.000 bit/s** vor serieller Zusatzrahmung und Umschaltpausen. 115.200 oder 460.800 Baud reichen für dieses unveränderte Vollduplex-PCM nicht.
- Bei 1 Mbit/s benötigt ein bisheriges Paket etwa 6,82 ms, beide Richtungen 13,64 ms je 20-ms-Zyklus. Serieller Rahmen, Antwortfenster und Steuerdaten müssen in die verbleibende Zeit passen; tatsächliche Fristüberschreitungen messen. Falls die Hardware 1 Mbit/s nicht zuverlässig schafft, keinen Sprachtest durch stillschweigende Codec- oder Qualitätsänderung beschönigen.
- Die Zentrale vergibt kollisionsfreie Sendefenster; der Fahrkorb sendet nur in seinem Fenster und bleibt nach Neustart zunächst empfangend. Gleichzeitiges Sprechen wird durch kurze wechselnde Datenfenster ermöglicht, nicht durch eine Sprechtaste.
- TX-Ende und Fahrkorb-RSE über den UART-Treiber koordinieren; keine blockierende Warteschleife im Codec-/AEC-Task. Während eigenem Zentralen-TX entstehende RX-Bytes nicht als gültige Gegenstellenantwort auswerten. UART-Overrun, Rahmungsfehler, Prüffehler, Zeitüberschreitungen und Richtungswechsel separat zählen.
- Notrufsteuerung erhält Vorrang vor Diagnosedaten; Audio bekommt feste Fristen. SD, Web und Simulator dürfen den UART-/Audiopfad nicht blockieren. Puffer begrenzen, SRAM-Verbrauch erneut messen; keine unbeschränkten Wiederholungen veralteter Audioframes.
- Transportauswahl explizit konfigurieren. Den alten lokalen UDP-Sprachweg im RS485-Lauf nicht parallel einspeisen; den Internet-Uplink beibehalten. Wiederanlauf und eine mögliche Rückkehr zum WLAN dürfen keine doppelten Audiodaten oder verdeckte Pfadwechsel verursachen.

## 9. Reihenfolge der späteren Inbetriebnahme

1. Reale Board-/Modulrevision, Zentralen-U7 und Versorgung wie oben klären; im unversorgten Zustand Kabel, GND und Abschlüsse prüfen.
2. Modul lokal mit 3,3 V versorgen, Sender deaktiviert lassen; Ruhepegel und gemeinsame Masse prüfen. Versorgung bleibt an beiden Geräten getrennt.
3. Mit separater Testfirmware bidirektionale Muster einschließlich langer 0x00-/0xFF-Folgen, 0x55/0xAA und wechselnder Daten testen. Baudrate schrittweise bis 1 Mbit/s erhöhen. Flanken, Richtung und Fehler messen; in diesem Leitungstest keine Notrufbereitschaft behaupten.
4. Erst bei bestandenem Leitungstest den bestehenden Notruf-/Audiopfad integrieren. RTC-Lesen, SD-Logschreiben, Display, Touch und USB parallel funktional prüfen.
5. Vergleich zuerst lokal ohne Hetzner, anschließend über dieselbe Hetzner-Pilotzentrale und denselben Internetzugang wie beim WLAN-Referenzlauf. WLAN-Uplink bleibt als eigener möglicher Fehlerort getrennt auswertbar.
6. Jeweils mindestens 30 Minuten zum Einstieg, danach mindestens 2 Stunden bidirektionale Sprache mit SD und RTC aktiv. SRAM, Reservierungsfehler, UART-Fehler, fehlende/verspätete Audioframes und Wiedergabe-Unter-/Überläufe zählen. Dauer allein ist keine Serienfreigabe.
7. Geplante Teststörungen: Fahrkorb- und Zentralenneustart getrennt, Kabelunterbrechung/-wiederanschluss, kontrollierte Verzögerungen und fehlende Sendefenster. Jede Störung muss erkannt werden; eine Unterbrechung darf nicht als erfolgreicher Sprachbetrieb erscheinen. Anschließend erneuter Notrufaufbau und Sprache prüfen.
8. Abschließend akustischer Vergleich mit dem Headset: Satzanfänge, beide Richtungen und gleichzeitiges Sprechen. Elektrisch fehlerfreie Frames allein beweisen keine lückenfreie Wiedergabe.

Die spätere Fernspeisung über dasselbe Adernpaar ist ein eigenes Hardwareprojekt. Dieser Versuch enthält keine Power-over-Bus-Bauteile und belegt weder deren Funktion noch die Eignung für lange Fahrkorbleitungen.

## Quellen

- [Waveshare 4.3B-Schaltplan: P1, U7, R15/SW2 und GPIO-Tabelle](https://files.waveshare.com/wiki/ESP32-S3-Touch-LCD-4.3B/ESP32-S3-Touch-LCD-4.3B-Sch.pdf).
- [Waveshare AMOLED-1.32-Schaltplan: J1, Audio und Display](https://files.waveshare.com/wiki/ESP32-S3-Touch-AMOLED-1.32/ESP32-S3-Touch-AMOLED-1.32-Schematic.pdf).
- [Exaktes Zusatzmodul: Waveshare RS485 Board (3.3V), SKU 4777](https://www.waveshare.com/product/rs485-board-3.3v.htm), [Modul-Schaltplan](https://files.waveshare.com/upload/b/bf/RS485-Board-Schematic.pdf) und [Handbuch](https://files.waveshare.com/upload/9/95/RS485-Board-UserManual.pdf).
- [SP3485-Datenblatt: Betriebsversorgung, Empfängerschwelle und Timing](https://files.waveshare.com/upload/2/25/MaxLinear-SP3485.pdf).
- [Belden 9842: zwei Paare, 120-Ω-RS485-Kabel](https://www.belden.com/products/cpr-euroclass/cpr-copper/9842).
- Lokale Firmware: `firmware/include/touch_hardware.h`, `touch_board.h`, `audio_duplex09.h`, `station_link.h` und `lab_core.h`. Dort wurden die RTC-/SD-Pins, Audiobelegung und aktuelle Paketgröße geprüft; eine vorhandene UART1-Nutzung wurde in `firmware/src` und `firmware/include` nicht gefunden.
