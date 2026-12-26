# Plan 1: Mobiles CAN-Servicegerät auf ESP32-S3

Version 0.1 · 16. Dezember 2026 · Copyright © 2026 Jörg Harzmann.

Status: Architektur- und Entwicklungsplan. Die beschriebenen Servicefunktionen
sind noch nicht implementiert oder für eine reale Aufzugssteuerung abgenommen.
Alternative: [Sniffer im ELENA Simulation Lab auf dem Pi](PLAN_Sniffer_Integration_Pi_Simulation_Lab.md).

Für eine displaylose USB-Erfassungsbaugruppe am Pi siehe den ergänzenden
[Plan mit isoliertem RS232-Abgriff und CAN](PLAN_ESP32_S3_Servicebaugruppe_RS232_CAN_USB.md).

## 1. Ziel

Das vorhandene Waveshare-Testboard wird als eigenständiges, mobiles Servicegerät
genutzt. Ein Techniker bedient es am Touchdisplay oder über den Browser eines
Android-Geräts. Es soll CAN-Verkehr aufzeichnen, unterstützte Steuerungszustände
darstellen, Parameter lesen und später ausgewählte Parameter kontrolliert ändern.

Die bisherige Notrufzentrale bleibt ein eigener Firmwarezweig. Das Servicegerät
übernimmt während der Entwicklung keine Notruffunktion. Eine gemeinsame Hardware
bedeutet keine automatische Übernahme aller bisherigen Firmwarefunktionen.

## 2. Vorhandene Hardware und Grenzen

Die Projektunterlagen nennen als Testzentrale das **Waveshare
ESP32-S3-Touch-LCD-4.3B**. Der Hersteller dokumentiert CAN und RS485, 16 MB Flash,
8 MB PSRAM, einen MicroSD-Steckplatz und ein 800 × 480 Pixel großes Touchdisplay.
Diese Ausstattung eignet sich als Grundlage für den Prototyp. [Waveshare-Herstellerangaben](https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B)

| Bestandteil | Geplante Verwendung |
|---|---|
| CAN-Anschluss mit Transceiver | Eine Verbindung zur Steuerung |
| RS485 | Spätere zusätzliche Serviceprotokolle |
| WLAN | Kennwortgeschützter lokaler Access Point |
| MicroSD | Rohmitschnitte, Parametersicherungen und Änderungsprotokolle |
| Flash | Firmware und fertig gebaute Webdateien |
| PSRAM | Begrenzte Arbeits- und Empfangspuffer, Display |
| Touchdisplay | Lokale Statusanzeige und Bedienung ohne Telefon |

Der ESP32-S3 besitzt einen TWAI-Controller für klassisches CAN mit 11- und
29-Bit-IDs; CAN-FD wird von diesem Controller nicht unterstützt. Controller und
elektrischer Transceiver sind verschiedene Komponenten. Das Waveshare-Board
stellt den Busanschluss bereit; seine konkrete Revision und Schaltung werden vor
der Verdrahtung geprüft. [Waveshare](https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B), [Espressif TWAI](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html)

Für den Feldeinsatz sind Buspegel, Bezugspotential, galvanische Trennung und die
Terminierung zu klären. Die isolierten digitalen Ein-/Ausgänge des Boards sind
kein Nachweis einer galvanisch getrennten CAN-Schnittstelle. Ein Abschluss wird
nur entsprechend der vorhandenen Bustopologie zugeschaltet.

## 3. Architektur

```mermaid
flowchart LR
    A["Android-Browser"] <-->|"Lokales WLAN"| W["Webserver und Service-API"]
    T["Touchdisplay"] <--> S["Serviceverwaltung"]
    W <--> S
    S <--> P["Steuerungsprofil und Protokolladapter"]
    P <--> C["TWAI und CAN-Transceiver"]
    C <-->|CAN| L["Aufzugssteuerung"]
    C --> Q["Begrenzte Empfangspuffer"]
    Q --> D["SD-Aufzeichnung"]
    S --> D
```

Die React-Oberfläche wird auf dem Entwicklungsrechner gebaut und als statische
Dateien auf dem Gerät abgelegt. React läuft im Browser. Auf dem ESP32 laufen
Webserver, CAN-Verarbeitung und Servicefunktionen als C/C++-Firmware, vorzugsweise
auf ESP-IDF-Basis. Ein Node.js-Laufzeitsystem auf dem Gerät ist nicht vorgesehen.
Die Python-Anwendung des Pi wird deshalb nicht unverändert auf den ESP32 kopiert.

CAN-Empfang, Speicherung, Webzugriff und Display erhalten getrennte Aufgaben mit
begrenzten Warteschlangen. Ein langsamer Browser darf keine CAN-Empfangsschleife
blockieren. Die Anzeige darf Daten verdichten; der Rohmitschnitt darf dadurch
keine zusätzlichen Daten verlieren.

## 4. Zugriff vom Android-Gerät

Vorgesehen ist ein eigener WLAN-Access-Point, beispielsweise mit SSID
`ELENA-Service-<Gerätekennung>`. Der ESP32-S3 unterstützt Soft-AP sowie den
kombinierten AP-/Clientbetrieb. Die gleichzeitige Internetanbindung ist eine
Option, keine Voraussetzung für die lokale Bedienung. [Espressif WLAN](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/network/esp_wifi.html)

- Individuelles WLAN-Kennwort und Anmeldung an der Serviceoberfläche.
- DHCP für das Telefon; feste Geräteadresse im Service-WLAN, beispielsweise
  `192.168.4.1`, nach Prüfung auf Adresskonflikte.
- QR-Code für WLAN-Verbindung und Öffnen der Serviceoberfläche auf dem Display.
- Sämtliche Webdateien lokal; keine zur Bedienung notwendigen Internet-CDNs.
- Bei Android-Hinweis „kein Internet“ Verbindung beibehalten.
- Für den späteren Schreibbetrieb geschützte Sitzung und ein dokumentiertes
  Verfahren zur Vertrauensstellung für lokale HTTPS-Zertifikate vorsehen.

USB-Netzwerkzugriff bleibt eine zusätzliche Entwicklungsoption. Die native
USB-Schnittstelle allein garantiert keine kompatible Netzwerkverbindung zu jedem
Android-Gerät. USB-Geräteklasse, Treiber, Stromversorgung und das konkrete Telefon
werden separat geprüft. Der erste Prototyp verwendet WLAN als Hauptzugang.

## 5. Drei klar getrennte Betriebsarten

| Betriebsart | Verhalten am CAN-Bus | Funktionen |
|---|---|---|
| Monitor | Hardware-Listen-only, keine ACK-/Fehler-/Anfragetelegramme des Geräts | Rohframes, Statistik, bekannte Zustände dekodieren |
| Diagnose | Explizit freigegebene aktive Leseanfragen | Unterstützte Parameter und Fehlerspeicher abfragen |
| Parametrieren | Freigegebene Schreibverfahren des ausgewählten Profils | Parameter sichern, ändern und zurücklesen |

Listen-only ist der Startzustand. Ein passiver Monitor kann nur bereits
vorhandenen Verkehr auswerten. Auch eine reine Parameter-Leseabfrage, etwa ein
CANopen-SDO-Upload, benötigt dagegen Sendetelegramme. „Nur lesen“ und „elektrisch
nur mithören“ sind deshalb verschiedene Betriebsarten. Der TWAI-Treiber bietet
einen eigenen Listen-only-Modus. [TWAI-Dokumentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html)

Ein freier Telegrammsender oder automatisches Replay auf reale Steuerungen ist
nicht Bestandteil der ersten Ausbaustufe. Sicherheitsrelevante Änderungen setzen
das passende Herstellerverfahren und den vorgesehenen Servicezustand voraus.

## 6. Steuerungsprofile statt universeller Programmierbehauptung

Für jede unterstützte Steuerung wird ein versioniertes Profil benötigt:

- Hersteller, Typ und unterstützte Firmwarestände.
- Anschlussbelegung, CAN-Bitrate, Kennungen und Teilnehmerzuordnung.
- Protokoll: CANopen/CiA-417 oder dokumentiertes herstellerspezifisches Verfahren.
- Parameter- bzw. Objektbeschreibung mit Datentyp, Einheit, Skalierung und Grenzen.
- Kennzeichnung lesbarer, flüchtig schreibbarer und dauerhaft speicherbarer Werte.
- Zugangsverfahren, erforderlicher Betriebszustand und Reihenfolge der Befehle.
- Fehlerantworten, Zeitüberschreitungen und Verhalten bei Verbindungsabbruch.

Das Vorhandensein einer CAN-Buchse reicht für diese Informationen nicht aus.
Unbekannte Telegramme bleiben als Rohdaten sichtbar und werden nicht als
verstandene Steuerungszustände ausgegeben.

Die erste Parametrierfunktion beschränkt sich auf einen dokumentierten,
unkritischen Testparameter an einer ausgewählten Prüfsteuerung. Firmwareflashen
und Änderungen von Steuerungsprogrammen sind getrennte Projekte mit eigenen
Bootloader-, Versions-, Integritäts- und Wiederanlaufprüfungen.

## 7. Bedienoberfläche

Die Weboberfläche erhält eigene, gut lesbare Ansichten:

1. **Verbindung:** Profil, Busstatus, Bitrate, Betriebsart und empfangene Frames.
2. **Livewerte:** Etage, Richtung, Türen, Last und Fehler, soweit das Profil sie
   tatsächlich liefert; unbekannte Werte ausdrücklich kennzeichnen.
3. **CAN-Monitor:** Zeit, ID, Standard/Extended, Flags, Länge, Hexdaten und Filter.
4. **Parameter:** Suche, Einheit, Beschreibung, aktueller und geplanter Wert.
5. **Sicherungen:** Parametersätze exportieren und zwei Stände vergleichen.
6. **Protokolle:** Mitschnitte, Änderungen, Diagnosemeldungen und Speicherstatus.

Parameterbearbeitung erfolgt als eigene große Ansicht. Rohdaten lassen sich
herunterladen. Eine eingefrorene Bildschirmansicht unterbricht die Aufzeichnung
nicht; „Aufzeichnung stoppen“ ist ein eigener Befehl.

## 8. Aufzeichnung und Pufferung

Rohframes erhalten eine Sitzungskennung, fortlaufende Nummer, monotone Zeit,
optional gültige UTC-Zeit, CAN-ID, Flags und unveränderte Nutzdaten. Gespeichert
werden außerdem Profilversion, Buskonfiguration sowie erkannte Überläufe und
Verbindungsunterbrechungen.

SD-Schreiben erfolgt blockweise in einer eigenen Aufgabe. RAM ist ein endlicher
Puffer und kein Ersatz für dauerhafte Speicherung. Die Oberfläche unterscheidet
empfangen, zum Schreiben vorgemerkt und dauerhaft gespeichert. Fehlende SD-Karte,
voller Speicher und Schreibfehler werden angezeigt. Eine verlustfreie
Vollaufzeichnung bei maximaler Buslast wird erst nach entsprechendem Lasttest
zugesagt. Bei Kapazitätsende wird die Aufzeichnung mit sichtbarem Grund beendet;
stilles Überschreiben wichtiger Sitzungen ist nicht die Vorgabe.

Zeitkorrekturen verändern keine bereits vergebenen monotonen Zeitstempel.
Ohne gültige Uhr läuft die Aufzeichnung mit relativer Zeit und entsprechender
Kennzeichnung weiter.

## 9. Ablauf einer Parameteränderung

1. Steuerung, Firmwarestand und Profilzuordnung prüfen.
2. Istwerte auslesen und Sicherung mit Zeit, Gerät und Profilversion anlegen.
3. Geplante Änderungen mit Datentyp, Wertebereich und Abhängigkeiten prüfen.
4. Änderungsvergleich anzeigen und Schreibbetrieb gezielt freigeben.
5. Dokumentierte Befehlsfolge mit begrenzten Zeitüberschreitungen ausführen.
6. Betroffene Werte erneut auslesen und Ergebnis protokollieren.
7. Bei unklarem Ergebnis keine blinden Wiederholungen nicht-idempotenter Befehle;
   Zustand erneut ermitteln und Herstellerverfahren anwenden.

Eine automatische Rücksicherung wird nur angeboten, wenn die betreffende
Steuerung dies in der vorliegenden Situation nachweislich unterstützt.

## 10. Entwicklung und Abnahme

| Stufe | Ergebnis und Nachweis |
|---|---|
| A: Hardware | Boardrevision, CAN-Schaltung, Isolation, Terminierung und Versorgung dokumentiert |
| B: Monitor | Listen-only auf Prüfbus; 11-/29-Bit-Frames, Filter, Fehler und Überlaufanzeige geprüft |
| C: Web/SD | Android-Zugriff, lokale Dateien, SD-Export, langsamer Client und Abbruch geprüft |
| D: Profil | Bekannte Telegramme gegen Herstellerbeschreibung und Referenzgerät dekodiert |
| E: Diagnose | Aktive Leseanfragen ohne unbeabsichtigte Schreib-/Bewegungsbefehle geprüft |
| F: Parameter | Sicherung, Vergleich, Freigabe, Rücklesen und Abbruch an Prüfsteuerung geprüft |
| G: Dauerlauf | Gleichzeitige Bus-, SD-, Display- und WLAN-Last mit vollständigem Zählerabgleich |

Abnahmedaten enthalten Generatorsequenzen bzw. bekannte Referenzmitschnitte,
Empfangs-/Speicherzähler und sichtbare Lücken. Ein erfolgreiches Webbild allein
ist kein Nachweis einer vollständigen CAN-Aufzeichnung.

Vor einer Lieferung wird das neue Serviceziel in den bestehenden Firmware-Build-
und Artefaktprüfweg aufgenommen. Vorhandene Herkunftskennungen bleiben erhalten;
fertige BINs werden geprüft. Private Herkunftsnachweise werden nicht ausgeliefert.

## 11. Noch benötigte Angaben

- Erste Aufzugssteuerung: Hersteller, Typ, Firmware und Serviceunterlagen.
- CAN-Protokoll, Bitrate, Anschlussbelegung und vorhandene Bustopologie.
- Ziel der ersten Schreibfunktion: Parameteränderung, nicht pauschal Firmwareupdate.
- Android-Modell für den Verbindungstest.
- Entscheidung zur galvanisch getrennten CAN-Ankopplung für den Feldeinsatz.

## Quellen

Abruf: 16. Dezember 2026. Herstellerangaben sind Grundlage der Planung, keine
Abnahme des konkreten Geräts.

- **W1:** [Waveshare ESP32-S3-Touch-LCD-4.3B](https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B).
- **E1:** [Espressif: ESP32-S3 TWAI](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html).
- **E2:** [Espressif: ESP32-S3 Wi-Fi](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/network/esp_wifi.html).
- Projektbezug: [ELENA Labor V0.10](SOFTWARE_V10.md).
