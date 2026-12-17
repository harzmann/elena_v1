"""Retire only offending routed copper for explicit OPT05 local rerouting.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Pads, component placement, board rules and DRC exclusions are never altered.
"""
from pathlib import Path
import json,sys,gc,hashlib
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();r=json.loads((p.parent/'Updated_DRC.json').read_text());proof=json.loads((p.parent/'OPT05_Native_Check.json').read_text());assert proof['source_sha256'][p.name]==hashlib.sha256(p.read_bytes()).hexdigest(),'Native DRC belongs to an earlier PCB; rerun check before removing copper'
items={q.m_Uuid.AsString():q for q in b.GetTracks()};hold=[];log=[]
for d in r['violations']:
 if d['type'] not in ['clearance','shorting_items','tracks_crossing','hole_clearance','solder_mask_bridge','track_dangling','via_dangling']:continue
 if '--keep-fanouts' in sys.argv and d['type'] in ['via_dangling','track_dangling']:continue
 for a in d['items']:
  q=items.get(a['uuid'])
  if '--keep-fanouts' in sys.argv and q is not None and q.IsLocked():continue
  q=items.pop(a['uuid'],None)
  if q is not None:hold.append(q);b.Remove(q);log.append(dict(uuid=a['uuid'],reason=d['type'],net=q.GetNetname()))
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_Last_Rip_Conflicts.json').write_text(json.dumps(log,indent=2)+'\n');print(sys.argv[1],len(log),'conflicting copper items retired for local reroute',flush=True)
