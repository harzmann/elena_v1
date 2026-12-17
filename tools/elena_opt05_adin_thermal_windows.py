"""ADIN2111 ground/thermal return using masked conventional through vias.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Continuous EP copper, four mask windows and eight paste apertures (50.9%).
Vias lie in the protected central cross, outside mask and paste openings.
"""
from pathlib import Path
import sys,json,gc,math
import pcbnew as k
from shapely.geometry import Polygon,Point
from shapely import STRtree
from elena_opt05_zone_fill import refill
from elena_opt05_eco import write,sp
import reflow_elena_schematics_smt04 as r

gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'))
b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes()
f=next(f for f in b.GetFootprints() if f.GetReference()=='U30')
assert not f.IsFlipped() and abs(f.GetOrientationDegrees())<.001
cx,cy=f.GetPosition().x/1e6,f.GetPosition().y/1e6
V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
hold=[];ground=b.FindNet('GND');layers=list(b.GetEnabledLayers().CuStack())
for q in list(f.Pads()):
    if not q.GetNumber() and q.IsOnLayer(k.F_Paste) and abs(q.GetPosition().x/1e6-cx)<2.8 and abs(q.GetPosition().y/1e6-cy)<2.8:
        hold.append(q);f.Remove(q)
    elif q.GetNumber()=='49' and q.IsOnLayer(k.F_Cu):
        ls=q.GetLayerSet();ls.RemoveLayer(k.F_Mask);ls.RemoveLayer(k.F_Paste);q.SetLayerSet(ls)
def aperture(x,y,sx,sy,layer):
    q=k.PAD(f);q.SetNumber('');q.SetAttribute(k.PAD_ATTRIB_SMD);q.SetShape(k.PAD_SHAPE_RECT)
    q.SetPosition(V(cx+x,cy+y));q.SetSize(V(sx,sy));ls=k.LSET();ls.AddLayer(layer);q.SetLayerSet(ls);f.Add(q)
for x in [-1.55,1.55]:
    for y in [-1.55,1.55]:
        aperture(x,y,2.3,2.3,k.F_Mask)
        for dy in [-.575,.575]:aperture(x,y+dy,2.1,.95,k.F_Paste)

def polygons(q,ly):
    ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
    for j in range(ps.OutlineCount()):
        o=ps.Outline(j)
        if o.PointCount()>2:yield Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())])
patterns={q['pattern']:q['netclass'] for q in json.loads(pr)['net_settings']['netclass_patterns']}
obstacles=[];meta=[];holes=[]
for q in list(b.GetTracks())+[q for ff in b.GetFootprints() for q in ff.Pads()]:
    if isinstance(q,k.PCB_VIA):holes.append((Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6),q.GetDrillValue()/2e6))
    if q.GetNetCode()==ground.GetNetCode():continue
    cl=.5 if patterns.get(q.GetNetname())=='PSE_55V' else .2
    for ly in layers:
        if q.IsOnLayer(ly):
            for g in polygons(q,ly):obstacles.append(g);meta.append((q,cl))
tree=STRtree(obstacles);plans=[]
for dx,dy in [(0,0),(0,-.8),(0,.8),(0,-1.6),(0,1.6),(-.8,0),(.8,0),(-1.6,0),(1.6,0)]:
    pt=Point(cx+dx,cy+dy);disk=pt.buffer(.3);bad={};okay=True
    if any(pt.distance(h)<rr+.41 for h,rr in holes):continue
    for j in tree.query(disk.buffer(.55)):
        q,cl=meta[int(j)]
        if disk.distance(obstacles[int(j)])>=cl+.01:continue
        if isinstance(q,k.PAD) or q.IsLocked():okay=False;break
        bad[q.m_Uuid.AsString()]=q
    if okay:plans.append((len(bad),dx,dy,bad))
assert plans,'No legal conventional EP ground via position'
selected=[];remove={}
for count,dx,dy,bad in sorted(plans,key=lambda a:(a[0],abs(a[1])+abs(a[2]))):
    if any(math.hypot(dx-x,dy-y)<.7 for x,y in selected):continue
    selected.append((dx,dy));remove.update(bad)
    if len(selected)==3:break
assert len(selected)==3,selected
for q in remove.values():hold.append(q);b.Remove(q)
for dx,dy in selected:
    q=k.PCB_VIA(b);q.SetPosition(V(cx+dx,cy+dy));q.SetViaType(k.VIATYPE_THROUGH);q.SetLayerPair(k.F_Cu,k.B_Cu);q.SetDrill(k.FromMM(.3))
    for ly in layers:q.SetWidth(ly,k.FromMM(.6))
    q.SetNet(ground);q.SetLocked(True);q.SetFrontTentingMode(k.TENTING_MODE_TENTED);q.SetBackTentingMode(k.TENTING_MODE_TENTED);b.Add(q)
name='ADIN2111_EP_Masked_Through_Vias_OPT05'
f.SetFPID(k.LIB_ID('OPT5',name))
n=f.Duplicate();n.SetOrientationDegrees(0);n.SetPosition(V(0,0));n.SetReference('REF**');n.SetValue(name);k.FootprintSave('/work/OPT5/OPT5.pretty',n)
t=r.parse(p.with_suffix('.kicad_sch').read_text())
for s in r.kids(t,'symbol'):
    if str(r.prop(s,'Reference')[2])=='U30':sp(s,'Footprint','OPT5:'+name)
write(p.with_suffix('.kicad_sch'),t)
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_ADIN_Thermal_Windows.json').write_text(json.dumps(dict(footprint='OPT5:'+name,EP_copper_mm=[5.6,5.6],mask_windows=4,paste_windows=8,paste_coverage_percent=100*8*2.1*.95/(5.6*5.6),central_masked_cross_mm=.8,via_xy_mm=[[cx+x,cy+y] for x,y in selected],via_drill_mm=.3,via_land_mm=.6,tented_both_sides=True,removed_foreign_copper=list(remove),supplier_stencil_and_mask_approval=False),indent=2)+'\n')
print('Z ADIN2111 EP: three masked 0.30/0.60-mm ground vias; paste coverage 50.9%; no filled/capped via process',flush=True)
