# Notruf V02 - vollstaendige Einblatt-Stromlaufplaene

Je Baugruppe eine eigenstaendige, bearbeitbare KiCad-9-Schaltung mit eingebetteten Symbolen. Die PDFs werden direkt mit kicad-cli exportiert. Das Gesamt-PDF enthaelt vier Seiten.

## Darstellung

IEC-Widerstaende, Kondensatoren, Dioden, LEDs, Sicherungen, Schalter, MOSFETs, Bipolartransistoren, gekoppelte Wicklungen mit Punktmarkierung, Puffer und Optokoppler. Lokale Signalnetze sind innerhalb der Funktionsgruppen direkt verdrahtet. Abblockkondensatoren gleicher Versorgung sind in parallelen Baenken zusammengefasst. Versorgung und Masse verwenden eigene KiCad-Powersymbole. Netzlabels verbinden entfernte Gruppen auf demselben Blatt. Die sechzehn I/O-Kanaele sind einzeln dargestellt.

Die grossen ICs und Module verwenden eigene funktional angeordnete Symbole mit den bisherigen Pinnummern. Gleichartige Versorgungsanschluesse koennen als gestapelte Pins dargestellt sein; alle physischen Pins sind in der KiCad-Netzliste und der Pinabgleich-CSV enthalten. Magnetics-Klemmen bleiben funktionale Wicklungsbezeichnungen; die Zuordnung zu Package-Pads ist offen.

## Pruefung und Entwurfsstand

Alle 630 Bauteile und 2146 Pins wurden erst mit den urspruenglichen Legacy-KiCad-Dateien und anschliessend mit dem nativen KiCad-XML-Export verglichen. Fuer jedes Netz muss die Menge seiner angeschlossenen Bauteilpins exakt gleich sein. Bauteilwerte und elektrische Verbindungen sind unveraendert. Beabsichtigte NC-Pins bleiben isoliert. Rein interne, direkt verdrahtete Netze verwenden teilweise automatische KiCad-Namen, damit keine unnoetigen Netztexte in den Schaltungsgruppen stehen. Die CSV dokumentiert die Zuordnung zwischen Original- und KiCad-Netznamen.

Die Pin-Elektriktypen der eigenen IC-Symbole sind noch passiv. Der Netzlistenabgleich ist deshalb kein bestandener elektrischer ERC und kein Funktionsnachweis. Footprint-Zuordnung, Datenblatt-/Padpruefung, Magnetics, Leistungs-/Schutzdimensionierung und Hardwaretests bleiben Aufgaben vor einer Fertigungsfreigabe. I/O-Ausgangsstrom weiterhin vorlaeufig 0,5 A je Kanal.

## Dateien

KiCad/<Baugruppe>/<Baugruppe>_Stromlauf_V02.kicad_sch: native Schaltung; daneben das Projekt.
PDF/<Baugruppe>_Stromlauf_V02.pdf: ein Blatt je Baugruppe.
Netzlisten/: direkte KiCad-XML-Exporte.
Pruefbericht_Stromlauf_V02.json und Pinabgleich_Stromlauf_V02.csv: vollstaendige Vergleichsergebnisse.

Generator im Projekt: tools/build_stromlauf_v02.py. Voraussetzungen: vorhandene V01-Quellen und die lokale Docker-Installation mit dem KiCad-Image dtco-k3-kicad:20261102.

## Blattgroessen

- Zentrale: A0 quer.
- Sprechstelle: A1 quer.
- 8 DI / 8 DO: A0 quer.
- LTE / VoLTE: A1 quer.
