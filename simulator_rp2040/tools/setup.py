"""Fetch pinned dependencies into the task cache; never modifies Tiny DLTNG."""
from pathlib import Path
import os,subprocess,json,shutil
ROOT=Path(__file__).resolve().parents[1]
lock=json.loads((ROOT/'dependencies.lock.json').read_text())
cache=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim';cache.mkdir(parents=True,exist_ok=True)
def run(*a,cwd=None):subprocess.run(a,cwd=cwd,check=True)
def revision(p):return subprocess.check_output(['git','-c','safe.directory=*','rev-parse','HEAD'],cwd=p,text=True).strip()
for tool in ('git','cmake','ninja','arm-none-eabi-gcc'):
 if not shutil.which(tool):raise SystemExit('Install required tool first: '+tool)
sdk=cache/'pico-sdk'
if not sdk.exists():run('git','clone','--branch',lock['pico-sdk']['tag'],'--depth','1',lock['pico-sdk']['repository'],str(sdk))
if revision(sdk)!=lock['pico-sdk']['revision']:raise SystemExit('SDK cache has another revision; use a separate SDK cache.')
run('git','-c','safe.directory=*','submodule','update','--init','--depth','1','lib/tinyusb','lib/cyw43-driver','lib/lwip','lib/mbedtls',cwd=sdk)
if revision(sdk/'lib/tinyusb')!=lock['tinyusb']['revision']:raise SystemExit('TinyUSB revision mismatch')
fat=ROOT/'vendor/fatfs'
if not fat.exists():
 fat.parent.mkdir(exist_ok=True);run('git','clone',lock['fatfs']['repository'],str(fat));run('git','-c','safe.directory=*','checkout',lock['fatfs']['revision'],cwd=fat)
# The release vendors FatFs without .git. Verify its files against a manifest.
manifest=ROOT/'vendor/fatfs-sha256.json'
if manifest.exists():
 import hashlib
 hashes=json.loads(manifest.read_text())
 for name,value in hashes.items():
  p=fat/name
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=value:raise SystemExit('Vendored dependency differs: '+name)
elif revision(fat)!=lock['fatfs']['revision']:raise SystemExit('FatFs revision mismatch')
print('Pinned SDK, TinyUSB and FatFs ready. Run python tools/build.py')
