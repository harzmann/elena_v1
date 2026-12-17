from pathlib import Path
import pcbnew as k,gc
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();f=next(f for f in b.GetFootprints() if f.GetReference()=='R300');f.SetPosition(k.VECTOR2I(k.FromMM(109),k.FromMM(34.5)))
if not f.IsFlipped():f.Flip(f.GetPosition(),False)
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);print('Z R300 pull-up on Bottom at 109,34.5')
