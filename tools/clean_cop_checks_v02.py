"""Iterate native-confirmed dangling copper cleanup; refuse functional opens.
Run inside container. ©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import json,sys,subprocess,collections
S=Path('/work/COP2');v=sys.argv[1];pcb=S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb';ledger=[]
for iteration in range(25):
 with (S/f'DRC_{v}.log').open('w') as log:subprocess.run(['kicad-cli','pcb','drc','--format','json','--schematic-parity','-o',str(S/f'DRC_{v}.json'),str(pcb)],stdout=log,stderr=subprocess.STDOUT,check=True)
 d=json.loads((S/f'DRC_{v}.json').read_text());count=collections.Counter(x['type'] for x in d['violations']);ledger.append({'iteration':iteration,'violations':dict(count),'opens':len(d['unconnected_items']),'parity':len(d['schematic_parity'])});print(v,ledger[-1],flush=True)
 assert not d['unconnected_items'] and not d['schematic_parity'],'Functional connectivity must be resolved first'
 assert not(set(count)-{'track_dangling','via_dangling'}),'Non-dangling DRC item requires review'
 if not count:break
 subprocess.run(['python3','/work/cleanup_cop_dangling_v02.py',v],check=True)
else:raise RuntimeError('Cleanup did not converge')
(S/f'engineering/Cleanup_Checks_{v}.json').write_text(json.dumps(ledger,indent=2)+'\n')
