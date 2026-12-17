"""Remove copper components that touch no same-net component pad.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Plane nets are deliberately retained. Reserved pin fanouts stay connected to pads.
"""
from pathlib import Path
import sys, json, gc, collections
import pcbnew as k
from shapely.geometry import Polygon
from shapely import STRtree
from elena_opt05_zone_fill import refill

gc.disable()
v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'))
b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes()
plane_nets={z.GetNetCode() for z in b.Zones() if not z.GetIsRuleArea()}
layers=list(b.GetEnabledLayers().CuStack())
objects=list(b.GetTracks())+[q for f in b.GetFootprints() for q in f.Pads() if q.GetNumber()]
by_net=collections.defaultdict(list)
for obj in objects:
    if obj.GetNetCode() and obj.GetNetCode() not in plane_nets:
        by_net[obj.GetNetCode()].append(obj)
hold=[];log=[]
for code,items in by_net.items():
    parent=list(range(len(items)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,z):parent[find(a)]=find(z)
    for ly in layers:
        shapes=[];ids=[]
        for i,obj in enumerate(items):
            if not obj.IsOnLayer(ly):continue
            ps=k.SHAPE_POLY_SET();obj.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
            for j in range(ps.OutlineCount()):
                o=ps.Outline(j)
                if o.PointCount()<3:continue
                shapes.append(Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())]));ids.append(i)
        if not shapes:continue
        tree=STRtree(shapes)
        for i,g in enumerate(shapes):
            for j in tree.query(g.buffer(.001)):
                j=int(j)
                if i<j and g.distance(shapes[j])<=.001:union(ids[i],ids[j])
    padded={find(i) for i,obj in enumerate(items) if isinstance(obj,k.PAD)}
    for i,obj in enumerate(items):
        if isinstance(obj,k.PAD) or find(i) in padded:continue
        log.append(dict(uuid=obj.m_Uuid.AsString(),net=obj.GetNetname(),locked=obj.IsLocked()))
        hold.append(obj);b.Remove(obj)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_Orphan_Copper.json').write_text(json.dumps(dict(removed=log,plane_nets_retained=True,pad_connected_components_retained=True),indent=2)+'\n')
print(v,'padless orphan copper removed',len(log),flush=True)
