"""Correct connector mouths after B-side mirroring; preserve mechanical centres."""
from pathlib import Path
import pcbnew as k,json
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard('/work/COP/COP_before_route.kicad_pcb');fs={f.GetReference():f for f in b.GetFootprints()}
for r in ['J1','J800','J820','J750','J760','J770','J850','J940','J950','J100']:
 f=fs[r];shapes=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]];x=(min(q.GetX() for q in shapes)+max(q.GetRight() for q in shapes))//2;y=(min(q.GetY() for q in shapes)+max(q.GetBottom() for q in shapes))//2;f.Rotate(k.VECTOR2I(x,y),k.EDA_ANGLE(180,k.DEGREES_T));print('Outward',r,f.GetOrientationDegrees())
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
