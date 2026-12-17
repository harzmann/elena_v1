"""Remove native-identified dead copper only after full routing is established.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Stops if a real connection, ERC, parity or other DRC issue remains.
"""
from pathlib import Path
import subprocess,sys,json
v=sys.argv[1];s=Path('/work/OPT5')/v
def run(name,*args):subprocess.run(['python3','/work/tools/'+name,v,*args],check=True)
for i in range(16):
 run('check_elena_opt05.py');d=json.loads((s/'Updated_DRC.json').read_text());p=json.loads((s/'OPT05_Native_Check.json').read_text());assert not p['counts']['ERC'] and not d['unconnected_items'] and not d['schematic_parity'],p['counts'];other=[q for q in d['violations'] if q['type'] not in ['via_dangling','track_dangling']];assert not other,other
 if not d['violations']:break
 print(v,'dead-copper pass',i,'warnings',len(d['violations']),flush=True);run('elena_opt05_prune.py')
else:raise RuntimeError('Dead copper did not converge; inspect topology')
run('elena_opt05_via_manufacturability.py','tent');run('check_elena_opt05.py');assert json.loads((s/'OPT05_Native_Check.json').read_text())['all_native_counts_zero'];print(v,'all native checks zero',flush=True)
