"""Additional bounded reference copper for return paths and split power islands."""
from pathlib import Path
import pcbnew as k,math,importlib.util
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));sp=importlib.util.spec_from_file_location('base','/work/build_electrical_pcb_v02.py');base=importlib.util.module_from_spec(sp);sp.loader.exec_module(base)
secondary=[(31.5,29.5),(64.4,29.5),(64.4,129.4),(.6,129.4),(.6,92),(31.5,92)]
for net,l in [('GND',k.F_Cu),('+3V3',k.In3_Cu)]:
 z=base.zone(b,net,secondary,l);z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
z=base.zone(b,'PD_GND',[(4.8,.6),(25.8,.6),(25.8,87),(4.8,87)],k.F_Cu);z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);f=next(f for f in b.GetFootprints() if f.GetReference()=='J1');pp=next(q for q in f.Pads() if q.GetNumber()=='3').GetPosition();idx=z.Outline().NewHole()
for i in range(64):a=i*math.pi/32;z.Outline().Append(round(pp.x+4.4e6*math.cos(a)),round(pp.y+4.4e6*math.sin(a)),0,idx)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('Added bounded F ground references and In3 supply copper')
