"""Copy reviewed S artifacts and completed I routing to the publication checkout.

No vendor reference PDF, private input, build cache or autorouter session is
copied. Repository commit/push and index-based manifest are separate steps.
"""
from pathlib import Path
import shutil,re,json
R=Path(__file__).resolve().parents[1];P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1')
assert (P/'.git').exists()
for rel in ['hardware/elena_sprechstelle_v01','output/elena_sprechstelle_v01']:shutil.copytree(R/rel,P/rel,dirs_exist_ok=True)
for path in (R/'tools').iterdir():
 if 'sprechstelle' in path.name or path.name in ['stackup_elena_v03.py','export_elena_layouts_a3_v03.py','refine_microphone_paste_v01.py']:shutil.copyfile(path,P/'tools'/path.name)
for name in ['I_Layout_V02.kicad_pcb','I_Layout_V02.kicad_pro','I_DRC_V03.json']:shutil.copyfile(R/'hardware/elena_v02/KiCad/I'/name,P/'hardware/elena_v02/KiCad/I'/name)
shutil.copyfile(R/'output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf',P/'output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf')
site=P/'site/sprechstelle';site.mkdir(exist_ok=True,parents=True);shutil.copyfile(R/'output/elena_sprechstelle_v01/ELENA_Sprechstelle_Interaktiv.html',site/'index.html')
nav='<a href="https://harzmann.github.io/elena_v1/sprechstelle/" style="color:#dceeff;margin-left:18px">ELENA Sprechstelle · BoTouch</a>'
p=P/'site/index.html';text=p.read_text(encoding='utf-8')
if nav not in text:text=text.replace('</header>',nav+'</header>');p.write_text(text,encoding='utf-8')
p=P/'README.md';text=p.read_text(encoding='utf-8');block='''## Sprechstelle im BOPLA BoTouch

[**Sprechstelle interaktiv öffnen**](https://harzmann.github.io/elena_v1/sprechstelle/) · [KiCad-Quellen und Prüfstand](hardware/elena_sprechstelle_v01/) · [A3-Stromlaufplan](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Stromlauf_A3_V01.pdf) · [A3-Layouts](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Layout_A3_V01.pdf) · [Mechanik und Montage](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Mechanik_A3_V01.pdf) · [Druckbare Explosion](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Explosion_A3_V01.pdf)

Die neue Sprechstelle verwendet BOPLA 78010505.S2 mit physischem Notruftaster und kleinem OLED-Statusdisplay. Haupt- und Mikrofonplatine sind vollständig geroutet und bestehen jeweils ERC sowie DRC mit 0 Fehlern, 0 Warnungen, 0 offenen Verbindungen und 0 Schaltplanabweichungen. Stückliste, Padzuordnung, Gerber-/Bohrdaten, Bearbeitungs-DXF und STL-Halter sind enthalten. Der Stand ist ein Hardware-Prototyp; Muster-, Akustik-, Firmware- und Systemprüfung stehen aus.

'''
if '## Sprechstelle im BOPLA BoTouch' not in text:text=text.replace('## Zielarchitektur und Baugruppen',block+'## Zielarchitektur und Baugruppen')
p.write_text(text,encoding='utf-8')
p=P/'hardware/elena_v02/STATUS.md';text=p.read_text(encoding='utf-8');text=re.sub(r'^\| I/O \|.*$', '| I/O | 0 Fehler / 0 Warnungen | 277 Bauteile; sechs Kupferlagen, vollständig geroutet. Native DRC V03: 0 Regelverletzungen, 0 offene Verbindungen und 0 Schaltplanabweichungen. A3-PDF aktualisiert. |',text,flags=re.M)
text=re.sub(r'^\| Sprechstelle \|.*$', '| Sprechstelle | 0 Fehler / 0 Warnungen | Neuer BoTouch-Stand S-V01 mit Haupt- und Mikrofonplatine: beide vollständig geroutet, DRC 0 / 0 / 0. Siehe ../elena_sprechstelle_v01/README.md. |',text,flags=re.M)
text=text.replace('Die unter KiCad enthaltenen Zentrale-/I/O-Dateien sind gespeicherte, prüfbare Arbeitsstände und keine vollständig geroutete Freigabe.','Die Zentrale wird weiter nachgeroutet; der öffentliche Zentralenstand bleibt bis zum Abschluss ein Arbeitsstand. I/O V03 und Sprechstelle S-V01 sind elektrisch geroutete, nativ geprüfte Prototypen.');p.write_text(text,encoding='utf-8')
p=P/'THIRD_PARTY_NOTICES.md';text=p.read_text(encoding='utf-8')
if 'BoTouch-Sprechstelle S-V01' not in text:text+='\n## BoTouch-Sprechstelle S-V01\n\nDie zusätzlichen KiCad-Landpatterns sind in hardware/elena_sprechstelle_v01/engineering/Footprint_Lizenzen.json einzeln zugeordnet. KiCad-Ableitungen behalten CC-BY-SA-4.0 mit KiCad-Bibliotheksausnahme. Die Mikrofon-Ringgeometrie, Halter, Bearbeitungszeichnungen und Gehäuserekonstruktion sind eigene ELENA-Entwürfe. Originale BOPLA-/Bauteil-Datenblätter werden verlinkt; ihre Rechte bleiben beim jeweiligen Hersteller. Der eigenständige Sprechstellen-Viewer enthält Three.js/OrbitControls unter MIT; der vollständige Lizenztext ist im HTML und unter LICENSES/ThreeJS_MIT.txt enthalten.\n'
p.write_text(text,encoding='utf-8')
print('Prepared S source/docs/viewer and I routing in publication checkout; no commit yet')
