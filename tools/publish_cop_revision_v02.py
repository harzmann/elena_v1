"""Copy reviewed COP V02 artifacts into existing publication checkout.
Does not commit/push; caller stages canonical manifest and reviews the diff.
©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import json,shutil
R=Path(__file__).resolve().parents[1];P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1')
for v in ['E','XE']:
 s=json.loads((R/f'hardware/elena_cop_v02/Pruefberichte/STATUS_{v}.json').read_text(encoding='utf-8'));assert not any(s[x] for x in ['drc_errors','drc_warnings','unconnected','schematic_parity','erc_errors','erc_warnings'])
checks=json.loads((R/'output/elena_cop_v02/Einbau_Viewer_Pruefung.json').read_text(encoding='utf-8'));assert {x['variant'] for x in checks['results']}=={'E','XE'}
assert all(x['sharedAssemblyModel'] and x['moduleBounds']['withinEnvelope'] for x in checks['results'])
for path in ['hardware/elena_cop_v02','output/elena_cop_v02']:shutil.copytree(R/path,P/path,dirs_exist_ok=True)
for p in (R/'tools').glob('*cop*v02*'):
 if p.is_file():shutil.copy2(p,P/'tools'/p.name)
for v in ['E','XE']:
 target=P/'site/cop'/v.lower();target.mkdir(parents=True,exist_ok=True);shutil.copy2(R/f'output/elena_cop_v02/ELENA_COP_{v}_Interaktiv.html',target/'index.html')
index=P/'site/cop/index.html';s=index.read_text(encoding='utf-8').replace('elena_cop_v01','elena_cop_v02').replace('Entwicklungsstand COP-V01','Entwicklungsstand PCB V02')
a=s.index('<p><strong>Einbauentwurf V02:');z=s.index('</p>',a)+4
s=s[:a]+'<p><strong>PCB-Revision V02 umgesetzt:</strong> Getrennte vollständig geroutete COP-E/COP-XE-Platinen. Mikrofon und LEDs bei COP-E direkt bestückt; Lautsprecher im PCB-Korb mit kurzen festen Lötleitungen. Explosion und Einbau übernehmen die nativen Bestückungspositionen. Modul 65 × 130 × 23,6 mm nominal, Grenzmaß 65 × 130 × 24 mm; Musterpassung bleibt offen. <a href="https://github.com/harzmann/elena_v1/tree/main/hardware/elena_cop_v02">Quellen und Prüfberichte</a>.</p>'+s[z:]
s=s.replace('Modul65 × 130 × 24 mm','Modul 65 × 130 × 23,6 mm').replace('native ERC und DRC','native ERC und DRC');index.write_text(s,encoding='utf-8',newline='\n')
readme=P/'README.md';s=readme.read_text(encoding='utf-8');a=s.index('## Zusätzliche COP-Sprechstellen E / XE');z=s.index('## Zielarchitektur und Baugruppen',a)
section='''## Zusätzliche COP-Sprechstellen E / XE – PCB V02

[**Interaktive Explosion und Einbau**](https://harzmann.github.io/elena_v1/cop/) · [KiCad und technische Hinweise](hardware/elena_cop_v02/) · [Native Prüfberichte und Dateihashes](hardware/elena_cop_v02/Pruefberichte/) · [A3-PDFs](output/elena_cop_v02/PDF/)

[COP-E Layout A3](output/elena_cop_v02/PDF/ELENA_COP_E_Layout_A3_V02.pdf) · [COP-XE Layout A3](output/elena_cop_v02/PDF/ELENA_COP_XE_Layout_A3_V02.pdf) · [Offline COP-E](output/elena_cop_v02/ELENA_COP_E_Interaktiv.html) · [Offline COP-XE](output/elena_cop_v02/ELENA_COP_XE_Interaktiv.html)

Die getrennten nativen V02-Platinen sind vollständig geroutet und bestehen ERC sowie DRC mit jeweils **0 Fehlern, 0 Warnungen, 0 offenen Verbindungen und 0 Schaltplanabweichungen**. Die Abstandsregeln bleiben erhalten, ohne DRC-Ausschlüsse. Native Padzuordnung, Stücklisten, Gerber/Bohrdaten und HDI-Prozessverzeichnis sind enthalten.

Modul 65 × 130 × 23,6 mm nominal, maximaler Zielbauraum65 × 130 × 24 mm; M4-Raster 57 × 122 mm. COP-E integriert Mikrofon und LEDs direkt auf der PCB, den K50FL über einen zweiteiligen PCB-Korb und kurze feste Lötleitungen. COP-XE behält abgesetzte Audioteile/LEDs. USB-C sitzt rückseitig an der linken Kante. C706 verwendet den flacheren 100 µF/25 V-Panasonic-Kondensator. Vier 13,6-mm-Distanzen und ein Deckel mit Anschlag bestimmen die Bautiefe; die vorgegebene obere Toleranzsumme beträgt 23,95 mm und ist noch am Muster zu bestätigen.

Explosion und Einbau verwenden denselben montierten Aufbau mit nativen Bestückungspositionen. Die Bedienung enthält fünf Montageschritte, transparente Tableauwand, Maße, bestückte LEDs mit optionalen Lichtleitern sowie abgesetzten Notruftaster und Notbeleuchtung bei den Etagen-/Türtastern. [Browser- und Geometrieprüfung](output/elena_cop_v02/Einbau_Viewer_Pruefung.json). Die Offline-HTML über „Download raw file“ herunterladen und lokal öffnen; alle Ressourcen sind eingebettet. Der Online-Stand ist vom erfolgreichen GitHub-Pages-Deployment abhängig.

**Entwicklungsprototyp ohne bestätigte Austauschfreigabe:** OEM-Musterpassung, Firmware, Akustik, Thermik, EMV und Gesamtsystemprüfung stehen aus. Volle SPE-/Notlichtlast erfordert die separate Class14-ECO der Zentrale; deren vorhandener Class13-Stand wird durch diese Revision nicht geändert. Kabel/Gegenstecker, frontseitige Lichtleiter und externe XE-Akustik brauchen zusätzlichen Einbauraum. [V01-Archiv](hardware/elena_cop_v01/).

'''
readme.write_text(s[:a]+section+s[z:],encoding='utf-8',newline='\n');print('Copied reviewed V02 sources/output and updated publication navigation')
