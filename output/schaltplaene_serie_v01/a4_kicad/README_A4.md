# Direkter KiCad-PDF-Export V01 / A4
Stand12.12.2026. A4 quer (297x210mm), Schwarzweiss, Vektor-PDF.
Der Gesamtsatz wird mit dem unveraenderten KiCad-PDF-Exporter9.0.2 erzeugt. Nur das Zusammenfuehren der vier Baugruppen-PDFs erfolgt mit pypdf.
Es handelt sich nicht um eine Skalierung der bisherigen ReportLab-PDF.

Die vorhandenen Legacy-.sch/.lib wurden fuer die Ausgabe in eine separate moderne KiCad-Kopie ueberfuehrt.
Die Symbolgeometrien, Bauteilwerte und Pin-Netz-Zuordnungen stammen aus den Legacy-Dateien.
Bibliotheksauflösung durch eingebettete Symbole; umgedrehte Netzlabel-Ausrichtung korrigiert.
Die Zeichnung ist auf A4 mit zwei Spalten neu aufgeteilt. Die Original-V01-Quelldateien bleiben unveraendert.
Alle630 Bauteile und2146 Pins wurden gegen die tatsaechlich von KiCad exportierten XML-Netzlisten abgeglichen.
Die Quelle fuer den Abgleich sind die Legacy-Dateien, nicht die fruehere PDF.

Gesamtsatz: Schaltplaene_Notruf_V01_KiCad_A4.pdf
Einzelsaetze: Z_KiCad_A4.pdf, S_KiCad_A4.pdf, M_KiCad_A4.pdf, I_KiCad_A4.pdf.
Jeder Einzelsatz beginnt mit einem KiCad-Hierarchieblatt.
Unter KiCad_A4/<Baugruppe> liegt jeweils <Baugruppe>_A4.kicad_sch als Einstieg.
Die Symbole sind in den modernen Schemas eingebettet; keine globale Bibliotheksinstallation erforderlich.
Die Dateien enthalten die A4-Blattgroesse und Kopf-/Fusszeilen als KiCad-Zeichnungstext.
Fuer denselben Export die normale KiCad-Zeichnungsblattvorlage ausblenden:
kicad-cli sch export pdf --exclude-drawing-sheet --no-background-color --black-and-white --output <Ausgabe.pdf> <Baugruppe>_A4.kicad_sch

Entwicklungsentwurf ohne Fertigungsfreigabe. Footprints, Magnetics-Pads, elektrische Auslegung/EMV und Hardwarefunktion sind weiterhin zu pruefen.
Die bisherigen Annahmen (unter anderem0.5A je Ausgang) gelten weiter.
