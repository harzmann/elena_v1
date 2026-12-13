from pathlib import Path
import shutil,json,hashlib,collections,re
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1');P.mkdir(parents=True,exist_ok=True);removed=[]
# Only clean the newly prepared publication copy. Originals on Z: remain intact.
for p in list(P.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(P)
 if '.git' in rel.parts:continue
 drop=any(v in rel.parts for v in ['_internal','__pycache__','.pio','node_modules','build']) or p.suffix.lower() in ['.elf','.exe','.dll','.pyd','.pyc','.pyo','.o','.a','.lib','.map','.zip','.kicad_prl','.lck']
 if drop:
  assert p.resolve().is_relative_to(P.resolve());removed.append(str(rel));p.unlink()
license_text='''ELENA – Nutzungsbedingungen für nichtkommerzielle Nutzung
LicenseRef-ELENA-NC-1.0

Copyright (c) 2026 Jörg Harzmann. Alle Rechte vorbehalten.

1. Geltungsbereich
Diese Bedingungen gelten für die von Jörg Harzmann bereitgestellten eigenen
Quelltexte, Firmware, Schaltungen, Platinenentwürfe, CAD-/Gehäuseentwürfe,
Zeichnungen, Konzepte, Dokumentationen und sonstigen eigenen Projektmaterialien
in diesem Repository, einschließlich des Pico-Fahrstuhlsimulators.
Ausdrücklich gekennzeichnete Drittbestandteile sind ausgenommen (siehe Ziffer 5).

2. Nichtkommerzielle Nutzung
Die Einsichtnahme, das Herunterladen, Kopieren, Untersuchen und Bearbeiten der
eigenen Projektmaterialien ist für private, nichtkommerzielle Lern-, Forschungs-
und Erprobungszwecke zulässig. Eine nichtkommerzielle Weitergabe unveränderter
oder bearbeiteter Fassungen ist nur mit diesem vollständigen Hinweis, mit
Urheberangabe und deutlicher Kennzeichnung eigener Änderungen gestattet.
Für die ursprünglichen Projektmaterialien dürfen dabei keine weitergehenden
Rechte eingeräumt werden.

3. Kommerzielle Nutzung nur nach vorheriger Zustimmung
JEGLICHE KOMMERZIELLE NUTZUNG IST OHNE VORHERIGE AUSDRÜCKLICHE SCHRIFTLICHE
ZUSTIMMUNG VON JÖRG HARZMANN UNTERSAGT.
Dies umfasst insbesondere Verkauf, entgeltliche Weitergabe, gewerbliche
Herstellung oder Vermarktung, Einbindung in kommerzielle Produkte oder
Dienstleistungen sowie einen gewerblichen Einsatz, der unmittelbar oder
mittelbar auf einen geschäftlichen oder wirtschaftlichen Vorteil gerichtet ist.
Eine kommerzielle Erlaubnis muss vor Beginn der betreffenden Nutzung gesondert
vereinbart werden. Die öffentliche Verfügbarkeit dieses Repositorys ersetzt
keine solche Zustimmung. Anfragen können an das GitHub-Konto harzmann gerichtet
werden; eine Anfrage allein begründet keine Erlaubnis.

4. Urhebervermerke und Kennzeichen
Der Hinweis „Copyright (c) 2026 Jörg Harzmann“ und diese Nutzungsbedingungen
müssen bei zulässiger Weitergabe erhalten bleiben. Die Verwendung des Namens
ELENA und des Logos begründet keine Markenlizenz und darf keine Zustimmung,
Freigabe oder Unterstützung durch Jörg Harzmann vortäuschen.

5. Fremdbestandteile
Für Drittsoftware, Bibliotheken, KiCad-Bibliotheksbestandteile und andere als
fremd gekennzeichnete Inhalte gelten ausschließlich deren jeweilige Lizenzen
und Rechteinhaberangaben. Diese Bedingungen schränken Rechte aus solchen
Drittlizenzen nicht ein und erteilen dafür keine zusätzlichen Rechte.
Lizenztexte und Zuordnungen stehen in THIRD_PARTY_NOTICES.md, LICENSES/ sowie
in den jeweiligen Quellverzeichnissen. Datenblätter und Hersteller-CAD werden,
soweit nicht mit entsprechender Erlaubnis enthalten, nur verlinkt.

6. Entwicklungsstand und Haftung
Die Materialien werden im vorhandenen Entwicklungsstand ohne Zusicherung
einer bestimmten Eigenschaft oder Eignung bereitgestellt. Sie sind keine
Freigabe für Herstellung, Serienbetrieb oder den sicherheitsbezogenen Einsatz
in Aufzügen. Soweit gesetzlich zulässig, werden Gewährleistung und Haftung
ausgeschlossen. Zwingende gesetzliche Rechte bleiben unberührt.

7. Vorbehaltene Rechte
Alle nicht ausdrücklich eingeräumten Rechte bleiben vorbehalten. Gesetzliche
Ausnahmen und Rechte, die zwingend aus der Nutzung der GitHub-Plattform folgen,
werden durch diese Bedingungen nicht eingeschränkt. Bei einem Verstoß endet
die hier eingeräumte Nutzungserlaubnis für die eigenen Projektmaterialien.
'''
readme='''# ELENA – Elevator Network Assistent

**Entwicklungsprojekt für Aufzug-Notruf, Sprechstellen, Vernetzung und Diagnose.**

Copyright © 2026 Jörg Harzmann.
**Jegliche kommerzielle Nutzung ist ohne vorherige ausdrückliche schriftliche Zustimmung von Jörg Harzmann untersagt.** Es gelten die [Nutzungsbedingungen](LICENSE). Fremdbestandteile behalten ihre eigenen Lizenzen; siehe [Drittanbieterhinweise](THIRD_PARTY_NOTICES.md).

## Interaktive Explosionszeichnung

[**ELENA-Explosionszeichnung im Browser öffnen**](https://harzmann.github.io/elena_v1/)

[Offline-Version herunterladen](output/elena_v02/ELENA_Explosionszeichnung_Interaktiv.html) · [Produktbilder und Ansichten als A3-PDF](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) · [Druckbare Explosionszeichnungen](output/elena_v02/PDF/ELENA_Explosionszeichnungen_A3.pdf) · [Gehäusebeschriftung](output/elena_v02/PDF/ELENA_Gehaeusebeschriftung_A3.pdf)

Die Ansicht lässt Baugruppen getrennt auswählen, zerlegen, drehen und transparent darstellen. Eine Detailansicht zeigt die USB-C- und RJ45-Anschlüsse. Das Logo ist einfarbig und transparent; Größe und Abstand zur linken/oberen Deckelkante sind für alle Module gleich. Rechts daneben steht nur „Zentrale“, „8/8 DI/DO“ bzw. „4G/LTE“.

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
'''
third='''# Drittanbieter und Quellen

Die eigenen ELENA-Materialien unterliegen [LICENSE](LICENSE). Bereits vorhandene Lizenzen fremder Bestandteile bleiben vollständig erhalten.

- **Three.js r128 / OrbitControls:** MIT; Copyright der Three.js-Autoren. Mitgelieferter Lizenztext in `LICENSES/ThreeJS_MIT.txt`; unveränderte Bibliotheken unter den jeweiligen `assets`-Verzeichnissen. Eingebettete Kopien in den Offline-HTML-Dateien behalten denselben Lizenzstatus.
- **KiCad-Footprints:** Copyright KiCad Community; CC BY-SA 4.0 mit KiCad-Ausnahme für elektronische Designs und erzeugte Dateien. Bibliotheksableitungen unter `hardware/elena_v02/KiCad/NotrufV02.pretty` behalten diese Lizenz. Lizenztext und Ausnahme in `LICENSES/KiCad_Libraries.txt`. Elektronische Entwürfe und Dokumente werden dadurch nicht pauschal als KiCad-Bibliothek umgedeutet.
- **Pico-/RP2040-Simulator:** Die Hinweise unter `simulator_rp2040/licenses` gelten insbesondere für Raspberry Pi Pico SDK, TinyUSB, FatFs und weitere dort benannte Komponenten. Das Vendor-Verzeichnis behält seine eigenen Copyright- und Lizenztexte.
- **Weitere Softwareabhängigkeiten:** Bestehende SPDX-, Copyright- und Lizenzvermerke in den Firmware-/PC-Quellen sind maßgeblich; Paketabhängigkeiten werden über die jeweiligen Build-Dateien bezogen.
- **Gehäuse- und Bauteilreferenzen:** [BOPLA CombiNorm Control](https://www.bopla.de/gehaeusetechnik/combinorm-control), [WIZ850io-Herstellerdokumentation](https://docs.wiznet.io/Product/ioModule/WIZ850io). Herstellerzeichnungen werden nur als Referenz verlinkt. Die aktuellen USB-C-/RJ45-Visualisierungen sind eigene parametrische Rekonstruktionen; fremde CAD-Meshes ohne geklärte Weitergaberechte wurden nicht in den öffentlichen Quellenstand übernommen.
- **ELENA-Logo:** Vom Auftraggeber benanntes Logo; Herkunft und Freistellungs-/Druckvarianten sind unter `output/elena_v02/Logo` dokumentiert. Das fremde Gestaltungselement wird nicht als eigener Bibliothekscode ausgegeben.

Die kommerziellen Beschränkungen der ELENA-Lizenz gelten ausschließlich im Umfang der Rechte an den eigenen ELENA-Materialien. Sie verändern keine MIT-, BSD-, Apache- oder sonstigen Drittlizenzen.
'''
for name,text in [('LICENSE',license_text),('README.md',readme),('THIRD_PARTY_NOTICES.md',third),('COPYRIGHT.md','Copyright © 2026 Jörg Harzmann.\n\nFür eigene ELENA-Unterlagen und Quellen gilt LICENSE. Jegliche kommerzielle Nutzung ohne vorherige ausdrückliche schriftliche Zustimmung von Jörg Harzmann ist untersagt. Fremde Rechte und Lizenzvermerke bleiben unberührt.\n')]:
 (P/name).write_text(text,encoding='utf-8');(R/name).write_text(text,encoding='utf-8')
(P/'LICENSES').mkdir(exist_ok=True);src=R/'output/bopla_layout_v01/THREE_MIT_LICENSE.txt'
if src.exists():shutil.copyfile(src,P/'LICENSES/ThreeJS_MIT.txt')
else:
 for p in (R/'output/bopla_layout_v01').rglob('*LICENSE*'):
  if p.is_file():shutil.copyfile(p,P/'LICENSES/ThreeJS_MIT.txt');break
(P/'.gitignore').write_text('''# Lokale Konfiguration / Zugangsdaten
.env
.env.*
!.env.example
*secrets*.json
*secrets*.ini
# Generierte und lokale Daten
__pycache__/
*.py[cod]
.pio/
node_modules/
tmp/
_internal/
build/
*.elf
*.map
*.o
*.a
*.exe
*.dll
*.pyd
*.zip
*.kicad_prl
*.lck
~*
''',encoding='utf-8')
(P/'.gitattributes').write_text('''* text=auto
*.kicad_sch text eol=lf
*.kicad_pcb text eol=lf
*.kicad_mod text eol=lf
*.pdf binary
*.png binary
*.jpg binary
*.webp binary
*.uf2 binary
*.bin binary
''',encoding='utf-8')
(P/'site').mkdir(exist_ok=True);(P/'site/.nojekyll').write_text('');shutil.copyfile(R/'output/elena_v02/ELENA_Explosionszeichnung_Interaktiv.html',P/'site/index.html')
W=P/'.github/workflows';W.mkdir(parents=True,exist_ok=True);(W/'pages.yml').write_text('''name: ELENA Explosionszeichnung
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: false
jobs:
  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v4
        with:
          path: site
      - name: Veröffentlichen
        id: deployment
        uses: actions/deploy-pages@v4
''',encoding='utf-8')
A=R/'output/elena_v02';A.mkdir(exist_ok=True);(A/'Veroeffentlichung_Vorbereitung.json').write_text(json.dumps({'repository':'harzmann/elena_v1','publication_copy':str(P),'source_files_preserved':True,'excluded_generated_files':removed,'commercial_use':'prior express written consent of Jörg Harzmann required'},ensure_ascii=False,indent=2),encoding='utf-8')
print('Prepared German README, NC license, third-party notices, Pages workflow; removed',len(removed),'generated files from publication copy')
