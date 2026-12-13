NOTRUF - CombiNorm Control - V01-MECH - 13.12.2026
© 2026 Jörg Harzmann

STATUS: MECHANISCHER BESTÜCKUNGS- UND GEHÄUSEENTWURF.
KEIN ELEKTRISCH GEROUTETES PCB. KEINE FERTIGUNGSFREIGABE.

Auswahl entsprechend Vorgabe: separate Hutschienenmodule, BOPLA CombiNorm Control.
Zentrale CNC 210.0, I/O CNC 175.0, LTE CNC 105.0.
Anordnung I/O - Zentrale - LTE, jeweils 8 mm Abstand; Elektronikbreite 514,4 mm.
Das externe Netzteil Z:A2 und Kabel-/Arbeitsraum kommen zusätzlich hinzu.

Dateien
-------
PDF/: Drei getrennte Baugruppen-PDFs zu je 3 A3-Blättern; Systemintegration
(3 Blätter), Produktbilder/Ansichten (5), Explosionszeichnungen (4).
Die Gesamtausgabe enthält alle 21 Blätter in A3 quer.
Bei bemaßten Blättern A3 und 100 % / tatsächliche Größe drucken.
Die mechanischen Bestückungspläne sind vergrößert; Maßstab steht im Blatt.
Produkt- und Explosionsbilder sind keine maßstäblichen Fertigungszeichnungen.

Bilder/: 16 PNG-Dateien, jeweils 2400 x 1500 Pixel, aus demselben 3D-Datenmodell.
Vereinfachte Entwurfsvisualisierungen, keine Produktfotos oder Original-Hersteller-CAD.

Explosionszeichnung_Interaktiv.html: lokal in einem aktuellen Browser mit WebGL
öffnen. Vollständig eigenständig; kein Internet und kein Webserver nötig.
Maus/Touch: drehen und zoomen; Regler: Explosionsabstand; Modulwahl;
Kameravorwahl; Gehäusetransparenz; Bauteilwahl und PNG-Speichern.
Die HTML-Datei darf einzeln an einen anderen Ort kopiert werden.

KiCad_Mechanik/: Drei KiCad-9-Leiterplattendateien mit Kontur und mechanischen
Platzhaltern sowie DXF-Konturen und SVG-Ansichten. Diese Dateien enthalten
absichtlich keine elektrischen Pads, Leiterbahnen oder Vias. Die Platzhalter
sind nicht mit fertigen Footprints zu verwechseln. Keine Gerber ausgeben.

Bauteilpositionen_V01.csv: 518 Hüllkörper mit X/Y ab linker unterer PCB-Ecke;
Bauteilmittelpunkte, Maße in mm, nominale Körperabmessungen und Annahmen.
191 Zentrale, 277 I/O, 50 LTE. Z:A2 ist extern und nicht auf einer Leiterplatte.
Modelldaten/: gemeinsame Geometrie, Quellen und V03-Schaltungsmodell als Kopie.
Prüfberichte: Referenzabdeckung, Hüllabstände, PDF-Format, KiCad-Import und
Offline-Viewer-Prüfung. Ein Gehäuse-Musterfit oder elektrischer DRC folgt daraus nicht.
Werkzeuge/: verwendete projektbezogene Generatoren (lokale Stage-Pfade).
Three.js und OrbitControls sind gemäß beiliegender MIT-Lizenz eingebettet.

Technische Grenzen und nächste elektrische Arbeiten
--------------------------------------------------
Alle 519 betroffenen V03-Schaltplanreferenzen haben noch keine Footprints.
Vor einem echten PCB-Layout müssen konkrete Bestelltypen, Landpatterns,
Padnummern, Pin-1-Lagen, Stecker-/Klemmenorientierungen und Lagenaufbau
festgelegt und gegen die Datenblätter geprüft werden. Kleine Gehäuse und
Magnetics sind Hüllvorschläge; der geprüfte Körperabstand 0,45 mm ist kein
elektrischer Isolations- oder Kriechstreckennachweis.
Danach Strompfade, Impedanzen, Kupfer, Rückströme und Isolation auslegen,
routen und DRC sowie EMV, Temperatur und reale Funktion prüfen.

Die BOPLA-Hülle ist aus den angegebenen Maßzeichnungen vereinfacht modelliert.
PCB-Position 1 und Nennkonturen stammen aus den Herstellerzeichnungen;
PCB-Z-Bezug 8,4 mm ist ein Planungswert. Rastungen, Führungen, Einführweg,
Toleranzen, Klemmenabdeckungen und Schutzart am Originalmuster abgleichen.
Paneladapter/Serviceleitungen und Sonderausschnitte sind Vorschläge, keine
freigegebenen Bearbeitungsdaten. Ausführung nach konkretem Adapter festlegen.
I/O-Ausgangswahl 5/12/24 V pro Kanal intern, spannungsfrei bei offener Abdeckung.
USB-C und LAN der Zentrale werden über kurze Paneladapter vorgeschlagen;
der WIZ850io-Anschluss liegt intern. LTE-Antennen über U.FL/SMA-Koaxadapter.
Der bisherige V03-Schaltplan bleibt unverändert; diese Ausgabe bestätigt
keine elektrische Fertigungsreife und keine Gehäusezulassung.
