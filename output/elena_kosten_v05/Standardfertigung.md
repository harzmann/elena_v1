# ELENA OPT-05 – dokumentierte Standardfertigung

Copyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.

Die Auslegung verwendet veröffentlichte JLCPCB-Standardoptionen. Eine individuelle Abstimmung von Via-Füllung, Maskierung, Laminierung oder Schablonenverfahren und eine entsprechende Sonderbestätigung sind keine Designvoraussetzung.

| Parameter | Vorgabe |
|---|---|
| Material / Lagen | Standard-FR-4, vier Kupferlagen |
| Nenndicke | Zentrale und LTE 1,6 mm; COP-E und COP-XE 1,2 mm |
| Oberfläche / Lötstopp | ENIG, grün |
| Via-Typ | Mechanisch durchgehend, beidseitig abgedeckt („Tented“) |
| Via-Bohrung | 0,30 mm; Leistungsdurchkontaktierungen bis 0,40 mm |
| Signalvia-Kupferland | Mindestens 0,45 mm, nomineller Ring 0,075 mm bei 0,30-mm-Bohrung |
| Bohrungen in offenen Lötflächen / Lötpaste | Keine |
| Füllen, Kupferkappen, Laser-, Blind- oder Buried-Vias | Nicht vorgesehen |
| Schablone | Normale SMT-Schablone nach gelieferten Pastenöffnungen |
| Elektrische Bauteilanschlüsse | Ausschließlich SMT |
| Fertigungsmenge | 25 Platinen und 25 bestückte Platinen je Baugruppe |

Die ADIN2111-Massefläche der Zentrale behält durchgehendes Kupfer. Vier Lötstoppöffnungen und acht Pastenfenster lassen ein mit Lötstopp bedecktes Kreuz zwischen den Lötflächen frei. Darin liegen drei mechanische Vias; ihre Bohrungen liegen außerhalb der offenen Lötflächen. Die Pastendeckung beträgt rund 50,9 Prozent. Die abgedeckten Bohrungen werden weder verfüllt noch überkupfert.

Frühere größere Leistungs-Vias wurden durch parallele 0,40-mm-Bohrungen ersetzt. Auf dem LTE-Board wurden 0,50-mm-Bohrungen auf 0,40 mm reduziert. Das COP-E-Mikrofon verwendet das normale Hersteller-Landpattern eines analogen MEMS-Mikrofons mit freier Schallöffnung und trockenem No-Clean-SMT-Prozess. Die mechanische Lautsprechermontage bei COP-E ist ein nachgelagerter Montageschritt außerhalb der SMT-Platinenbestückung.

In jedem Baugruppenordner stehen unter `Fertigungsdaten/` die Standard-Bestellparameter (`JLC_Standard_Order_Parameters.json`), der hashgebundene geometrische Nachweis (`Standard_Process_Audit.json`), die Pasten-/Via-Prüfung (`SMT_Process_Audit.json`) sowie Pin-1-Koordinaten und Pad-Netz-Zuordnung. Die normale Online-Bauteilzuordnung wird anhand dieser Daten vorgenommen; eine individuelle Prozessfreigabe wird dadurch nicht eingeführt. Die interne Funktions- und Temperaturprüfung am Prototyp bleibt ein eigener Arbeitsschritt.

Veröffentlichte Grundlagen, geprüft am 17.12.2026:

- [Via-Abdeckung: Tented als übliche Option, ideal bis 0,40 mm Bohrung](https://jlcpcb.com/help/article/pcb-via-covering)
- [Standard-Via-Geometrie 0,30/0,45 mm](https://jlcpcb.com/blog/how-to-avoid-pitfalls-in-pcb-design)
- [Grüner Lötstopp und LDI-Registrierung bei vier Lagen](https://jlcpcb.com/blog/basic-design-of-solder-mask)
- [QFN-Landpattern und segmentierte Pastenöffnungen](https://jlcpcb.com/blog/the-ultimate-guide-to-qfn-package)
