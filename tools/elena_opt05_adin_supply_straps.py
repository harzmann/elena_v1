"""Short local straps between adjacent same-net ADIN supply pins.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No nets, components, rules or pin assignments are changed.
"""
from pathlib import Path
import pcbnew as k,json,gc
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();f=next(f for f in b.GetFootprints() if f.GetReference()=='U30');pads={q.GetNumber():q for q in f.Pads()};log=[]
for a,z in [('6','7'),('13','14'),('29','30'),('35','36')]:
 aa,zz=pads[a],pads[z]
 if aa.GetNetCode()!=zz.GetNetCode():continue
 t=k.PCB_TRACK(b);t.SetStart(aa.GetPosition());t.SetEnd(zz.GetPosition());t.SetLayer(k.F_Cu);t.SetWidth(k.FromMM(.25));t.SetNet(aa.GetNet());t.SetLocked(True);b.Add(t);log.append(dict(pins=[a,z],net=aa.GetNetname(),width_mm=.25))
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_ADIN_Supply_Straps.json').write_text(json.dumps(log,indent=2)+'\n');print('Z adjacent same-net ADIN supply straps',len(log))
