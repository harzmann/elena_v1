# ELENA Hardwarestatus – Routing V03 / Sprechstelle S-V01

© 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger ausdrücklicher schriftlicher Zustimmung gemäß [Projektlizenz](../../LICENSE).

## Native Prüfungen vom 13.12.2026

| Baugruppe | ERC | PCB-Stand |
|---|---|---|
| Zentrale | 0 Fehler / 0 Warnungen | 191 Bauteile; sechs Kupferlagen, vollständig gerouteter HDI-Prototyp. Native DRC V03: 0 Regelverletzungen, 0 offene Verbindungen, 0 Schaltplanabweichungen. |
| I/O | 0 Fehler / 0 Warnungen | 277 Bauteile; sechs konventionelle Kupferlagen, vollständig geroutet. Native DRC V03: 0 / 0 / 0. |
| Sprechstelle | 0 Fehler / 0 Warnungen je Platine | BoTouch S-V01: Haupt- und Mikrofonplatine vollständig geroutet, beide DRC 0 / 0 / 0. [Eigenes Dossier](../elena_sprechstelle_v01/README.md). |
| 4G/LTE | 0 Fehler / 0 Warnungen | Bestehender Stand mit 50 Bauteilen; DRC 0 / 0 / 0. In dieser Änderung elektrisch unverändert. |

Die aktuellen Zentralen-/I/O-Dateien behalten zur Linkkompatibilität den Dateinamen V02; ihr Titelblock und die A3-PDFs tragen Routingrevision V03. Maßgeblich sind [Prüfstand mit SHA-256](engineering/Pruefstand_Layout_V03.json), [Z-DRC](KiCad/Z/Z_DRC_V03.json) und [I-DRC](KiCad/I/I_DRC_V03.json). V02-/WIP-Berichte dokumentieren ältere Zwischenstände. Keine DRC-Ausnahmen oder herabgesetzten Fehlerschweregrade wurden für den Abschluss verwendet. Die 0-Befunde schließen Warnungen ein. Eine bestandene DRC ist keine Funktions- oder Einsatzfreigabe.

## Fertigung Zentrale: HDI zwingend beachten

- 210,2 × 86,1 × nominell 1,6 mm; sechs Lagen F.Cu / In1.Cu / In2.Cu / In3.Cu / In4.Cu / B.Cu.
- Laser-Microvias ausschließlich L1–L2: Land Ø0,25 mm / Laserbohrung Ø0,10 mm; Mindest-Ringbreite 0,075 mm. Via-in-Pad gefüllt, planarisiert und überkupfert (VIPPO).
- Vergrabene Kernvias L2–L5: Land Ø0,60 mm / Bohrung Ø0,30 mm; gefüllt/gekapselt vor der äußeren Laminierung. Zusätzlich konventionelle Durchkontaktierungen Ø0,60/0,30 mm. Ein konventioneller Sechslagenprozess allein reicht für diesen Zentralenstand nicht.
- Nomineller Aufbau: Kupfer außen 35 µm, innen 18 µm; Dielektrika 0,100 / 0,300 / 0,638 / 0,300 / 0,100 mm; Lötstopp nominell je 10 µm. Der Leiterplattenhersteller muss Aufbau, Prozessfolge und Viafüllung bestätigen. Keine festgelegte Impedanz wird damit zugesichert.
- Nicht benötigte Innenlagen-Lands einzelner gerouteter Vias sind entfernt; die erzeugten Kupfer-/Bohrdaten und das native Padstack-Modell gemeinsam prüfen. Bauteil-PTH-Lands entsprechen weiterhin ihrer Bibliotheksdefinition.
- Standard-Mindestleiterbreite 0,15 mm, Durchkontaktierungsbohrung 0,30 mm, Kupfer zu Fräskante 0,50 mm. PSE-Abstand außerhalb der Hersteller-Landpatterns 0,50 mm; örtliche 0,25-mm-Landpattern-Regeln für U40/Q41/Q42 stehen ausdrücklich in der DRU-Datei. Diese ersetzen keine Qualifikation für die Betriebsspannung.

## Fertigung I/O und Gehäuse

I/O: 210,2 × 86,1 × 1,6 mm; konventionelle sechs Lagen, Vias Ø0,60/0,30 mm. Nominelle Dielektrika 0,180 / 0,280 / 0,518 / 0,280 / 0,180 mm, Kupfer 35 µm außen / 18 µm innen. Zentrale und I/O sind für separate BOPLA CombiNorm Control CNC 210.0 vorgesehen; LTE 103,1 × 86,1 mm im eigenen Modul.

USB-C und RJ45 der Zentrale bleiben an der unteren Platinenkante links neben den Schraubklemmen. Gehäuseaussparungen, Steckerfreiraum und Toleranzen sind am Originalmuster abzugleichen. Die Gehäusedarstellungen sind eigene Rekonstruktionen, keine freigegebenen Hersteller-STEP-Daten.

Je I/O-Ausgang genau eine Steckbrücke für 5 / 12 / 24 V; nur spannungsfrei umstecken. Zentrale J1 besitzt fünf Kontakte einschließlich geschütztem Abgang zum externen A2-Netzteil. Physische Pad-/Netzzuordnungen sind in der bestehenden Pad-Tabelle dokumentiert.

## Ausstehende Qualifikation

Musteraufbau und Gehäusepassung, Stromtragfähigkeit und lokale Engstellen, PoDL-Anlauf und Versorgung, Signalintegrität einschließlich USB/SPE und Rückstrompfaden, EMV/Surge, Temperatur, Audio sowie SIP-/VoLTE-Interoperabilität sind noch zu prüfen. Die bisherige Laborfirmware ist kein nachgewiesener Betriebsstand für die neue Serienhardware. Eine einsatzfähige oder zugelassene Aufzug-Notrufanlage wird nicht behauptet.
