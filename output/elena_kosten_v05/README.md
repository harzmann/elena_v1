# ELENA OPT-05 – vierlagige Kostenoptimierung

Copyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.

CAD-Abschlussstand: Zentrale, COP-E, COP-XE und LTE sind vollständig verbunden. Native KiCad-ERC/DRC, offene Verbindungen und Schaltplanparität: **jeweils 0**. Vier Kupferlagen, mechanische Durchkontaktierungen ab 0,30 mm Bohrung / 0,45 mm Kupferland, keine Laser-/Blind-/Buried-Vias. Die geometrische Prüfung findet keine Via-Bohrung in offenen SMD-Lötpastenflächen. Es wurde nichts bestellt.

## A3-Unterlagen und Quellen

| Baugruppe | Stromlaufplan | Bestückung / vier Kupferlagen, 1:1 | Native KiCad-Daten |
|---|---|---|---|
| Zentrale | [PDF, 3 A3-Blatt/Blätter](Zentrale/ELENA_Zentrale_Stromlaufplan_A3_OPT05.pdf) | [PDF, 6 A3-Blätter](Zentrale/ELENA_Zentrale_Layout_A3_OPT05.pdf) | [KiCad-ZIP](Zentrale/ELENA_Zentrale_OPT05_KiCad.zip) |
| COP-E | [PDF, 3 A3-Blatt/Blätter](COP-E/ELENA_COP-E_Stromlaufplan_A3_OPT05.pdf) | [PDF, 6 A3-Blätter](COP-E/ELENA_COP-E_Layout_A3_OPT05.pdf) | [KiCad-ZIP](COP-E/ELENA_COP-E_OPT05_KiCad.zip) |
| COP-XE | [PDF, 3 A3-Blatt/Blätter](COP-XE/ELENA_COP-XE_Stromlaufplan_A3_OPT05.pdf) | [PDF, 6 A3-Blätter](COP-XE/ELENA_COP-XE_Layout_A3_OPT05.pdf) | [KiCad-ZIP](COP-XE/ELENA_COP-XE_OPT05_KiCad.zip) |
| 4G-LTE | [PDF, 1 A3-Blatt/Blätter](4G-LTE/ELENA_4G-LTE_Stromlaufplan_A3_OPT05.pdf) | [PDF, 6 A3-Blätter](4G-LTE/ELENA_4G-LTE_Layout_A3_OPT05.pdf) | [KiCad-ZIP](4G-LTE/ELENA_4G-LTE_OPT05_KiCad.zip) |

Layouts ohne Detailvergrößerungen, mit 50-mm-Kontrollmaß. Beim Drucken „Tatsächliche Größe / 100 %“ wählen. Rückseitige Bestückung ist gespiegelt und beschriftet. Die äußeren Kupferlagen zeigen die gekennzeichnete Draufsicht. Zentrale und COP-Varianten sind beidseitig bestückt; LTE ist vollständig einseitig bestückt.

- [Standardfertigung ohne individuelle Prozessbestätigung](Standardfertigung.md)
- [24-V-/55-V-Systemverdrahtung, A3](ELENA_OPT05_Versorgung_A3.pdf)
- [Technische Änderungen, Lastbudget und Prüfgrenzen](Technische_Aenderungen.md)
- [Prüfprotokoll über alle vier Baugruppen](Abschlusspruefung.json)
- [Kalkulation, Preisgrundlagen und Voll-BOMs](Kalkulation/README.md)
- [Kostenübersicht als A3-PDF](Kalkulation/ELENA_OPT05_Kalkulation_A3.pdf)

## Netto-Kostenplanung für je 25 bestückte Platinen

**Planungsspanne, kein verbindliches JLCPCB-Angebot.** Jede native MPN-Gruppe hat einen dokumentierten Preisstand oder einen ausdrücklich gekennzeichneten Budgetansatz. Historische JLC-Rohpreise sind USD; verwendete Planungsumrechnung: 0,94 EUR/USD. Aktuelle Bestände sind nicht reserviert.

| Baugruppe / Umfang | je Stück, netto | Los mit 25 Stück, netto |
|---|---:|---:|
| Zentrale – Bestückte Platine | 129.06–172.78 € | 3226.40–4319.59 € |
| COP-E – Bestückte Platine | 124.41–162.87 € | 3110.20–4071.76 € |
| COP-XE – Bestückte Platine | 119.01–156.87 € | 2975.20–3921.83 € |
| 4G-LTE – Bestückte Platine | 31.87–44.84 € | 796.64–1121.10 € |
| Z+A2 – Zentrale + 55-V-Wandler + Absicherung | 189.45–240.17 € | 4736.23–6004.42 € |

**Alle vier Lose einschließlich 25 externer 55-V-Wandler und deren Absicherung: 11618.27–15119.11 € netto.** Die Zentralenplatine wird dabei genau einmal gerechnet. Stückpreise sind gerundet.

Die früheren Zielbudgets sind für Zentrale und COP nicht über die gesamte Spanne abgesichert. Das LTE-Budget hat weiterhin Spielraum. Der DDR-120B-48 sitzt separat auf der Hutschiene, wird auf 55,0 V eingestellt und benötigt einen eigenen abgesicherten USV-Abzweig. Das 13,8-W-Lastbudget je COP einschließlich Notbeleuchtung bleibt erhalten.

Nicht enthalten sind die vorhandene USV, Gehäuse, externe Audio-/Feldgeräte, Lautsprechermontage, Antennen/SIM, Programmierung, Funktionsprüfung und Zulassung. Vollständige aktuelle Zeilenangebote, Beistell-/Übermengenkosten, Online-Angebot, Bauteilzuordnung und Transport sind vor einer Bestellung abzugleichen. Die obere Planungsspanne ist keine Lieferantengarantie.

## Fertigungsdaten

Je Baugruppe liegen `JLC_BOM.csv`, `JLC_CPL.csv`, `Beschaffung_25_Stueck.csv`, ein Gerber-/Bohrdaten-ZIP und die vollständigen Prüf-/Bestückungs-/Padzuordnungsdaten unter `Fertigungsdaten/`. Die Mengenplanung lautet 25 Platinen und 25 bestückte Platinen je Typ. Die Auslegung verwendet Standard-FR-4, vier Lagen, grüne Lötstoppmaske, ENIG und beidseitig abgedeckte mechanische Durchkontaktierungen mit 0,30–0,40 mm Bohrung. Die Lötpastenflächen lassen alle Via-Bohrungen frei; Sonderfüllung, Kupferkappen, HDI und eine individuelle Prozessbestätigung sind nicht vorgesehen. Die dokumentierten Hersteller-Pin-1- und Modellnullpunkte dienen der normalen Online-Bestückungszuordnung. Bestellparameter und geometrischer Nachweis liegen unter `Fertigungsdaten/JLC_Standard_Order_Parameters.json` und `Standard_Process_Audit.json`. COP-E benötigt nach dem SMT-Prozess die mechanische Lautsprechermontage; für COP-XE sind externe anschließbare Audioelemente vorgesehen.

Die CAD-Prüfungen ersetzen keine thermische, EMV-, Notruf-, Isolations- oder Netzbetreiberqualifikation. Die vollständigen Prüfgrenzen stehen im technischen Änderungsbericht.

## Lizenz

Copyright 2026 Jörg Harzmann. Jegliche kommerzielle Nutzung erfordert vorherige Zustimmung. Rechte an Herstellerunterlagen und Bauteilbibliotheken bleiben bei den jeweiligen Rechteinhabern.
