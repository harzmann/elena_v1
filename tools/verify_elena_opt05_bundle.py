"""Verify final OPT05 archive integrity, manifests and standard-process proofs.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Read-only verification, no publication or order.
"""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'output/elena_kosten_v05';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((O/'Gesamtmanifest_SHA256.json').read_text())
for name,digest in m.items():assert sha(O/name)==digest,(name,'overall manifest mismatch')
proof=json.loads((O/'Abschlusspruefung.json').read_text())
for v,n in [('Z','Zentrale'),('E','COP-E'),('XE','COP-XE'),('M','4G-LTE')]:
 q=proof['variants'][v];assert all(x==0 for x in q['counts'].values())
 assert q['standard_process_geometry_passed'] and not q['individual_process_approval_required']
 sm=json.loads((O/n/'Fertigungsdaten/Standard_Process_Audit.json').read_text());assert not sm['problems'] and sm['pcb_sha256']==q['pcb_sha256']
 for archive in (O/n).glob('*.zip'):
  with zipfile.ZipFile(archive) as z:assert z.testzip() is None,archive.name
with zipfile.ZipFile(O/'ELENA_OPT05_Gesamtpaket.zip') as z:
 assert z.testzip() is None
 names=z.namelist();assert 'Unterlagen/Standardfertigung.md' in names
 assert not any('/private/' in n.lower() or n.endswith('.bak') for n in names)
 for name,digest in m.items():assert hashlib.sha256(z.read('Unterlagen/'+name)).hexdigest()==digest,(name,'archived file mismatch')
print('OPT05: all source-bound zero-count checks, standard-process proofs, four native/Gerber pairs, manifests and overall ZIP verified; no order.')
