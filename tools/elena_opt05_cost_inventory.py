"""Read-only OPT05 cost quantities from native footprints, never from a drawing.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Public fee model is a calculation basis, not a supplier-confirmed quotation.
"""
from pathlib import Path
import sys,json,csv,collections,re,gc,hashlib
import pcbnew as k
gc.disable();v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));rows=[];outside=[];types=set();side_types=set();mpns=set();side_mpns=set();side_refs=collections.Counter();joints=0;xray=[]
for f in b.GetFootprints():
 ref=f.GetReference()
 if f.IsDNP() or f.GetAttributes()&k.FP_EXCLUDE_FROM_BOM or ref.startswith(('H','TP')) or ref=='SP1':
  if ref=='SP1':outside.append(dict(ref=ref,reason=('Mechanically integrated loudspeaker and wire attachment' if v=='E' else 'External connectorized loudspeaker')+' are separate from SMT PCB assembly.'))
  continue
 mpn=f.GetFieldText('MPN') if f.GetFieldByName('MPN') else '';assert mpn,(v,ref,'Missing MPN')
 fp=f.GetFPIDAsString();side='Bottom' if f.IsFlipped() else 'Top';types.add((mpn,fp));side_types.add((mpn,fp,side));mpns.add(mpn);side_mpns.add((mpn,side));side_refs[side]+=1
 # Count copper solder lands, including EPs with separate paste-only windows.
 from shapely.geometry import Polygon
 def poly(q,ly):
  ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
  for i in range(ps.OutlineCount()):
   o=ps.Outline(i)
   if o.PointCount()>2:yield Polygon([(o.CPoint(j).x/1e6,o.CPoint(j).y/1e6) for j in range(o.PointCount())])
 windows={ly:[g for q in f.Pads() if q.IsOnLayer(pl) for g in poly(q,pl)] for ly,pl in [(k.F_Cu,k.F_Paste),(k.B_Cu,k.B_Paste)]}
 n=0
 for q in f.Pads():
  if q.GetAttribute()!=k.PAD_ATTRIB_SMD or not q.GetNumber():continue
  if any(q.IsOnLayer(ly) and any(g.intersects(w) for g in poly(q,ly) for w in windows[ly]) for ly in [k.F_Cu,k.B_Cu]):n+=1
 joints+=n
 if re.search('QFN|DFN|LFCSP|BGA|LGA|EC200|PowerPAK|LFPAK|ESP32|1EP|CMM2718|ADIN2111|ADIN1110|LM76005',fp,re.I):xray.append(ref)
 rows.append(dict(Designator=ref,MPN=mpn,Manufacturer=f.GetFieldText('Manufacturer') if f.GetFieldByName('Manufacturer') else '',LCSC=f.GetFieldText('LCSC') if f.GetFieldByName('LCSC') else '',Footprint=fp,Side=side,Quantity_per_board=1,Quantity_for_25=25,SMD_solder_lands=n))
with (p.parent/'OPT05_Cost_BOM.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(sorted(rows,key=lambda q:q['Designator']))
q=dict(variant=v,pcb_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),populated_references=len(rows),unique_mpns=len(mpns),mpns_counted_per_side=len(side_mpns),unique_mpn_footprint_types=len(types),types_counted_per_side=len(side_types),populated_sides=dict(side_refs),smd_solder_lands_per_board=joints,xray_candidate_refs=xray,xray_count_is_estimate_until_standard_online_quote=True,individual_process_approval_required=False,off_board_or_post_smt=outside,assembly_quantity=25)
(p.parent/'OPT05_Cost_Inventory.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n');print(json.dumps(q,ensure_ascii=False),flush=True)
