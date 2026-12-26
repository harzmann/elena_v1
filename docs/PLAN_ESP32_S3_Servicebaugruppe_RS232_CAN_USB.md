# Plan: ESP32-S3-Servicebaugruppe für das ELENA Simulation Lab

Version 0.1 · 16. Dezember 2026 · Copyright © 2026 Jörg Harzmann.

Status: Entwicklungs- und Beschaffungsplan. Noch keine implementierte Firmware,
fertige Leiterplatte oder hardwareseitig abgenommene Servicebaugruppe.

Projektbezug: [Pi-Sniffer-Integration](PLAN_Sniffer_Integration_Pi_Simulation_Lab.md),
[RS232-Abgriff und Parametererkennung](ANLEITUNG_RS232_Abgriff_und_Parametererkennung.md),
[eigenständiges Servicegerät](PLAN_Servicegeraet_ESP32_S3_CAN.md).

## 1. Entscheidung

Eine **ESP32-S3-DevKitC-1-N16R8-Baugruppe mit eigener Schnittstellenplatine**
ersetzt die beiden FTDI-Empfänger. Sie erfasst gleichzeitig die zwei
Datenrichtungen einer RS232-Verbindung und einen klassischen CAN-Bus. Eine
native USB-Verbindung führt zum Raspberry Pi 1 B. Webbedienung, Protokolldecoder,
Langzeitspeicherung und die vorhandenen 16 Simulationen bleiben auf dem Pi.

Die Schnittstellenplatine erhält einen hochohmigen RS232-Messeingang mit eigener
Isolation sowie einen davon unabhängig isolierten CAN-Anschluss. Ein
MAX3232-Standardmodul ersetzt den hochohmigen Eingang nicht: Konventionelle
RS232-Empfänger haben eine Eingangsimpedanz von 3–7 kΩ und belasten die vorhandene
Verbindung zusätzlich. [TI: RS232-Eingangsbelastung](https://www.ti.com/lit/an/snla037b/snla037b.pdf)

Der Pi benötigt damit einen USB-Port für diese Baugruppe und einen für den
vorhandenen BIGtec-RT3070-WLAN-Stick. Der vorhandene Hub bleibt bei Bedarf für
Stromversorgung oder weitere Geräte nutzbar. Ob direkter Betrieb ohne Hub
zuverlässig ist, entscheidet die Strommessung am konkreten Pi-1-B-Board.

**Beschaffungsgrenze:** Amazon-Bezugsansätze stehen in Abschnitt 10. Für die
hochohmige, isolierte RS232-Eingangsstufe konnte kein ausreichend dokumentiertes
Amazon-Fertigmodul bestätigt werden. Der Plan ist deshalb keine vollständig
verifizierte Amazon-Einkaufsliste für einen sofort zusammensteckbaren Aufbau.
Die Eingangsplatine muss entwickelt und vorzugsweise fertig bestückt bezogen
werden. Außenanschlüsse können anschließend lötfrei gesteckt/geschraubt werden.

## 2. Prüfung des verlinkten ESP32-C3-Boards

Prüfgegenstand: [Amazon B0FX4RKL18](https://www.amazon.de/dp/B0FX4RKL18).
Der Nutzer hat den Chip als **ESP32-C3** bestätigt. Die konkrete Amazon-Seite
war nicht zuverlässig abrufbar; Boardrevision, Schaltplan, zugängliche GPIOs
und die tatsächliche USB-Verdrahtung sind daher nicht bestätigt.

| Gesichtspunkt | Bewertung |
|---|---|
| Zwei serielle Empfangsrichtungen | Der C3 besitzt zwei UARTs; prinzipiell möglich, wenn Pins und Debugbelegung passen |
| Klassisches CAN | TWAI ist vorhanden; externer Transceiver bleibt erforderlich |
| USB zum Pi | USB Serial/JTAG stellt CDC-ACM bereit; darüber ist auch ein eigener binärer Datenstrom möglich, sofern der Anschluss nativ verbunden ist |
| Frei gestaltbare USB-Geräteklassen | Kein allgemeiner USB-OTG-Gerätecontroller wie beim S3; kein gleichwertiger Ersatz für die hier geplante TinyUSB-Architektur |
| Reserven und Boardbelegung | Weniger Rechen-/Speicherreserven; eventuell durch OLED belegte Pins sind am konkreten Board zu prüfen |
| Galvanische Trennung und RS232-Pegel | Erfordern bei beiden Chips zusätzliche Hardware |

**Ergebnis:** Für einen reduzierten Versuch grundsätzlich denkbar, für die hier
beschriebene vollständige Servicebaugruppe **nicht als Referenz empfohlen**.
Es ist weder CAN-los noch USB-los. Die Empfehlung für den S3 beruht auf
USB-Flexibilität, Ressourcen und Erweiterbarkeit, nicht auf einem generellen
Unvermögen des C3. [Espressif: ESP32-C3-Datenblatt](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf)

Als Referenz dient das **ESP32-S3-DevKitC-1 mit N16R8-Modul**, also 16 MB Flash
und 8 MB PSRAM. Der S3 bietet drei UARTs, natives USB-OTG und einen TWAI-Controller.
Die genaue DevKit-Nachbauvariante muss zum Anschlussplan passen.
[S3-Datenblatt](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf),
[DevKitC-1-Dokumentation](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html)

## 3. Aufbau und galvanische Bereiche

```text
 Android / Notebook
        │ WLAN zum BIGtec RT3070 oder vorhandenes LAN
        ▼
 Raspberry Pi 1 B: ELENA Simulation Lab + Sniffer + SD-Logs
        │ ein USB-Datenkabel, native USB-Buchse des S3
        ▼
 Bereich A: ESP32-S3 + USB_GND + lokale Bedienung
        │                                  │
 ADuM1400, nur Feld → S3            ISO1050, RX und gesperrter TX
        │                                  │
 Bereich B: RS232_GND               Bereich C: CAN_GND
 eigene isolierte 3,3 V             eigene isolierte 5 V
 hochohmiger 2-Kanal-Empfänger       CAN_H / CAN_L / CAN_GND
        │                                  │
 TX- und RX-Leitung                 ein bestehender CAN-Bus
 einer bestehenden Verbindung
```

| Bereich | Versorgung / Bezug | Verbindung zur Anlage |
|---|---|---|
| A | USB-5 V, lokale 3,3 V, USB_GND | Keine direkte Feldmasse |
| B | Separater isolierter DC/DC, 3,3 V / RS232_GND | RS232-Signalmasse und zwei Messeingänge |
| C | Zweiter isolierter DC/DC, 5 V / CAN_GND | CAN-H, CAN-L und Busbezug |

RS232_GND, CAN_GND und USB_GND werden auf der Baugruppe **nicht verbunden**.
RS232-Kanäle A und B teilen sich dagegen die Masse der einen beobachteten
RS232-Strecke; sie sind nicht für zwei unabhängige Anlagen vorgesehen.
Alle Signale über eine Barriere benötigen auch eine entsprechend getrennte
Versorgung. Schirme, Gehäuse, Messgeräte und Debugkabel dürfen die Barrieren
nicht unbemerkt überbrücken.

Die Durchgangsverbindung der beiden DB9-Stecker führt alle neun Pins und den
vorhandenen Schirm unverändert weiter. Ihr Schirm wird nicht automatisch mit
USB-Schirm/USB_GND verbunden. Auch die CAN-Schirmanbindung wird separat geplant.
Die Spannungsfestigkeit eines einzelnen Isolator-ICs ist keine Freigabe für
die gesamte Platine als Netzspannungs-Messgerät. Leiterplattenabstände,
Schutzbeschaltung und tatsächliche Einsatzpotentiale sind gesondert auszulegen.

## 4. RS232-Abgriff

### 4.1 Durchgang und Anschluss

Die vorhandene Verbindung erhält einen kurzen DB9-Durchgangsadapter mit
einem Stecker und einer Buchse. Der Datenweg funktioniert unverändert auch bei
ausgeschaltetem Sniffer. Die beiden Datenleitungen werden lediglich parallel
hochohmig abgegriffen. Keine Sendetreiber, RTS-, DTR- oder sonstigen Ausgänge
der Servicebaugruppe werden mit dieser Strecke verbunden.

Nur bei bestätigter Standard-DTE-Belegung gilt als Beispiel:

| Beobachtete Leitung am Messpunkt | Anschluss am isolierten Frontend |
|---|---|
| DB9 Pin 3 | RX_A: erste Datenrichtung |
| DB9 Pin 2 | RX_B: zweite Datenrichtung |
| DB9 Pin 5 | RS232_GND |

Die Benennung „Steuerung → Gegenstelle“ wird erst nach Anschlussprüfung vergeben.
Nullmodemkabel und herstellerspezifische Belegungen ändern diese Zuordnung.
DB9 bedeutet nicht automatisch RS232. Einstecken des Durchgangsadapters kann
die Strecke kurz unterbrechen und erfolgt im vereinbarten Anlagenzustand.

### 4.2 Konkreter Frontend-Entwurf

Referenz für die eigene Eingangsplatine:

- Ein **TLV3202** als schneller Doppelkomparator auf der isolierten 3,3-V-Seite.
- Pro Eingang ein hochohmiger, spannungsfester Widerstands-/Biasteiler,
  begrenzte Hysterese sowie eine für RS232 dimensionierte Schutzbeschaltung.
- Ein **ADuM1400ARWZ**, vier Kanäle in derselben Richtung Feld → S3. Zwei
  Kanäle zunächst für Daten, zwei als Erweiterungsreserve. Ein ADuM1402 mit
  anderer Kanalrichtung ist kein ungeprüfter Ersatz.
- Ein eigener geregelter isolierter Wandler **TRACO TMR 0510**: 5-V-Eingang,
  3,3-V-Ausgang für Komparator und Feldseite des Isolators.
- UART-Invertierung passend zur Komparatorpolarität; negativer RS232-Ruhepegel
  muss in der dekodierten UART als logische Eins erscheinen.

Diese Bauteile sind Entwicklungsreferenzen. Widerstandswerte, Klemmen,
ESD-Bauteile und Layout werden erst nach Schaltungssimulation und Messung
freigegeben. Es liegt noch kein nachbaureifer Schaltplan vor.
[TLV3202](https://www.ti.com/product/TLV3202),
[ADuM1400](https://www.analog.com/en/products/adum1400.html),
[TMR 0510](https://www.tracopower.com/int/cn/model/tmr-0510)

Abnahmekriterien für das Frontend:

| Eigenschaft | Entwicklungsziel |
|---|---|
| Zusätzlicher Gleichstrom-Eingangswiderstand | Mindestens 100 kΩ, Ziel mindestens 1 MΩ je Datenleitung, einschließlich Schutz- und Biaspfad |
| Eingangskapazität | Ziel höchstens 30 pF an der Platine; Adapter und Stichleitung separat vermessen |
| RS232-Nutzpegel | Sichere Erkennung ab ±3 V; ±25 V dauerhaft tolerieren, ein- und ausgeschaltet |
| Verhalten im Bereich um 0 V | Definierte Hysterese, kein zugesicherter RS232-Datenpegel im undefinierten Bereich |
| Anfangsfreigabe | 1.200 bis 115.200 Baud nach Pegel-/Kabellängentest; höhere Raten erst nach gesonderter Prüfung |
| Ausgeschaltete Baugruppe | Kein Rückspeisen; Eingangsbelastung bleibt innerhalb der Abnahmewerte |
| Laufende Bestandsverbindung | Pegel, Flanken und Fehlerrate vor/nach Zuschalten messen |

Die Verbindung ist damit weiterhin physikalisch belastet, wenn auch erheblich
weniger als mit einem zusätzlichen Standardempfänger. „Passiv“ bedeutet hier
empfangend; vollständige elektrische Rückwirkungsfreiheit wird nicht behauptet.
Keine langen ungeschirmten Jumperleitungen für den Messabzweig verwenden.

### 4.3 Unbekannte Übertragungsparameter

Die UI bietet getrennt je Richtung Baudrate, Datenbits, Parität und Stopbits.
Standardprofile: 1.200 / 2.400 / 4.800 / 9.600 / 19.200 / 38.400 / 57.600 /
115.200 Baud; 7/8 Datenbits, N/E/O, 1/2 Stopbits. Weitere Kombinationen nur,
wenn der konkrete UART-Treiber sie unterstützt.

Optional erfasst ein kurzer RMT-Flankenmitschnitt Bitzeitkandidaten, anschließend
werden UART-Kandidaten nach Fehlern und Telegrammplausibilität bewertet.
Ergebnis mit Konfidenz anzeigen; bei Stille oder mehrdeutigen Daten gibt es
keine garantierte automatische Erkennung. Nie Testzeichen auf die Anlage senden.
Eine falsche UART-Einstellung lässt sich aus empfangenen Bytes allein nicht
vollständig rückgängig machen. Flankenmitschnitt und dauerhafte Byte-Erfassung
sind deshalb unterschiedliche Aufzeichnungsarten.

RTS/CTS können später mit weiteren hochohmigen Eingängen beobachtet werden.
Die zwei Reservekanäle des Isolators allein sind noch keine solchen Eingänge.

## 5. CAN-Anschluss

Der S3-TWAI-Controller wird mit einem **ISO1050DUB** verbunden. Dieser Transceiver
benötigt 3,3 V auf der Logikseite und eine getrennte 5-V-Versorgung auf der
CAN-Seite. Dafür ist der zweite geregelte isolierte Wandler **TRACO TMR 0511**
vorgesehen. Ein angebotener ISO1050-Modulaufbau darf diese Teile ersetzen,
wenn Versorgung, Trennung, Schutzbeschaltung und Pegel dokumentiert passen.
[ISO1050](https://www.ti.com/product/ISO1050),
[TMR 0511](https://www.tracopower.com/int/model/tmr-0511)

- **Klassisches High-Speed-CAN nach ISO 11898-2**, 11-/29-Bit-IDs und RTR.
  Kein CAN-FD und kein fehlertolerantes Low-Speed-CAN. Ein CAN-FD-Transceiver
  allein würde den Controller nicht CAN-FD-fähig machen.
- Geplante Bitraten: 10 / 20 / 50 / 100 / 125 / 250 / 500 / 1.000 kbit/s.
  Tatsächlich freigeben, was mit gewähltem Takt und Bit-Timing geprüft wurde.
- Standardzustand **Listen-only**, ohne ACK und ohne aktive Fehlertelegramme.
  Unbekannte Bitraten ausschließlich in diesem Zustand untersuchen.
- Zusätzlich ein beschrifteter zweipoliger Hardware-Umschalter **MONITOR / SERVICE**:
  In MONITOR wird ISO1050-TXD fest auf rezessiv High gelegt. In SERVICE
  wird TWAI-TX verbunden. Ein Pull-up hält TXD während einer Kontaktunterbrechung
  rezessiv. Der zweite Schalterpol meldet die Stellung an GPIO17: MONITOR = Low,
  SERVICE = High, mit Pull-down bei offener Leitung. Break-before-make-Schalter
  verwenden; Umschalt- und Einschaltverhalten am Prüfbus messen.
- Erst Hardwarefreigabe und expliziter Software-Servicezustand erlauben Senden.
  Rückkehr zu MONITOR beendet jede aktive Übertragung. Der ISO1050 besitzt
  keinen einfach vorauszusetzenden Silent-Enable-Pin.
- CAN-H/L/GND über eine verriegelte dreipolige Klemme. DB9-CAN nur über
  einen passend belegten Adapter, getrennt vom RS232-Anschluss beschriften.
- Zuschaltbarer 120-Ω-Abschluss, im Snifferbetrieb **standardmäßig aus**.
  An einem bestehenden, korrekt abgeschlossenen Bus keinen dritten Abschluss
  hinzufügen. Stichleitung kurz halten und am konkreten Netz prüfen.

Ein Listen-only-Sniffer bestätigt keine Frames. Ein Prüfbus mit nur einem Sender
und dem Sniffer benötigt deshalb einen weiteren aktiv bestätigenden CAN-Knoten.
Fehlerzustände und Überläufe werden als Metadaten erfasst; der TWAI-Empfang ist
kein analoger Busanalysator und liefert nicht jedes beschädigte Bit als Rohframe.
[Espressif: TWAI und Betriebsarten](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html)

## 6. Pin- und USB-Plan

Vorläufige Belegung für ein DevKitC-1 mit N16R8, vor PCB-Freigabe gegen den
Schaltplan des tatsächlich beschafften Boards prüfen:

| Funktion | S3-GPIO | Ausführung |
|---|---:|---|
| Native USB D− / D+ | 19 / 20 | Bestehende native USB-Buchse des DevKits verwenden |
| RS232 RX_A | 4 | UART1-RX, hinter Isolator |
| RS232 RX_B | 5 | UART2-RX, hinter Isolator |
| Reserve digitale Feldbeobachtung | 6 / 7 | Noch ohne Anschluss an die Anlage |
| TWAI-TX | 15 | Über MONITOR/SERVICE-Schalter zum Transceiver |
| TWAI-RX | 16 | Vom Transceiver, 3,3-V-Logikseite |
| Hardware-Servicefreigabe | 17 | Zweiter Pol des Schalters, Pull-down, nur Bereich A |
| Lokaler Markierungstaster | 18 | Nur Bereich A, erzeugt ein Log-Lesezeichen |
| Lokale Status-LED | 21 | Mit Vorwiderstand, nur Bereich A |

UART-TX der beiden RS232-Kanäle wird nicht herausgeführt. GPIO0/3/45/46 als
Strapping-Pins vermeiden. Für Octal-PSRAM reservierte GPIO35–37 nicht belegen.
GPIO43/44 bleiben für lokale Debugausgabe frei; GPIO48 wird wegen möglicher
Board-LED nicht eingeplant. Steckerpositionen verschiedener Nachbauten sind
nicht allein aus der Bezeichnung „DevKitC“ abzuleiten.
[DevKit-Referenz und Pinbelegung](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html)

Verbindung zum Pi über die Buchse **USB/OTG**, nicht ausschließlich über eine
USB-UART-Bridge. Ein USB-A-auf-USB-C-Datenkabel reicht; keine reine Ladeleitung.
USB-OTG-Gerätemodus mit ESP-IDF/TinyUSB, zunächst **ein CDC-ACM-Dateninterface**.
Die drei Erfassungskanäle werden in diesem Interface multiplexiert.
Native USB und USB Serial/JTAG teilen sich beim S3 den internen PHY; für den
Betrieb wird der OTG-Pfad gewählt, Debugging erfolgt bei Bedarf über UART.
[Espressif: USB Device Stack](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/usb_device.html)

Der Pi verwendet den Linux-Treiber `cdc_acm`, stabile Gerätezuordnung über
Seriennummer und udev sowie einen eigenen USB-Lesedienst. Kein proprietäres
ARMv6-Herstellerprogramm erforderlich. CDC-ACM macht den CAN-Kanal nicht
automatisch zu SocketCAN: Erstversion verwendet den Lab-eigenen Adapter;
eine SocketCAN-Brücke ist ein gesondertes späteres Vorhaben.

## 7. Firmware, Zeit und Datenintegrität

### 7.1 Erfassung

ESP-IDF-Version und Treiberstand im Build festhalten. Interne RAM-Ringe für die
zeitkritischen UART-/TWAI-Ereignisse; PSRAM dient größeren Transportpuffern.
Keine Heap-Allokationen und keine Flash-Schreibvorgänge im Empfangs-ISR.
Treiberfähigkeiten, ISR-/Cache-Verhalten und Ringgrößen am gewählten Stand prüfen.
WLAN und Bluetooth bleiben im Erfassungsbetrieb zunächst aus; den WLAN-AP
stellt der Pi bereit.

Ein gemeinsamer monotoner 64-Bit-Zeitbezug gilt für alle Kanäle. Ziel ist eine
Zeitauflösung von 1 µs. Das ist keine Garantie für entsprechende Genauigkeit
oder einen Hardware-Zeitstempel pro Byte: UART-FIFO-Blöcke und CAN-Empfangsereignisse
werden mit ihrer tatsächlichen Erfassungsart gekennzeichnet. Die Latenz wird
gemessen. Eine abgeleitete Bytezeit darf nicht als gemessene Flankenzeit erscheinen.
Kurze RMT-Aufzeichnungen haben eigene Zeit-/Mengenbegrenzungen.

Der Pi ordnet diese Zeit über regelmäßige Austauschmessungen seiner UTC-Zeit
zu; Offset und Unsicherheit werden gespeichert. NTP-Korrekturen verändern
nicht die monotone Reihenfolge. Eine RTC auf der Servicebaugruppe ist nicht nötig.

### 7.2 USB-Protokoll Version 1

Binär, Little Endian, feste Felddefinitionen und begrenzte Längen:

```text
COBS-Rahmung mit 0x00-Trenner
  Version u8 | Typ u8 | Kanal u8 | Flags u8
  Session-ID u64 | Sequenz u64 | monotone_us u64
  Payload-Länge u16 | Payload[0..1024] | CRC32C u32
```

Maximaler unkodierter Frame: 1.058 Byte einschließlich CRC. CRC32C umfasst
Header und Payload vor COBS; abweichende Versionen und ungültige Längen verwerfen.
Typen: HELLO/CAPABILITIES, CONFIG/ACK, UART_DATA, UART_ERROR, CAN_FRAME,
CAN_STATUS, GAP, MARKER, TIME_SYNC, HEARTBEAT, ERROR. Diagnose-Text nicht in
den binären Datenstrom mischen. Sequenzen innerhalb einer Sitzung fortlaufend;
Neustart erzeugt eine neue Session-ID. Konfigurationswechsel werden mit
Konfigurationskennung und Zeitgrenze protokolliert.

UART-Blöcke werden bei 128 Byte oder spätestens nach 5 ms ausgeliefert.
CAN-Frames bekommen einzeln Zeitmetadaten und können im USB-Paket gebündelt
werden. Heartbeat jede Sekunde mit Zählern, Pufferfüllstand und Status.
Der USB-Treiber des Pi bestätigt die Übertragung nicht automatisch als dauerhaft
gespeichert: Ein gesondertes kumulatives ACK bestätigt erst vom Pi-Lesedienst
persistierte Sequenzen. Wiederholungen anhand Session/Sequenz deduplizieren.

### 7.3 Endliche Puffer und Lastziele

Initiales Budget: 64 KiB interner Erfassungs-/Arbeits-RAM plus **2 MiB begrenzter
PSRAM-Transportpuffer**. Restlicher Speicher bleibt für Treiber, Stacks und
Fehlerpfade frei. Tatsächlicher Verbrauch wird vor Freigabe vermessen.
Die Haltezeit hängt vom gemessenen kodierten Datenstrom ab: 2 MiB bei
100 KiB/s entsprechen etwa 20 Sekunden, kein allgemeines Zeitversprechen.

USB-Unterbrechungen werden innerhalb dieser Reserve überbrückt. Bei Überlauf
bleibt die Erfassung zeitlich nachvollziehbar: GAP-Ereignis, verlorene Mengen
und Kanal nennen, soweit zählbar; unbekannte Verlustmenge ausdrücklich markieren.
Nicht bestätigte Transportdaten können innerhalb der Reserve erneut gesendet
werden. Ein USB-getrennter, stromloser S3 hat keinen dauerhaften Ausfallpuffer.
Während des Betriebs speichert der Pi auf SD; unbegrenzte verlustfreie
Aufzeichnung ohne verfügbaren Speicher ist nicht möglich.

Erste gemeinsame Lastabnahme: **2 × 115.200 Baud 8N1 plus CAN mit 125/250 kbit/s**
unter definierter Buslast. 500 kbit/s und 1 Mbit/s werden separat vermessen.
Die 12-Mbit/s-USB-Nennrate ist kein Nachweis für verlustfreien Gesamtdurchsatz.
Filter wirken zunächst nur auf die Darstellung; Rohdaten werden unverändert
gespeichert. Optionale Aufnahmefilter erfordern sichtbare Kennzeichnung im Log.

## 8. Einbindung in das Pi-Labor

Ein eigener Dienst `elena-capture` übernimmt USB-Lesen, Prüfung, Deduplizierung,
Append-only-Rohdateien und Zustandsmeldungen. Ein langsamer Protokolldecoder
darf den Lesepfad nicht blockieren. Bestehende Simulator- und ELENA-Puffer
bleiben getrennte Datenbestände mit getrennten Kontingenten.

Die bestehende React-Oberfläche erhält **Service → Schnittstellen / Live-Monitor /
Aufzeichnungen / Geräteprofil**. Bedienung über Android-Browser im WLAN des Pi;
keine zusätzliche ESP-Weboberfläche nötig. Anzeigen:

- Gerätekennung, Firmware, USB-Verbindung, MONITOR/SERVICE, Erfassung läuft/steht.
- RS232-Parameter und Richtung A/B, CAN-Bitrate, Busstatus, Zähler und Auslastung.
- Live-Telegramme mit begrenzter Historie, Zeitdifferenzen, Hex/ASCII, Filter.
- Rohaufzeichnung aktiv, Dateigröße, freie SD-Kapazität, Pufferfüllung, GAP-Zähler.
- Sitzungen, Marker, Export und Vergleich von später unterstützten Parametern.

Live-Ausgabe auf etwa 5 Aktualisierungen/s bündeln und sichtbare Zeilen begrenzen.
Die Erfassung bleibt davon unabhängig. Die UI meldet getrennt „Anzeige verwirft
Zwischenbilder“ und „Erfassung hat Daten verloren“. Bei knapper SD-Reserve wird
das Aufnahmeverhalten anhand der vorgewählten Quote kontrolliert beendet oder
als Ringarchiv fortgesetzt; Lücken und Rotation bleiben dokumentiert.

Der bestehende CANopen-Parser wird für ausgewählte Decoder weiterverwendet,
aber nicht als vollständiger Rohsniffer betrachtet. Der neue Rohpfad unterstützt
auch 29-Bit-IDs und speichert CAN-Statusereignisse. Rückwirkung auf die laufenden
16 Simulationen und die ELENA-Auslieferung ist ausdrücklich zu messen.

## 9. Lesen, Diagnose und spätere Programmierung

| Stufe | Umfang | Technische Freigabe |
|---|---|---|
| 1: Sniffer | RS232 empfangen, CAN Listen-only, Rohaufzeichnung | Standardzustand nach jedem Start |
| 2: Diagnose | Dokumentierte aktive CAN-Leseabfragen für ein Geräteprofil | Hardware SERVICE und explizit gestartete Service-Sitzung |
| 3: Parameter schreiben | Unterstützte Parameter mit Sicherung, Bereichsprüfung, Rücklesen und Audit-Log | Geräteprofil, Herstellerablauf und gesonderte Abnahme |
| Später: aktives RS232 | Dedizierter isolierter RS232-Serviceport mit Sendetreiber | Neue Hardware; nicht durch TX an den passiven TAP improvisieren |

Ein Empfangs-TAP kann nicht programmieren. Aktive RS232-Kommunikation wird
gegebenenfalls anstelle des bisherigen Servicepartners oder an einem dokumentierten
Serviceport aufgebaut, nicht als zusätzlicher Sender auf die bestehende Leitung.
Universelles Programmieren beliebiger Aufzugssteuerungen folgt aus CAN/RS232
allein nicht; Protokoll, Berechtigungen und Herstellerunterlagen sind erforderlich.

## 10. Stückliste und Amazon-Bezugsansätze

Stand: 16. Dezember 2026. **Keine aktuellen Amazon-Preise oder Lagerbestände
bestätigt.** Direkte Artikelkennungen sind Kandidaten; Suchlinks dienen der
Beschaffung und sind keine geprüften Produktfreigaben. Händler können unter
ähnlichen Namen andere Revisionen anbieten. Mengen gelten für eine Baugruppe,
ohne vorhandenen Pi, WLAN-Stick und SD-Karte.

### 10.1 DevKit und mechanische Teile

| Pos. | Menge | Konkrete Anforderung | Amazon-Bezug | Prüfstatus |
|---|---:|---|---|---|
| A1 | 1 | ESP32-S3-DevKitC-1 N16R8, vorzugsweise bestiftet, native USB-Datenbuchse | [diymore-Kandidat B0F3XMYYQY](https://www.amazon.de/dp/B0F3XMYYQY), alternativ [S3-N16R8-Suche](https://www.amazon.de/s?k=ESP32-S3-DevKitC-1+N16R8) | ASIN wird extern als S3-N16R8-Zweierpack geführt; genaue aktuelle Variante und Schaltplan vor Kauf prüfen |
| A2 | 1 | USB-A auf USB-C **Daten**kabel, kurz, geschirmt | [Amazon-Suche](https://www.amazon.de/s?k=USB+A+USB+C+Datenkabel+0%2C5m) | Handelsware, Datenfähigkeit und Steckertyp prüfen |
| A3 | je 1 | DB9-Stecker und DB9-Buchse mit nummerierten Schraubklemmen, alle 9 Pins zugänglich | [DB9-Schraubklemmen-Suche](https://www.amazon.de/s?k=DB9+Stecker+Buchse+Schraubklemmen+Breakout) | Kein Nullmodemadapter; Pin-zu-Klemme-Zuordnung durchmessen |
| A4 | 1 Satz | Kurze geschirmte 9-adrige Durchgangsverdrahtung mit Zugentlastung | [Kabel-Suche](https://www.amazon.de/s?k=Steuerleitung+9+adrig+geschirmt) | Alle 9 Pins 1:1, Schirm durchgehend; keine Verbindung zu USB-Schirm |
| A5 | 1 Satz | CAN-Klemme 3-polig, steckbar und verriegelbar, passende Gegenstücke | [Klemmen-Suche](https://www.amazon.de/s?k=Schraubklemme+steckbar+3+polig+3.81) | Raster und Leiterquerschnitt zum PCB wählen |
| A6 | 1 Satz | DevKit-Buchsenleisten, zweipoliger MONITOR/SERVICE-Umschalter (DPDT, break-before-make), Abschlussjumper, 120-Ω-Widerstand, LED, Taster, Anschlussmaterial | [Leisten-Suche](https://www.amazon.de/s?k=Stiftleiste+Buchsenleiste+2.54+Jumper), [Schalter-Suche](https://www.amazon.de/s?k=Kippschalter+DPDT+ON+ON) | Schaltverhalten und DevKit-Abmessungen prüfen; nicht auf Breadboard im Feld betreiben |
| A7 | 1 | ABS-Gehäuse ca. 120 × 80 × 40 mm, Abstandhalter/Zugentlastung | [Gehäuse-Suche](https://www.amazon.de/s?k=ABS+Elektronik+Geh%C3%A4use+120+80+40) | Endmaß nach PCB/Steckern festlegen |

Die Zuordnung des DevKit-Kandidaten stammt aus einer externen
[Boardrecherche mit ASIN](https://github.com/peterhagelhof7-cmd/esp-bmc/blob/main/docs/board-recherche.md).
Sie bestätigt weder den aktuellen Lieferumfang noch die elektrische Güte.
Das vom Nutzer verlinkte **B0FX4RKL18 (C3)** ist kein Ersatz für A1 in diesem Plan.

### 10.2 Schnittstellenplatine: Referenzbauteile

| Pos. | Menge | Bauteil / Funktion | Amazon-Bezugsansatz | Beschaffungsentscheidung |
|---|---:|---|---|---|
| B1 | 1 | TLV3202, dualer Komparator für hochohmiges RS232-Frontend | [Suchlink](https://www.amazon.de/s?k=TLV3202) | Kein passendes dokumentiertes Fertigmodul bestätigt; Bauteil aus nachvollziehbarer Quelle auf eigener Platine |
| B2 | 1 | ADuM1400ARWZ, vier Kanäle Feld → MCU | [Suchlink](https://www.amazon.de/s?k=ADUM1400) | Kanalrichtung, Versorgung und Modulabstände prüfen; bei unklarer Herkunft Fachdistributor |
| B3 | 1 | TRACO **TMR 0510**, geregelt, isoliert, 5 V → 3,3 V | [Suchlink](https://www.amazon.de/s?k=TRACO+TMR+0510) | Keine Amazon-Verfügbarkeit bestätigt; Hersteller nennt Distributoren |
| B4 | 1 | ISO1050DUB, isolierter CAN-Transceiver | [Modul-Suche](https://www.amazon.de/s?k=ISO1050+CAN+isoliert+Modul) | Nur mit Schaltplan und 3,3-V-Logik; enthaltene isolierte Stromversorgung muss nachgewiesen sein |
| B5 | 1 | TRACO **TMR 0511**, geregelt, isoliert, 5 V → 5 V, nur für CAN | [Suchlink](https://www.amazon.de/s?k=TRACO+TMR+0511) | Entfällt nur, wenn B4 eine nachweislich passende eigene isolierte Versorgung mitbringt |
| B6 | 1 Satz | Spannungsfeste hochohmige Teiler, Referenz/Bias, RS232-/CAN-Schutz, Entkopplung, TXD-Pull-up, Leistungsabsicherung | [Bauteile-Suche](https://www.amazon.de/s?k=Elektronik+Widerstand+Kondensator+Sortiment) | Werte und konkrete Schutztypen erst nach Schaltplanfreigabe; kein beliebiges Sortiment als geprüfter Ersatz |
| B7 | 1 | Eigene Träger-/Frontendplatine mit drei Massebereichen und DB9-Durchgang | Kein qualifiziertes Amazon-Fertigprodukt gefunden | PCB-Fertigung und Bestückung erforderlich; lötfreier Endanschluss durch Schraubklemmen/Buchsenleisten |

Ein unisoliertes SN65HVD230-/TJA1050-Modul erfüllt B4 nicht. Ein MAX3232-Modul
erfüllt B1 nicht. Ein ADuM3160-USB-Isolator allein trennt RS232 und CAN nicht
voneinander und beseitigt keine RS232-Eingangsbelastung. Der Isolationsnachweis
eines ICs ersetzt nicht den des Modulaufbaus.

**Amazon-only:** Für A1–A7 bestehen konkrete Such-/Artikelansätze. Für B1–B7
ist eine ausschließlich über Amazon verfügbare, ausreichend dokumentierte
Komplettlösung derzeit nicht nachgewiesen. Empfehlung: Standardteile über Amazon,
kritische ICs/Wandler über dokumentierte Herstellerdistributoren und eine
fertig bestückte Schnittstellenplatine. Nur so wird der Endaufbau lötfrei,
ohne einen ungeprüften Standardempfänger als Mess-TAP auszugeben.

### 10.3 Kostenrahmen

Unverbindliche **Planungsansätze**, keine recherchierten Tagespreise:

| Gruppe | Ansatz je Baugruppe |
|---|---:|
| S3-DevKit | 10–20 EUR |
| RS232-Frontend einschließlich Digitalisolator, ohne DC/DC | 15–35 EUR |
| Isolierter CAN-Teil, ohne DC/DC | 10–25 EUR |
| Zwei dokumentierte geregelte isolierte DC/DC-Wandler | 35–60 EUR |
| Steckverbinder, Kabel, Kleinmaterial, Gehäuse | 25–45 EUR |
| Anteil Leiterplatte ohne Bestückung | 20–45 EUR |
| **Material gesamt** | **115–230 EUR** |

Entwicklung, Messmittel, Versand, Mindestbestellmengen und externe Bestückung
kommen hinzu. Für den ersten bestückten Einzelprototyp zusätzliche 50–150 EUR
als Fertigungsreserve ansetzen; belastbares Angebot erst mit fertigem PCB.
Günstigere DC/DC-Module sind nach Prüfung möglich. Ungeregelte B0505S-Module
nicht ungeprüft an 3,3-V-Elektronik anschließen; Leerlaufspannung und Mindestlast
sind Teil der Auslegung. Ein pauschaler 20-EUR-Gesamtaufbau wird nicht zugesagt.

## 11. Umsetzung in sechs Arbeitspaketen

1. **Schnittstellenprofil festlegen:** Erste Steuerung, RS232-Belegung/Pegel,
   Baudrate, Handshakebedarf, CAN-Art/Bitrate und verfügbare Protokollunterlagen.
   Bestandsverkehr und elektrische Werte als Referenz aufnehmen.
2. **USB-/Firmware-Prototyp:** S3-DevKit zunächst am galvanisch getrennten
   Laborgenerator, CDC-Framing, Sitzungen, Sequenzen, Zähler und Pi-Lesedienst.
3. **Frontend und PCB:** Hochohmigen Eingang simulieren und messen, drei
   Versorgungsbereiche layouten, Schutz und MONITOR-Schalter prüfen, danach
   bestückte Platine fertigen. Keine Verbindung zu einer Betriebsanlage vorher.
4. **Pi-Integration:** Aufnahmen und Kontingente, stabile USB-Zuordnung,
   Webmonitor/Filter/Exporte, Android-Bedienung. Bestehende Aufzugs- und
   ELENA-Prozesse hinsichtlich Last und Durchsatz vergleichen.
5. **Last- und Feldabnahme:** Tests gemäß Abschnitt 12; zunächst rein empfangend
   an einer festgelegten Steuerung. Freigegebene Bitraten und Grenzen dokumentieren.
6. **Aktiver Service später:** Unterstütztes CAN-Profil, Parametersicherung und
   geprüfte Schreibabläufe. Aktives RS232 als eigene Hardwareerweiterung.

Spätere Firmware-/Pi-Auslieferungen müssen den im Arbeitsbaum vorgeschriebenen
Herkunfts-, Buildidentitäts- und Artefaktprüfungen folgen. Für neue Buildziele
sind dafür passende Einstiegspunkte vorzusehen. Private Nachweise bleiben
außerhalb von Repository und Releasepaket. Dieser Plan baut oder veröffentlicht
keine Firmware und verändert keine laufende Installation.

## 12. Prüf- und Abnahmematrix

| Prüfung | Nachweis / Erfolgskriterium |
|---|---|
| DB9-Durchgang | Alle 9 Pins und Schirm korrekt; keine Vertauschung/unerwünschte Brücke; Hauptverbindung auch stromlos funktionsfähig |
| Eingangsbelastung | Widerstand/Kapazität, ±3-V-Erkennung, ±25-V-Toleranz, ein/aus; Pegel und Fehlerrate der beobachteten Strecke vergleichen |
| Isolation | Keine leitende Verbindung zwischen A/B/C; Auslegung und geeignete Isolationsmessung durch fachkundigen Aufbauprüfer, auch mit Gehäuse/USB/Schirm |
| Stromversorgung | Anlauf und gleichzeitiger Betrieb mit WLAN-Stick, 16 Simulationen und SD-Schreiben; keine Unterspannung/USB-Resets oder Rückspeisung |
| RS232-Voll-Duplex | Zwei Generatorrichtungen mit Sequenz/CRC, verschiedene Muster, Parität/Break/Fehler; keine unbemerkten Lücken |
| Unbekannte Parameter | Mehrdeutige Daten/Stille werden als unsicher angezeigt; keine aktive Aussendung |
| CAN rein empfangend | Nach Reset, falscher Bitrate und MONITOR kein ACK, kein dominanter Impuls; Terminierung aus; Referenzanalysator vergleichen |
| CAN-Daten | 11-/29-Bit-IDs, RTR, Buslast und Status; keine CAN-FD-Unterstützung behaupten |
| Zeitbezug | Bekannte zeitgleiche RS232-/CAN-Reize; Auflösung, Latenz, Unsicherheit und Drift dokumentieren |
| Gemeinsame Last | 2 × 115.200 Baud plus CAN 125/250 kbit/s unter 16 Simulationen und ELENA; Rohvergleich mit Quellsequenzen, Verlustzähler null im freizugebenden Bereich |
| USB-/Pi-Unterbrechung | Reserve und Wiederholung prüfen; Deduplizierung; Überlauf sichtbar als GAP, Reset als neue Sitzung |
| SD voll/Lesedienst langsam | Kein stilles Verwerfen; Fehler, Quotenaktion und Aufnahmestatus eindeutig |
| Dauerlauf | 24 h, Speichergrenzen, USB-Reconnect, Rotation und laufende Browserfilter; Rohdaten unabhängig von UI-Rate |
| Aktive Diagnose | Nur SERVICE + expliziter Sitzungszustand; Rückkehr zu MONITOR sperrt Senden; anfangs ausschließlich am Prüfbus |

Das Ergebnis der Entwicklung ist ein gemeinsames Erfassungsgerät mit einer
USB-Verbindung. Eine Freigabe als universelles Programmiergerät oder die
Zusicherung beliebiger verlustfreier Maximalraten ist damit nicht verbunden.

## Quellen und Beschaffungsstand

Herstellerdokumentation ist für die Bauteile maßgeblich; Amazon-Titel ersetzen
keine Schaltpläne. Recherchestand 16. Dezember 2026. Die C3-Angabe zum verlinkten
Board und die vorhandene Pi-/WLAN-Hardware beruhen auf Nutzerangaben.

- [Espressif ESP32-S3-Datenblatt](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf).
- [Espressif ESP32-C3-Datenblatt](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf).
- [Espressif DevKitC-1-Referenz](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html).
- [ESP-IDF: UART](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/uart.html),
  [RMT](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/rmt.html),
  [USB Device Stack](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/usb_device.html),
  [TWAI](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html).
- [TI: RS232-Anwendungsbericht SNLA037B](https://www.ti.com/lit/an/snla037b/snla037b.pdf).
- [TI TLV3202](https://www.ti.com/product/TLV3202),
  [Analog Devices ADuM1400](https://www.analog.com/en/products/adum1400.html),
  [TI ISO1050](https://www.ti.com/product/ISO1050).
- [TRACO TMR 0510](https://www.tracopower.com/int/cn/model/tmr-0510),
  [TRACO TMR 0511](https://www.tracopower.com/int/model/tmr-0511).
