"""Keep copper paths between all pads; remove only unused branches on named nets.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Geometric connectivity graph, followed by mandatory native verification.
"""
from pathlib import Path
import sys,json,gc,collections
import pcbnew as k
from shapely.geometry import Polygon
from shapely import STRtree
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();layers=list(b.GetEnabledLayers().CuStack());hold=[];log=[]
for net in sys.argv[2:]:
 objs=[q for q in b.GetTracks() if q.GetNetname()==net]+[q for f in b.GetFootprints() for q in f.Pads() if q.GetNetname()==net];geoms=[];meta=[];graph=[set() for q in objs];pads=[i for i,q in enumerate(objs) if isinstance(q,k.PAD)]
 assert pads,(net,'no pads')
 assert not any(z.GetNetname()==net and not z.GetIsRuleArea() for z in b.Zones()),'Plane net not supported'
 for i,q in enumerate(objs):
  for ly in layers:
   if not q.IsOnLayer(ly):continue
   ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,50,k.ERROR_INSIDE)
   for n in range(ps.OutlineCount()):
    o=ps.Outline(n)
    if o.PointCount()>2:geoms.append(Polygon([(o.CPoint(j).x/1e6,o.CPoint(j).y/1e6) for j in range(o.PointCount())]));meta.append((i,ly))
 tree=STRtree(geoms)
 for i,g in enumerate(geoms):
  a,ly=meta[i]
  for j in tree.query(g,predicate='intersects'):
   z,lz=meta[int(j)]
   if a!=z and ly==lz:graph[a].add(z);graph[z].add(a)
 root=pads[0];prev={root:None};queue=collections.deque([root])
 while queue:
  a=queue.popleft()
  for z in graph[a]:
   if z not in prev:prev[z]=a;queue.append(z)
 assert all(i in prev for i in pads),(net,'all pad connectivity must exist before pruning')
 keep=set(pads)
 for i in pads:
  while i is not None:keep.add(i);i=prev[i]
 gone=[]
 for i,q in enumerate(objs):
  if i not in keep:
   assert not isinstance(q,k.PAD);gone.append(q.m_Uuid.AsString());hold.append(q);b.Remove(q)
 log.append(dict(net=net,objects_before=len(objs),kept_objects=len(keep),all_pads_connected=True,removed=gone));print(net,'unused copper objects removed',len(gone),flush=True)
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Unused_Branches.json').write_text(json.dumps(log,indent=2)+'\n')
