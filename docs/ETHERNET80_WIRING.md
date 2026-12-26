# W5500-Ethernet-Prüfstand mit zwei AMOLED-Boards

**Für den aktuell gewünschten Testaufbau abgelöst:** RTC und SD sollen an der bestehenden 4,3B-Zentrale erhalten bleiben. Der dafür erstellte RS485-Plan steht in [RS48581_WIRING.md](RS48581_WIRING.md). Die nachfolgende frühere Ethernet-Variante bleibt zur Nachvollziehbarkeit erhalten.

Stand: 19.12.2026. **Verdrahtungsentwurf nach Schaltplan- und Quellcodeprüfung; noch nicht elektrisch erprobt.**

Der Nutzer hat ein zweites identisches **Waveshare ESP32-S3-Touch-AMOLED-1.32, 466 × 466, N8R8** bestätigt. Der empfohlene Aufbau verwendet deshalb dieses Board als neue Testzentrale und das bisherige AMOLED-Board als Fahrkorb. Beide erhalten die gleiche W5500-Verdrahtung. Die bisherige 4,3B-Zentrale bleibt als Referenz unverändert.

**Ergebnis der Konfliktprüfung:** Das AMOLED und die Audiohardware können auf beiden neuen Testboards angeschlossen bleiben. Ethernet bekommt den eigenen Controller **SPI3_HOST**. Der Displaytreiber verwendet **SPI2_HOST**, der Audiotreiber **I2S0**. Die beiden AMOLED-Boards besitzen keinen SD-Steckplatz und keine PCF85063-RTC; die bisherigen entsprechenden Funktionen der 4,3B-Zentrale müssen bei einer Portierung ausdrücklich behandelt werden.

## 1. Festgelegte Module und Topologie

Als Ethernetmodul ist hier ausdrücklich **WIZnet WIZ850io mit W5500** vorgesehen. Die untenstehenden Modul-Steckernummern gelten für dieses Modell. Andere W5500-Platinen können andere Anschlüsse und Spannungsregler besitzen.

```mermaid
flowchart LR
    F["Fahrkorb: AMOLED 1.32"] <-->|"SPI3, vier Signale"| EF["WIZ850io / W5500"]
    EF <-->|"Cat5e"| S["Ethernet-Switch"]
    S <-->|"Cat5e"| EZ["WIZ850io / W5500"]
    EZ <-->|"SPI3, vier Signale"| Z["Neue Testzentrale: AMOLED 1.32"]
    S <-->|"für vollständigen LAN-Test"| R["Router / vorhandener Internetzugang"]
```

Für einen ersten lokalen Test kann der Switch ohne Routerverbindung betrieben werden. Für den Hetzner-Test wird zusätzlich der Router angeschlossen. Ein separater erster Vergleich kann Ethernet nur zwischen den ESP32 verwenden und WLAN als Internet-Uplink der Zentrale behalten. Erst beim vollständig verkabelten Vergleich werden WLAN und Service-AP auf beiden Geräten ausgeschaltet. Diese Varianten sind getrennt zu protokollieren.

## 2. Stückliste für beide Seiten zusammen

| Anzahl | Teil | Festlegung / Verwendung |
|---:|---|---|
| 2 | Waveshare ESP32-S3-Touch-AMOLED-1.32 N8R8 | Bereits vorhanden; einmal Zentrale, einmal Fahrkorb |
| 2 | **WIZnet WIZ850io** | W5500, PHY, Übertrager und RJ45 auf einem Modul |
| 2 | **SH1.0-12P-Kabel**, passend zum Waveshare-J1, mit offenen Enden oder Breakout | Vorhandene mitgelieferte Kabel nutzbar; Steckerausführung/Polung anhand der Boardmarkierungen abgleichen |
| 4 | Buchsenleiste 1 × 6, Raster 2,54 mm | Zwei pro WIZ850io; mechanischen Reihenabstand am Modul übernehmen |
| 2 | Kleine Lochraster-/Adapterplatine mit Zugentlastung | Jeweils direkt neben dem betreffenden ESP32 befestigen |
| 2 | **Microchip MCP130-315DI/TO** | Reset-Supervisor, TO-92 mit **D-Belegung**, ein Baustein pro W5500 |
| 2 | 10 kΩ, 1 %, 0,25 W | W5500-CS gegen 3,3 V; definiert abgewählt während ESP32-Start/Reset |
| 8 | 33 Ω, 0,25 W | Je vier Serienwiderstände für SCLK, MOSI, MISO und CS |
| 4 | 100 nF, X7R, mindestens 10 V | Pro Seite einer am Supervisor und einer an der WIZ850io-Versorgung |
| 2 | 47 µF, mindestens 6,3 V, Low-ESR | Pro Seite an 3,3 V/GND nahe dem Ethernetmodul |
| 2 | Schließer-Taster, optional | Manueller W5500-Reset gegen GND; nicht mit BOOT verbinden |
| 1 | Unmanaged 5-Port-Ethernet-Switch, 10/100/1000 Mbit/s, mit Netzteil | Vorhandener Switch mit freien Ports genügt; PoE ist nicht nötig |
| 3 | Cat5e- oder Cat6-Patchkabel, ca. 0,5–2 m | Zwei ESP32-Module und Router zum Switch |
| 2 | USB-Datenkabel für die ESP32-Boards | Bisherige Kabel weiterverwenden |
| 1 | Aktiver USB-Datenhub mit eigener Versorgung, falls die vorhandenen Datenports nicht ausreichend versorgen | Dokumentierte Versorgung auch bei Datenbetrieb, Planungsbudget mindestens 5 V / 1 A je Board; keine Zusicherung allein aus der Bezeichnung „USB 3“ ableiten |

Es wird kein zusätzlicher Mikrocontroller pro Ethernetmodul benötigt. Die SPI-Leitungen sollen möglichst **höchstens 10 cm** lang sein. Als anfänglicher SPI-Takt sind **4 MHz**, Mode 0, vorgesehen; höhere Takte erst nach Prüfung der Signalqualität.

Die Kaufpositionen sind außerdem in [ETHERNET80_BOM.csv](ETHERNET80_BOM.csv) enthalten. Preise und Verfügbarkeit sind nicht verbindlich erfasst.

## 3. Pinbelegung: auf beiden AMOLED-Boards identisch

**AMOLED-J1** bezeichnet den 12-poligen Anschluss am Waveshare-Board. **WIZ-J1/J2** bezeichnen die beiden sechspoligen Leisten am WIZ850io. Die Nummerierung darf nicht aus Aderfarben oder einer gespiegelten Steckeransicht abgeleitet werden.

| Funktion | Waveshare-Anschluss | ESP32-GPIO | WIZ850io-Anschluss | Hinweis |
|---|---|---:|---|---|
| SPI-Takt SCLK | **AMOLED-J1/11**, U0TXD | **43** | **WIZ-J1/4**, SCLK | UART0-Anschluss wird für SPI umgewidmet |
| MOSI | **AMOLED-J1/5**, GP1 | **1** | **WIZ-J1/3**, MOSI | Ausgang des ESP32 |
| MISO | **AMOLED-J1/12**, U0RXD | **44** | **WIZ-J2/6**, MISO | Eingang des ESP32 |
| Chip-Select, aktiv low | **AMOLED-J1/6**, GP2 | **2** | **WIZ-J1/5**, SCNn/CS | 10-kΩ-Pull-up nach 3,3 V |
| Versorgung | **AMOLED-J1/3**, VCC3V3 | – | **WIZ-J2/2 und J2/3**, 3V3D | Beide Versorgungspins anschließen |
| Masse | **AMOLED-J1/1**, GND | – | **WIZ-J1/1, J1/2 und J2/1** | Kurze, niederohmige Masseverbindung |
| Interrupt | Kein ESP32-Anschluss | – | **WIZ-J1/6**, INTn | Offen lassen; Polling statt IRQ |
| Hardware-Reset | Vom Reset-Supervisor | – | **WIZ-J2/5**, RSTn | Schaltung unten; kein ESP32-GPIO nötig |
| Nicht beschaltet | – | – | **WIZ-J2/4**, NC | Offen lassen |

Die Zuordnung steht zusätzlich in [ETHERNET80_PINOUT.csv](ETHERNET80_PINOUT.csv).

Die drei Serienwiderstände für SCLK, MOSI und CS gehören möglichst dicht an die ESP32-Seite; der MISO-Widerstand an die W5500-Seite. Der CS-Pull-up wird an der WIZ-Seite angeschlossen. WIZ850io und ESP32 verwenden ausschließlich **3,3-V-Logik**. **AMOLED-J1/2 ist VSYS, nicht der hier vorgesehene 3,3-V-Anschluss.**

GPIO0 / AMOLED-J1/4 bleibt unbeschaltet. Damit bleibt die BOOT-Taste nutzbar und ein ausstehendes W5500-Interruptsignal kann den ESP32 nicht beim Neustart in den Download-Modus ziehen.

## 4. Versorgung und Reset ohne zusätzliche GPIOs

Vorgesehen ist zunächst die Versorgung des WIZ850io aus **VCC3V3 am jeweiligen AMOLED-Board**. Der Waveshare-Schaltplan zeigt hierfür einen MP1605-Regler; dessen Bauteil-Maximalstrom ist jedoch keine Freigabe des gesamten USB-/Leiterplattenpfads. Die zusätzliche Ethernetlast wird für die Planung mit etwa 150–200 mA pro Modul angesetzt und muss am aufgebauten Prüfstand einschließlich Spitzen geprüft werden.

Nach Aufbau zuerst 3,3 V und Massezuordnung prüfen, anschließend Spannung am Modul während Ethernetverkehr, Audio und gegebenenfalls WLAN beobachten. Als Prüfziel sind stabile ungefähr 3,3 V ohne erkennbare Einbrüche bis an die Supervisor-Schwelle vorgesehen. Reicht die Versorgung nicht, ist zunächst der Stromversorgungspfad zu korrigieren. Ein externer Regler darf nicht einfach parallel an den vorhandenen 3,3-V-Ausgang gelegt werden.

Der Supervisor löst das Problem der fehlenden Reset-GPIO-Leitung:

```text
AMOLED-J1/3  3,3 V --------+-------------- WIZ-J2/2 und J2/3
                         |
                         +-- MCP130 VDD
                         +-- 100 nF -- GND

MCP130 /RST ----------------------------- WIZ-J2/5 RSTn
                         |
                         +-- optionaler Schließer -- GND

AMOLED-J1/1  GND ------------------------- MCP130 VSS
                         +--------------- WIZ-J1/1, J1/2, J2/1
```

Für **MCP130-315DI/TO mit D-Belegung** gilt nach dem Herstellerbild bei flacher Vorderseite zum Betrachter und Beinchen nach unten: **links /RST, Mitte VDD, rechts VSS/GND**. Andere Bondout-Buchstaben sind nicht austauschbar verdrahtet. Die numerische Pinbezeichnung eines Fremd-Breakouts ist separat zu kontrollieren.

Der Supervisor besitzt einen internen Pull-up; das WIZ850io hat ebenfalls eine Reset-Beschaltung. Kein zusätzlicher Reset-Pull-up ist hier erforderlich. Ein Reset des ESP32 bei weiter anliegender Versorgung setzt den W5500 über diesen Supervisor **nicht** automatisch zurück: Die Firmware muss den W5500 deshalb bei jeder Initialisierung auch per Software vollständig zurücksetzen.

Der Supervisor kann Reset bis zu **700 ms** halten; WIZnet fordert anschließend mindestens **50 ms** bis zur SPI-Kommunikation. Die Firmware darf deshalb nicht mit nur 350 ms fest rechnen: **mindestens 1 s nach stabiler Versorgung warten**, anschließend Chip-Erkennung mit begrenzten Wiederholungen und sauberer Fehlermeldung. Der W5500 wird nicht an den BOOT-Pin angeschlossen.

## 5. Konfliktprüfung der beiden AMOLED-Boards

| Funktion | Vorhandene Belegung | Ergebnis mit dem vorgeschlagenen W5500-Anschluss |
|---|---|---|
| AMOLED-Datenbus | GPIO10–15, QSPI auf **SPI2_HOST** | GPIOs unberührt; W5500 zwingend **SPI3_HOST**, nicht automatisch den Arduino-Standardhost wählen |
| AMOLED-Steuerung | Reset GPIO8, TE GPIO9 | Unberührt |
| Touch-Steuerung | INT GPIO6, Reset GPIO7, I2C GPIO47/48 | Unberührt |
| ES8311-Audio | I2S0, GPIO38–42 | Unberührt; im Fahrkorb bleiben Codec/AEC und Audiopuffer nutzbar |
| Codec-I2C | GPIO47/48 | Unberührt; W5500 wird nicht an diesen Bus angeschlossen |
| Codec-/Verstärker-/Versorgungssteuerung | GPIO16, GPIO46, GPIO18 sowie PWR-Taste GPIO17 | Unberührt |
| Batterie-Messung | GPIO4 | Unberührt |
| USB Serial/JTAG | GPIO19/20, auch AMOLED-J1/9 und /10 | Unberührt; USB-Konfiguration und Programmierung bleiben möglich |
| UART0 an Erweiterungsleiste | GPIO43/44 | Bewusst für Ethernet umgewidmet; dort kein gleichzeitiger externer UART-Adapter. ROM-Ausgaben auf GPIO43 während des Starts werden vom W5500 bei hochgezogenem CS ignoriert |
| BOOT-Taste | GPIO0, AMOLED-J1/4 | Bleibt frei; nicht als IRQ verwenden |
| Flash/PSRAM | Interne Speicheranschlüsse des N8R8-Moduls | Unberührt; SPI0/SPI1 nicht als Ethernet-Host verwenden |
| SD-Karte | **Kein SD-Steckplatz vorhanden** | Kein physischer Konflikt; es gibt aber auch keine SD-Protokollierung wie auf der 4,3B-Zentrale |
| RTC / I/O-Erweiterung | Keine PCF85063-/CH422G-Bestückung wie beim 4,3B | Für die neue Testzentrale funktionaler Unterschied; Firmwareport und Zeitversorgung erforderlich |

Der SPI-Host-Konflikt ist unabhängig von der GPIO-Zuordnung: Zwei verschiedene Pinlisten allein verhindern ihn nicht. In der installierten Arduino-GFX-Bibliothek ist `ESP32QSPI_SPI_HOST` standardmäßig `SPI2_HOST`.

## 6. Was an der Firmware erforderlich ist

Diese Verdrahtung funktioniert **nicht** durch Einstecken mit den aktuellen Images. Es ist noch keine Ethernet-Firmware erstellt oder aufgespielt.

1. **Neuer Zentralen-Build für AMOLED N8R8:** logische Rolle Zentrale, aber 8-MB-Flash-Ziel und passendes AMOLED-/I2C-Boardprofil. Die vorhandene 16-MB-4,3B-Zentralenfirmware darf nicht auf das neue Board übertragen werden.
2. **Boardtyp von der Rolle trennen:** Die aktuelle Firmware wählt RGB-Display, GPIOs, SD und RTC teilweise über `NODE_ROLE==0`. Für die AMOLED-Zentrale ist das falsch. In ihr wird kein I2S-Lautsprecher-/Mikrofonbetrieb als notwendige Zentralenfunktion vorausgesetzt; dessen Pins bleiben dennoch reserviert.
3. **SD-/RTC-Abhängigkeiten behandeln:** Kein SD-MMC-Logger auf GPIO11–13 starten, denn diese gehören hier zum AMOLED. Zeit für den Prüfstand über NTP/Software-Uhr bereitstellen; fehlende Hardware-RTC darf den Notruf nicht unbeabsichtigt sperren. Vorhandenes dauerhaftes Flash-Journal nicht als SD-Speicher ausgeben.
4. **W5500 in den ESP-IDF-/lwIP-Netzwerkpfad integrieren**, sodass UDP-Paketformat, Authentisierung, Audiocode und Sequenznummern erhalten bleiben. Nicht gleichzeitig eine zweite unabhängige Arduino-Ethernet-Socketbibliothek einführen.
5. **Konfiguration:** `SPI3_HOST`, Mode 0, zunächst 4 MHz, SCLK43, MOSI1, MISO44, CS2, `int_gpio_num=-1`, `reset_gpio_num=-1`. Eigener Power-on-Supervisor wie oben und Software-Reset bei Initialisierung.
6. **Polling explizit konfigurieren:** Startwert 1 ms als zu messende Testkonfiguration. Der vorhandene Arduino-ETH-Code setzt ohne IRQ derzeit **10 ms**. Die gewünschte Einstellung erfordert daher direkten Zugriff auf die W5500-MAC-Konfiguration beziehungsweise eine passende Treiberintegration; nur `IRQ=-1` setzen genügt nicht für 1 ms.
7. **Verbindungsprüfung abstrahieren:** `WiFi.status()` darf einen funktionierenden Ethernet-Link nicht als offline behandeln. UDP-Sockets, lokale IP, Ereignisse und Routing müssen die ausgewählte Netzwerkschnittstelle verwenden.
8. Jedem Gerät eine eigene MAC/IP geben. Bei parallelem Betrieb der bisherigen Zentrale keine doppelte IP-Adresse verwenden. Auch die Pilot-Gerätekennung/Registrierung darf nicht gleichzeitig von zwei Zentralen benutzt werden; für die neue Testzentrale eine getrennte Testkennung vorsehen. DHCP mit anschließender Zuordnung über die vorhandene USB-Konfiguration ist für den ersten LAN-Test möglich.
9. Die bestehenden Notruf-, Audio- und Wiedergabeprioritäten beibehalten; Ethernet-Task, Pollingkosten und benötigten internen SRAM erneut messen. W5500 bedeutet nicht automatisch null internen Speicherbedarf.

## 7. Vergleich und Inbetriebnahme

1. Kabelbelegung im spannungslosen Zustand gegen Schaltplan prüfen; insbesondere J1/1 GND, J1/3 3,3 V und die beiden unterschiedlich nummerierten WIZ-Leisten.
2. Versorgung und Reset ohne SPI-Verkehr messen; anschließend W5500-Chip-Erkennung und Linkaufbau mit 4 MHz prüfen.
3. Display/Touch und anschließend Fahrkorb-Audio/AEC getrennt prüfen. USB muss weiterhin erreichbar sein.
4. Mit der **neuen AMOLED-Zentrale zuerst einen WLAN-Referenzlauf** durchführen. Erst danach mit derselben Firmware/Boardkonfiguration auf Ethernet wechseln.
5. Erst lokaler Vollduplex-Test ohne Internetabhängigkeit, dann identischer Test über Hetzner. Für einen vollständigen LAN-Vergleich Router über den Switch anbinden und WLAN/AP wirklich abschalten.
6. Je Lauf SRAM-Stichproben, Fehlreservierungen mit Aufgabe/Aufrufstelle, UDP-Sendefehler samt konkretem Fehlercode, RTP-Zähler, FIFO-Unterläufe/-Verwerfungen und Wiederanlauf erfassen. Erst danach längere Läufe und gezielte Verzögerungen.

**Vergleichsgrenze:** Ein Wechsel von 4,3B/RGB auf 1,32″/QSPI ändert bereits Display-DMA, SRAM-Bedarf, Tasks und Peripherie. Ein Vergleich „alte 4,3B-Zentrale über WLAN“ gegen „neue AMOLED-Zentrale über Ethernet“ wäre deshalb kein isolierter Nachweis für die Wirkung des Kabels. Ebenso ersetzt normales Ethernet noch keinen abschließenden SPE-Test.

## 8. Prüfung des ursprünglichen 4,3B-Aufbaus

Die originale Zentrale wird in diesem empfohlenen Aufbau nicht umgelötet. Für eine spätere direkte Nachrüstung wären folgende Konflikte relevant:

| Ressource 4,3B | Belegung / Konsequenz |
|---|---|
| RGB-Display | Unter anderem GPIO17/18/21/38 belegt; als SPI-Signale nur nach Stilllegung des RGB-Treibers und geprüfter Hardwaretrennung nutzbar |
| SD-Karte | Aktuell **SD_MMC**, CLK12/CMD11/D0=13; diese Leitungen nicht einfach als gemeinsamen SPI-Bus für W5500 verwenden |
| Touch, RTC, I/O | Gemeinsames I2C auf GPIO8/9; für Audio-Ethernet nicht umwidmen |
| RS485 | GPIO43/44 mit Transceiver beschaltet; dessen Empfangsausgang darf nicht mit einem zusätzlichen MISO-Treiber verbunden werden |
| CAN | GPIO15/16 mit Transceiver beschaltet; keine pauschal freien SPI-Pins |
| USB | GPIO19/20 für bestehende USB-Konfiguration beibehalten |

Die zwei bestätigten AMOLED-Boards vermeiden diese Löt- und Nutzungskonflikte. Dafür sind der neue Zentralen-Build und die oben genannten fehlenden SD-/RTC-/I/O-Funktionen ausdrücklich Bestandteil des Testaufbaus.

## Quellen und Nachvollziehbarkeit

- [Waveshare AMOLED-1.32: Übersicht](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.32) und [Schaltplan, insbesondere J1](https://files.waveshare.com/wiki/ESP32-S3-Touch-AMOLED-1.32/ESP32-S3-Touch-AMOLED-1.32-Schematic.pdf).
- [WIZnet WIZ850io: Modul-Pinbelegung und Resetvorgaben](https://docs.wiznet.io/Product/ioModule/WIZ850io).
- [Microchip MCP130](https://www.microchip.com/en-us/product/MCP130), [Datenblatt DS11184D: Bondout und Resetdauer](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/11184d.pdf).
- [Waveshare 4,3B: Schnittstellen](https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B) und [Schaltplan](https://files.waveshare.com/wiki/ESP32-S3-Touch-LCD-4.3B/ESP32-S3-Touch-LCD-4.3B-Sch.pdf).
- Lokale Firmware: `touch_display.h`, `touch_board.h`, `audio_duplex09.h`, `touch_hardware.h`, `central_rgb19.h` und `station_link.h`. Zusätzlich wurden die tatsächlich installierten Dateien `Arduino_ESP32QSPI.h` und `ETH.cpp` auf SPI-Host beziehungsweise IRQ-losen Pollingbetrieb geprüft.

Dieser Entwurf ändert keine Firmware und keine Gerätekonfiguration. Die originalen Betriebsgeräte bleiben in ihrem geprüften Zustand.
