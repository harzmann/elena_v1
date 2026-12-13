"""Short inward B.Cu bond from codec AGND25 to its exposed ground pad33."""
from pathlib import Path
import pcbnew as k
from shapely.geometry import Polygon,LineString
S=Path('/work/COP2');p=S/'KiCad/E/ELENA_COP_E_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));f=next(f for f in b.GetFootprints() if f.GetReference()=='U700');pad=next(p for p in f.Pads() if p.GetNumber()=='25');net=pad.GetNet();a=pad.GetPosition();z=k.VECTOR2I(k.FromMM(35.65),k.FromMM(112.5));path=LineString([(a.x/1e6,a.y/1e6),(35.65,112.5)]).buffer(.075)
items=list(b.GetTracks())+[p for f in b.GetFootprints() for p in f.Pads()]
for i in items:
 if i.GetNetCode()==pad.GetNetCode() or not i.IsOnLayer(k.B_Cu):continue
 q=k.SHAPE_POLY_SET();i.TransformShapeToPolygon(q,k.B_Cu,0,5000,k.ERROR_OUTSIDE)
 for j in range(q.OutlineCount()):
  o=q.Outline(j);g=Polygon([(o.CPoint(n).x/1e6,o.CPoint(n).y/1e6) for n in range(o.PointCount())]);assert path.distance(g)>=.2,(i.m_Uuid.AsString(),path.distance(g))
t=k.PCB_TRACK(b);t.SetStart(a);t.SetEnd(z);t.SetLayer(k.B_Cu);t.SetWidth(k.FromMM(.15));t.SetNet(net);b.Add(t);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('AGND25 to exposed pad33 inward bond added; exact foreign-copper clearance >=0.2mm')
