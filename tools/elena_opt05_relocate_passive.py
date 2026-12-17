"""Relocate one passive component, preserving its value and every pad net.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Native ERC/DRC and rerouting are mandatory after placement.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();v,ref=sys.argv[1:3];x,y=map(float,sys.argv[3:5]);p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();f=next(q for q in b.GetFootprints() if q.GetReference()==ref);before=[f.GetPosition().x/1e6,f.GetPosition().y/1e6];nets=[q.GetNetname() for q in f.Pads()];f.SetPosition(k.VECTOR2I(k.FromMM(x),k.FromMM(y)));
if '--bottom' in sys.argv and not f.IsFlipped():f.Flip(f.GetPosition(),False)
if '--top' in sys.argv and f.IsFlipped():f.Flip(f.GetPosition(),False)
assert nets==[q.GetNetname() for q in f.Pads()];b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/('OPT05_Relocate_'+ref+'.json')).write_text(json.dumps(dict(ref=ref,before_xy_mm=before,after_xy_mm=[x,y],pad_nets_preserved=True,native_check_pending=True),indent=2)+'\n');print(v,ref,'relocated',before,'->',[x,y],flush=True)
