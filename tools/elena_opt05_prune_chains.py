"""Remove geometrically dangling track chains; preserve pad/zone/via junctions.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Native DRC remains authoritative; removed copper is logged, never excluded.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
from shapely.geometry import Polygon,Point
from shapely import STRtree
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();layers=list(b.GetEnabledLayers().CuStack());gg=[];meta=[];tracks=list(b.GetTracks());hold=[]
def add(q,ly,idx,ps=None):
 if ps is None:ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
 for i in range(ps.OutlineCount()):
  o=ps.Outline(i)
  if o.PointCount()<3:continue
  hs=[]
  for j in range(ps.HoleCount(i)):
   h=ps.Hole(i,j);hs.append([(h.CPoint(t).x/1e6,h.CPoint(t).y/1e6) for t in range(h.PointCount())])
  gg.append(Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())],hs));meta.append((idx,q.GetNetCode(),ly))
for idx,q in enumerate(tracks):
 for ly in layers:
  if q.IsOnLayer(ly):add(q,ly,idx)
for f in b.GetFootprints():
 for q in f.Pads():
  for ly in layers:
   if q.IsOnLayer(ly):add(q,ly,-1)
for q in b.Zones():
 if q.GetIsRuleArea():continue
 for ly in layers:
  if q.IsOnLayer(ly):add(q,ly,-1,q.GetFilledPolysList(ly))
tree=STRtree(gg);alive=set(range(len(tracks)));removed=[]
for turn in range(500):
 dead=[]
 for idx in alive:
  q=tracks[idx]
  if isinstance(q,k.PCB_VIA):continue
  for pos in [q.GetStart(),q.GetEnd()]:
   pt=Point(pos.x/1e6,pos.y/1e6).buffer(.00001);touch=False
   for hit in tree.query(pt,predicate='intersects'):
    j,n,ly=meta[int(hit)]
    if j==idx or j>=0 and j not in alive:continue
    if n==q.GetNetCode() and ly==q.GetLayer():touch=True;break
   if not touch:dead.append(idx);break
 if not dead:break
 for idx in dead:alive.remove(idx);q=tracks[idx];removed.append(q.m_Uuid.AsString());hold.append(q);b.Remove(q)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_Prune_Chains.json').write_text(json.dumps({'removed':removed,'passes':turn+1,'native_check_pending':True},indent=2)+'\n');print(sys.argv[1],'pruned track chain items',len(removed),flush=True)
