"""Reserve a legal, paste-free analogue line-out escape on the COP codec.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Only conflicting routed copper is ripped; components and clearance rules stay.
"""
from pathlib import Path
import sys,math,json,gc,os
import pcbnew as k
from elena_opt05_zone_fill import refill
from shapely.geometry import Point,LineString,Polygon
from shapely import STRtree
gc.disable();v=sys.argv[1];ref=sys.argv[2] if len(sys.argv)>2 else 'U700';pin=sys.argv[3] if len(sys.argv)>3 else '27';direction=sys.argv[4] if len(sys.argv)>4 else 'down';p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();fs={f.GetReference():f for f in b.GetFootprints()};pad=next(q for q in fs[ref].Pads() if q.GetNumber()==pin);net=pad.GetNet();name=pad.GetNetname();start=(pad.GetPosition().x/1e6,pad.GetPosition().y/1e6);items=list(b.GetTracks());hold=[]
settings=json.loads(pr)['net_settings'];patterns={q['pattern']:q['netclass'] for q in settings['netclass_patterns']};layers=list(b.GetEnabledLayers().CuStack());pad_layer=k.B_Cu if pad.IsOnLayer(k.B_Cu) else k.F_Cu;obstacles=[];pastes=[];holes=[];courtyards=[]
if v=='Z':
 from shapely.geometry import box
 for f in b.GetFootprints():
  if f.GetReference() not in ['U40','Q41','Q42']:continue
  bb=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
  if bb:courtyards.append(box(min(q.GetX() for q in bb)/1e6,min(q.GetY() for q in bb)/1e6,max(q.GetRight() for q in bb)/1e6,max(q.GetBottom() for q in bb)/1e6))
width=float(os.environ.get('ELENA_ESCAPE_WIDTH_MM','.15'));diameter=float(os.environ.get('ELENA_ESCAPE_VIA_DIAMETER_MM','.45'));drill=float(os.environ.get('ELENA_ESCAPE_DRILL_MM','.3'));assert width>=.15 and drill>=.3 and diameter-drill>=.15

def required(a,g,clearance):return .25 if v=='Z' and clearance<=.5 and any(a.intersects(cy) and g.intersects(cy) for cy in courtyards) else clearance
def shapes(q,layer):
 ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,layer,0,5000,k.ERROR_OUTSIDE);out=[]
 for i in range(ps.OutlineCount()):
  o=ps.Outline(i)
  if o.PointCount()>=3:out.append(Polygon([(o.CPoint(j).x/1e6,o.CPoint(j).y/1e6) for j in range(o.PointCount())]))
 return out
for f in b.GetFootprints():
 for q in f.Pads():
  if q.GetDrillSize().x:holes.append((Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6),q.GetDrillSize().x/2e6))
  if q.IsOnLayer(k.F_Paste) or q.IsOnLayer(k.B_Paste):pastes+=shapes(q,k.F_Cu if q.IsOnLayer(k.F_Cu) else k.B_Cu)
  if q.GetNetCode()==net.GetNetCode():continue
  cl=3 if patterns.get(q.GetNetname()) in ['Primary','PrimaryPower','Field1','Field2'] else .5 if v=='Z' and (patterns.get(q.GetNetname())=='PSE_55V' or patterns.get(name)=='PSE_55V') else .2
  for ly in layers:
   if q.IsOnLayer(ly):
    for g in shapes(q,ly):obstacles.append((g,ly,cl,None))
for q in items:
 if isinstance(q,k.PCB_VIA):holes.append((Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6),q.GetDrillValue()/2e6))
 if q.GetNetCode()==net.GetNetCode():continue
 cl=3 if patterns.get(q.GetNetname()) in ['Primary','PrimaryPower','Field1','Field2'] else .5 if v=='Z' and (patterns.get(q.GetNetname())=='PSE_55V' or patterns.get(name)=='PSE_55V') else .25
 for ly in layers:
  if q.IsOnLayer(ly):
   for g in shapes(q,ly):obstacles.append((g,ly,cl,q))
obstacle_tree=STRtree([a[0] for a in obstacles]);paste_tree=STRtree(pastes);hole_tree=STRtree([p.buffer(r) for p,r in holes]);options=[]
for dy in [1.2,1.5,1.8,2.1,2.4,2.7,3.0,3.3,3.6,4.0]:
 for dx in [0,.5,-.5,1,-1,1.5,-1.5]:
  forward={'down':(0,1),'right':(1,0),'left':(-1,0),'up':(0,-1)}[direction];side=(-forward[1],forward[0]);q=(start[0]+dy*forward[0]+dx*side[0],start[1]+dy*forward[1]+dx*side[1]);vg=Point(q).buffer(diameter/2);paths=[start,(start[0]+.8*forward[0],start[1]+.8*forward[1]),q] if dx else [start,q];tg=LineString(paths).buffer(width/2);conflicts={};okay=True
  pg=Point(q)
  if len(paste_tree.query(pg.buffer(drill/2+.1),predicate='intersects')):continue
  if any(pg.distance(holes[int(idx)][0])<drill/2+holes[int(idx)][1]+.25+.01 for idx in hole_tree.query(pg.buffer(drill/2+.26))):continue
  for idx in obstacle_tree.query(tg.union(vg).buffer(3.02)):
   g,ly,cl,obj=obstacles[int(idx)]
   bad=vg.distance(g)<required(vg,g,cl)+.01 or (ly==pad_layer and tg.distance(g)<required(tg,g,cl)+.01)
   if not bad:continue
   if obj is None or obj.IsLocked() or obj.GetNetname() in os.environ.get('ELENA_PROTECT_ESCAPE_NETS','').split(';'):okay=False;break
   conflicts[obj.m_Uuid.AsString()]=obj
  if okay:options.append((len(conflicts),dy+abs(dx),q,paths,conflicts))
assert options,'No component-safe codec escape; placement revision required'
_,_,q,paths,conflicts=min(options,key=lambda a:a[:2])
for obj in conflicts.values():hold.append(obj);b.Remove(obj)
V=lambda xy:k.VECTOR2I(k.FromMM(xy[0]),k.FromMM(xy[1]))
for a,z in zip(paths,paths[1:]):
 tr=k.PCB_TRACK(b);tr.SetStart(V(a));tr.SetEnd(V(z));tr.SetLayer(pad_layer);tr.SetWidth(k.FromMM(width));tr.SetNet(net);tr.SetLocked(os.environ.get('ELENA_LOCK_ESCAPE')=='1');b.Add(tr)
via=k.PCB_VIA(b);via.SetPosition(V(q));via.SetViaType(k.VIATYPE_THROUGH);via.SetLayerPair(k.F_Cu,k.B_Cu);via.SetDrill(k.FromMM(drill))
for ly in layers:via.SetWidth(ly,k.FromMM(diameter))
via.SetFrontTentingMode(k.TENTING_MODE_TENTED);via.SetBackTentingMode(k.TENTING_MODE_TENTED);via.SetNet(net);via.SetLocked(os.environ.get('ELENA_LOCK_ESCAPE')=='1');b.Add(via)
for z in b.Zones():
 if not z.GetIsRuleArea():z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/('OPT05_Escape_'+ref+'_'+pin+'.json')).write_text(json.dumps(dict(pin=ref+'.'+pin,net=name,start=start,via=q,drill_mm=drill,diameter_mm=diameter,width_mm=width,ripped_uuids=list(conflicts)),indent=2)+'\n');print(v,ref,pin,'escape',q,'ripped',len(conflicts),'blocking copper items',flush=True)
