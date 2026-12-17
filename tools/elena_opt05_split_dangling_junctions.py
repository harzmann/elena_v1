"""Split partially used dangling segments before deleting their unused tips.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Copper centre lines and widths are preserved; no connectivity or DRC waiver.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from shapely.geometry import Polygon,Point,LineString,MultiPoint
from shapely.ops import nearest_points
from shapely import STRtree
from elena_opt05_zone_fill import refill

gc.disable();v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();report=json.loads((p.parent/'Updated_DRC.json').read_text());targets={i['uuid'] for d in report['violations'] if d['type']=='track_dangling' for i in d['items']}
tracks=list(b.GetTracks());objects=tracks+[q for f in b.GetFootprints() for q in f.Pads()];geoms=[];meta=[];layers=list(b.GetEnabledLayers().CuStack());hold=[];log=[]
def polys(ps):
    for i in range(ps.OutlineCount()):
        o=ps.Outline(i)
        if o.PointCount()<3:continue
        hs=[]
        for j in range(ps.HoleCount(i)):
            h=ps.Hole(i,j);hs.append([(h.CPoint(t).x/1e6,h.CPoint(t).y/1e6) for t in range(h.PointCount())])
        yield Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())],hs)
for obj in objects:
    if not obj.GetNetCode():continue
    for ly in layers:
        if not obj.IsOnLayer(ly):continue
        ps=k.SHAPE_POLY_SET();obj.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
        for g in polys(ps):geoms.append(g);meta.append((obj,obj.GetNetCode(),ly))
for obj in b.Zones():
    if obj.GetIsRuleArea():continue
    for ly in layers:
        if obj.IsOnLayer(ly):
            for g in polys(obj.GetFilledPolysList(ly)):geoms.append(g);meta.append((obj,obj.GetNetCode(),ly))
tree=STRtree(geoms)
def points(g):
    if g.is_empty:return []
    if g.geom_type=='Point':return [g]
    if g.geom_type in ['LineString','LinearRing']:return [Point(g.coords[0]),Point(g.coords[-1]),g.interpolate(.5,normalized=True)]
    if hasattr(g,'geoms'):return [p for q in g.geoms for p in points(q)]
    return []
for old in tracks:
    if isinstance(old,k.PCB_VIA) or old.m_Uuid.AsString() not in targets:continue
    a,z=old.GetStart(),old.GetEnd();line=LineString([(a.x/1e6,a.y/1e6),(z.x/1e6,z.y/1e6)]);length=line.length
    if length<.00002:continue
    cuts=[0.,length];width=old.GetWidth()/1e6
    for j in tree.query(line.buffer(width/2+.001)):
        other,n,ly=meta[int(j)];g=geoms[int(j)]
        if other==old or n!=old.GetNetCode() or ly!=old.GetLayer() or line.distance(g)>width/2+.001:continue
        ps=points(line.intersection(g))
        if isinstance(other,k.PCB_TRACK) and not isinstance(other,k.PCB_VIA):
            otherline=LineString([(other.GetStart().x/1e6,other.GetStart().y/1e6),(other.GetEnd().x/1e6,other.GetEnd().y/1e6)])
            ps+=points(line.intersection(otherline))
            ps += [Point(other.GetStart().x/1e6,other.GetStart().y/1e6),Point(other.GetEnd().x/1e6,other.GetEnd().y/1e6)]
        elif isinstance(other,(k.PAD,k.PCB_VIA)):
            ps.append(Point(other.GetPosition().x/1e6,other.GetPosition().y/1e6))
        for pt in ps:
            if pt.distance(line)<=width/2+.001:cuts.append(line.project(pt))
    cs=[]
    for t in sorted(cuts):
        if not cs or t-cs[-1]>.00001:cs.append(t)
    if len(cs)<3:continue
    coords=[]
    for t in cs:
        q=line.interpolate(t);coords.append(k.VECTOR2I(k.FromMM(q.x),k.FromMM(q.y)))
    for aa,zz in zip(coords,coords[1:]):
        if aa==zz:continue
        q=k.PCB_TRACK(b);q.SetStart(aa);q.SetEnd(zz);q.SetWidth(old.GetWidth());q.SetLayer(old.GetLayer());q.SetNet(old.GetNet());q.SetLocked(old.IsLocked());b.Add(q)
    hold.append(old);b.Remove(old);log.append(dict(uuid=old.m_Uuid.AsString(),net=old.GetNetname(),pieces=len(coords)-1))
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Dangling_Junction_Splits.json').write_text(json.dumps(log,indent=2)+'\n');print(v,'partially used dangling tracks split at copper junctions',len(log),flush=True)
