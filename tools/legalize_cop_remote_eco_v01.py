"""Legalize ECO diode against copper as well as courtyards; canonical net names."""
from pathlib import Path
import pcbnew as k,math
from shapely.geometry import Polygon,box,LineString,Point
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};f=fs['DZ508'];side=f.GetLayer()
for code,net in b.GetNetsByNetcode().items():
 name=net.GetNetname()
 if name.startswith(('Net-(','unconnected-')) and '/' in name:net.SetNetname(name.replace('/','{slash}'))
def rect(ff):
 qq=[q.GetBoundingBox() for q in ff.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not qq:qq=[ff.GetBoundingBox(False,False)]
 return box(min(q.GetX() for q in qq)/1e6,min(q.GetY() for q in qq)/1e6,max(q.GetRight() for q in qq)/1e6,max(q.GetBottom() for q in qq)/1e6)
occupied=[rect(ff).buffer(.35) for rr,ff in fs.items() if rr!='DZ508' and ff.GetLayer()==side]
for ff in fs.values():
 if ff==f:continue
 for pad in ff.Pads():
  if pad.GetAttribute()==k.PAD_ATTRIB_PTH and pad.GetDrillSize().x:occupied.append(Point(pad.GetPosition().x/1e6,pad.GetPosition().y/1e6).buffer(max(pad.GetSize().x,pad.GetSize().y)/2e6+.35))
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):occupied.append(Point(t.GetPosition().x/1e6,t.GetPosition().y/1e6).buffer(t.GetWidth(side)/2e6+.35))
 elif t.GetLayer()==side:occupied.append(LineString([(t.GetStart().x/1e6,t.GetStart().y/1e6),(t.GetEnd().x/1e6,t.GetEnd().y/1e6)]).buffer(t.GetWidth()/2e6+.35))
q=rect(f);x0,y0,x1,y1=q.bounds;orig=f.GetPosition();candidates=sorted([(xx*.25,yy*.25) for xx in range(-48,49) for yy in range(-80,81)],key=lambda a:a[0]**2+a[1]**2)
for dx,dy in candidates:
 g=box(x0+dx,y0+dy,x1+dx,y1+dy)
 if g.bounds[0]<4.8 or g.bounds[2]>25.8 or g.bounds[1]<9 or g.bounds[3]>87:continue
 if any(g.intersects(o) for o in occupied):continue
 f.Move(k.VECTOR2I(k.FromMM(dx),k.FromMM(dy)));print('ECO diode legal shift',dx,dy);break
else:raise ValueError('No legal diode placement')
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
