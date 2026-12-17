"""Hash-bound, serialized native ERC/DRC and netlist checks for OPT05.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No exclusions or severity overrides are added. Zero counts are not a bench test.
"""
from pathlib import Path
import subprocess,sys,json,hashlib,time,fcntl
v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));lock=(p.parent/'native_check.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX)
paths=[p,p.with_suffix('.kicad_sch'),p.with_suffix('.kicad_pro'),p.with_suffix('.kicad_dru')]
digest=lambda:{q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in paths if q.exists()}
before=digest();counts={}
for kind in ['sch','pcb']:
 target=p.with_suffix('.kicad_sch') if kind=='sch' else p;out=p.parent/('Checked_ERC.tmp.json' if kind=='sch' else 'Checked_DRC.tmp.json');cmd=['kicad-cli',kind,'erc' if kind=='sch' else 'drc','--format','json','-o',str(out)]
 if kind=='pcb':cmd+=['--schematic-parity']
 subprocess.run(cmd+[str(target)],check=True,stdout=subprocess.DEVNULL)
 report=json.loads(out.read_text());assert digest()==before,'CAD changed during native check; this report cannot be used'
 if kind=='sch':counts['ERC']=sum(len(s['violations']) for s in report['sheets'])
 else:counts.update({n:len(report.get(n,[])) for n in ['violations','unconnected_items','schematic_parity']})
 out.replace(p.parent/('Updated_ERC.json' if kind=='sch' else 'Updated_DRC.json'))
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(p.parent/'Netlist.xml'),str(p.with_suffix('.kicad_sch'))],check=True,stdout=subprocess.DEVNULL)
assert digest()==before,'CAD changed during netlist export'
proof=dict(variant=v,timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),source_sha256=before,counts=counts,all_native_counts_zero=not any(counts.values()),supplier_or_functional_release=False)
(p.parent/'OPT05_Native_Check.json').write_text(json.dumps(proof,indent=2)+'\n');print(v,json.dumps(counts),flush=True)
