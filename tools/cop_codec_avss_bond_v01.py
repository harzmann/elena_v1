"""Direct AVSS-to-EP bond at codec pin16; both are real ground pins."""
from pathlib import Path
import pcbnew as k
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));t=k.PCB_TRACK(b);t.SetStart(k.VECTOR2I(k.FromMM(35.66),k.FromMM(108.5625)));t.SetEnd(k.VECTOR2I(k.FromMM(35.66),k.FromMM(109.65)));t.SetWidth(k.FromMM(.15));t.SetLayer(k.B_Cu);t.SetNet(b.FindNet('GND'));b.Add(t);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('U700 pin16 bonded directly to thermal ground EP33')
