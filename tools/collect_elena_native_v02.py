from pathlib import Path
import shutil,json,re
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02');D=json.loads((S/'qualified_model.json').read_text());old='SP3T / 5V-12V-24V / BBM';new='Jumper 5/12/24V'
for sh in D['I']['sheets']:
 for p in sh['parts']:
  if p['ref'] in [f'SW{i}' for i in range(1,9)]:p['value']=new
(S/'qualified_model.json').write_text(json.dumps(D,ensure_ascii=False,indent=2),encoding='utf-8')
for base in [S/'I',S/'I6']:
 for name in ['I_Layout_V02.kicad_sch','NotrufV03.kicad_sym']:
  p=base/name;s=p.read_text(encoding='utf-8');p.write_text(s.replace(old,new),encoding='utf-8')
p=R/'tools/build_electrical_pcb_v02.py';s=p.read_text(encoding='utf-8').replace("r.startswith('SW') and 'SP3T' in v","r.startswith('SW') and ('SP3T' in v or 'Jumper / 5V' in v)").replace('tr.SetWidth(k.FromMM(.27))','tr.SetWidth(k.FromMM(.24))');p.write_text(s,encoding='utf-8')
H=R/'hardware/elena_v02';E=H/'engineering';E.mkdir(parents=True,exist_ok=True)
for name in ['source_model.json','qualified_model.json','placement_v01.json','schematic_paths.json','design_rules_v02.json','Padzuordnung_V02.csv','Pinabgleich_V03.csv','Z_Netzliste_V02.xml','Z_Netzliste_V03.xml','I_Netzliste_V03.xml','M_Netzliste_V03.xml']:
 shutil.copyfile(S/name,E/name)
for b in 'ZIMS':
 dest=H/'KiCad'/b;dest.mkdir(parents=True,exist_ok=True)
 for p in (S/b).iterdir():
  if p.suffix in ['.kicad_sch','.kicad_pro','.kicad_pcb','.kicad_dru','.kicad_sym'] or p.name in ['sym-lib-table','fp-lib-table']:shutil.copyfile(p,dest/p.name)
 if b!='S':(E/b).mkdir(exist_ok=True);shutil.copyfile(S/b/'placement_v02.json',E/b/'placement_v02.json')
 for name in [b+'_ERC_V02.json',b+'_DRC_V02.json']:
  if (S/b/name).exists():shutil.copyfile(S/b/name,dest/name)
shutil.copytree(S/'NotrufV02.pretty',H/'KiCad/NotrufV02.pretty',dirs_exist_ok=True)
B=E/'baseline';B.mkdir(exist_ok=True);shutil.copyfile(Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-bopla-v01')/'layout_model.json',B/'layout_model.json');shutil.copyfile(Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212')/'report_geometry.json',E/'Schaltplan_Geometrie.json')
p=R/'tools/build_elena_viewer_v02.py';s=p.read_text(encoding='utf-8').replace("S=Path(r'C:\\Users\\harzmann.EH-SYSTEMHAUS\\AppData\\Local\\Temp\\notruf-pcb-elektrisch-v02')","S=ROOT/'hardware/elena_v02/engineering'").replace("old=Path(r'C:\\Users\\harzmann.EH-SYSTEMHAUS\\AppData\\Local\\Temp\\notruf-pcb-bopla-v01')","old=S/'baseline'");p.write_text(s,encoding='utf-8')
print('Native ELENA sources copied: Z/S/I/M; KiCad library and generator inputs included')
