"""Final conventional U31 ground land and short SPE-port power connection.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import pcbnew as k,gc,json
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();layers=list(b.GetEnabledLayers().CuStack());changes=[]
for q in b.GetTracks():
 if isinstance(q,k.PCB_VIA) and q.m_Uuid.AsString()=='806fabb9-16c3-46cf-8206-1c55ca61837e':
  assert abs(q.GetDrillValue()/1e6-.3)<.00001
  for ly in layers:q.SetWidth(ly,k.FromMM(.45))
  changes.append('U31 low-current GND: 0.30/0.45 mm, unchanged plated barrel')
f=next(f for f in b.GetFootprints() if f.GetReference()=='L540');pad=next(q for q in f.Pads() if q.GetNumber()=='B1');target=next(q for q in b.GetTracks() if q.m_Uuid.AsString()=='da100bfe-242a-4506-be72-ee64307a79a2');assert target.GetNetCode()==pad.GetNetCode();assert target.GetLayer()==k.F_Cu
q=k.PCB_TRACK(b);q.SetStart(pad.GetPosition());q.SetEnd(target.GetStart());q.SetLayer(k.F_Cu);q.SetWidth(k.FromMM(.6));q.SetNet(pad.GetNet());q.SetLocked(True);b.Add(q);changes.append('L540 B1 SPE1_B: direct 0.60-mm surface power trace')
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Final_Port_Connection.json').write_text(json.dumps(changes,indent=2)+'\n');print('Z final U31 GND land and L540 B1 connection completed')
