# Plan 2: Sniffer im ELENA Simulation Lab auf dem Raspberry Pi

Version 0.1 · 16. Dezember 2026 · Copyright © 2026 Jörg Harzmann.

Status: Entwicklungsplan, keine bereits implementierte Sniffer-Erweiterung.
Alternative: [Eigenständiges ESP32-S3-CAN-Servicegerät](PLAN_Servicegeraet_ESP32_S3_CAN.md).

Ergänzung: [Unbekannte RS232-Parameter und lötfreier Empfangsabgriff](ANLEITUNG_RS232_Abgriff_und_Parametererkennung.md).

Bevorzugter weiterer Ausbau anstelle der beiden FTDI-Empfänger:
[ESP32-S3-Servicebaugruppe mit isoliertem RS232-Abgriff, CAN und einer USB-Verbindung](PLAN_ESP32_S3_Servicebaugruppe_RS232_CAN_USB.md).
Der folgende Plan hält den bisherigen FTDI-/Hub-Ansatz als Alternative fest.

## 1. Ziel und vorhandener Stand

Das ELENA Simulation Lab auf dem Raspberry Pi 1 B erhält einen integrierten
Sniffer-Arbeitsbereich. Die vorhandene React-Weboberfläche bedient zusätzlich
serielle Mitschnitte und später einen CAN-Monitor. Die 16 Aufzugssimulationen,
ihre Konfiguration, Logs und die bestehende ELENA-Übertragung bleiben verfügbar.

Das ist eine Erweiterung des bestehenden Python-/C++-Systems. Node.js baut die
Webdateien auf dem Entwicklungsrechner; auf dem Pi bleibt der Betrieb ohne Node.js.
Die aktuelle Architektur steht in der [Headless-Beschreibung](../simulator_headless/README.md).

Der vorhandene CANopen-Adapter unterstützt ausgewählte PDO-Auswertungen und aktive
SDO-Leseabfragen. Er ist kein vollständiger Rohsniffer: seine Diagnosehistorie ist
kurz, sein Parser unterstützt aktuell nur Standard-IDs und klassische Frames.
Schreibzugriffe und eine universelle Steuerungsprogrammierung sind nicht vorhanden.
Die neue Rohaufzeichnung erhält daher einen eigenen kontinuierlichen Empfangspfad.
Die bisherige Softwareoption `passive` schaltet für sich allein noch keinen
hardwareseitigen CAN-Listen-only-Modus ein.

## 2. Vorhandene Hardware

| Vorhanden | Verwendung | Vorbehalt |
|---|---|---|
| Raspberry Pi 1 B | Webserver, 16 Simulationen, Erfassung und Speicherung | ARMv6 und begrenzte Rechen-/SD-Leistung berücksichtigen |
| 4-Port-USB-Hub | Gemeinsamer Anschluss der Zusatzgeräte | Eigenversorgung und Verhalten bei Rückspeisung prüfen |
| 2 × FTDI UC232R-10-NE | Zwei RS232-Empfangskanäle | Kein CAN-, RS485- oder TTL-Adapter |
| BIGtec 150 Mbit/s Slim USB WLAN, laut Nutzer Ralink RT3070 | Lokaler WLAN-Access-Point | USB-ID, Treiber, Firmware und AP-Betrieb am konkreten Stick prüfen |
| SD-Karte des Pi | Bestehende Datenbank und zusätzliche Mitschnittdateien | Getrennte Kontingente und freie Reserve erforderlich |

Die FTDI-Produktfamilie verbindet USB mit RS232-Pegeln und besitzt einen DB9-
Anschluss. Der Anschluss an GPIO-UART, RS485 oder CAN ist damit nicht direkt
möglich. Die tatsächlich benötigte Baudrate wird an der Gegenstelle ausgerichtet;
Maximalraten sind kein ungeprüftes Leistungsversprechen. [FTDI-Produktseite](https://ftdichip.com/products/uc232r-10-ne/), [FTDI-Datenblatt](https://ftdichip.com/wp-content/uploads/2023/07/DS_UC232R.pdf)

Der RT3070 wird vom Linux-Treiber `rt2800usb` erfasst. Die Nutzerangabe konkretisiert
den verlinkten Stick; die Amazon-Seite konnte beim Erstellen des Plans nicht
zuverlässig ausgelesen werden. Treibereignung und funktionsfähiger AP-Betrieb sind
getrennte Prüfungen. [Linux-Wireless-Dokumentation](https://wireless.docs.kernel.org/en/latest/en/users/drivers/rt2800usb.html), [Kernel-Gerätetabelle](https://github.com/torvalds/linux/blob/master/drivers/net/wireless/ralink/rt2x00/rt2800usb.c)

Eine rein lesende Kontrolle des vorhandenen Pi am 16. Dezember 2026 zeigte nur den
internen USB-Hub und Ethernet-Controller. Externer Hub, FTDI-Adapter und WLAN-Stick
waren dabei nicht sichtbar. Daraus folgt keine Inkompatibilität der Zusatzgeräte;
ihre praktische Prüfung steht nach dem Anstecken noch aus.

## 3. USB- und Netzwerkaufbau

```mermaid
flowchart LR
    A["Android-Browser"] <-->|"Service-WLAN"| W["BIGtec RT3070"]
    W --- H["4-Port-USB-Hub"]
    F1["FTDI A: RS232-Empfang"] --- H
    F2["FTDI B: RS232-Empfang"] --- H
    C["Optional: zusätzlicher USB-CAN-Adapter"] --- H
    H --- P["Pi 1 B: ELENA Simulation Lab"]
    P --- D["SD: Datenbank und Mitschnittdateien"]
    P <-->|"Ethernet, optional"| E["LAN / ELENA-Uplink"]
```

| Hub-Port | Belegung |
|---|---|
| 1 | FTDI A |
| 2 | FTDI B |
| 3 | WLAN-Stick |
| 4 | Zunächst frei; später USB-CAN |

Ein aktiver Hub ist bei unzureichender Versorgung vorzusehen. Ein vorhandener,
nur busgespeister Hub wird zunächst unter Last geprüft. Versorgung, Kabel und
USB-Rückspeisung sind vor dem Dauerbetrieb zu klären. Funk, Ethernet und Erfassung
teilen sich auf dem Pi 1 Ressourcen; vier Buchsen ergeben keine vier unabhängigen
Hostcontroller.

## 4. RS232: Zwei Richtungen einer vorhandenen Verbindung erfassen

Mit beiden FTDI-Empfängern kann eine bestehende RS232-Verbindung zwischen zwei
Teilnehmern in beiden Richtungen beobachtet werden. Die bestehende Datenstrecke
bleibt direkt verbunden; die Adapter werden nicht als Softwarebrücke dazwischen
geschaltet.

```text
Teilnehmer A TX ─────────────────────────── Teilnehmer B RX
                    │
                    └── Messabgriff ── FTDI A RXD

Teilnehmer B TX ─────────────────────────── Teilnehmer A RX
                    │
                    └── Messabgriff ── FTDI B RXD

Signalbezug ── entsprechend geprüfter Mess-/Isolationsschaltung
```

Beim FTDI-DB9-Anschluss liegt RXD auf Pin 2 und Signalmasse auf Pin 5. Ein
Empfangs-TAP führt nur diese benötigten Eingänge bzw. den geprüften Bezug heraus.
Alle übrigen FTDI-Pins bleiben im passiven Kabel unverbunden, insbesondere die
Ausgänge TXD, DTR und RTS. Deren Zustandsänderungen beim Öffnen eines Ports dürfen
die Anlage nicht erreichen. Die Pinbelegung der beiden beobachteten Geräte wird
separat anhand ihrer Unterlagen ermittelt; DTE/DCE oder ein Nullmodemkabel ändern
die Zuordnung. [FTDI-Datenblatt](https://ftdichip.com/wp-content/uploads/2023/07/DS_UC232R.pdf)

Ein einfaches Y-Kabel ist nicht automatisch ein rückwirkungsfreier TAP. Zusätzliche
RS232-Empfänger belasten die Leitungen. Für reale Anlagen sind ein hochohmiger,
gegebenenfalls gepufferter und galvanisch getrennter Messabgriff sowie ein Nachweis
der Signalqualität vorzusehen. Die beiden FTDI-Adapter allein ersetzen diesen
Nachweis nicht. Das NE-Modell erhält für den Einsatz eine geschützte mechanische
Aufnahme.

Die zwei Adapter reichen für **eine bidirektionale RS232-Verbindung** oder zwei
einzelne Empfangssignale. Für zwei vollständige bidirektionale Verbindungen sind
vier Empfangskanäle erforderlich. Eine direkte Serviceverbindung, bei der ein
FTDI-Adapter selbst sendet, ist ein eigener aktiver Betriebsmodus.

## 5. CAN bleibt ein eigener zusätzlicher Hardwarepfad

Der Pi 1 B und die vorhandenen UC232R-Adapter stellen noch keinen physischen
CAN-Anschluss bereit. Für CAN wird ein zusätzlicher Adapter mit Linux-SocketCAN-
Unterstützung, geeignetem Transceiver und vorzugsweise galvanischer Trennung
benötigt. Er kann den vierten Hub-Port verwenden.

Für die erste CAN-Ausbaustufe werden klassisches CAN, 11-/29-Bit-IDs und ein
nachweislich unterstützter Hardware-Listen-only-Modus verlangt. Die tatsächliche
Bitrate und Busterminierung richten sich nach der Anlage. CAN-FD ist nur mit
entsprechender zusätzlicher Hardware und Software ein späteres Ziel. [SocketCAN-Dokumentation](https://www.kernel.org/doc/html/latest/networking/can.html)

Das Waveshare-Board aus Plan 1 könnte später als USB-CAN-Gateway dienen. Dafür
wären jedoch Bridge-Firmware, ein dokumentiertes Transportformat, Zeitstempel,
Verlustzähler und ein Linux-Adapter erforderlich. Eine USB-CDC-Schnittstelle wird
nicht automatisch zu einem SocketCAN-Gerät. Dieser Weg ist nicht als bereits
vorhandener USB-CAN-Adapter eingeplant.

## 6. WLAN-Access-Point mit dem RT3070-Stick

Ziel ist ein kennwortgeschütztes Service-WLAN, beispielsweise `ELENA-Service-Pi`,
mit DHCP für das Android-Gerät. Eine mögliche feste Pi-Adresse ist
`192.168.4.1`; vor Festlegung werden bestehende Netze auf Überschneidungen geprüft.
Die Weboberfläche bleibt über den bestehenden Dienstport erreichbar.

Zuerst nur lesen und dokumentieren:

```sh
lsusb
lsusb -t
iw dev
iw list
modinfo rt2800usb
ip -br address
```

Erfasst werden tatsächliche USB-ID, Kernel-/OS-Version, Treiberbindung,
Firmwareanforderung, angekündigter AP-Modus und zulässige Interfacekombinationen.
Ein fehlender Funkadapter ist von fehlender AP-Unterstützung zu unterscheiden.
Bei fehlender Firmware wird das zum installierten Raspberry Pi OS passende
Distributionspaket verwendet. Ein fremder Hersteller-DKMS-Treiber ist nicht die
Vorgabe. [Linux-Wireless-Dokumentation](https://wireless.docs.kernel.org/en/latest/en/users/drivers/rt2800usb.html), [Kernel-Gerätetabelle](https://github.com/torvalds/linux/blob/master/drivers/net/wireless/ralink/rt2x00/rt2800usb.c)

Danach wird genau ein Netzwerkverwaltungsweg gewählt: bevorzugt ein zum vorhandenen
NetworkManager passendes AP-Profil; andernfalls gezielt hostapd mit DHCP-Dienst.
Konkurrierende Netzwerk-/DHCP-Konfigurationen werden vermieden. Funkland und
zulässiger Kanal werden korrekt gesetzt. Der Abnahmetest erfolgt am konkreten
RT3070-Stick mit Android.

Die Standardtopologie verwendet WLAN ausschließlich als Service-AP und Ethernet
als optionalen Uplink. Gleichzeitiger AP-/WLAN-Clientbetrieb mit demselben Stick
wird nicht vorausgesetzt. Ohne Internet funktionieren Bedienung und Mitschnitt
lokal; ELENA-Meldungen nutzen weiterhin ihren vorhandenen Ausfallpuffer. Es wird
keine automatische Netzwerkbrücke vom Technikertelefon in die Anlage eingerichtet.

Die Netzumstellung erfolgt mit weiterhin verfügbarem Ethernet-Zugang und
gesicherter Ausgangskonfiguration. Dieser Plan schaltet den laufenden Pi nicht um.

## 7. Integration in die bestehende Anwendung

```mermaid
flowchart TB
    U["Gemeinsame React-Weboberfläche"] <--> A["Bestehende authentifizierte API"]
    A <--> S["Sniffer-Sitzungsverwaltung"]
    S --> R["Kontinuierliche RS232-/CAN-Empfänger"]
    R --> Q["Begrenzte Rohdatenpuffer"]
    Q --> W["Eigener Mitschnitt-Schreiber"]
    W --> D["Segmentdateien und Sitzungsindex"]
    R --> B["Begrenzte Liveansicht und Decoder"]
    B --> A
    A <--> F["16 Aufzugssimulationen"]
    F --> J["Bestehendes Telemetriejournal / HTTPS"]
```

Vorgeschlagene neue Module unter `simulator_headless/sniffer/`:

| Modul | Aufgabe |
|---|---|
| `manager.py` | Sitzungen, Zustände, Ressourcenbesitz und Zähler |
| `serial_capture.py` | RS232-Empfang ohne Schreibfunktion im Monitormodus |
| `can_capture.py` | Kontinuierlicher SocketCAN-Rohempfang |
| `capture_store.py` | Segmentdateien, Integrität, Flush und Wiederanlauf |
| `decode.py` | Versionierte, vom Empfang getrennte Auswertung |
| `models.py` | Konfiguration, Ereignisse und Validierung |

Die Namen sind Entwürfe. Empfang und Dateischreiben dürfen weder im 20-ms-
Simulationsschritt noch im HTTP-Handler stattfinden. Ein eigener beaufsichtigter
Prozess für die Rohaufzeichnung ist auf dem Pi 1 vorzuziehen; ein Fehler dieses
Prozesses beendet nicht die Simulation. Lokale IPC und Warteschlangen sind begrenzt.

Gelesen werden nur vom Benutzer ausgewählte Ports. Es gibt keine automatische
Portsuche, die Geräte probeweise öffnet oder Befehle sendet. FTDI-Geräte werden
nach überprüfter Serienkennung über `/dev/serial/by-id/` zugeordnet; `/dev/ttyUSB0`
ist keine dauerhafte Identität. Fehlende oder gleiche Kennungen werden vor Start
aufgelöst. Ports werden exklusiv belegt.

Ein Ressourcenverwalter verhindert konkurrierende Nutzung derselben Schnittstelle.
Ein hardwareseitiger CAN-Listen-only-Modus gilt für das gesamte betreffende
Interface: Währenddessen dürfen bestehende SDO-Abfragen dort nicht aktiv sein.
Virtuelle CAN-Testbusse bleiben von realen Interfaces getrennt. Auch ein zweiter
Socket oder eine zweite Websitzung darf diese Sperre nicht umgehen.

## 8. Betriebsarten und Weboberfläche

Navigation: **Labor – Sniffer – Profile – Geräte – System**. Flotte und Sniffer
erhalten getrennte Start-/Stop-Befehle. Eine Aufzeichnung läuft unabhängig davon,
ob eine Simulation gestartet oder ein Browser verbunden ist.

| Ansicht | Inhalt |
|---|---|
| Geräte | Zugeordnete FTDI-Kanäle, WLAN, später CAN und belegte Ressourcen |
| Neue Sitzung | Quelle, Kanalnamen/Richtung, Baudrate, Datenbits, Parität, Stopbits, Profil, Speichergrenze |
| Live-Monitor | Gemeinsame Zeitachse, getrennte Richtungen, Hex/ASCII, Filter, Datenrate, Lücken |
| Decoder | Unterstützte Telegramme und Zustände; unbekannte Daten bleiben sichtbar |
| Sitzungen | Aufzeichnungen, Größe, Zeitspanne, Integritätsstatus und Export |
| Diagnose | Empfangs-/Schreibwarteschlangen, SD, USB-Abbrüche, Verluste und Systemlast |

Konfiguration erfolgt in einer eigenen großen Ansicht mit vollständig lesbaren
Auswahlfeldern. Android-Bedienung erhält große Schaltflächen und eine Darstellung
mit zwei untereinander angeordneten Kanälen auf kleinen Bildschirmen.

„Ansicht einfrieren“ stoppt nur die Anzeige. „Aufzeichnung stoppen“ beendet die
Erfassung ausdrücklich. Die Liveansicht darf Zeilen begrenzen und aggregieren;
Anzahl ausgeblendeter Zeilen und vollständiger Rohdatenexport bleiben sichtbar.

Vorgeschlagene neue API-Familie: `/api/sniffer/devices`, `/sessions`, `/status`,
`/live` und `/export`. Authentifizierung und CSRF-Schutz werden vom bestehenden
Dienst übernommen und für Servicezugriffe überprüft. Es gibt keine API für freie
Shellbefehle. Schnittstellenkonfiguration erhält nur eng begrenzte Rechte; der
Webserver läuft nicht pauschal als root.

Der MVP ist ein Monitor. Aktive Diagnose und Parametrierung sind spätere getrennte
Funktionen mit Profilprüfung, Berechtigung, Sicherung, Änderungsvergleich und
Rücklesen wie in Plan 1. Ein aufgezeichneter Datenstrom wird niemals automatisch
an eine reale Anlage zurückgespielt.

## 9. Zeitstempel und Aussagegrenzen

Baudrate, Datenbits, Parität und Stopbits müssen zur Leitung passen. Der geplante
Suchmodus darf Kandidaten ausschließlich empfangend prüfen und als unbestätigt
bewerten. Ein FTDI-Mitschnitt enthält UART-dekodierte Bytes unter der jeweiligen
Einstellung, keinen vollständigen Signalverlauf. Eine mit falscher Baudrate
aufgenommene Sitzung lässt sich damit nicht verlustfrei nachträglich umdekodieren.
Ohne Verkehr oder eindeutige Protokollnachweise bleiben die Parameter unbekannt.
Die Suchphase wird von einer bestätigten normalen Aufzeichnung getrennt.

Jeder Empfangsblock erhält Sitzungskennung, Quellkanal, fortlaufende Blocknummer,
Byteoffset und monotone Host-Empfangszeit. Bei gültiger Uhr wird die Zuordnung zu
UTC zusätzlich gespeichert; Zeitkorrekturen erzeugen ein eigenes Ereignis.

USB-Serial überträgt gepufferte Daten. Die Host-Empfangszeit eines Blocks ist kein
exakter Leitungszeitstempel jedes Bytes. Zwei FTDI-Kanäle besitzen keine gemeinsame
Hardware-Zeitbasis. Die zeitliche Reihenfolge nahe beieinander liegender Ereignisse
beider Richtungen kann deshalb unsicher sein. Latenztimer und Paketierung werden
gemessen und dokumentiert, nicht als feste Zeitauflösung ausgegeben. [FTDI zur USB-Latenz](https://ftdichip.com/wp-content/uploads/2024/03/AN232B_04_DataThroughput_LatencyandHandshaking.pdf)

Eine Telegrammgrenze, die ausschließlich aus kurzen Pausen zwischen einzelnen
Bytes entsteht, kann damit nicht immer sicher rekonstruiert werden. Dafür ist
gegebenenfalls ein Erfassungsgerät mit Hardwarezeitstempeln nötig. CAN verwendet
verfügbare Kernel-/Adapterzeitstempel mit dokumentierter Bedeutung und Genauigkeit.

## 10. Speicherung, Kapazität und Verlustanzeige

Die Rohdaten werden unverändert in blockweise geschriebenen, versionierten
Segmentdateien mit Längenprüfung, Prüfsummen und Sitzungsindex gespeichert. Die
SQLite-Datenbank verwaltet Sitzungsmetadaten und ausgewählte Decoderergebnisse,
nicht jedes einzelne serielle Byte als eigene Zeile. Rohaufzeichnungen liegen
außerhalb des Quell-/Releasebaums, beispielsweise unter `/var/lib/elena-sniffer`.

Das bestehende Telemetriejournal, seine dauerhaften Bestätigungen, Nutzdaten-
identitäten und Speichergrenzen werden nicht für Rohmitschnitte umfunktioniert.
CAN-/Serial-Empfänger dürfen nicht hinter dessen SD-Schreibmutex warten. Globale
SD-Last wird dennoch berücksichtigt; lange Exporte lesen vorzugsweise geschlossene
Segmente statt dauerhafte Datenbanksnapshots zu halten.

Startwerte für den Prototyp, nach Geräteprüfung anzupassen:

| Parameter | Entwurf |
|---|---|
| Serielle Kanäle | Zwei |
| Erste Lastprüfung | Je 115200 Baud, 8N1; reale Leitungseinstellung bleibt maßgeblich |
| Empfangspuffer | Zusammen höchstens etwa 4 MiB zusätzlicher RAM als Ausgangsbudget |
| Rohdatenkontingent | 512 MiB, getrennt von Telemetrie und Historie |
| Mindestreserve auf SD | 512 MiB; bei Unterschreitung keine neue Aufzeichnung |
| Segmentgröße | Etwa 16 MiB, zusätzlich zeitlich abschließbar |
| Dauerhafte Synchronisation | Zielintervall 0,5–1 s, unter SD-Last zu messen |
| Liveausgabe | Begrenzt und gebündelt; keine Einzelbyte-Webmeldungen |

Bei zwei dauerhaft belegten Leitungen mit je 115200 Baud und 8N1 entstehen
`2 × 115200 / 10 = 23040 Byte/s`, also ungefähr **79,1 MiB Rohdaten pro Stunde**.
Index, Metadaten und Dateisystem kommen hinzu. Bei verdoppelter Baudrate verdoppelt
sich das Rohdatenvolumen. Eine pauschale Kompressionsquote wird nicht vorausgesetzt.

Die Oberfläche unterscheidet empfangene, gepufferte und dauerhaft gespeicherte
Bytes. RAM-/Kernelüberläufe, USB-Abbrüche, voller Speicher und Schreibfehler
erzeugen sichtbare Lücken bzw. einen Sitzungsabbruch. Nicht verfügbare Hardware-
Fehlerzähler werden als unbekannt gekennzeichnet. Bei Kontingentende wird die
Aufzeichnung beendet; automatisches Löschen älterer Sitzungen wäre eine gesondert
wählbare Aufbewahrungsregel. Ein Stromausfall kann den noch nicht synchronisierten
Rest verlieren. Wiederanlauf prüft den letzten Block und kennzeichnet unvollständige
Dateien, statt sie als vollständigen Mitschnitt auszugeben.

## 11. Abgrenzung zu Simulation und ELENA

Aufzeichnungen realer Schnittstellen werden niemals mit simulierten Ersatzwerten
gefüllt. Nachträgliche Auswertung arbeitet auf Kopien bzw. unveränderten Sitzungen
und speichert die Decoder-/Profilversion. Ein Replay ist zunächst ausschließlich
in isolierten Testumgebungen, etwa `vcan`, zulässig und trägt die Kennzeichnung
„Simulation/Replay“.

Rohmitschnitte werden standardmäßig nur lokal gespeichert. Das bestehende strenge
ELENA-Telemetrieschema erhält keine ungeprüften Rohdatenfelder. Eine spätere
Übernahme dekodierter Zustände benötigt eigene Quellenzuordnung, geprüfte
Qualitätskennzeichnung und separate Geräteidentität. Automatisches Hochladen von
Serviceprotokollen ist kein Bestandteil dieses Plans.

## 12. Umsetzung und Abnahme

| Stufe | Ergebnis | Abnahme |
|---|---|---|
| A: Inventar | Hub, beide FTDI, RT3070 und OS dokumentiert | Treiber, Identitäten, Versorgung, stabile Gerätezuordnung |
| B: WLAN | Service-AP mit vorhandenem Stick | Android-Anmeldung, DHCP, Offline-Webzugriff, Neustart und LAN-Rückweg |
| C: RS232 | Zwei kontinuierliche Empfangskanäle | Generierte Sequenzen/Prüfsummen vollständig; TAP-Ausgänge nachweislich getrennt |
| D: Oberfläche/Dateien | Neue Ansichten, Sitzungen und Export | Browserabbruch, Anzeige einfrieren, Filter und großer Export verlieren keine Rohdaten |
| E: Parallelbetrieb | Sniffer und 16 Aufzüge zusammen | CPU/RAM, SD-Latenz, verpasste Simulationstakte, ELENA-Quittierung und Warteschlangen vor/nach Zuschaltung vergleichen |
| F: CAN | Zusätzlicher SocketCAN-Adapter | Listen-only am Prüfbus, Standard/Extended, Fehler, Filter, Ressourcen-Sperren |
| G: Profile | Erste dokumentierte Steuerung | Rohdaten und dekodierte Werte gegen Referenz und Unterlagen vergleichen |
| H: Dauerlauf | Definierte Betriebsgrenze | Mindestens 24 h mit geprüften Zählern und wiederholten USB-/SD-Fehlerfällen |

Erste Parallelprüfung: 30 Minuten mit 16 Simulationen im bisherigen Profil und
Fünf-Sekunden-Telemetrieintervall, zwei seriellen Generatoren mit je 115200 Baud
sowie einer Android-Liveansicht. Danach höhere Raten und CAN getrennt vermessen.
Der Pi 1 wird erst für den tatsächlich geprüften Lastbereich freigegeben. Bei
Überlast werden Anzeige-/Decoderlast reduziert oder eine Betriebsgrenze gemeldet;
Rohdaten werden nicht still ausgedünnt und Simulationen nicht ungefragt beendet.

Zusätzlich prüfen: Abziehen und Vertauschen der Adapter, Neustart mitten in einer
Datei, voller Datenträger, langsame SD, ungültige Uhr, doppelte Portbelegung,
SDO-Konflikt mit Listen-only und unerlaubte Schreibversuche. Ohne angeschlossene
Referenzquelle lässt sich Verlustfreiheit nicht allein aus leeren Fehlerzählern
ableiten.

Vor Veröffentlichung werden neue Module und Hilfsdienste in den vorhandenen
Headless-Build-/Artefaktprüfweg aufgenommen. Herkunftsmerkmale, native Binäridentität
und Webdateien werden erhalten bzw. geprüft; private Nachweise bleiben außerhalb
des Pakets. Der vorliegende Dokumentationsauftrag installiert oder aktiviert
keinen Sniffer und verändert keine Anlagen- oder Netzwerkkonfiguration.

## 13. Entscheidung und offene Punkte

Der vorhandene Aufbau reicht als Grundlage für den **RS232-Sniffer-Prototyp**.
Für den bidirektionalen Anschluss fehlt noch ein geprüfter Empfangs-TAP bzw.
Messabgriff. Für **CAN** ist zusätzliche Hardware erforderlich. Der benannte
RT3070-Stick ist ein nachvollziehbarer Linux-AP-Kandidat; die konkrete Hardware-
Abnahme steht noch aus.

Vor Beginn der Implementierung klären:

1. Zielgeräte, Anschlussbelegung und elektrische Schnittstelle der ersten Strecke.
2. RS232-Baudrate, Parität und benötigte Handshake-Signale.
3. Aktiver oder busgespeister Hub und Versorgung unter gleichzeitiger Last.
4. Galvanisch getrennter TAP bzw. geeigneter USB-CAN-Adapter für die erste CAN-Anlage.
5. Protokollunterlagen, erste Decoder und Umfang einer späteren Parametrierung.

## Quellen

Abruf: 16. Dezember 2026. Die Hardwarebezeichnungen des Hubs und des BIGtec-Sticks
beruhen auf den Nutzerangaben; die praktische Geräteprüfung bleibt erforderlich.

- **F1:** [FTDI UC232R-10-NE, Produktseite](https://ftdichip.com/products/uc232r-10-ne/).
- **F2:** [FTDI UC232R, Datenblatt Version 1.1](https://ftdichip.com/wp-content/uploads/2023/07/DS_UC232R.pdf), insbesondere Anschlussbelegung und Schaltung.
- **F3:** [FTDI: Data Throughput, Latency and Handshaking](https://ftdichip.com/wp-content/uploads/2024/03/AN232B_04_DataThroughput_LatencyandHandshaking.pdf).
- **L1:** [Linux Wireless: rt2800usb](https://wireless.docs.kernel.org/en/latest/en/users/drivers/rt2800usb.html).
- **L2:** [Linux-Kernel: rt2800usb-Gerätetabelle](https://github.com/torvalds/linux/blob/master/drivers/net/wireless/ralink/rt2x00/rt2800usb.c).
- **L3:** [Linux-Kernel: SocketCAN](https://www.kernel.org/doc/html/latest/networking/can.html).
- **L4:** [Linux Wireless: iw](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html).
- Vorhandener WLAN-Stick: [vom Nutzer genannter Amazon-Artikel](https://www.amazon.de/dp/B00403QTIU), BIGtec/RT3070 laut ergänzender Nutzerangabe.
- Projektbezug: [CANopen-Adapter](../simulator_headless/protocols/canopen.py) und [Headless-Handbuch](../simulator_headless/BENUTZERHANDBUCH.md).
