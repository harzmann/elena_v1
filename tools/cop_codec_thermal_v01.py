"""Filled/capped thermal ground vias under codec EP, chosen against real copper."""
from pathlib import Path
import pcbnew as k,json,math
from shapely.geometry import Point
from shapely import STRtree
src=Path('/work/route_cop_residual_v01.py').read_text();exec(src[:src.index('def route(')])
gnd=b.FindNet('GND');nc=gnd.GetNetCode();foreign=[(g,3 if patterns.get(b.FindNet(n).GetNetname(),'Default') in ['Primary','PrimaryPower','Field1','Field2'] else max(.2,c)) for g,n,l,c in obstacles if n!=nc];gg=[g for g,c in foreign];tree=STRtree(gg);log=[]
pts=[(35,110)]+[(x/4,y/4) for x in range(131,142) for y in range(439,450)]
for x,y in pts:
 pt=Point(x,y);land=pt.buffer(.25)
 if any(land.intersects(v) for v in keep):continue
 if any(land.distance(gg[int(j)])<foreign[int(j)][1]+.01 for j in tree.query(land.buffer(3.01))):continue
 if any(pt.distance(h)<r+.35+.005 for h,r in holes):continue
 if any(math.dist((x,y),(a['x'],a['y']))<.85 for a in log):continue
 addvia((x,y),gnd);log.append({'x':x,'y':y,'net':'GND','land_mm':.5,'drill_mm':.2,'process':'IPC4761typeVII filled/capped thermal via under U700 EP33'})
 if len(log)>=4:break
assert log,'No thermal reference via available'
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);path.with_suffix('.kicad_pro').write_bytes(probackup);Path('/work/COP/engineering/Codec_Thermalvias.json').write_text(json.dumps(log,indent=2));print('Codec thermal/reference vias',log)
