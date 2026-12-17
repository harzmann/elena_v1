"""Actual four-layer / mechanical-via / paste-hole process audit for OPT05.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No unconditional HDI or filled/capped-via assumption from previous revisions.
"""
from pathlib import Path
import sys,json,hashlib,collections,csv,gc
import pcbnew as k
from shapely.geometry import Polygon,Point
from shapely import STRtree
gc.disable()
def polys(ps):
 for i in range(ps.OutlineCount()):
  o=ps.Outline(i)
  if o.PointCount()<3:continue
  hs=[]
  for j in range(ps.HoleCount(i)):
   h=ps.Hole(i,j);hs.append([(h.CPoint(t).x/1e6,h.CPoint(t).y/1e6) for t in range(h.PointCount())])
  yield Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())],hs)
for v in sys.argv[1:]:
 p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));out=p.parent/'Manufacturing';out.mkdir(exist_ok=True);paste=[];tht=[];embedded=[];holes=[];refs=[]
 for f in b.GetFootprints():
  for q in f.Pads():
   if q.GetAttribute()==k.PAD_ATTRIB_SMD:
    for ly in [k.F_Paste,k.B_Paste]:
     if not q.IsOnLayer(ly):continue
     ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
     for g in polys(ps):paste.append(g);refs.append(f.GetReference()+'.'+q.GetNumber())
   if q.GetDrillSize().x:
    if q.GetAttribute()==k.PAD_ATTRIB_PTH:
     if any(a.GetNumber()==q.GetNumber() and a.GetAttribute()==k.PAD_ATTRIB_SMD for a in f.Pads()):embedded.append(f.GetReference()+'.'+q.GetNumber())
     else:tht.append(f.GetReference()+'.'+q.GetNumber())
    holes.append([q.m_Uuid.AsString(),f.GetReference()+'.'+q.GetNumber(),q.GetPosition().x/1e6,q.GetPosition().y/1e6,q.GetDrillSize().x/1e6,q.GetDrillSize().y/1e6,'NPTH mechanical peg/mount' if q.GetAttribute()==k.PAD_ATTRIB_NPTH else 'PTH requires review'])
 tree=STRtree(paste);hits=[];vias=[q for q in b.GetTracks() if isinstance(q,k.PCB_VIA)];dims=collections.Counter();untented=[]
 for q in vias:
  x,y=q.GetPosition().x/1e6,q.GetPosition().y/1e6;dr=q.GetDrillValue()/1e6;disk=Point(x,y).buffer(dr/2);lands=[refs[int(t)] for t in tree.query(disk,predicate='intersects')]
  if lands:hits.append(dict(uuid=q.m_Uuid.AsString(),xy_mm=[x,y],lands=lands))
  dims[(dr,q.GetWidth(k.F_Cu)/1e6)]+=1
  if q.GetFrontTentingMode()!=k.TENTING_MODE_TENTED or q.GetBackTentingMode()!=k.TENTING_MODE_TENTED:untented.append(q.m_Uuid.AsString())
  holes.append([q.m_Uuid.AsString(),'VIA '+q.GetNetname(),x,y,dr,dr,'Mechanical through via; soldermask tent both sides; no fill/cap specified'])
 proof=dict(pcb_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),copper_layers=b.GetCopperLayerCount(),THT_component_leads=tht,thermal_via_pads=embedded,paste_over_any_via_holes=hits,untented_vias=untented,all_vias_mechanical_through=all(q.GetViaType()==k.VIATYPE_THROUGH for q in vias),minimum_via_drill_mm=min(d for d,w in dims),via_dimensions_counts=[dict(drill_mm=d,diameter_mm=w,count=n) for (d,w),n in sorted(dims.items())],PCB_process='Four copper layers, mechanical through vias >=0.30 mm drill, signal lands >=0.45 mm; no blind/buried/laser vias, no via fill/cap requested; larger power/thermal vias allowed.',supplier_process_approved=False)
 (out/'SMT_Process_Audit.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 with (out/'Hole_Process.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(['UUID','Item','X_mm','Y_mm','Drill_X_mm','Drill_Y_mm','Process']);w.writerows(holes)
 assert proof['copper_layers']==4 and not tht and not embedded and not hits and not untented and proof['all_vias_mechanical_through'] and proof['minimum_via_drill_mm']>=.3,proof
 print(v,'4L conventional process audit passed',flush=True)
