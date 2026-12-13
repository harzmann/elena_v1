"""Short adjacent microvia-to-core transitions for the I2S receive pair endpoints."""
from pathlib import Path
import math,json,pcbnew as k
from shapely.geometry import Point,LineString
from shapely import STRtree
src=Path('/work/route_cop_residual_v01.py').read_text();exec(src[:src.index('def route(')])
fs={f.GetReference():f for f in b.GetFootprints()};net=b.FindNet('/I2S_RX');nc=net.GetNetCode();foreign={l:[(g,3 if patterns.get(b.FindNet(n).GetNetname(),'Default') in ['Primary','PrimaryPower','Field1','Field2'] else max(.2,c)) for g,n,ll,c in obstacles if n!=nc and ll==l] for l in layers};trees={l:STRtree([g for g,c in foreign[l]]) for l in layers}
def legal(g,l):
 if any(g.intersects(v) for v in keep):return False
 for idx in trees[l].query(g.buffer(3.01)):
  ob,c=foreign[l][int(idx)]
  if g.distance(ob)<c+.005:return False
 return True
log=[]
for ref,pin in [('U700','4'),('U10','11')]:
 pp=next(q for q in fs[ref].Pads() if q.GetNumber()==pin);a=(pp.GetPosition().x/1e6,pp.GetPosition().y/1e6);found=False
 for radius in [.45,.5,.6,.7,.8,.9,1.1,1.3,1.5]:
  for ang in [math.pi,0,math.pi/2,3*math.pi/2]+[i*math.pi/16 for i in range(32)]:
   z=(a[0]+radius*math.cos(ang),a[1]+radius*math.sin(ang));pt=Point(z);land=pt.buffer(.25);line=LineString([a,z]).buffer(.075)
   if not all(legal(land,l) for l in layers[1:-1]) or not legal(line,k.In4_Cu):continue
   if any(pt.distance(h)<r+.35+.005 for h,r in holes):continue
   addvia(z,net,True);addtrack(a,z,.15,k.In4_Cu,net);log.append({'ref':ref,'pin':pin,'micro':a,'core':z,'core_layers':['In1.Cu','In4.Cu'],'land':.5,'drill':.2});found=True;break
  if found:break
 print('Core transition',ref,found,flush=True)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);path.with_suffix('.kicad_pro').write_bytes(probackup);Path('/work/COP/engineering/HDI_Core_Transitions.json').write_text(json.dumps(log,indent=2))
