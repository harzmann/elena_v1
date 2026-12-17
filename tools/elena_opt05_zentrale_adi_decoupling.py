"""Bring ADIN2111 bypass capacitors to the free back side beside their pins.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
All component values and pad nets remain unchanged; four-layer rerouting follows.
"""
from pathlib import Path
import json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();fs={f.GetReference():f for f in b.GetFootprints()};changes=[]
for ref,x,y,pin in [('C330',100,40,'9'),('C331',100,44,'10'),('C332',112,40.5,'32'),('C333',112,36.5,'33')]:
 f=fs[ref];target=next(q for q in fs['U30'].Pads() if q.GetNumber()==pin).GetPosition();before=[f.GetPosition().x/1e6,f.GetPosition().y/1e6,f.IsFlipped()];nets=[q.GetNetname() for q in f.Pads()];f.SetPosition(k.VECTOR2I(k.FromMM(x),k.FromMM(y)))
 if not f.IsFlipped():f.Flip(f.GetPosition(),False)
 choices=[]
 for angle in [0,90,180,270]:
  f.SetOrientationDegrees(angle);pad=next(q for q in f.Pads() if q.GetNumber()=='1');choices.append(((pad.GetPosition()-target).EuclideanNorm(),angle))
 f.SetOrientationDegrees(min(choices)[1]);assert nets==[q.GetNetname() for q in f.Pads()];changes.append(dict(ref=ref,before=before,after=[x,y,'Bottom',f.GetOrientationDegrees()],pad_nets_preserved=True))
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_ADIN_Decoupling.json').write_text(json.dumps(changes,indent=2)+'\n');print('Z: four ADIN2111 bypass capacitors placed beside their pins on the free back side',flush=True)
