"""Stitch otherwise isolated outer ground islands to their real In1 reference plane."""
from pathlib import Path
import pcbnew as k,json,math
from shapely.geometry import Point,Polygon
from shapely import STRtree
src=Path('/work/route_cop_residual_v01.py').read_text();exec(src[:src.index('def route(')])
gnd=b.FindNet('GND');nc=gnd.GetNetCode();foreign=[(g,3 if patterns.get(b.FindNet(n).GetNetname(),'Default') in ['Primary','PrimaryPower','Field1','Field2'] else max(.2,c)) for g,n,l,c in obstacles if n!=nc];gg=[g for g,c in foreign];tree=STRtree(gg)
def filled(z,l):
 ps=z.GetFilledPolysList(l);out=[]
 for i in range(ps.OutlineCount()):
  outer=ps.Outline(i);ring=[(outer.CPoint(j).x/1e6,outer.CPoint(j).y/1e6) for j in range(outer.PointCount())];hh=[]
  for h in range(ps.HoleCount(i)):
   line=ps.Hole(i,h);hh.append([(line.CPoint(j).x/1e6,line.CPoint(j).y/1e6) for j in range(line.PointCount())])
  poly=Polygon(ring,hh)
  if poly.is_valid and poly.area>.1:out.append(poly)
 return out
inner=[g for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetCode()==nc and z.GetLayer()==k.In1_Cu for g in filled(z,k.In1_Cu)]
existing=[Point(v.GetPosition().x/1e6,v.GetPosition().y/1e6) for v in b.GetTracks() if isinstance(v,k.PCB_VIA) and v.GetNetCode()==nc and v.IsOnLayer(k.In1_Cu)]
existing += [Point(p.GetPosition().x/1e6,p.GetPosition().y/1e6) for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode()==nc and p.GetAttribute()==k.PAD_ATTRIB_PTH]
ledger=[]
for z in list(b.Zones()):
 if z.GetIsRuleArea() or z.GetNetCode()!=nc or z.GetLayer() not in [k.F_Cu,k.B_Cu]:continue
 for poly in filled(z,z.GetLayer()):
  if any(poly.distance(pt)<.31 for pt in existing):continue
  q=poly.representative_point();xmin,ymin,xmax,ymax=poly.bounds;candidates=[q]+[Point(x/4,y/4) for x in range(math.ceil(xmin*4),math.floor(xmax*4)+1) for y in range(math.ceil(ymin*4),math.floor(ymax*4)+1)];candidates.sort(key=lambda t:t.distance(q))
  for pt in candidates:
   shape=pt.buffer(.25)
   if not poly.contains(pt) or not any(g.distance(pt)<.21 for g in inner):continue
   if not(.8<pt.x<64.2 and .8<pt.y<129.2):continue
   if any(shape.intersects(g) for g in keep):continue
   if any(shape.distance(gg[int(j)])<foreign[int(j)][1]+.01 for j in tree.query(shape.buffer(3.01))):continue
   if any(pt.distance(h)<r+.35 for h,r in holes):continue
   addvia((pt.x,pt.y),gnd);existing.append(pt);ledger.append({'x':pt.x,'y':pt.y,'layer':b.GetLayerName(z.GetLayer()),'island_area_mm2':poly.area});break
  else:print('No legal stitch',b.GetLayerName(z.GetLayer()),poly.bounds,poly.area,flush=True)
for f in b.GetFootprints():
 for pad in f.Pads():
  if pad.GetNetname() in ['GND','PD_GND','/PD_GND'] and pad.GetAttribute()==k.PAD_ATTRIB_SMD:pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);path.with_suffix('.kicad_pro').write_bytes(probackup);Path('/work/COP/engineering/GND_Stitching.json').write_text(json.dumps(ledger,indent=2));print('Ground island stitches',len(ledger),flush=True)
