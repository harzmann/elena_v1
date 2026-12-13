"""Copy only verified final COP sources and manufacturing deliverables to project."""
from pathlib import Path
import json,shutil,hashlib,csv
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP');H=R/'hardware/elena_cop_v01';O=R/'output/elena_cop_v01';result={'date':'2026-12-13','kicad':'9.0.2','variants':{},'mechanical_fit_verified':False,'device_firmware':'COP driver/integration and end-to-end validation required','central':'ECO COP-PSE14 required; old Class13 central not approved for full load','emergency_light':'provisional12V/max3W; central UPS supply required','copyright':'©2026 Jörg Harzmann','license':'LicenseRef-ELENA-NC-1.0'}
for v in ['E','XE']:
 base='ELENA_COP_'+v+'_V01';src=S/'KiCad'/v;dest=H/'KiCad'/v;dest.mkdir(parents=True,exist_ok=True);erc=json.loads((S/('ERC_'+v+'.json')).read_text());drc=json.loads((S/('DRC_routed.json' if v=='E' else 'DRC_XE.json')).read_text());assert not any(x['violations'] for x in erc['sheets']);assert all(not drc.get(n) for n in ['violations','unconnected_items','schematic_parity'])
 for name in [base+'.kicad_pcb',base+'.kicad_sch',base+'.kicad_pro',base+'.kicad_dru','sym-lib-table','fp-lib-table','NotrufV02.kicad_sym','NotrufV03.kicad_sym']:shutil.copyfile(src/name,dest/name)
 assert not json.loads((dest/(base+'.kicad_pro')).read_text())['board']['design_settings'].get('drc_exclusions')
 for typ,rep in [('ERC',erc),('DRC',drc)]: (dest/(base+'_'+typ+'.json')).write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 result['variants'][v]={'erc_errors':0,'erc_warnings':0,'drc_errors':0,'drc_warnings':0,'unconnected':0,'schematic_parity':0,'sha256':{ext:hashlib.sha256((dest/(base+'.'+ext)).read_bytes()).hexdigest() for ext in ['kicad_pcb','kicad_sch','kicad_pro','kicad_dru']}}
q=json.loads((S/'engineering/Qualifiziertes_Modell.json').read_text());lib=H/'KiCad/COP.pretty';lib.mkdir(exist_ok=True,parents=True);names={p['footprint'].split(':')[1] for sh in q['sheets'] for p in sh['parts'] if not p.get('off_board')}
for name in names:shutil.copyfile(S/'KiCad/COP.pretty'/(name+'.kicad_mod'),lib/(name+'.kicad_mod'))
for name in ['Qualifiziertes_Modell.json','Footprint_Lizenzen.json','Padzuordnung.csv','Bestueckung.json','Platzierungsnachweis.json','HDI_Escapes.json','HDI_Core_Transitions.json','Codec_Thermalvias.json','PCB_Metriken.json','VIP_HDI_Bohrplan.csv']:shutil.copyfile(S/'engineering'/name,H/'engineering'/name)
shutil.copytree(S/'Fertigung',O/'Fertigung',dirs_exist_ok=True)
# Test lands are not parts to place; keep the raw KiCad export separately.
pos=O/'Fertigung/Bestueckungspositionen.csv';shutil.copyfile(pos,pos.with_name('Bestueckungspositionen_KiCad_Roh.csv'));rows=list(csv.reader(pos.open(encoding='utf-8-sig')));filtered=[rows[0]]+[x for x in rows[1:] if x[0]!='TP1']
with pos.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(filtered)
result['assembly_testlands_excluded']=['TP1'];result['qualified_footprint_files']=len(names);(H/'STATUS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
