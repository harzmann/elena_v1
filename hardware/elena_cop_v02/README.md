# ELENA COP-E / COP-XE – PCB-Revision V02

ELENA steht für **Elevator Network Assistent**. Diese Revision setzt die zuvor gezeichnete Einbauanordnung in getrennten nativen KiCad-Projekten für COP-E und COP-XE um. V01 bleibt als Archiv erhalten.

| Merkmal | COP-E | COP-XE |
|---|---|---|
| Leiterplatte | 65 × 130 × 1,2 mm, sechs Lagen HDI 1+4+1 | gleich |
| Hauptbefestigung | vier NPTH Ø4,5, Raster 57 × 122 mm | gleich |
| Mikrofon | CMA-4544PF-W direkt THT, Mitte (32,5; 123) | abgesetzt über J700 |
| LEDs | gelb/grün direkt THT, (22,5;113)/(42,5;113), Lichtleiter | abgesetzt über J900/J910, Lichtleiter |
| Lautsprecher | K50FL im PCB-Korb, Mitte (32,5;28), feste kurze AWG26-Lötleitungen an J30 | abgesetzt über J30 |
| Korbbefestigung | drei NPTH Ø2,2 bei (4,5;28), (60,5;28), (30;56); isolierende M2 | entfällt |
| USB-C | linke Platinenkante, rückseitig, Öffnung nach −X | gleich |

Alle Koordinaten in mm ab linker oberer Ecke, Blick vom Fahrkorb durch das Tableau, z nach hinten. Der K50FL hat Lötfahnen; die zwei J30-Lötflächen stellen **keine erfundenen Lautsprecher-Anschlusspins** dar. Er wird mechanisch mit der PCB verbunden und dauerhaft mit kurzen Drähten angeschlossen. Das Mikrofon nur entsprechend Herstellerangabe von Hand löten.

## Bautiefe und Montage

Die PCB-Vorderseite liegt bei z=13,60, die Rückseite bei z=14,80 mm hinter der Tableau-Innenfläche. Vier isolierende Distanzhülsen ersetzen den früheren separaten FR4-Frontträger. Runde M4-Muttern OD7 × 6 halten die PCB. Der Rückdeckel ist 64,8 × 129,8 × 0,6 mm groß, innen z=23,0 und außen z=23,6 mm. Seine vier Clip-Schultern sitzen bei z=20,8 auf den Muttern auf. Ein Durchgang Ø4,5 gibt den Stehbolzen frei. Stehbolzenlänge und tatsächliche Mutterabmessungen am Original prüfen.

| Tiefenanteil | Soll | vorgesehene obere Toleranz |
|---|---:|---:|
| isolierende Distanz | 13,60 | +0,05 |
| PCB | 1,20 | +0,10 |
| Rundmutter | 6,00 | +0,10 |
| Anschlag bis Deckelaußenseite inkl. Verklebung | 2,80 | +0,10 |
| **Summe** | **23,60** | **23,95 mm** |

Diese Toleranzen sind Bestell-/Fertigungsanforderungen, keine Messwerte. Die Reserve beträgt rechnerisch 0,05 mm zur 24-mm-Grenze. Eine dickere Klebefuge oder abweichende Muttern sind nicht zusätzlich zulässig. Die höchsten rückseitigen Bauteile sind mit 7,25 mm angesetzt (Phoenix-MC-Stiftleisten): Oberkante z=22,05, nominell 0,95 mm Abstand zum Deckel. C706 verwendet den flacheren Panasonic **EEEFT1E101AP, 100 µF / 25 V, Ø6,3 × 5,8 mm**, maximal 6,1 mm; sein Landpattern bleibt unverändert. Eingesteckte Gegenstecker, Kabelradien, frontseitige Lichtleiter und externe COP-XE-Akustik benötigen zusätzlichen Einbauraum außerhalb des Modulquaders.

Der Lautsprecherkorb ist zweiteilig: separater Frontring erlaubt das Einsetzen des Ø50-Lautsprechers; rückseitige Lippe und drei Säulen halten ihn an der PCB. Vorderseitige M1,6 und rückseitige M2 haben getrennte Blindbohrungen. Nur isolierende M2-Schrauben verwenden. Die STL-Quellen enthalten geschlossene, topologisch geprüfte Körper. Material, Druckpassung, Klebung, Haltekraft, Schallabdichtung und Diaphragmafreiheit sind am Muster zu prüfen.

## KiCad und Fertigung

- Je Variante ein eigenständiges Projekt unter `KiCad/E` bzw. `KiCad/XE`, lokale Symbol- und Footprintbibliotheken.
- Tatsächliche Positionen und elektrische Padzuordnung: `engineering/Bestueckung_*.json`, `Padzuordnung_*.csv`; native Prüfberichte und SHA256 in `Pruefberichte/STATUS_*.json`.
- A3-Layouts und vollständige Stromlauf-Unterlagen: `../../output/elena_cop_v02/PDF`. Offline-Ansichten teilen ein gemeinsames montiertes Modell für Einbau und Explosion; die Bestückung wird aus der jeweiligen nativen PCB gelesen. Bauteilkörper sind vereinfacht; die Ansichten sind keine vollständigen Hersteller-STEP-Baugruppen.
- Die qualifizierten Abstandsregeln bleiben erhalten. DRC-Ausschlüsse und herabgesetzte Schweregrade werden nicht zur Freigabe eingesetzt. Dichte Bauteilkonturen liegen auf Fab statt auf dem Bestückungsdruck; Fab-Seiten tragen lesbare Referenzen. Bei COP-E sind die GND-Pads von J850 und J770 direkt an die Masseflächen angebunden; damit entfallen isolierte Thermalinseln. Lötwärmeführung am Muster abstimmen.
- Laser-Microvias F–In1 bzw. B–In4, vergrabene Kernvias In1–In4 und gefüllte/überkupferte PCB-Vias unter Bauteilen benötigen einen ausdrücklich bestätigten HDI-Prozess. **Echte Anschlussbohrungen** für Mikrofon, LEDs, Stecker und Wandler sowie NPTH dürfen nicht gefüllt werden. Native Bohr-/Lagenpaare und Via-Verzeichnis sind maßgebend.

## Referenzen und Prüfgrenzen

Die Kundenreferenz „Kurz-Handbuch (DE) – 2N Lift1 COP“ liefert das Einbauziel 65 × 130 × 24 mm und das M4-Raster; Herstellerunterlagen werden nicht als eigene Quellen veröffentlicht. Weitere technische Referenzen:

- [VISATON K50FL](https://www.visaton.de/sites/default/files/dd_product/K%2050%20FL_2948-50_0.pdf)
- [CMA-4544PF-W Herstellerzeichnung, Distributor-Spiegel](https://www.ic-components.com/files/8c/CMA-4544PF-W.pdf)
- [Panasonic EEEFT1E101AP](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-smd/models/EEEFT1E101AP)
- [Phoenix MC 1,5/3-G-3,81](https://www.phoenixcontact.com/ro-ro/produse/pcb-header-mc-15-3-g-381-1803280)
- [Bivar PLP5-2-XXX](https://www.bivar.com/parts_content/Datasheets/PLP5-2-XXX.pdf)

Die native CAD-Prüfung ersetzt keine Funktions-, Akustik-, EMV- oder mechanische Musterprüfung. OEM-Ersatzpassung und Einsatz im Aufzug sind noch nicht praktisch nachgewiesen. COP-XE-Akustikhalter und deren Montagepositionen sind eigene Entwürfe. Der Notruftaster bleibt ein abgesetzter potentialfreier Kontakt an J750; die abgesetzte Notbeleuchtung liegt an J850/1–2 (12 V, vorläufig maximal 3 W). Etagen- und Türtaster werden durch die vorhandene Aufzugsteuerung ausgewertet.

Die volle COP-Leistungsbilanz setzt die vorgesehene **SPE-Klasse 14** voraus. Die vorhandene Zentrale mit Klasse 13 muss dafür separat angepasst und qualifiziert werden; diese PCB-Revision ändert deren Einspeisung nicht. Firmware, Sprachbetrieb und Notlicht-Leistungsbilanz müssen mit dem realen Aufbau validiert werden.

© 2026 Jörg Harzmann. Eigene Unterlagen/Quellen: `LicenseRef-ELENA-NC-1.0`. Jegliche kommerzielle Nutzung erfordert vorherige schriftliche Zustimmung. Drittanbieterbibliotheken behalten ihre jeweiligen Lizenzbedingungen; siehe Repository-`LICENSES` und Bibliotheksnachweise.
