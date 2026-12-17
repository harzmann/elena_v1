"""Checked native manufacturing exports and assembly inventories for SER02.
Copyright © 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Exports CAD data, not a supplier-confirmed price or prototype qualification.
"""
from pathlib import Path
import sys,json,hashlib,csv,subprocess,collections
import pcbnew as k
S=Path('/work/SMT4')
for v in sys.argv[1:] or ['Z','E','XE','M']:
 p=next((S/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pro=p.with_suffix('.kicad_pro').read_bytes()
 for a in b.GetFootprints():
  if a.GetReference().startswith(('TP','H')) or a.GetReference()=='SP1':a.SetAttributes(a.GetAttributes()|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
 k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
 for kind in ['pcb','sch']:
  target=p if kind=='pcb' else p.with_suffix('.kicad_sch');cmd=['kicad-cli',kind,'drc' if kind=='pcb' else 'erc','--format','json','-o',str(p.parent/('Updated_DRC.json' if kind=='pcb' else 'Updated_ERC.json'))]
  if kind=='pcb':cmd+=['--schematic-parity']
  subprocess.run(cmd+[str(target)],check=True)
 drc=json.loads((p.parent/'Updated_DRC.json').read_text());erc=json.loads((p.parent/'Updated_ERC.json').read_text());assert not any(drc.get(n) for n in ['violations','unconnected_items','schematic_parity']),v;assert not any(s.get('violations') for s in erc['sheets']),v
 out=p.parent/'Manufacturing';out.mkdir(exist_ok=True);g=out/'Gerber';g.mkdir(exist_ok=True);layers=[b.GetLayerName(ly) for ly in b.GetEnabledLayers().CuStack()]+['F.Mask','B.Mask','F.Paste','B.Paste','F.Silkscreen','B.Silkscreen','Edge.Cuts']
 subprocess.run(['kicad-cli','pcb','export','gerbers','--layers',','.join(layers),'--subtract-soldermask','-o',str(g)+'/',str(p)],check=True)
 subprocess.run(['kicad-cli','pcb','export','drill','--excellon-separate-th','--generate-map','--map-format','pdf','-o',str(g)+'/',str(p)],check=True)
 subprocess.run(['kicad-cli','pcb','export','pos','--format','csv','--units','mm','--exclude-dnp','-o',str(out/'Native_CPL.csv'),str(p)],check=True)
 rows=[];exceptions=[];dnp=[]
 for a in sorted(b.GetFootprints(),key=lambda f:f.GetReference()):
  if a.GetAttributes()&k.FP_EXCLUDE_FROM_BOM:continue
  q={'Designator':a.GetReference(),'Comment':a.GetValue(),'Footprint':str(a.GetFPID().GetUniStringLibId()),'Manufacturer':a.GetFieldText('Manufacturer'),'MPN':a.GetFieldText('MPN'),'LCSC Part #':a.GetFieldText('LCSC'),'Quantity':1,'Side':'Bottom' if a.IsFlipped() else 'Top','Mounting':'THT' if any(z.GetAttribute()==k.PAD_ATTRIB_PTH and z.GetDrillSize().x>.31e6 for z in a.Pads()) else 'SMT'}
  if a.IsDNP():dnp.append(q);continue
  if not q['MPN']:exceptions.append(q['Designator'])
  rows.append(q)
 assert not exceptions,(v,'missing MPN',exceptions)
 assert all(a['Mounting']=='SMT' for a in rows),(v,'THT assembly remains')
 for name,data in [('BOM.csv',rows),('DNP.csv',dnp)]:
  with (out/name).open('w',newline='',encoding='utf-8-sig') as file:
   w=csv.DictWriter(file,fieldnames=list(rows[0]));w.writeheader();w.writerows(data)
 with (out/'Native_CPL.csv').open(newline='') as file:positions=list(csv.DictReader(file))
 with (out/'JLC_CPL.csv').open('w',newline='',encoding='utf-8-sig') as file:
  w=csv.writer(file);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
  for a in positions:w.writerow([a['Ref'],a['PosX']+'mm',a['PosY']+'mm','Top' if a['Side']=='top' else 'Bottom',a['Rot']])
 proof={'board_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'schematic_sha256':hashlib.sha256(p.with_suffix('.kicad_sch').read_bytes()).hexdigest(),'DRC':0,'unconnected':0,'schematic_parity':0,'ERC':0,'populated_references':len(rows),'DNP_references':len(dnp),'catalogue_unmatched_references':[a['Designator'] for a in rows if not a['LCSC Part #']],'CPL':'Native KiCad positions, unmirrored XY. JLC model rotation validation required before order.','manufacturing_release':False}
 (out/'Export_Audit.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(v,'manufacturing CAD exported',len(rows),'populated refs',flush=True)


