"""Bounded ground/power reference planes and perimeter shield; ©2026 Jörg Harzmann."""
from pathlib import Path
import pcbnew as k,math,importlib.util,json
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));spec=importlib.util.spec_from_file_location('base','/work/build_electrical_pcb_v02.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
secondary=[(31.5,29.5),(64.4,29.5),(64.4,129.4),(.6,129.4),(.6,92),(31.5,92)]
fs={f.GetReference():f for f in b.GetFootprints()};s=next(q for q in fs['J1'].Pads() if q.GetNumber()=='3').GetPosition()
for net,poly,l in [('GND',secondary,k.In1_Cu),('GND',secondary,k.F_Cu),('GND',secondary,k.B_Cu),('PD_GND',[(4.8,.6),(25.8,.6),(25.8,87),(4.8,87)],k.In1_Cu),('PD_GND',[(4.8,.6),(25.8,.6),(25.8,87),(4.8,87)],k.F_Cu),('+12V_ISO',secondary,k.In2_Cu),('+3V3',secondary,k.In4_Cu),('+3V3',secondary,k.In3_Cu),('+5V',[(31.5,82),(44.5,82),(44.5,129.4),(.6,129.4),(.6,92),(31.5,92)],k.In3_Cu)]:
 z=base.zone(b,net,poly,l);z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);z.SetAssignedPriority(2 if net=='+5V' else 1);z.SetMinIslandArea(1000000000000)
 if net=='PD_GND':
  idx=z.Outline().NewHole()
  for i in range(64):a=i*math.pi/32;z.Outline().Append(round(s.x+4.4e6*math.cos(a)),round(s.y+4.4e6*math.sin(a)),0,idx)
# Copper-filled thermal/VIP ground lands are deliberately bonded to planes.
for f in b.GetFootprints():
 for pad in f.Pads():
  if pad.GetAttribute()==k.PAD_ATTRIB_PTH and pad.GetDrillSize().x and pad.GetDrillSize().x<=k.FromMM(.3):pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
a=(s.x/1e6,s.y/1e6);shell=sorted({(round(q.GetPosition().x/1e6,5),round(q.GetPosition().y/1e6,5)) for q in fs['J100'].Pads() if q.GetNetname()=='CHASSIS'});lx=min(x for x,y in shell);rx=max(x for x,y in shell);yb=max(y for x,y in shell);yt=min(y for x,y in shell)
paths=[[a,(a[0],1),(10,1),(10,7.5),(8.7,7.5),(8.7,10),(1,10),(1,116),(10,116),(10,128.7),(lx,128.7),(lx,yb),(rx,yb),(rx,yt)],[(lx,yb),(lx,yt)]]
for points in paths:
 for aa,zz in zip(points,points[1:]):
  t=k.PCB_TRACK(b);t.SetStart(base.V(*aa));t.SetEnd(base.V(*zz));t.SetWidth(k.FromMM(.2));t.SetLayer(k.In4_Cu);t.SetNet(b.FindNet('CHASSIS'));b.Add(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);k.ExportSpecctraDSN(b,'/work/COP/COP_planes.dsn');print('Reference copper and priority shield; fresh DSN exported')
