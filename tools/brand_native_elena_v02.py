from pathlib import Path
import json,re,shutil
S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02');R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger')
for b in 'ZIMS':
 if b=='S':
  src=R/'output/schaltplaene_erc_v03/KiCad/S';dest=S/b;dest.mkdir(exist_ok=True)
  for p in src.iterdir():
   if p.suffix in ['.kicad_sch','.kicad_pro'] :shutil.copyfile(p,dest/(b+'_Layout_V02'+p.suffix))
   elif p.name in ['sym-lib-table','NotrufV03.kicad_sym']:shutil.copyfile(p,dest/p.name)
 p=S/b/(b+'_Layout_V02.kicad_sch');s=p.read_text(encoding='utf-8');s=re.sub(r'\(title "([^"]*)"\)',lambda m:'(title "ELENA / '+m[1]+'")',s,count=1);s=s.replace('(comment 1 "© 2026 Jörg Harzmann")','(comment 1 "© 2026 Jörg Harzmann") (comment 2 "ELENA - Elevator Network Assistent")');s=s.replace('(project "'+b+'_Stromlauf_V03"','(project "'+b+'_Layout_V02"')
 if b=='I':s=s.replace('SP3T / 5-12-24V / BBM','1 Jumper / 5-12-24V / spannungsfrei waehlen')
 p.write_text(s,encoding='utf-8')
 if b=='S':
  pro=S/b/(b+'_Layout_V02.kicad_pro');d=json.loads(pro.read_text());d.setdefault('schematic',{})['connection_grid_size']=1000/25.4;pro.write_text(json.dumps(d,ensure_ascii=False,indent=2))
print('ELENA title blocks and copyright: Z, S, I, M')
