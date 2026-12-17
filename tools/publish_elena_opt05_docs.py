"""One-time publication of the checked Standard JLCPCB and Premium CAD documents.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Explicit documentation scope only; Git commit/push is performed separately.
"""
from pathlib import Path
import ast,hashlib,shutil,subprocess,re,json
from provenance_gate import require_provenance
R=Path(__file__).resolve().parents[1]
P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1')
require_provenance(R,'publish')
require_provenance(P,'publish')
assert not subprocess.check_output(['git','-C',str(P),'status','--porcelain']), 'Publication checkout has existing changes'
old={n:(P/n).read_bytes() for n in ['README.md','README.en.md','CHANGELOG.md','.gitignore']}
release_title='## 2026-12-17 – Standard JLCPCB OPT-05 und Premium-Unterlagen'
assert release_title not in old['CHANGELOG.md'].decode('utf-8-sig'), 'This release is already published; do not rerun this one-time helper'
selected=set()
def tree(rel):
 for q in (R/rel).rglob('*'):
  if q.is_file():selected.add(q.relative_to(R))
for folder in ['hardware/elena_kosten_v05','output/elena_kosten_v05','hardware/elena_prototyp_v04/KiCad']:
 tree(folder)
# COP-E Premium uses SMT-04. Include the project and every shared local library.
base=R/'hardware/elena_smt_v04/KiCad'
for q in base.iterdir():
 if q.is_dir() and (q.name=='E' or q.name.endswith('.pretty')):tree(q.relative_to(R))
 elif q.is_file() and q.suffix=='.kicad_sym':selected.add(q.relative_to(R))
for folder in ['Zentrale','COP-XE','4G-LTE']:
 base=Path('output/elena_prototyp_v04')/folder
 for kind in ['Layout','Stromlaufplan']:
  selected.add(base/f'ELENA_{folder}_{kind}_A3_PROTO04.pdf')
 selected.update(base/n for n in ['Updated_ERC.json','Updated_DRC.json','Fertigungsdaten/Export_Audit.json'])
 selected.add(base/f'ELENA_{folder}_Stromlaufplan_A3_PROTO04_Audit.json')
for kind in ['Layout','Stromlaufplan']:
 selected.add(Path('output/elena_smt_v04/SMT4_PDF')/f'ELENA_COP-E_{kind}_A3_SMT04.pdf')
selected.add(Path('output/elena_smt_v04/SMT4_Release/Pruefuebersicht.json'))
# Export templates are dynamically loaded; other local tool dependencies use AST imports.
tools=set(q.name for q in (R/'tools').glob('*elena_opt05*.py'))
tools.update(['export_elena_smt04_manufacturing.py','export_elena_smt04_assembly.py','export_elena_smt04_stackup.py','export_elena_smt04_layout_pdf.py','export_elena_smt04_schematic_pdf.py'])
queue=list(tools)
while queue:
 name=queue.pop();t=ast.parse((R/'tools'/name).read_text(encoding='utf-8-sig'))
 for node in ast.walk(t):
  modules=[node.module] if isinstance(node,ast.ImportFrom) and node.module else [a.name for a in node.names] if isinstance(node,ast.Import) else []
  for module in modules:
   dep=module.split('.')[0]+'.py'
   if (R/'tools'/dep).is_file() and dep not in tools:tools.add(dep);queue.append(dep)
selected.update(Path('tools')/name for name in tools)
# Publication configuration and provenance tools already installed in P are preserved.
assert 'provenance_gate.py' in tools
selected.discard(Path('tools/provenance_gate.py'))
for rel in selected:
 assert (R/rel).is_file(),rel
 assert not any(x in ['.git','private','__pycache__'] for x in rel.parts),rel
 assert (R/rel).stat().st_size<95*1024*1024,rel
 assert (R/rel).suffix not in ['.kicad_prl','.lck','.bak','.pyc'],rel
for name,data in old.items():assert (P/name).read_bytes()==data, 'Publication file changed concurrently: '+name
for rel in sorted(selected):
 out=P/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/rel,out)
for name,start,end,overview in [('README.md','## ELENA Zentrale','## Pico Fahrstuhlsimulator','## Platinenvarianten:'),('README.en.md','## ELENA central unit','## Pico elevator simulator','## PCB variants:')]:
 src=(R/name).read_text(encoding='utf-8-sig');dst=old[name].decode('utf-8-sig');a=src.index(start);z=src.index(end,a);x=dst.index(start);y=dst.index(end,x)
 dst=dst[:x]+src[a:z]+dst[y:]
 a=src.index(overview);z=src.index('## ',a+3);block=src[a:z]
 at=dst.index('## ');dst=dst[:at]+block+dst[at:]
 (P/name).write_text(dst,encoding='utf-8')
source_log=(R/'CHANGELOG.md').read_text(encoding='utf-8-sig');start=source_log.index(release_title);stop=source_log.find('\n## ',start+3);entry=source_log[start:] if stop<0 else source_log[start:stop]+'\n';ch=old['CHANGELOG.md'].decode('utf-8-sig');at=ch.index('## ');(P/'CHANGELOG.md').write_text(ch[:at]+entry+ch[at:],encoding='utf-8')
ignore=old['.gitignore'].decode('utf-8-sig');ignore+='\n# Checked Standard JLCPCB fabrication archives linked in README\n!output/elena_kosten_v05/*.zip\n!output/elena_kosten_v05/**/*.zip\n';(P/'.gitignore').write_text(ignore,encoding='utf-8')
attributes=P/'.gitattributes'
attr=attributes.read_text(encoding='utf-8-sig')+'\n# Preserve exact bytes of hash-bound CAD and manufacturing dossiers\n'
for prefix in ['hardware/elena_kosten_v05','hardware/elena_prototyp_v04','hardware/elena_smt_v04','output/elena_kosten_v05','output/elena_prototyp_v04','output/elena_smt_v04']:attr+=prefix+'/** -text !eol\n'
attributes.write_text(attr,encoding='utf-8')
# The final package contains source-bound CAD checks and complete file manifests.
subprocess.run(['python',str(P/'tools/verify_elena_opt05_bundle.py')],check=True,cwd=P)
for name in ['README.md','README.en.md']:
 text=(P/name).read_text(encoding='utf-8');missing=[]
 for link in re.findall(r'\]\(([^)]+)\)',text):
  if re.match(r'[A-Za-z]+://|#',link):continue
  target=link.split('?')[0].split('#')[0]
  if not (P/target).exists():missing.append(target)
 assert not missing,(name,'Missing published README targets',missing)
 print(name,'all local document links resolve')
print(json.dumps(dict(copied_files=len(selected),hardware_tools=len(tools),firmware_modified=False,web_modified=False,pc_software_modified=False,ordered=False),indent=2))
