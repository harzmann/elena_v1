"""Find physical power-copper components, including filled zones, for real stitching routes."""
from pathlib import Path
import pcbnew as k,json,math,sys
from shapely.geometry import Polygon
from shapely import STRtree
v=sys.argv[1];netname=sys.argv[2];S=Path('/work/COP2');b=k.LoadBoard(str(S/'KiCad'/v/('ELENA_COP_'+v+'_V02.kicad_pcb')));layers=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];net=b.FindNet(netname).GetNetCode();objs=[i for i in list(b.GetTracks())+[p for f in b.GetFootprints() for p in f.Pads()] if i.GetNetCode()==net];parents=list(range(len(objs)));gs={l:[] for l in layers};labs={l:[] for l in layers}
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
def shapes(ps):
 out=[]
 for n in range(ps.OutlineCount()):
  a=ps.Outline(n);ring=[(a.CPoint(j).x/1e6,a.CPoint(j).y/1e6) for j in range(a.PointCount())];holes=[]
  for h in range(ps.HoleCount(n)):
   a=ps.Hole(n,h);holes.append([(a.CPoint(j).x/1e6,a.CPoint(j).y/1e6) for j in range(a.PointCount())])
  g=Polygon(ring,holes)
  if not g.is_valid:g=g.buffer(0)
  if not g.is_empty:out.append(g)
 return out
for idx,obj in enumerate(objs):
 for l in layers:
  if not obj.IsOnLayer(l):continue
  q=k.SHAPE_POLY_SET();obj.TransformShapeToPolygon(q,l,0,5000,k.ERROR_OUTSIDE)
  for g in shapes(q):gs[l].append(g);labs[l].append(idx)
for z in b.Zones():
 if z.GetIsRuleArea() or z.GetNetCode()!=net:continue
 l=z.GetLayer()
 for g in shapes(z.GetFilledPolysList(l)):
  idx=len(parents);parents.append(idx);gs[l].append(g);labs[l].append(idx)
for l in layers:
 tr=STRtree(gs[l])
 for idx,g in enumerate(gs[l]):
  for j in tr.query(g.buffer(.00002)):
   if g.distance(gs[l][int(j)])<.00003:parents[find(labs[l][idx])]=find(labs[l][int(j)])
groups={}
for i,obj in enumerate(objs):
 if not isinstance(obj,k.PAD):continue
 groups.setdefault(find(i),[]).append(obj)
print('Power components',[[p.GetParentFootprint().GetReference()+'.'+p.GetNumber() for p in pp] for pp in groups.values()],flush=True)
gg=sorted(groups.values(),key=len,reverse=True);out=[]
for src in gg[1:]:
 a,z=min(((a,z) for a in src for z in gg[0]),key=lambda v:math.hypot(v[0].GetPosition().x-v[1].GetPosition().x,v[0].GetPosition().y-v[1].GetPosition().y));out.append({'items':[{'uuid':a.m_Uuid.AsString(),'description':'Physical '+netname+' island pad '+a.GetParentFootprint().GetReference()},{'uuid':z.m_Uuid.AsString(),'description':'Physical '+netname+' main pad '+z.GetParentFootprint().GetReference()}]})
(S/('Power_Bridges_'+v+'_'+netname.replace('+','')+'.json')).write_text(json.dumps({'unconnected_items':out},indent=2));print('Physical power bridges',len(out))
