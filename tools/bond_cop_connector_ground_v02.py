"""Bond J770 GND directly to its planes after native-reported isolated thermal island."""
from pathlib import Path
import pcbnew as k
p=Path('/work/COP2/KiCad/E/ELENA_COP_E_V02.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));f=next(f for f in b.GetFootprints() if f.GetReference()=='J770');pad=next(p for p in f.Pads() if p.GetNumber()=='1');assert pad.GetNetname()=='GND';pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
