"""Place a passive near a target, avoiding copper, vias and same-side courtyards.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Native validation and connection of moved pads remain mandatory.
"""
from pathlib import Path
import sys,json,gc,math
import pcbnew as k
from shapely.geometry import Polygon,Point,box
from shapely.affinity import translate
from shapely import STRtree
from elena_opt05_zone_fill import refill

gc.disable();v,ref=sys.argv[1:3];tx,ty=map(float,sys.argv[3:5]);p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes()
f=next(f for f in b.GetFootprints() if f.GetReference()==ref);ly=k.B_Cu if f.IsFlipped() else k.F_Cu;cyly=k.B_CrtYd if f.IsFlipped() else k.F_CrtYd
ox,oy=f.GetPosition().x/1e6,f.GetPosition().y/1e6
def shapes(q,layer):
    ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,layer,0,5000,k.ERROR_OUTSIDE)
    for j in range(ps.OutlineCount()):
        o=ps.Outline(j)
        if o.PointCount()>2:yield Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())])
def courtyard(ff):
    bs=[q.GetBoundingBox() for q in ff.GraphicalItems() if q.GetLayer()==cyly]
    return box(min(q.GetX() for q in bs)/1e6,min(q.GetY() for q in bs)/1e6,max(q.GetRight() for q in bs)/1e6,max(q.GetBottom() for q in bs)/1e6) if bs else None
own=[(g,q.GetNetCode()) for q in f.Pads() if q.IsOnLayer(ly) for g in shapes(q,ly)]
cy=courtyard(f);other_cy=[g for ff in b.GetFootprints() if ff!=f for g in [courtyard(ff)] if g is not None]
objects=list(b.GetTracks())+[q for ff in b.GetFootprints() if ff!=f for q in ff.Pads()]
patterns={q['pattern']:q['netclass'] for q in json.loads(pr)['net_settings']['netclass_patterns']}
geom=[];meta=[];holes=[]
for q in objects:
    if isinstance(q,k.PCB_VIA):holes.append(Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6).buffer(q.GetDrillValue()/2e6+.1))
    if not q.IsOnLayer(ly):continue
    for g in shapes(q,ly):geom.append(g);meta.append((q.GetNetCode(),.5 if patterns.get(q.GetNetname())=='PSE_55V' else .2))
tree=STRtree(geom);ht=STRtree(holes);ct=STRtree(other_cy)
offsets=sorted([(i*.25,j*.25) for i in range(-12,13) for j in range(-12,13)],key=lambda z:(z[0]**2+z[1]**2,abs(z[0]),abs(z[1])))
chosen=None
for dx,dy in offsets:
    x,y=tx+dx,ty+dy;move=(x-ox,y-oy)
    if cy is not None:
        shifted=translate(cy,*move)
        if len(ct.query(shifted,predicate='intersects')):continue
    legal=True
    for g,net in own:
        pg=translate(g,*move)
        if len(ht.query(pg,predicate='intersects')):legal=False;break
        for j in tree.query(pg.buffer(.52)):
            other,cl=meta[int(j)]
            if other!=net and pg.distance(geom[int(j)])<cl+.01:legal=False;break
        if not legal:break
    if legal:chosen=(x,y);break
assert chosen,(v,ref,'No legal component placement near target')
nets=[q.GetNetname() for q in f.Pads()];f.SetPosition(k.VECTOR2I(k.FromMM(chosen[0]),k.FromMM(chosen[1])));assert nets==[q.GetNetname() for q in f.Pads()]
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/('OPT05_Safe_Placement_'+ref+'.json')).write_text(json.dumps(dict(ref=ref,old_mm=[ox,oy],target_mm=[tx,ty],chosen_mm=chosen,pad_nets_preserved=True,native_check_pending=True),indent=2)+'\n')
print(v,ref,'copper/courtyard-safe placement',chosen,flush=True)
