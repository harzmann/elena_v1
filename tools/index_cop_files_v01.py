"""Index current deliverable working files after validation; Git manifest is separate."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v01';p=O/'Paketindex.json';old=json.loads(p.read_text(encoding='utf-8'));old['hash_scope']='Arbeitsdateien vor eventueller Git-Textnormalisierung; kanonische Repository-Hashes siehe PUBLICATION_MANIFEST.json im Repository.';old['files']=[{'file':str(x.relative_to(O)).replace('\\','/'),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in sorted(O.rglob('*')) if x.is_file() and x.name!='Paketindex.json'];p.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf-8');print('Indexed',len(old['files']),'deliverables')
