"""Place COP-E microphone bias resistor beside the codec on the same side.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Preserves all component values and nets; new location requires native checks.
"""
from pathlib import Path
import sys,gc,json
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/E').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();fs={f.GetReference():f for f in b.GetFootprints()};f=fs['R701'];before=[f.GetPosition().x/1e6,f.GetPosition().y/1e6,f.IsFlipped()];pos=k.VECTOR2I(k.FromMM(33.0),k.FromMM(107.6));f.SetPosition(pos)
if not f.IsFlipped():f.Flip(pos,False)
for angle in [90,270]:
 f.SetOrientationDegrees(angle);pad=next(q for q in f.Pads() if q.GetNumber()=='1')
 if pad.GetPosition().y>pos.y:break
source=next(q for q in fs['U700'].Pads() if q.GetNumber()=='12');assert source.GetNetname()==pad.GetNetname();pts=[source.GetPosition(),k.VECTOR2I(k.FromMM(33.75),k.FromMM(109.8)),pad.GetPosition()]
for a,z in zip(pts,pts[1:]):
 tr=k.PCB_TRACK(b);tr.SetStart(a);tr.SetEnd(z);tr.SetWidth(k.FromMM(.15));tr.SetLayer(k.B_Cu);tr.SetNet(pad.GetNet());b.Add(tr)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_COP_E_Bias_Placement.json').write_text(json.dumps(dict(ref='R701',before=before,after=[33.0,107.6,'Bottom'],reason='Direct same-side MICBIAS connection; no via in codec paste land',native_checks_pending=True),indent=2)+'\n');print('E: microphone bias resistor moved to codec side',flush=True)
