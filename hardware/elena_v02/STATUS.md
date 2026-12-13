# ELENA Hardwarestatus V02

© 2026 Jörg Harzmann. Nichtkommerzieller Entwicklungsstand gemäß ../../LICENSE.

## Native Prüfungen

| Baugruppe | ERC | PCB-Stand |
|---|---|---|
| Zentrale | 0 Fehler / 0 Warnungen | Native Footprints, 191 Bauteile und korrekte Pad-/Netzzuordnung; Platzierung einschließlich USB-C/RJ45 unten. Native Platzierungsprüfung: 0 Regelverletzungen, 481 noch offene Verbindungen. Routing läuft. |
| Sprechstelle | 0 Fehler / 0 Warnungen | Vollständiger nativer Schaltplan; PCB nicht Bestandteil der drei beauftragten Zentralen-/Erweiterungslayouts. |
| I/O | 0 Fehler / 0 Warnungen | 277 Bauteile; einzeln wählbare Ausgangsspannung über genau einen Steckjumper je Kanal. Native Platzierungsprüfung: 0 Regelverletzungen, 499 noch offene Verbindungen. Routing läuft; eine 6-Lagen-Variante mit getrennten Versorgungsflächen wird untersucht. |
| 4G/LTE | 0 Fehler / 0 Warnungen | 50 Bauteile, geroutet. Native DRC: 0 Regelverletzungen, 0 offene Verbindungen und 0 Abweichungen zum Schaltplan. |

Die unter KiCad enthaltenen Zentrale-/I/O-Dateien sind gespeicherte, prüfbare Arbeitsstände und keine vollständig geroutete Freigabe. Zwischenstände des Autorouters sind nicht als bestandene native DRC ausgegeben. Änderungen der Gehäusedarstellung verändern keinen elektrischen Prüfnachweis.

## Abweichungen zum älteren Konzept

- I/O benötigt CNC 210.0 statt CNC 175.0. Zentrale und I/O: PCB 210,2 × 86,1 mm; LTE: 103,1 × 86,1 mm.
- Zentrale J1 besitzt fünf Kontakte: 24-V-Eingang, Rückleiter, Chassis sowie geschützter Abgang zum externen A2-Netzteil und dessen Rückleiter.
- Je I/O-Kanal genau eine Steckbrücke für 5/12/24 V; nur spannungsfrei umstecken. Die frühere SP3T-Darstellung wurde entsprechend bezeichnet.
- 1.899 physische Kontaktzuordnungen sind in der aktuellen Pad-Tabelle dokumentiert. Mehrfachkontakte wie USB-Versorgung, Thermal-Pads und Auswahljumper sind ausdrücklich berücksichtigt.
- PSE-Abstand außerhalb der Bauteile 0,5 mm; Hersteller-Landpatterns von U40/Q41/Q42 besitzen örtlich 0,25 mm. Diese Ausnahme ist offen in der KiCad-Regeldatei aufgeführt und ersetzt keine Serienqualifikation.
- USB-C und RJ45 benötigen lokale Bearbeitung der unteren Gehäusekontur. Die Aussparungen und Portformen sind geometrische Entwürfe. Original-STEP, Gehäusemuster, Steckerfreiraum und Toleranzen sind vor Fertigung abzugleichen.

EMV, Surge, thermische Auslegung, HF-/SPE-Signalqualität, SIP-/VoLTE-Interoperabilität und die Eignung für sicherheitsbezogenen Serienbetrieb sind durch diese Dateien nicht nachgewiesen.
