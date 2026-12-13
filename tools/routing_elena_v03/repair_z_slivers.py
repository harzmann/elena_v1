import sys
from pathlib import Path
sys.argv=['repair','Z'];exec(Path('/work/route_residual_v03.py').read_text().split('pairs=json.loads')[0])
tracks={t.m_Uuid.AsString():t for t in b.GetTracks()};fixed=[]
# Replace an acute two-ray TX branch by a chain through its existing branch node.
t=tracks['b39ec28a-f3b3-4997-948e-a6c13370afb0'];aa=(158.019,40.193);zz=(t.GetEnd().x/1e6,t.GetEnd().y/1e6);gg=LineString([aa,zz]).buffer(t.GetWidth()/2e6)
collisions=[(b.FindNet(n).GetNetname(),gg.distance(g),max(.2,c)) for g,n,l,c in obstacles if l==k.In2_Cu and n!=t.GetNetCode() and gg.distance(g)<max(.2,c)+.015]
if not collisions:t.SetStart(V(aa));fixed.append('P2_TXP 115-degree branch')
else:print('P2 branch needs detour',collisions[:8],flush=True)
# Meet the charge-pump backbone with a short perpendicular stub rather than
# following it in parallel and forming an acute copper cusp.
t=tracks['f0163017-53bc-4ebc-99d0-09d253004c17'];backbone=tracks['7e0a2c4c-d4f7-4eeb-8ae7-36fb30b2e310'];xx=t.GetStart().x/1e6;pa=(backbone.GetStart().x/1e6,backbone.GetStart().y/1e6);pz=(backbone.GetEnd().x/1e6,backbone.GetEnd().y/1e6);yy=pa[1]+(xx-pa[0])*(pz[1]-pa[1])/(pz[0]-pa[0]);join=V((xx,yy));old=t.GetEnd();hasvia=any(isinstance(q,k.PCB_VIA) and q.GetPosition()==old for q in b.GetTracks());t.SetEnd(join)
if not hasvia:
 if backbone.GetStart()==old:backbone.SetStart(join)
 if backbone.GetEnd()==old:backbone.SetEnd(join)
fixed.append('CPO perpendicular branch')
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);print('Removed acute copper tips',fixed,flush=True)
