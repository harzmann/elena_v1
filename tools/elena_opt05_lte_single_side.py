"""Move the four LTE bypass capacitors to the component side, same outline.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Their VBAT lands face the modem's VBAT pin row. Native routing checks follow.
"""
from pathlib import Path
import json,gc,shutil
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/M').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();log=[]
assert not (p.parent/'OPT05_LTE_Single_Side.json').exists()
shutil.copy2(p,p.parent/'Before_Single_Side.kicad_pcb.bak')
for f in b.GetFootprints():
 if f.GetReference() not in ['C31','C32','C33','C34']:continue
 assert f.IsFlipped();f.Flip(f.GetPosition(),False);f.SetOrientationDegrees(90)
 x={'C31':78.5,'C32':76,'C33':73.5,'C34':71}[f.GetReference()];f.SetPosition(k.VECTOR2I(k.FromMM(x),k.FromMM(20.5)))
 log.append(dict(ref=f.GetReference(),new_side='Top',xy_mm=[f.GetPosition().x/1e6,f.GetPosition().y/1e6],rotation=90))
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_LTE_Single_Side.json').write_text(json.dumps(dict(moved=log,outline_changed=False,routing_verification_pending=True),indent=2)+'\n');print('M: four bypass capacitors moved to top; rerouting required',flush=True)
