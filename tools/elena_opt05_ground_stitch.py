"""Join disconnected ground pours using paste-free mechanical through vias.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Geometry is checked again by native DRC; isolation rules are preserved.
"""
from pathlib import Path
import sys, json, gc
import pcbnew as k
from elena_opt05_zone_fill import refill
from shapely.geometry import Polygon, Point, LineString
from shapely import STRtree
gc.disable()
v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();layers=list(b.GetEnabledLayers().CuStack())
def polys(ps):
 for i in range(ps.OutlineCount()):
  o=ps.Outline(i)
  if o.PointCount()<3:continue
  hs=[]
  for j in range(ps.HoleCount(i)):
   h=ps.Hole(i,j);hs.append([(h.CPoint(t).x/1e6,h.CPoint(t).y/1e6) for t in range(h.PointCount())])
  yield Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())],hs)
geoms=[];lys=[];labels=[];zones=[];foreign=[];paste=[];holes=[]
patterns={q['pattern']:q['netclass'] for q in json.loads(pr)['net_settings']['netclass_patterns']}
items=list(b.GetTracks())+[a for f in b.GetFootprints() for a in f.Pads()]
for idx,q in enumerate(items):
 if isinstance(q,k.PCB_VIA):holes.append((Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6),q.GetDrillValue()/2e6))
 elif isinstance(q,k.PAD) and q.GetDrillSize().x:holes.append((Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6),max(q.GetDrillSize().x,q.GetDrillSize().y)/2e6))
 for ly in layers:
  if not q.IsOnLayer(ly):continue
  ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
  for g in polys(ps):
   if q.GetNetname()=='GND':geoms.append(g);lys.append(ly);labels.append(idx)
   else:foreign.append((g,3 if patterns.get(q.GetNetname()) in ['Primary','PrimaryPower','Field1','Field2'] else .5 if patterns.get(q.GetNetname())=='PSE_55V' else .26))
   if isinstance(q,k.PAD) and q.GetAttribute()==k.PAD_ATTRIB_SMD and (q.IsOnLayer(k.F_Paste) or q.IsOnLayer(k.B_Paste)):paste.append(g)
for z in b.Zones():
 if z.GetIsRuleArea() or z.GetNetname()!='GND':continue
 for ly in layers:
  if not z.IsOnLayer(ly):continue
  for g in polys(z.GetFilledPolysList(ly)):
   idx=len(items)+len(zones);zones.append((g,ly,idx));geoms.append(g);lys.append(ly);labels.append(idx)
parents=list(range(len(items)+len(zones)))
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for ly in layers:
 ids=[i for i,l in enumerate(lys) if l==ly];gg=[geoms[i] for i in ids];tree=STRtree(gg)
 for j,g in enumerate(gg):
  for t in tree.query(g.buffer(.00002)):
   t=int(t)
   if g.distance(gg[t])<.00003:parents[find(labels[ids[t]])]=find(labels[ids[j]])
print(v,'GND components',len({find(t) for t in labels}),flush=True)
if '--inspect' in sys.argv:
 repair=[]
 for root in {find(t) for t in labels}:
  members=[items[j] for j in range(len(items)) if find(j)==root]
  pads=[q.GetParentFootprint().GetReference()+'.'+q.GetNumber() for q in members if isinstance(q,k.PAD)]
  zz=[(ly,round(g.area,2),tuple(round(a,2) for a in g.bounds)) for g,ly,idx in zones if find(idx)==root]
  print('GROUP',root,'pads',pads,'zones',zz,flush=True)
  if len(pads)<4:
   own=[q for q in members if isinstance(q,k.PAD)];other=[q for j,q in enumerate(items) if find(j)!=root and isinstance(q,k.PAD) and q.GetNetname()=='GND']
   if own and other:
    a,z=min(((a,z) for a in own for z in other),key=lambda q:(q[0].GetPosition()-q[1].GetPosition()).EuclideanNorm())
    def item(q):return dict(uuid=q.m_Uuid.AsString(),description='Pad '+q.GetNumber()+' [GND] of '+q.GetParentFootprint().GetReference())
    repair.append(dict(type='unconnected_items',description='Ground plane component requires routed stitch',items=[item(a),item(z)]))
 (p.parent/'Ground_Repair.json').write_text(json.dumps({'unconnected_items':repair},indent=2)+'\n')
 sys.exit(0)
# Include paste-only and mask-only stencil/mask windows (no copper layer).
paste=[];mask=[]
for f in b.GetFootprints():
 for q in f.Pads():
  if q.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
  for ly,target in [(k.F_Paste,paste),(k.B_Paste,paste),(k.F_Mask,mask),(k.B_Mask,mask)]:
   if q.IsOnLayer(ly):
    ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE);target.extend(polys(ps))
ft=STRtree([g for g,c in foreign]);pt=STRtree(paste+mask);zg=[a[0] for a in zones];zt=STRtree(zg);inside=[g.buffer(-.31) for g in zg];added=[]
W,H={'Z':(210.2,86.1),'E':(65,130),'XE':(65,130),'M':(103.1,86.1)}[v]
for yy in range(2,int(H*2)-2):
 y=yy/2
 for xx in range(2,int(W*2)-2):
  x=xx/2
  c=Point(x,y);disk=c.buffer(.3);near=[int(t) for t in zt.query(c) if inside[int(t)].covers(c)]
  roots={find(zones[t][2]) for t in near}
  if len(roots)<2:continue
  if len(pt.query(c.buffer(.25),predicate='intersects')):continue
  if any(c.distance(h)<r+.41 for h,r in holes):continue
  if any(disk.distance(foreign[int(t)][0])<foreign[int(t)][1]+.01 for t in ft.query(disk.buffer(3.1))):continue
  q=k.PCB_VIA(b);q.SetPosition(k.VECTOR2I(k.FromMM(x),k.FromMM(y)));q.SetViaType(k.VIATYPE_THROUGH);q.SetLayerPair(k.F_Cu,k.B_Cu);q.SetDrill(k.FromMM(.3))
  for ly in layers:q.SetWidth(ly,k.FromMM(.6))
  q.SetNet(b.FindNet('GND'));q.SetFrontTentingMode(k.TENTING_MODE_TENTED);q.SetBackTentingMode(k.TENTING_MODE_TENTED);b.Add(q)
  roots=list(roots)
  for r in roots[1:]:parents[find(r)]=find(roots[0])
  holes.append((c,.15));added.append([x,y]);print('stitch',x,y,'components',len(roots),flush=True)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_Ground_Stitches.json').write_text(json.dumps({'added_xy_mm':added,'native_check_pending':True},indent=2)+'\n')
