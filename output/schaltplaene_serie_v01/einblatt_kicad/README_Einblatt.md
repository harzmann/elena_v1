# Einblatt-Schaltplaene V01

Vier vollstaendige Schaltungen, je Baugruppe genau eine Seite. Native KiCad-PDF-Exporte in Schwarzweiss.

- Zentrale: A1 quer, 190 Bauteile.
- Sprechstelle: A1 quer, 113 Bauteile.
- 8 DI / 8 DO Erweiterung: A0 quer, 277 Bauteile.
- LTE / VoLTE Erweiterung: A2 quer, 50 Bauteile.

Die A4-Datei enthaelt denselben vollstaendigen Inhalt als skalierte Vektoransicht. Die Schrift ist auf einem A4-Ausdruck besonders bei Zentrale und I/O klein; fuer Detailarbeit die jeweilige Originalgroesse verwenden.

Alle 630 Bauteile und 2146 Pins sind einzeln enthalten. Keine Abkuerzung der I/O-Kanaele durch ein einzelnes Beispiel. Bauteilwerte und Pin-Netz-Zuordnungen wurden gegen die direkt von KiCad exportierten XML-Netzlisten abgeglichen.

Unter KiCad_Einblatt/<Baugruppe>/<Baugruppe>_Einblatt.kicad_sch liegen die bearbeitbaren Einblattdateien. Symbole sind eingebettet. Darstellungsanpassungen: kuerzere passive Anschlusslinien, kompaktere Anordnung, Funktionsrahmen. Die mehrseitigen Detailfassungen bleiben bestehen.

Die PDF-Ausgabe verwendet --exclude-drawing-sheet --no-background-color --black-and-white. Die Kopf-/Fusszeilen und Rahmen gehoeren zur KiCad-Zeichnung.

Entwicklungsentwurf ohne Fertigungsfreigabe;0.5A je Ausgang vorlaeufig. Die Zusammenfassung aendert den elektrischen Entwicklungsstand nicht.
