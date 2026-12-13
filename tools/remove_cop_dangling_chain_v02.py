"""Remove a signal's degree-two dangling tail up to a pad/via/junction.
Only nets without zones; no functional pad-to-pad path is removed.
©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import pcbnew as k,sys
from shapely.geometry import Point,LineString,Polygon
S=Path('/work/COP2');v=sys.argv[1];name=sys.argv[2] if len(sys.argv)>2 else "Net-(U10-IO15)";p=S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));net=b.FindNet(name);assert net
assert not any(not z.GetIsRuleArea() and z.GetNetCode()==net.GetNetCode() for z in b.Zones()),'Plane nets require separate connectivity analysis'
alltracks=list(b.GetTracks());tracks=[t for t in alltracks if not isinstance(t,k.PCB_VIA) and t.GetNetCode()==net.GetNetCode()];contacts=[t for t in alltracks if isinstance(t,k.PCB_VIA) and t.GetNetCode()==net.GetNetCode()]+[p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode()==net.GetNetCode()]
def xy(p):return (p.x/1e6,p.y/1e6)
def contact(t,q):
 point=Point(q)
 for c in contacts:
  if not c.IsOnLayer(t.GetLayer()):continue
  ps=k.SHAPE_POLY_SET();c.TransformShapeToPolygon(ps,t.GetLayer(),0,5000,k.ERROR_OUTSIDE)
  for j in range(ps.OutlineCount()):
   o=ps.Outline(j);g=Polygon([xy(o.CPoint(n)) for n in range(o.PointCount())])
   if g.distance(point)<t.GetWidth()/2e6+.00002:return True
 return False
removed=set()
while True:
 chosen=None
 for t in tracks:
  uid=t.m_Uuid.AsString()
  if uid in removed:continue
  for q in [xy(t.GetStart()),xy(t.GetEnd())]:
   if contact(t,q):continue
   others=[x for x in tracks if x.m_Uuid.AsString() not in removed and x.m_Uuid!=t.m_Uuid and x.GetLayer()==t.GetLayer() and LineString([xy(x.GetStart()),xy(x.GetEnd())]).distance(Point(q))<(x.GetWidth()+t.GetWidth())/2e6+.00002]
   if not others:chosen=uid;break
  if chosen:break
 if chosen is None:break
 removed.add(chosen)
for t in alltracks:
 if t.m_Uuid.AsString() in removed:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('Removed',len(removed),'leaf-chain segments from',name,flush=True)
