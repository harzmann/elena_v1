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

## Zusätzliche COP-Sprechstellen E / XE

[**COP-E und COP-XE interaktiv öffnen**](https://harzmann.github.io/elena_v1/cop/) · [KiCad-Quellen, Funktionen und Grenzen](hardware/elena_cop_v01/) · [Prüfstatus mit Dateihashes](hardware/elena_cop_v01/STATUS.json) · [Fertigungsvorgaben](hardware/elena_cop_v01/FERTIGUNG.md)

[**COP-E: vollständige A3-Unterlagen**](output/elena_cop_v01/PDF/ELENA_COP_E_Gesamt_A3_V01.pdf) · [**COP-XE: vollständige A3-Unterlagen**](output/elena_cop_v01/PDF/ELENA_COP_XE_Gesamt_A3_V01.pdf) · [Einzel-PDFs / druckbare Explosionen](output/elena_cop_v01/PDF/)

**Online-Status vom13.12.2026:** Zwei GitHub-Pages-Veröffentlichungen wurden beim Synchronisieren mit einem Timeout beendet. Bis zur erfolgreichen Freischaltung bitte die Offline-Dateien verwenden. [Veröffentlichungsprotokoll](https://github.com/harzmann/elena_v1/actions/runs/49154189856).

[Offline-Viewer COP-E](output/elena_cop_v01/ELENA_COP_E_Interaktiv.html) · [Offline-Viewer COP-XE](output/elena_cop_v01/ELENA_COP_XE_Interaktiv.html)

Für die Offline-Nutzung die HTML-Datei über „Download raw file“ herunterladen und lokal im Browser öffnen. Sämtliche Ressourcen sind enthalten; die Offline-Version benötigt GitHub Pages nicht.

COP-E ist für den Einbau anstelle einer 2N919640E vorgesehen, COP-XE anstelle einer919640XE. Beide verwenden dasselbe65×130×24-mm-Modul, vierM4 im Raster57×122mm und eine vollständig geroutete gemeinsame Hauptplatine. E integriert Lautsprecher/Mikrofon/LEDs, XE verwendet abgesetzte Audioteile und1-m-Kabel. Zwei Adern übertragen SPE-Daten, Sprache und zentrale Versorgung einschließlich Notlicht, vorläufig12V/max3W. Die analoge Telefonleitung wird ersetzt.

Beide native KiCad-Projekte bestehen ERC sowie DRC mit jeweils **0 Fehlern, 0 Warnungen, 0 offenen Verbindungen und 0 Schaltplanabweichungen**. Enthalten sind Stromlaufpläne, Layouts, Stücklisten/Padzuordnung, Gerber/Bohrdaten, Halter-STLs, DXF/SVG, Produktansichten und Offline-Viewer. Fertigung: sechslagiges1+4+1-HDI mit gefüllten/überkupferten VIP- und Laservias.

**Hardware-Prototyp ohne bestätigte1:1-Austauschfreigabe:** Originalmuster und OEM-Toleranzen, COP-Treiber/Firmware, Akustik, Thermik, EMV und vollständiger Notrufablauf sind noch zu qualifizieren. Die Zentrale benötigt ECO COP-PSE14; ihr bisheriger Class13-Stand ist für den Vollausbau nicht geeignet. Kein unveränderter Anschluss an Telefonnetz oder proprietäres2N-Servicezubehör.

### Neue interaktive Einbauansicht

Der Notruftaster und die separate Notbeleuchtung sind abgesetzt bei Etagen- und Türtastern dargestellt; ihre Kontakt- und Versorgungsleitungen führen zur Sprechstelle. Größen und Positionen des Bedienfelds sind beispielhaft.

In beiden [Offline-Viewern](output/elena_cop_v01/) kann zwischen **Explosion** und **Einbau** umgeschaltet werden. Die Einbauansicht enthält fünf Montageschritte, transparente oder teilweise ausgeblendete Tableauwand, Einbaumaße und bestückte LEDs mit optional verwendeten Lichtleitern. Die Tableaustärke ist verstellbar; der Lichtleiterabstand wird berechnet und auf ungeeignete Werte hingewiesen.

[Bedienung, Maßgrundlage und Umsetzungsstand](hardware/elena_cop_v01/EINBAU_INTERAKTIV.md) · [COP-E-Ansichten](output/elena_cop_v01/Bilder/E/Einbau/) · [COP-XE-Ansichten](output/elena_cop_v01/Bilder/XE/Einbau/) · [Browserprüfung](output/elena_cop_v01/Einbau_Viewer_Pruefung.json).

**Die Einbauansicht ist der Entwurf V02.** Die PCB-Audiointegration bei COP-E sowie die Class-14-ECO der Zentrale sind noch umzusetzen. Explosion und Einbau verwenden denselben Aufbau V02. Der Modulbauraum ist geometrisch auf **65 × 130 × 24 mm** geprüft. Native CAD-Dateien und bestehende PDFs bleiben auf V01. Für COP-E gilt im Einbauentwurf jetzt das Maßbild des vom Kunden bereitgestellten Kurz-Handbuchs; die abgesetzten Akustikpositionen bei COP-XE sind Beispiele.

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
