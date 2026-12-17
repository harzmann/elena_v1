"""Joint staggered right-bank codec fanout for 0.30/0.45-mm through vias.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Plans the whole bank together, never relocates component pads or relaxes rules.
"""
from pathlib import Path
import sys,json,gc,math,fcntl
import pcbnew as k
from elena_opt05_zone_fill import refill
from shapely.geometry import Polygon,Point,LineString
from shapely import STRtree
gc.disable();v=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'right';s=Path('/work/OPT5')/v;lock=(s/'repair.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX);p=next(s.glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();layers=list(b.GetEnabledLayers().CuStack());profiles={
 'left':('U700',list(range(1,9)),'left',[29.4,29.0,28.6,28.2,27.8]),
 'right':('U700',list(range(17,25)),'right',[37.8,38.0,38.3,38.6,39.0]),
 'pse_left':('U40',[2,3,4,6,7,8,9,10],'left',[139.7,139.3,138.9,138.5,138.1,137.7]),
 'pse_right':('U40',[33,34,35],'right',[149.7,150.1,150.5,150.9,151.3]),
 'adi_left':('U30',[1,9,10],'left',[101.4,101.2,101.0,100.8]),
 'adi_right':('U30',[27,28,29,30,32,33,35,36],'right',[110.7,110.9,111.1,111.3]),
 'adi_top':('U30',[39,42,43,44,45],'up',[35.2,34.8,34.4,34.0,33.6]),
 'adi_bottom':('U30',[19,20,21,22,23,24],'down',[44.8,45.2,45.6,46.0])}
ref,selected,direction,columns=profiles[mode];horizontal=direction in ['left','right'];sign=-1 if direction in ['left','up'] else 1;f=next(q for q in b.GetFootprints() if q.GetReference()==ref);bank=[q for q in f.Pads() if q.GetNumber() in list(map(str,selected))];bank.sort(key=lambda q:q.GetPosition().y if horizontal else q.GetPosition().x);bank_codes={q.GetNetCode() for q in bank};patterns={q['pattern']:q['netclass'] for q in json.loads(pr)['net_settings']['netclass_patterns']};hold=[]
pse=mode.startswith('pse_')
cyboxes=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer()==k.F_CrtYd]
from shapely.geometry import box
cy=box(min(q.GetX() for q in cyboxes)/1e6,min(q.GetY() for q in cyboxes)/1e6,max(q.GetRight() for q in cyboxes)/1e6,max(q.GetBottom() for q in cyboxes)/1e6)
def netclear(name):return .5 if pse and patterns.get(name)=='PSE_55V' else .2
def collide(a,z,clearance):
 if pse and a.intersects(cy) and z.intersects(cy):clearance=min(clearance,.25)
 return a.distance(z)<clearance+.001

def path_for(q,i,column,spacing):
 a=(q.GetPosition().x/1e6,q.GetPosition().y/1e6);row=a[1 if horizontal else 0]+(i-(len(bank)-1)/2)*spacing;via=(column,row) if horizontal else (row,column);launch=(a[0]+sign*.65,a[1]) if horizontal else (a[0],a[1]+sign*.65);return via,[a,launch,via]
def shapes(q,ly):
 ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
 for j in range(ps.OutlineCount()):
  o=ps.Outline(j)
  if o.PointCount()>2:yield Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())])
pads=[];paste=[]
for ff in b.GetFootprints():
 for q in ff.Pads():
  for ly in layers:
   if q.IsOnLayer(ly):
    for g in shapes(q,ly):pads.append((g,ly,q.GetNetCode(),3 if patterns.get(q.GetNetname()) in ['Primary','PrimaryPower','Field1','Field2'] else netclear(q.GetNetname())))
  if q.GetAttribute()==k.PAD_ATTRIB_SMD and (q.IsOnLayer(k.F_Paste) or q.IsOnLayer(k.B_Paste)):paste+=list(shapes(q,k.F_Cu if q.IsOnLayer(k.F_Cu) else k.B_Cu))
items=list(b.GetTracks());options=[];pad_layer=k.B_Cu if f.IsFlipped() else k.F_Cu
trackshapes=[];trackmeta=[]
for obj in items:
 for ly in layers:
  if obj.IsOnLayer(ly):
   for g in shapes(obj,ly):trackshapes.append(g);trackmeta.append((obj,ly))
tracktree=STRtree(trackshapes)
for x in columns:
 for spacing in ([.3,.4,.5,.6,.7,.8] if pse else [.16,.18,.20,.24]):
  plan=[];okay=True;conflicts={}
  for i,q in enumerate(bank):
   via,pts=path_for(q,i,x,spacing);tr=LineString(pts).buffer(.075);vg=Point(via).buffer(.225);code=q.GetNetCode()
   if any(Point(via).buffer(.25).intersects(g) for g in paste):
    if x==columns[0] and spacing==(.3 if pse else .16):print('paste blocks',q.GetNumber(),via,flush=True)
    okay=False;break
   badpads=[(ly,b.FindNet(n).GetNetname(),g.bounds,vg.distance(g),tr.distance(g),cl) for g,ly,n,cl in pads if n!=code and (collide(vg,g,max(cl,netclear(q.GetNetname()))) or ly==pad_layer and collide(tr,g,max(cl,netclear(q.GetNetname()))))]
   if badpads:
    if x==columns[0] and spacing==(.3 if pse else .16):print('pad blocks',q.GetNumber(),via,badpads,flush=True)
    okay=False;break
   for other,og,ovg in plan:
    if other.GetNetCode()!=code and any(collide(a,z,max(netclear(q.GetNetname()),netclear(other.GetNetname()))) for a,z in [(tr,og),(vg,ovg),(vg,og),(ovg,tr)]):
     if x==columns[0] and spacing==(.3 if pse else .16):print('planned fanout conflict',q.GetNumber(),other.GetNumber(),tr.distance(og),vg.distance(ovg),vg.distance(og),ovg.distance(tr),flush=True)
     okay=False;break
   if not okay:break
   plan.append((q,tr,vg));
  if not okay:continue
  for q,tr,vg in plan:
   for idx in tracktree.query(tr.union(vg).buffer(3.1)):
    obj,ly=trackmeta[int(idx)];g=trackshapes[int(idx)]
    if obj.GetNetCode()==q.GetNetCode():continue
    cl=3 if patterns.get(obj.GetNetname()) in ['Primary','PrimaryPower','Field1','Field2'] else max(.22,netclear(q.GetNetname()),netclear(obj.GetNetname()))
    if collide(vg,g,cl) or ly==pad_layer and collide(tr,g,cl):
     if obj.IsLocked() and obj.GetNetCode() not in bank_codes:
      if x==columns[0] and spacing==(.3 if pse else .16):print('locked track blocks',q.GetNumber(),obj.GetNetname(),obj.m_Uuid.AsString(),g.bounds,flush=True)
      okay=False;break
     conflicts[obj.m_Uuid.AsString()]=obj
   if not okay:break
  if okay:options.append((len(conflicts),x,spacing,conflicts))
assert options,'No component-safe joint codec fanout; placement revision required'
_,x,spacing,conflicts=min(options,key=lambda q:q[:3])
reused={}
for i,q in enumerate(bank):
 pos,_=path_for(q,i,x,spacing)
 for obj in items:
  if not isinstance(obj,k.PCB_VIA) or obj.GetNetCode()!=q.GetNetCode():continue
  distance=math.dist(pos,(obj.GetPosition().x/1e6,obj.GetPosition().y/1e6))
  if distance<.0001:reused[q.GetNumber()]=obj
  elif distance<.56:conflicts[obj.m_Uuid.AsString()]=obj
for obj in conflicts.values():hold.append(obj);b.Remove(obj)
V=lambda xy:k.VECTOR2I(k.FromMM(xy[0]),k.FromMM(xy[1]));added=[]
for i,q in enumerate(bank):
 via,pts=path_for(q,i,x,spacing)
 for a0,z0 in zip(pts,pts[1:]):
  t=k.PCB_TRACK(b);t.SetStart(V(a0));t.SetEnd(V(z0));t.SetLayer(pad_layer);t.SetWidth(k.FromMM(.15));t.SetNet(q.GetNet());t.SetLocked(True);b.Add(t)
 t=reused.get(q.GetNumber())
 if t is None:
  t=k.PCB_VIA(b);t.SetPosition(V(via));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetDrill(k.FromMM(.3));b.Add(t)
 for ly in layers:t.SetWidth(ly,k.FromMM(.45))
 t.SetFrontTentingMode(k.TENTING_MODE_TENTED);t.SetBackTentingMode(k.TENTING_MODE_TENTED);t.SetNet(q.GetNet());t.SetLocked(True);added.append(dict(pin=q.GetNumber(),net=q.GetNetname(),via_xy=via,fanout_locked=True))
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(s/('OPT05_Fanout_'+mode+'.json')).write_text(json.dumps(dict(reference=ref,bank=mode,plan=added,ripped=list(conflicts),native_check_pending=True),indent=2)+'\n');print(v,ref,mode,'joint fanout',x,spacing,'ripped',len(conflicts),flush=True)
