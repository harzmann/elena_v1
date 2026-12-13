# Notruf-Schaltplaene Serie V01

Stand 12.12.2026. **Entwicklungsentwurf, keine Fertigungsfreigabe.**

## Oeffnen

- Schaltplaene_Notruf_Serie_V01.pdf: gesamter Satz mit Entwurfsbericht und Herstellerlinks.
- Z_Zentrale_V01.pdf: Zentrale.
- S_Sprechstelle_V01.pdf: Sprechstelle, fuer Fahrkorb/Maschinenraum identisch.
- M_LTE_VoLTE_V01.pdf: optionale Modemkarte.
- I_IO_8x8_V01.pdf: optionale I/O-Karte.
- START_Schaltplaene_V01.html: lokale Dateiauswahl mit relativen Links.

## Elektrische Festlegungen

Zentrale: ein ESP32-S3-WROOM-1-N16R8, WIZ850io (W5500/RJ45), ADIN2111 fuer zwei SPE-Links.
Sprechstelle: ESP32-S3, ADIN1110, INMP441 und MAX98357A. Versorgung und Daten auf einem Paar, Punkt-zu-Punkt.
SPoE Klasse13: nominal55V, maximal7.7W am PD vor DC/DC-Verlusten.
LTE: SIM7600E-H mit AT-UART plus digitalem PCM, Pegelanpassung3.3/1.8V. VoLTE/PCM ist bestellcode-, firmware- und betreiberabhaengig.
I/O: 8 isolierte5...30V-Eingaenge; 8 Plus schaltende Ausgaenge, **je Kanal eigener 5/12/24V-Wahlschalter**.
Die drei Feldspannungen werden extern eingespeist. Gemeinsame Feldmasse, galvanisch von der Zentrale getrennt.
**Vorlaeufig0.5A/Kanal**; 4A gleichzeitig. Keine Praezisionsspannungsquelle; Dioden-/Schaltverluste beachten.
USB-C ist Daten-/Konfigurationsanschluss, keine Versorgung des kompletten Systems.

## Unbedingt den Ausarbeitungsstand beachten

PSE und PD sind als Einzelbauteilschaltungen ausgearbeitet: LTC4296-1, MOSFETs, Sense-R,
SCCP-Sender/-Empfaenger, Snubber, Daten-/Leistungskopplung sowie LTC9111-Gleichrichter und Hot-Swap.
Die Zentrale verwendet fuer55V ein externes DDR-120B-48-DIN-Modul (V.ADJ=55V), das im Zentralengehaeuse sitzt.
Die Sprechstelle verwendet einen fertigen isolierten THN30-4811WI-DC/DC statt des im alten Konzept genannten LT8304.
Die hohe Typenleistung dieses Moduls wird hier NICHT ausgeschoepft: Ziel5V/<=1A, maximal7.7W am PD inkl.Verlusten.
Die Wandlerfreigabe erfolgt ueber PD_EN und zwei Transistoren auf dem Remote-Eingang.
**Magnetics-Anschluesse A1/A2/B1/B2 und P1/P2/S1/S2 sind funktionale Wicklungsklemmen.**
Diese muessen anhand des exakten Datenblatts auf physische Pads abgebildet werden; Punktlage beachten.
BUK/PSMN-Anschluss mb bezeichnet die Drain-Montagebasis. Erfordert entsprechende Padzuordnung im Footprint.
Bauteil-Footprints, Kabel/Stecksystem und Schaltertyp sind offen. PSE-Referenz RevA und Surge-/SOA-Abstimmung gegenpruefen.
Dies ist ein vollstaendiger elektrischer Entwicklungsentwurf mit Kaufmodulen, kein fertigungsfreigegebener PCB-Datensatz.

Die gezeichneten Schaltungen verwenden signalbenannte Netzlabels:
gleiche Netznamen sind **innerhalb einer Baugruppe** elektrisch verbunden, ueber alle Unterblaetter hinweg.
Netze sind zwischen den vier separaten Baugruppen nur ueber die dokumentierten Stecker verbunden.
Bezeichnungen A/K, C/E/B und G/S/D am Bauteil gelten funktional.
Pin_Netzliste_V01.csv listet jeden Pin inklusive absichtlicher NC-Verbindungen.
Die KiCad-Dioden/LEDs haben Pin1=K, Pin2=A. Bei spaeterer Footprintzuweisung jedes Package gegenpruefen.

## KiCad weiterbearbeiten

Jede Baugruppe hat ein eigenes Verzeichnis unter kicad_legacy/Z, S, M, I.
Dort Z_START.sch, S_START.sch, M_START.sch bzw.I_START.sch in KiCad importieren und unter aktuellem Format speichern.
Notruf.lib, sym-lib-table und Cache-Bibliothek liegen jeweils bei. Die Darstellung verwendet lokale projektspezifische Symbole.
Kein KiCad ist hier installiert: **Import/Anzeige und ERC wurden nicht in KiCad getestet**.
Pin-Typen der generierten Symbole sind vor dem ERC fachlich zuzuordnen; alle stehen bisher auf passiv.
Keine PCB-/Gerberdaten. Die CSV/JSON-Dateien sind fuer Review und Weiterverarbeitung geeignet.

## Umsetzung und Verifikation

LTC4296-1 benoetigt zusaetzlich zum SPI je Port SCCP-TX und SCCP-RX direkt am ESP32.
GPIO6/15/16/48 sind dafuer reserviert. NET_RST_N, IO_PRESENT, IO_RST_H_N und USB_DET liegen auf dem I2C-Expander.
SCCP muss vor Freigabe der vollen PSE-Spannung implementiert und geprueft werden. 55V-Quelle mindestens30W vorsehen.
MODEM_OK ist durch Q11 invertiert: LOW bedeutet STATUS18=HIGH; Firmware entsprechend auswerten.

V09 hat bisher das direkte Labor-SIP-Profil. Provider-SIP, SPE-/SCCP-Treiber, PCM-Modemtreiber und Ausgangs-Heartbeat
sind Firmwarearbeit; die bestehende Firmware wurde fuer diesen Plan nicht veraendert.
Betrieb der gezeichneten eigenen Boards erfordert eine neue Boarddefinition.
Watchdog-Jumper im Labor offen lassen, bis WDI implementiert und Boot-/Updatezeiten geprueft sind.
Die Eingangsbestueckung LM334M begrenzt den vorlaeufigen Laborbereich auf0...60C.
Entwurfsbericht_V01.pdf beschreibt Mess-/Abnahmepunkte. Pruefbericht_V01.json enthaelt nur Generator-/Strukturpruefungen,
keine Behauptung elektrischer Funktion, Normkonformitaet oder Fertigungsreife.

## Reproduzieren

Python mit reportlab und pypdf:
python tools/build_series_schematics_v01.py

Der Generator benoetigt daneben tools/series_spe_circuits_v01.py (im ZIP enthalten).
Historische V09-Unterlagen und Firmware bleiben unveraendert.
