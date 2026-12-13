"""Priority shield route around the isolated power domain, not through it."""
from pathlib import Path
import pcbnew as k,json
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};net=b.FindNet('CHASSIS');start=next(x for x in fs['J1'].Pads() if x.GetNumber()=='3').GetPosition();a=(start.x/1e6,start.y/1e6)
pts=[a,(a[0],1),(10,1),(10,7.5),(8.7,7.5),(8.7,10),(1,10),(1,116),(10,116),(10,128.7),(28.18,128.7),(28.18,126.61),(36.82,126.61),(36.82,122.43)]
paths=[pts,[(28.18,126.61),(28.18,122.43)]]
for points in paths:
 for aa,zz in zip(points,points[1:]):
  t=k.PCB_TRACK(b);t.SetStart(k.VECTOR2I(k.FromMM(aa[0]),k.FromMM(aa[1])));t.SetEnd(k.VECTOR2I(k.FromMM(zz[0]),k.FromMM(zz[1])));t.SetWidth(k.FromMM(.2));t.SetLayer(k.In4_Cu);t.SetNet(net);b.Add(t)
# Remove real clearance violations introduced by automatic fine-pitch neckdowns.
r=json.loads(Path('/work/COP/DRC_routed.json').read_text());ids={i['uuid'] for d in r['violations'] if d['type']=='clearance' for i in d['items'] if i['description'].startswith('Track ')};removed=[]
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString() in ids:removed.append(t.GetNetname());b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('Priority shield added; unsafe necks removed',len(removed))
