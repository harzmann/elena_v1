"""Trim unused native-DRC track ends at same-net copper contacts.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Keeps the connected centre section; never waives native errors.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from shapely.geometry import Polygon,Point,LineString
from shapely import STRtree
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();report=json.loads((p.parent/'Updated_DRC.json').read_text());targets={i['uuid'] for d in report['violations'] if d['type']=='track_dangling' for i in d['items']};layers=list(b.GetEnabledLayers().CuStack());items=list(b.GetTracks())+[q for f in b.GetFootprints() for q in f.Pads()];geoms=[];meta=[];hold=[];log=[]
for q in items:
 if not q.GetNetCode():continue
 for ly in layers:
  if not q.IsOnLayer(ly):continue
  ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_INSIDE)
  for n in range(ps.OutlineCount()):
   o=ps.Outline(n)
   if o.PointCount()>2:geoms.append(Polygon([(o.CPoint(j).x/1e6,o.CPoint(j).y/1e6) for j in range(o.PointCount())]));meta.append((q,ly))
tree=STRtree(geoms)
for q in list(b.GetTracks()):
 if q.GetClass()!='PCB_TRACK' or q.m_Uuid.AsString() not in targets:continue
 a,z=q.GetStart(),q.GetEnd();line=LineString([(a.x/1e6,a.y/1e6),(z.x/1e6,z.y/1e6)]);ts=[]
 if line.length<.00001:hold.append(q);b.Remove(q);continue
 for j in tree.query(line.buffer(.00001)):
  other,ly=meta[int(j)];shape=geoms[int(j)]
  if other==q or ly!=q.GetLayer() or other.GetNetCode()!=q.GetNetCode():continue
  inter=line.intersection(shape)
  if inter.is_empty:continue
  if other.GetClass()=='PCB_TRACK':
   aa,zz=other.GetStart(),other.GetEnd();cross=line.intersection(LineString([(aa.x/1e6,aa.y/1e6),(zz.x/1e6,zz.y/1e6)]))
   if not cross.is_empty:inter=cross
  elif isinstance(other,(k.PAD,k.PCB_VIA)):
   pp=Point(other.GetPosition().x/1e6,other.GetPosition().y/1e6);proj=line.interpolate(line.project(pp))
   if shape.covers(proj):inter=proj
  if inter.geom_type=='Point':pt=inter
  elif inter.geom_type in ['LineString','LinearRing']:pt=inter.interpolate(.5,normalized=True)
  else:pt=inter.representative_point()
  ts.append(line.project(pt))
 if not ts:continue
 lo,hi=min(ts),max(ts)
 if hi-lo<.00001:hold.append(q);b.Remove(q);log.append(dict(uuid=q.m_Uuid.AsString(),action='remove one-contact branch'));continue
 aa,zz=line.interpolate(lo),line.interpolate(hi);q.SetStart(k.VECTOR2I(k.FromMM(aa.x),k.FromMM(aa.y)));q.SetEnd(k.VECTOR2I(k.FromMM(zz.x),k.FromMM(zz.y)));log.append(dict(uuid=q.m_Uuid.AsString(),action='trim to outermost same-net contacts',old_mm=line.length,new_mm=hi-lo))
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Track_Tip_Trim.json').write_text(json.dumps(log,indent=2)+'\n');print('trimmed',len(log),flush=True)
