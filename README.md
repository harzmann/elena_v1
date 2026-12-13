# ELENA – Elevator Network Assistent

**Entwicklungsprojekt für Aufzug-Notruf, Sprechstellen, Vernetzung und Diagnose.**

Copyright © 2026 Jörg Harzmann.
**Jegliche kommerzielle Nutzung ist ohne vorherige ausdrückliche schriftliche Zustimmung von Jörg Harzmann untersagt.** Es gelten die [Nutzungsbedingungen](LICENSE). Fremdbestandteile behalten ihre eigenen Lizenzen; siehe [Drittanbieterhinweise](THIRD_PARTY_NOTICES.md).

## Interaktive Explosionszeichnung

[**ELENA-Explosionszeichnung im Browser öffnen**](https://harzmann.github.io/elena_v1/)

[Offline-Version herunterladen](output/elena_v02/ELENA_Explosionszeichnung_Interaktiv.html) · [Produktbilder und Ansichten als A3-PDF](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) · [Druckbare Explosionszeichnungen](output/elena_v02/PDF/ELENA_Explosionszeichnungen_A3.pdf) · [Gehäusebeschriftung](output/elena_v02/PDF/ELENA_Gehaeusebeschriftung_A3.pdf)

Die Ansicht lässt Baugruppen getrennt auswählen, zerlegen, drehen und transparent darstellen. Eine Detailansicht zeigt die USB-C- und RJ45-Anschlüsse. Das Logo ist einfarbig und transparent; Größe und Abstand zur linken/oberen Deckelkante sind für alle Module gleich. Rechts daneben steht nur „Zentrale“, „8/8 DI/DO“ bzw. „4G/LTE“.

## Geroutete Zentrale und I/O – Revision V03

[Zentrale: A3-Layout](output/elena_v02/PDF/ELENA_Zentrale_Layout_A3_V02.pdf) · [I/O: A3-Layout](output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf) · [Prüfstand und Fertigungsvorgaben](hardware/elena_v02/STATUS.md)

Beide Platinen sind vollständig geroutet und bestehen die native KiCad-DRC einschließlich Warnungen und Schaltplanparität mit jeweils **0 / 0 / 0**. Die Dateinamen bleiben V02, die Routingrevision ist V03. **Die Zentrale benötigt sechs Lagen mit Laser-VIPPO und vergrabenen Kernvias; I/O nutzt einen konventionellen Sechslagenaufbau.** Die native Prüfung bestätigt Regel- und Netzkonformität; Muster-, Stromtragfähigkeits-, Signalintegritäts- und Funktionsprüfungen stehen aus.

## Sprechstelle im BOPLA BoTouch

[**Sprechstelle interaktiv öffnen**](https://harzmann.github.io/elena_v1/sprechstelle/) · [KiCad-Quellen und Prüfstand](hardware/elena_sprechstelle_v01/) · [A3-Stromlaufplan](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Stromlauf_A3_V01.pdf) · [A3-Layouts](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Layout_A3_V01.pdf) · [Mechanik und Montage](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Mechanik_A3_V01.pdf) · [Druckbare Explosion](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Explosion_A3_V01.pdf)

Die neue Sprechstelle verwendet BOPLA 78010505.S2 mit physischem Notruftaster und kleinem OLED-Statusdisplay. Haupt- und Mikrofonplatine sind vollständig geroutet und bestehen jeweils ERC sowie DRC mit 0 Fehlern, 0 Warnungen, 0 offenen Verbindungen und 0 Schaltplanabweichungen. Stückliste, Padzuordnung, Gerber-/Bohrdaten, Bearbeitungs-DXF und STL-Halter sind enthalten. Der Stand ist ein Hardware-Prototyp; Muster-, Akustik-, Firmware- und Systemprüfung stehen aus.

## Zusätzliche COP-Sprechstellen E / XE – PCB V02

[**Interaktive Explosion und Einbau**](https://harzmann.github.io/elena_v1/cop/) · [KiCad und technische Hinweise](hardware/elena_cop_v02/) · [Native Prüfberichte und Dateihashes](hardware/elena_cop_v02/Pruefberichte/) · [A3-PDFs](output/elena_cop_v02/PDF/)

[COP-E Layout A3](output/elena_cop_v02/PDF/ELENA_COP_E_Layout_A3_V02.pdf) · [COP-XE Layout A3](output/elena_cop_v02/PDF/ELENA_COP_XE_Layout_A3_V02.pdf) · [Offline COP-E](output/elena_cop_v02/ELENA_COP_E_Interaktiv.html) · [Offline COP-XE](output/elena_cop_v02/ELENA_COP_XE_Interaktiv.html)

Die getrennten nativen V02-Platinen sind vollständig geroutet und bestehen ERC sowie DRC mit jeweils **0 Fehlern, 0 Warnungen, 0 offenen Verbindungen und 0 Schaltplanabweichungen**. Die Abstandsregeln bleiben erhalten, ohne DRC-Ausschlüsse. Native Padzuordnung, Stücklisten, Gerber/Bohrdaten und HDI-Prozessverzeichnis sind enthalten.

Modul 65 × 130 × 23,6 mm nominal, maximaler Zielbauraum65 × 130 × 24 mm; M4-Raster 57 × 122 mm. COP-E integriert Mikrofon und LEDs direkt auf der PCB, den K50FL über einen zweiteiligen PCB-Korb und kurze feste Lötleitungen. COP-XE behält abgesetzte Audioteile/LEDs. USB-C sitzt rückseitig an der linken Kante. C706 verwendet den flacheren 100 µF/25 V-Panasonic-Kondensator. Vier 13,6-mm-Distanzen und ein Deckel mit Anschlag bestimmen die Bautiefe; die vorgegebene obere Toleranzsumme beträgt 23,95 mm und ist noch am Muster zu bestätigen.

Explosion und Einbau verwenden denselben montierten Aufbau mit nativen Bestückungspositionen. Die Bedienung enthält fünf Montageschritte, transparente Tableauwand, Maße, bestückte LEDs mit optionalen Lichtleitern sowie abgesetzten Notruftaster und Notbeleuchtung bei den Etagen-/Türtastern. [Browser- und Geometrieprüfung](output/elena_cop_v02/Einbau_Viewer_Pruefung.json). Die Offline-HTML über „Download raw file“ herunterladen und lokal öffnen; alle Ressourcen sind eingebettet. Der Online-Stand ist vom erfolgreichen GitHub-Pages-Deployment abhängig.

**Entwicklungsprototyp ohne bestätigte Austauschfreigabe:** OEM-Musterpassung, Firmware, Akustik, Thermik, EMV und Gesamtsystemprüfung stehen aus. Volle SPE-/Notlichtlast erfordert die separate Class14-ECO der Zentrale; deren vorhandener Class13-Stand wird durch diese Revision nicht geändert. Kabel/Gegenstecker, frontseitige Lichtleiter und externe XE-Akustik brauchen zusätzlichen Einbauraum. [V01-Archiv](hardware/elena_cop_v01/).

## Zielarchitektur und Baugruppen

| Baugruppe | Aufgabe |
|---|---|
| Zentrale | ESP32-basierte Steuerung, RJ45-Ethernet und vorgesehener SIP-Client; zwei 10BASE-T1L-SPE-Verbindungen einschließlich Versorgung der Sprechstellen |
| Sprechstelle | Audio, Notruftaster und Signalisierung im Fahrkorb bzw. Maschinenraum; Anschluss an die Zentrale über 2-Draht-SPE/PoDL |
| I/O-Modul | Acht Eingänge für 5–30 V sowie acht geschützte Ausgänge; 5/12/24 V je Ausgang einzeln wählbar; LED-Signalisierung |
| 4G/LTE-Modul | Optionale SIM7600-Erweiterung mit UART/PCM-Anbindung für Mobilfunk und VoLTE |
| Pico-Fahrstuhlsimulator | Separater RP2040-/Pico- bzw. Pico-2-W-Testaufbau für Aufzugzustände, Anzeigen und Schnittstellentests |

Die Zentrale und Erweiterungen sind als getrennte Hutschienenmodule für BOPLA CombiNorm Control vorgesehen. USB-C und der native RJ45-Anschluss der Zentrale sitzen an der unteren Platinenkante links neben den Schraubklemmen. Die Gehäusedarstellungen sind aus Herstellerzeichnungen nachgebildet; lokale Aussparungen werden im Entwurf gezeigt. Es handelt sich nicht um freigegebene Hersteller-STEP-Daten oder eine fertige Bearbeitungsschablone.

## Unterlagen und Quellen

| Verzeichnis | Inhalt |
|---|---|
| [hardware/elena_v02](hardware/elena_v02/) | Aktuelle native KiCad-Quellen, Footprints, Padzuordnung, Schaltungsmodell, Platzierungsdaten und Prüfberichte |
| [output/elena_v02/PDF](output/elena_v02/PDF/) | Aktuelle ELENA-A3-Stromlaufpläne, Gehäusebeschriftung, Produktansichten und Explosionszeichnungen |
| [output/elena_v02/Logo](output/elena_v02/Logo/) | Transparentes Logo, einfarbige SVG-Druckfassung und geometrische Prüfung der Druckpositionen |
| [output/elena_v02/Unterlagen](output/elena_v02/Unterlagen/) | Mit ELENA gekennzeichnete Fassungen der Konzepte, Labor-, Software- und bisherigen Schaltungsunterlagen; technischer Quellstand jeweils im Dokument angegeben |
| [firmware](firmware/) | ESP32-Versuchsfirmware und Konfiguration |
| [pc](pc/) | PC-Anwendung und Notruf-/Laborwerkzeuge |
| [simulator_rp2040](simulator_rp2040/) | Pico-Fahrstuhlsimulator einschließlich Build-Anleitung, Varianten und Tests |
| [docs](docs/) | Aufbau, Bedienung, Softwarestände und technische Hinweise |
| [tests](tests/) | Vorhandene Softwaretests |
| [tools](tools/) | Generatoren, Exporte, Prüf- und Paketierungswerkzeuge |
| [output](output/) | Weitere technische Entwicklungsstände mit ihren jeweiligen Versionsbezeichnungen |

## Entwicklungsstand und Nutzung

Die Versionsnummern der einzelnen Labor-, Firmware-, Hardware- und Dokumentenstände unterscheiden sich. Die Projektbezeichnung `elena_v1` ist keine Serienfreigabe. Die im Repository enthaltenen Entwicklungs- und Zwischenstände sind ausdrücklich anhand der jeweiligen Prüfberichte zu beurteilen; ältere PDFs bleiben als technische Historie gekennzeichnet.

Die bisherige Laborsoftware und der Pico-Simulator sind vom Serien-Hardwarekonzept zu unterscheiden. Vorgesehene SIP-/VoLTE-Funktionen des Serienkonzepts sind nicht allein durch einen Schaltplan oder eine Visualisierung als implementiert und geprüft nachgewiesen. Den aktuellen Hardwarestatus beschreibt [hardware/elena_v02/STATUS.md](hardware/elena_v02/STATUS.md).

Für die Firmware zunächst [docs](docs/) und die `platformio.ini` lesen. Der Pico-Simulator besitzt eine eigene [Build- und Bedienungsanleitung](simulator_rp2040/README.md). KiCad-Dateien sind für KiCad 9 vorbereitet; die lokale Footprint-Bibliothek ist mitgeliefert. Die interaktive HTML-Datei läuft offline ohne Installation und ohne CDN-Abhängigkeit.

Temporäre Caches, Debug-ELF-Dateien, PyInstaller-Laufzeitkopien und redundant gepackte ZIP-Bundles sind nicht Teil des Quellenstands. Die zugehörigen eigenen Quellen und Dokumente sind in den oben genannten Verzeichnissen enthalten. Zugangsdaten sind vor eigenen Tests lokal einzutragen und dürfen nicht eingecheckt werden.

## Rechte und kommerzielle Nutzung

Dieses Projekt wird mit **projektspezifischen nichtkommerziellen Nutzungsbedingungen** veröffentlicht. Es wird nicht als OSI-Open-Source-Lizenz angeboten.

**Vor jeder kommerziellen Nutzung ist die ausdrückliche schriftliche Zustimmung von Jörg Harzmann einzuholen.** Dies betrifft insbesondere gewerbliche Fertigung, Verkauf, Vertrieb, kommerzielle Dienstleistungen und die Integration in kommerzielle Systeme. Die vollständigen Bedingungen stehen in [LICENSE](LICENSE). Vorhandene Rechte an Drittbestandteilen werden dadurch nicht eingeschränkt.

Lizenz- und Zustimmungsanfragen: [GitHub-Profil harzmann](https://github.com/harzmann).
