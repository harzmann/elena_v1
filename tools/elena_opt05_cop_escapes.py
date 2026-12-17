"""Reserve final analogue / regulator escapes after an active repair completes.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No pad moves or rule changes; all removals require rerouting and native DRC.
"""
from pathlib import Path
import sys,subprocess,fcntl,os
v=sys.argv[1];s=Path('/work/OPT5')/v;lock=(s/'repair.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX)
escapes=[('U701','2','left'),('U700','19','right')] if v=='XE' else [('U700','4','left'),('U700','12','up'),('MIC1','1','left')]
for ref,pin,direction in escapes:
 env=dict(os.environ)
 if v=='XE' and ref=='U700':env['ELENA_PROTECT_ESCAPE_NETS']='Net-(FB700-Pad1);/LOOP_LINE'
 subprocess.run(['python3','/work/tools/elena_opt05_loop_escape.py',v,ref,pin,direction],check=True,env=env)
fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
subprocess.run(['python3','/work/tools/elena_opt05_repair_pass.py',v],check=True)
