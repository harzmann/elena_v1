"""Export native KiCad stack-up values for CAM review; no supplier stack-up approval.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
import pathlib,json,csv,hashlib,sys
sys.path.insert(0,'/work/tools')
from qualify_erc_v03 import parse,kids,one
for v in sys.argv[1:]:
 s=pathlib.Path('/work/SMT4')/v;p=next(s.glob('*.kicad_pcb'));t=parse(p.read_text());setup=one(t,'setup');stack=one(setup,'stackup');rows=[]
 for q in (kids(stack,'layer') if stack else []):
  r={'Layer':str(q[1])}
  for key in ['type','thickness','material','epsilon_r','loss_tangent']:
   a=one(q,key);r[key]=str(a[1]) if a else ''
  rows.append(r)
 if not stack:
  for q in one(t,'layers')[1:]:
   if isinstance(q,list) and len(q)>1 and str(q[1]).endswith('.Cu'):rows.append({'Layer':str(q[1]),'type':'copper','thickness':'','material':'supplier standard','epsilon_r':'','loss_tangent':''})
 out=s/'Manufacturing';out.mkdir(exist_ok=True)
 with (out/'Native_Stackup.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=['Layer','type','thickness','material','epsilon_r','loss_tangent']);w.writeheader();w.writerows(rows)
 j={'pcb_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'units':'mm','board_thickness_mm':float(one(one(t,'general'),'thickness')[1]),'explicit_native_stackup':bool(stack),'layers':rows,'supplier_stackup_approved':False,'note':'Native KiCad layer order and thickness. If no explicit dielectric stack is stored, the manufacturer standard stack must be agreed. Supplier must confirm material, dielectric thickness, copper weight, filled/capped through vias and impedance before CAM approval.'}
 (out/'Native_Stackup.json').write_text(json.dumps(j,indent=2));print(v,'native CAM stack-up exported',flush=True)
