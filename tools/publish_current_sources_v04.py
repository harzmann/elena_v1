"""Publish current ELENA sources; exclude private deployment/runtime material.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import os,shutil,json
R=Path(__file__).resolve().parents[1]
from provenance_gate import require_provenance
require_provenance(R, "publish")
P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1')
SKIP={'node_modules','__pycache__','.pytest_cache','.ruff_cache','.venv','.pio','.git','runtime','reports','releases','test-results','dist','build','_internal'}
def copy_file(source,target):
 # Preserve hidden Windows file attributes and support interrupted reruns.
 if target.is_file():
  if source.read_bytes()==target.read_bytes():return
  with source.open('rb') as src,target.open('r+b') as dst:
   shutil.copyfileobj(src,dst);dst.truncate()
  shutil.copystat(source,target)
 else:shutil.copy2(source,target)

def copy_tree(source,target,web=False):
 count=0
 for folder,dirs,files in os.walk(source):
  dirs[:]=[d for d in dirs if d not in SKIP and not d.startswith('build') and not d.endswith('.egg-info') and not(web and d=='fleeton')]
  for name in files:
   path=Path(folder)/name;rel=path.relative_to(source)
   if name.startswith('.env') or path.suffix.lower() in {'.pyc','.elf','.bin','.exe','.db','.key','.pfx','.p12','.tsbuildinfo'}:continue
   if web and ('docs' in rel.parts or name=='README.md'):continue
   out=target/rel;out.parent.mkdir(parents=True,exist_ok=True)
   copy_file(path,out);count+=1
 return count
counts={}
for name in ['firmware','pc','tests','simulator_rp2040']:
 # The existing pinned FatFs vendor is already published; do not copy SDK caches.
 if name=='simulator_rp2040':
  counts[name]=0
  for child in (R/name).iterdir():
   if child.is_dir() and child.name in ['src','tools','docs','tests','licenses','assets']:counts[name]+=copy_tree(child,P/name/child.name)
   elif child.is_file() and child.name in ['README.md','CHANGELOG.md','CMakeLists.txt','dependencies.lock.json']:copy_file(child,P/name/child.name);counts[name]+=1
 else:counts[name]=copy_tree(R/name,P/name)
counts['webzentrale']=copy_tree(R/'webzentrale',P/'webzentrale',web=True)
counts['build_support']=copy_tree(R/'build_support',P/'build_support')
copy_file(R/'build_identity.json',P/'build_identity.json')
for name in ['provenance_gate.py','verify_build_artifacts.py','build_firmware_v11.py','build_windows_v11.py','build_web.py']:
 copy_file(R/'tools'/name,P/'tools'/name)
for name in ['SCHNITTSTELLEN.md','PICO_ANBINDUNG.md']:
 target=P/'webzentrale/docs'/name;target.parent.mkdir(parents=True,exist_ok=True);copy_file(R/'webzentrale/docs'/name,target)
archive='Aufzugssimulator_Pico2W_ELENA_V1_5_komplett.zip';copy_file(R/'output'/archive,P/'output'/archive)
for name in ['README.md','README.en.md','CHANGELOG.md']:
 if (R/name).exists():copy_file(R/name,P/name)
print(json.dumps(counts))

for f in (R/"webzentrale/docs/publication").glob("*.md"):
 target=P/"webzentrale"/("README.md" if f.name=="README.md" else "docs/"+f.name);target.parent.mkdir(parents=True,exist_ok=True);copy_file(f,target)
