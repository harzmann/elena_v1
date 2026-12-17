"""Unlock retained six-layer signal fragments for conventional rerouting.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Preserves locked wide power copper and physical differential pair routes.
"""
from pathlib import Path
import sys,re,json,gc
import pcbnew as k
gc.disable();v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();changes=[]
for q in b.GetTracks():
 if not q.IsLocked():continue
 name=q.GetNetname();physical=bool(re.match(r'^/(SPE[12]?_(A|B|AH[12]?|AL[12]?)|MDI[0-9]*[PN]|ANT.*|PHY_[RT]X[PN])$',name))
 if physical or not isinstance(q,k.PCB_VIA) and q.GetWidth()>=k.FromMM(.9):continue
 q.SetLocked(False);changes.append(dict(uuid=q.m_Uuid.AsString(),net=name))
k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Unlocked_Signal_Stubs.json').write_text(json.dumps(changes,indent=2)+'\n');print(v,len(changes),'noncritical retained signal fragments unlocked for rerouting',flush=True)
