"""Discard every cached zone fill, rebuild copper from current native geometry.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Does not modify outlines, nets, clearances or exclusions. Native DRC follows.
"""
from pathlib import Path
import sys,json,gc,fcntl,hashlib
import pcbnew as k
gc.disable();v=sys.argv[1];s=Path('/work/OPT5')/v;lock=(s/'repair.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX);p=next(s.glob('*.kicad_pcb'));pr=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));before=hashlib.sha256(p.read_bytes()).hexdigest()
for z in b.Zones():
 if not z.GetIsRuleArea():z.UnFill()
b.BuildConnectivity();result=k.ZONE_FILLER(b).Fill(b.Zones());assert result is not False,'Native zone fill did not complete';k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(s/'OPT05_Fresh_Fill.json').write_text(json.dumps(dict(before_sha256=before,after_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),native_fill_result=str(result),native_check_pending=True),indent=2)+'\n');print(v,'all cached zone copper discarded and filled afresh',flush=True)
