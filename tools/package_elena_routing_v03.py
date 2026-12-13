"""Package native, passing Z/I routing V03; retain historical V02 reports."""
from pathlib import Path
import os,json,hashlib,shutil,re
R=Path(__file__).resolve().parents[1];S=Path(os.environ.get('ELENA_ROUTING_STAGE',r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02'));P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1');h=R/'hardware/elena_v02';proof={'revision':'Routing V03','date':'2026-12-13','copyright':'© 2026 Jörg Harzmann','license':'LicenseRef-ELENA-NC-1.0','boards':[]}
for key in ['Z','I']:
 src=S/(key+'3');d=json.loads((src/'DRC_work.json').read_text());assert not any(d[x] for x in ['violations','unconnected_items','schematic_parity']),key
 summary=json.loads((src/'PCB_summary_V03.json').read_text());assert summary['sha256']==hashlib.sha256((src/(key+'_Layout_V02.kicad_pcb')).read_bytes()).hexdigest()
 summary.update({'pcb':'KiCad/'+key+'/'+key+'_Layout_V02.kicad_pcb','drc_violations':0,'unconnected':0,'schematic_parity':0,'drc_report':'KiCad/'+key+'/'+key+'_DRC_V03.json','fabrication':'6-layer HDI; filled/capped laser L1-L2 0.25/0.10 mm and buried core L2-L5 0.60/0.30 mm' if key=='Z' else 'Conventional 6-layer; through vias 0.60/0.30 mm'});proof['boards'].append(summary)
 for destroot in [R,P]:
  dest=destroot/'hardware/elena_v02/KiCad'/key
  for ext in ['kicad_pcb','kicad_pro','kicad_sch','kicad_dru']:shutil.copyfile(src/(key+'_Layout_V02.'+ext),dest/(key+'_Layout_V02.'+ext))
  shutil.copyfile(src/'DRC_work.json',dest/(key+'_DRC_V03.json'))
  pdf='ELENA_'+('Zentrale' if key=='Z' else 'IO_Board')+'_Layout_A3_V02.pdf'
  if destroot!=R:shutil.copyfile(R/'output/elena_v02/PDF'/pdf,destroot/'output/elena_v02/PDF'/pdf)
status='''# ELENA Hardwarestatus – Routing V03 / Sprechstelle S-V01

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
'''
for dest in [R,P]:
 (dest/'hardware/elena_v02/STATUS.md').write_text(status,encoding='utf-8');(dest/'hardware/elena_v02/engineering/Pruefstand_Layout_V03.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
 p=dest/'output/elena_v02/START_ELENA.html';text=p.read_text(encoding='utf-8');text=text.replace('Die Layouts für Zentrale und I/O sind gespeicherte Arbeitsstände mit noch offenen Verbindungen. Das LTE-Layout ist geroutet und nativ DRC-geprüft.','Zentrale und I/O sind mit Routingrevision V03 vollständig geroutet: native DRC jeweils 0 / 0 / 0. Die Zentrale benötigt einen HDI-Fertigungsprozess. Das LTE-Layout ist ebenfalls geroutet und nativ DRC-geprüft.')
 if 'sprechstelle/' not in text:text=text.replace('<h2>Aktuelle A3-Unterlagen</h2>','<p><a href="https://harzmann.github.io/elena_v1/sprechstelle/">Neue BoTouch-Sprechstelle interaktiv</a> · <a href="../../hardware/elena_sprechstelle_v01/README.md">Sprechstellen-Unterlagen S-V01</a></p><h2>Aktuelle A3-Unterlagen</h2>')
 p.write_text(text,encoding='utf-8')
# Own routing tools only; temporary third-party diagnostics are excluded.
q=R/'tools/routing_elena_v03';q.mkdir(exist_ok=True)
for name in ['route_residual_v03.py','rip_z_residual.py','clean_drc_copper_v03.py','bridge_z_3v3.py','bridge_z_3v3_island.py','repair_z_slivers.py']:shutil.copyfile(S/name,q/name)
(q/'README.md').write_text('''# ELENA Routinghilfen V03

© 2026 Jörg Harzmann · nichtkommerzielle Projektlizenz.

Arbeitswerkzeuge für KiCad 9 pcbnew mit Shapely 2.1, NumPy und Pillow im Container. Die finalen nativen KiCad-Dateien sind der maßgebliche, direkt editierbare Quellstand; diese Hilfen ersetzen keinen KiCad-Router und keine Herstellerprüfung.

Erwartete Arbeitsstruktur: `/work/Z3/Z_Layout_V02.kicad_pcb`, gleichnamige PRO/DRU/SCH, `/work/Z3/DRC_work.json` aus `kicad-cli pcb drc --format json --schematic-parity`, sowie `/work/design_rules_v02.json` aus `hardware/elena_v02/engineering`. Die Skripte wurden als Entwicklungsschritte auf wechselnden Zwischenständen benutzt. UUID-gebundene Reparaturen nicht auf den fertigen Stand erneut anwenden. Vor jedem Eingriff eine Kopie anlegen und danach native DRC einschließlich Parität durchführen.

`route_residual_v03.py Z` sucht konservativ geometrisch freie Verbindungen. `rip_z_residual.py NETZNAME` erlaubt begrenztes Verlegen vorhandener Signalstrecken; neue Lücken müssen anschließend geschlossen werden. `clean_drc_copper_v03.py Z` entfernt nur im aktuellen Report bezeichnete unbenutzte oder konfliktbehaftete Kupferelemente; danach können weitere Prüf-/Routingdurchläufe nötig sein. Keine Regelabschaltung erfolgt. Die zwei Brückenskripte und `repair_z_slivers.py` halten gezielte manuelle Geometrieänderungen fest.
''',encoding='utf-8')
shutil.copytree(q,P/'tools/routing_elena_v03',dirs_exist_ok=True)
for name in ['package_elena_routing_v03.py','export_elena_layouts_a3_v03.py','stackup_elena_v03.py']:shutil.copyfile(R/'tools'/name,P/'tools'/name)
p=P/'README.md';text=p.read_text(encoding='utf-8');block='''## Geroutete Zentrale und I/O – Revision V03

[Zentrale: A3-Layout](output/elena_v02/PDF/ELENA_Zentrale_Layout_A3_V02.pdf) · [I/O: A3-Layout](output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf) · [Prüfstand und Fertigungsvorgaben](hardware/elena_v02/STATUS.md)

Beide Platinen sind vollständig geroutet und bestehen die native KiCad-DRC einschließlich Warnungen und Schaltplanparität mit jeweils **0 / 0 / 0**. Die Dateinamen bleiben V02, die Routingrevision ist V03. **Die Zentrale benötigt sechs Lagen mit Laser-VIPPO und vergrabenen Kernvias; I/O nutzt einen konventionellen Sechslagenaufbau.** Die native Prüfung bestätigt Regel- und Netzkonformität; Muster-, Stromtragfähigkeits-, Signalintegritäts- und Funktionsprüfungen stehen aus.

'''
if '## Geroutete Zentrale und I/O' not in text:text=text.replace('## Sprechstelle im BOPLA BoTouch',block+'## Sprechstelle im BOPLA BoTouch')
p.write_text(text,encoding='utf-8');print('Packaged native Z/I V03, A3 exports, proof, fabrication notes and own routing sources')
