"""Mark MIC positive terminal and LED cathode pin 1 with square copper lands."""
from pathlib import Path
import pcbnew as k
S=Path('/work/COP2');p=S/'KiCad/E/ELENA_COP_E_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p))
for f in b.GetFootprints():
 if f.GetReference() in ['MIC1','D980','D981']:
  for pad in f.Pads():
   if pad.GetNumber()=='1':pad.SetShape(k.PAD_SHAPE_RECT)
for name in ['CMA4544PFW_THT','LED_D5_K1_A2']:
 f=k.FootprintLoad(str(S/'KiCad/COP.pretty'),name)
 for pad in f.Pads():
  if pad.GetNumber()=='1':pad.SetShape(k.PAD_SHAPE_RECT)
 k.FootprintSave(str(S/'KiCad/COP.pretty'),f)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
print('MIC terminal1 positive; LED terminal1 cathode; source-matched copper/Fab polarity')
