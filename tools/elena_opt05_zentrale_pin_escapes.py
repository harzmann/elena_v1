"""Explicit locked mechanical-via escapes for remaining ADIN/PSE control pins.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Failures are retained in the ledger and must not be reported as routed.
"""
from pathlib import Path
import os,subprocess,json
env=dict(os.environ,ELENA_LOCK_ESCAPE='1');results=[]
for ref,pin,direction in [('U30','9','left'),('U30','10','left'),('U30','32','right'),('U30','33','right'),('U30','39','up'),('U30','42','up'),('U30','44','up'),('U30','20','down'),('U30','21','down'),('U40','2','left'),('U40','3','left'),('U40','7','left'),('U40','9','left'),('U40','34','right')]:
 r=subprocess.run(['python3','/work/tools/elena_opt05_loop_escape.py','Z',ref,pin,direction],env=env);results.append(dict(ref=ref,pin=pin,direction=direction,exit_code=r.returncode));print('ESCAPE',ref,pin,r.returncode,flush=True)
Path('/work/OPT5/Z/OPT05_Pin_Escape_Results.json').write_text(json.dumps(results,indent=2)+'\n')
