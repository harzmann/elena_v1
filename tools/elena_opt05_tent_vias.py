"""Set standard two-sided soldermask tenting on all mechanical through vias.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Copper, drill sizes and connectivity are unchanged. Recheck native DRC afterwards.
"""
from pathlib import Path
import sys,gc
import pcbnew as k
gc.disable()
for v in sys.argv[1:]:
 p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();n=0
 for q in b.GetTracks():
  if isinstance(q,k.PCB_VIA):
   assert q.GetViaType()==k.VIATYPE_THROUGH
   q.SetFrontTentingMode(k.TENTING_MODE_TENTED);q.SetBackTentingMode(k.TENTING_MODE_TENTED);n+=1
 k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);print(v,'two-sided tented through vias',n,flush=True)
