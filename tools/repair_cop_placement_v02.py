"""Resolve body/through-pad conflicts and rip native-confirmed conflicting copper.
Run one variant per process. No clearance or ERC/DRC severity is relaxed.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import pcbnew as k,json,sys,math
from shapely.geometry import box,Point,Polygon
from shapely.ops import unary_union
from shapely import STRtree
S=Path('/work/COP2');v=sys.argv[1];p=S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def rect(f):
 a=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not a:a=[f.GetBoundingBox(False,False)]
 return [min(q.GetX() for q in a)/1e6,min(q.GetY() for q in a)/1e6,max(q.GetRight() for q in a)/1e6,max(q.GetBottom() for q in a)/1e6]
def pose(f,x,y,a):
 f.SetOrientationDegrees(a);q=rect(f);f.Move(V(x-(q[0]+q[2])/2,y-(q[1]+q[3])/2))
def pg(p):
 q=p.GetBoundingBox();return box(q.GetX()/1e6,q.GetY()/1e6,q.GetRight()/1e6,q.GetBottom()/1e6)
def layers(p):return {l for l in [0,4,6,8,10,2] if p.IsOnLayer(l)}
moves=[];original_tracks=list(b.GetTracks());remove_ids=set();no_tracks=[]
for zone in b.Zones():
 if zone.GetIsRuleArea() and zone.GetDoNotAllowTracks():
  for idx in range(zone.Outline().OutlineCount()):
   poly=zone.Outline().Outline(idx);no_tracks.append(Polygon([(poly.CPoint(i).x/1e6,poly.CPoint(i).y/1e6) for i in range(poly.PointCount())]))
for spec in (sys.argv[2:] or (['K2','J30','R853','C710','C705','C100'] if v=='E' else ['C100'])):
 ref,_,targetside=spec.partition('@');f=fs[ref];q=rect(f);cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
 if targetside and f.GetLayer()!=(k.F_Cu if targetside=='F' else k.B_Cu):f.Flip(f.GetPosition(),False)
 if ref=='C706' and targetside=='B':f.SetOrientationDegrees(270)
 if ref=='J30':f.SetOrientationDegrees(90)
 angle=f.GetOrientationDegrees();side=f.GetLayer();px,py={'C706':(35.5,121),'R104':(16,107),'C100':(16,101.5),'K1':(23,96.5),'K2':(22,107),'J30':(33.5,42.5),'R102':(33.5,48.5),'R853':(32.5,52)}.get(ref,(cx,cy))
 bodies=[box(*rect(of)) for r,of in fs.items() if r!=ref and of.GetLayer()==side]
 body_union=unary_union(bodies).buffer(.03)
 # Filled/capped VIP vias do not protrude mechanically, unlike true leads.
 leads=[pg(p) for r,of in fs.items() if r!=ref and of.GetLayer()!=side for p in of.Pads() if p.GetAttribute()==k.PAD_ATTRIB_PTH and p.GetDrillSize().x>=k.FromMM(.5)]
 lead_union=unary_union(leads).buffer(.25)
 others=[(pg(p),p.GetNetCode(),layers(p)) for r,of in fs.items() if r!=ref for p in of.Pads() if p.GetNumber() or p.GetAttribute()==k.PAD_ATTRIB_NPTH]
 tree=STRtree([g for g,n,l in others]);patterns={x['pattern']:x['netclass'] for x in json.loads(pro)['net_settings']['netclass_patterns']}
 cand=sorted(((x*.5-px)**2+(y*.5-py)**2,x*.5,y*.5) for x in range(10,122) for y in range(178,254)) if py>88 else sorted(((x*.5-px)**2+(y*.5-py)**2,x*.5,y*.5) for x in range(61,117) for y in range(70,122))
 found=None
 for score,x,y in cand:
  for a in ([angle,angle+90] if ref=='K2' else [angle]):
   pose(f,x,y,a);r=rect(f);g=box(*r)
   if r[0]<.3 or r[2]>64.7 or r[1]<.3 or r[3]>129.7:continue
   if g.intersects(body_union):continue
   if g.intersects(lead_union):continue
   if ref in ['K1','K2'] and any(g.intersects(z) for z in no_tracks):continue
   bad=False
   for pad in f.Pads():
    shape=pg(pad);ll=layers(pad)
    if any(shape.buffer(.15).intersects(z) for z in no_tracks):bad=True;break
    for j in tree.query(shape.buffer(3.02)):
     og,n,ol=others[int(j)];cls=patterns.get(b.FindNet(n).GetNetname(),'Default') if n else 'Default';required=3.015 if cls in ['Primary','PrimaryPower','Field1','Field2'] else .215
     if n!=pad.GetNetCode() and ll&ol and shape.distance(og)<required:bad=True;break
    if bad:break
   if bad:continue
   found=(x,y,a);break
  if found:break
 assert found,ref
 pose(f,*found);moves.append([ref,cx,cy,*found]);print('Placed',moves[-1],flush=True)
 # Every signal's old branch near the former body is obsolete.
 old=box(*q).buffer(.2);tracks=[]
 touched_nets={pad.GetNetCode() for pad in f.Pads() if pad.GetNumber()}
 for t in original_tracks:
  if isinstance(t,k.PCB_VIA):continue
  if t.GetNetCode() not in touched_nets:continue
  if old.contains(Point(t.GetStart().x/1e6,t.GetStart().y/1e6)) or old.contains(Point(t.GetEnd().x/1e6,t.GetEnd().y/1e6)):remove_ids.add(t.m_Uuid.AsString())

# Dense assembly outlines belong on fabrication layers. Preserve their complete
# geometry in both native boards and local library; copper/pad mappings unchanged.
for t in original_tracks:
 if t.m_Uuid.AsString() in remove_ids:b.Remove(t)
for f in fs.values():
 for g in f.GraphicalItems():
  if g.GetLayer()==k.F_SilkS:g.SetLayer(k.F_Fab)
  elif g.GetLayer()==k.B_SilkS:g.SetLayer(k.B_Fab)
for lib in (S/'KiCad/COP.pretty').glob('*.kicad_mod'):
 f=k.FootprintLoad(str(lib.parent),lib.stem)
 for g in f.GraphicalItems():
  if g.GetLayer()==k.F_SilkS:g.SetLayer(k.F_Fab)
  elif g.GetLayer()==k.B_SilkS:g.SetLayer(k.B_Fab)
 k.FootprintSave(str(lib.parent),f)
for net in b.GetNetsByNetcode().values():
 if net.GetNetname().startswith(('unconnected-','Net-(')) and '/' in net.GetNetname():net.SetNetname(net.GetNetname().replace('/','{slash}'))
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
log=S/f'engineering/Placement_Repair_{v}.json';old=json.loads(log.read_text()) if log.exists() else [];log.write_text(json.dumps(old+moves,indent=2)+'\n')
