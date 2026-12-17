"""Remove only native-DRC-identified dangling copper from OPT05 routing.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Re-run native DRC afterwards; connections are never waived.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));pr=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));r=json.loads((p.parent/'Updated_DRC.json').read_text());items={q.m_Uuid.AsString():q for q in b.GetTracks()};removed=[];hold=[]
for d in r['violations']:
 if d['type'] not in ['track_dangling','via_dangling']:continue
 for a in d['items']:
  q=items.pop(a['uuid'],None)
  if q is not None:hold.append(q);b.Remove(q);removed.append(a['uuid'])
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_Last_Prune.json').write_text(json.dumps(removed,indent=2)+'\n');print(sys.argv[1],'pruned',len(removed),'DRC-identified dangling items',flush=True)
