"""Collect only final, passing S sources and manufacturing data for publication."""
from pathlib import Path
import json,shutil,csv,hashlib
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\S_BoTouch');H=R/'hardware/elena_sprechstelle_v01';E=H/'engineering'
proof=[]
for board,base,parts in [('Hauptplatine','S_Hauptplatine_V01',112),('Mikrofon','S_Mikrofon_V01',4)]:
 drc=json.loads((S/'engineering'/('DRC_'+board+'.json')).read_text());erc=json.loads((S/'engineering'/('ERC_'+board+'.json')).read_text());assert not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'];assert not any(s.get('violations') for s in erc['sheets'])
 dest=H/'KiCad'/board;dest.mkdir(parents=True,exist_ok=True)
 for p in (S/'KiCad'/board).iterdir():
  if p.suffix in ['.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_sym'] or p.name.endswith('-table'):shutil.copyfile(p,dest/p.name)
 for name in ['DRC_'+board+'.json','ERC_'+board+'.json']:shutil.copyfile(S/'engineering'/name,E/name)
 proof.append({'board':board,'parts':parts,'pcb':str((dest/(base+'.kicad_pcb')).relative_to(H)).replace('\\','/'),'sha256':hashlib.sha256((dest/(base+'.kicad_pcb')).read_bytes()).hexdigest(),'drc_violations':0,'unconnected':0,'schematic_parity':0,'erc_errors':0,'erc_warnings':0})
shutil.copytree(S/'KiCad/NotrufS.pretty',H/'KiCad/NotrufS.pretty',dirs_exist_ok=True)
shutil.copytree(S/'Fertigung',H/'Fertigung',dirs_exist_ok=True)
for n in ['Qualifiziertes_Modell.json','Padzuordnung.csv','Bestueckung_Hauptplatine.json','Symbolpfade.json']:shutil.copyfile(S/'engineering'/n,E/n)
m=json.loads((E/'Qualifiziertes_Modell.json').read_text(encoding='utf-8'));rows=[];licenses={}
for sh in m['sheets']:
 for p in sh['parts']:
  ref=p['ref'];board='Frontgerät' if ref in ['A1','LS1','SW1'] else 'Mikrofon' if ref in ['U30','C300','R300','J41'] else 'Hauptplatine'
  rows.append([board,ref,p['value'],1,p.get('footprint',''),p.get('footprint_source',''),p.get('footprint_note','')])
  if p.get('footprint'):
   own=p['footprint_source'].startswith('NotrufV02:');licenses[p['footprint']]={'source':p['footprint_source'],'license':'LicenseRef-ELENA-NC-1.0' if own else 'CC-BY-SA-4.0 WITH KiCad-Libraries-exception','note':p.get('footprint_note','')}
with (H/'Stueckliste.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Baugruppe','Referenz','Bauteil','Menge','Footprint','Ursprung','Hinweis']);w.writerows(rows)
(E/'Footprint_Lizenzen.json').write_text(json.dumps(licenses,ensure_ascii=False,indent=2),encoding='utf-8')
(E/'Pruefstand.json').write_text(json.dumps({'product':'ELENA Sprechstelle','revision':'S-V01','date':'2026-12-13','copyright':'© 2026 Jörg Harzmann','license':'LicenseRef-ELENA-NC-1.0','boards':proof,'assembly_parts':119,'status':'Elektrisch gerouteter und DRC-geprüfter Hardware-Prototyp; Muster- und Funktionserprobung ausstehend'},ensure_ascii=False,indent=2),encoding='utf-8')
print('Collected two passing native boards, 119 BOM entries, provenance and fabrication files')
