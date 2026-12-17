"""Sequential native checking and residual-routing passes for OPT05 candidates.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Never relaxes rules, excludes errors or declares a nonzero result released.
"""
from pathlib import Path
import subprocess,sys,json,time,fcntl
v=sys.argv[1];s=Path('/work/OPT5')/v
lock=(s/'repair.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX)
def run(name,*args):subprocess.run(['python3','/work/tools/'+name,v,*args],check=True)
previous=None
for n in range(4):
 print('PASS',v,n,flush=True);run('check_elena_opt05.py');d=json.loads((s/'Updated_DRC.json').read_text())
 if not any(d.get(q) for q in ['violations','unconnected_items','schematic_parity']):break
 signature=tuple(len(d.get(q,[])) for q in ['violations','unconnected_items','schematic_parity'])
 if n and signature==previous and not d['violations']:break
 previous=signature
 if d['violations']:
  run('elena_opt05_rip_conflicts.py')
  run('elena_opt05_prune_chains.py')
  run('check_elena_opt05.py')
  run('elena_opt05_prune.py')
  run('check_elena_opt05.py')
 if n<3:run('elena_opt05_local_repair.py')
run('elena_opt05_via_manufacturability.py','tent');run('check_elena_opt05.py')
