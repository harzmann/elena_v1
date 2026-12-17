"""Remove native-identified dead copper before routing remaining connections.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import subprocess,json,sys
v=sys.argv[1];p=Path('/work/OPT5')/v
for i in range(12):
 subprocess.run(['python3','/work/tools/check_elena_opt05.py',v],check=True)
 d=json.loads((p/'Updated_DRC.json').read_text());dead=[a for a in d['violations'] if a['type'] in ['via_dangling','track_dangling']];other=[a for a in d['violations'] if a not in dead];assert not other,other
 if not dead:break
 subprocess.run(['python3','/work/tools/elena_opt05_prune.py',v],check=True)
print(v,'all dead-copper chains removed; any open nets must be routed, not waived')
