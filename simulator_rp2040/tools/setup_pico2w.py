"""Prepare pinned SDK and official Windows picotool for the Pico 2 W build."""
from pathlib import Path
import os,subprocess,sys,json,hashlib,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(ROOT/'tools/setup.py')],check=True)
cache=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim'
info=json.loads((ROOT/'dependencies.lock.json').read_text())['picotool-windows']
archive=cache/'picotool.zip'
if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest()!=info['sha256']:
 urllib.request.urlretrieve(info['url'],archive)
if hashlib.sha256(archive.read_bytes()).hexdigest()!=info['sha256']:raise SystemExit('picotool archive SHA256 mismatch')
with zipfile.ZipFile(archive) as z:z.extractall(cache/'picotool-2.2.0-a4')
tool=cache/'picotool-2.2.0-a4/picotool/picotool.exe'
subprocess.run([str(tool),'version'],check=True)

info=json.loads((ROOT/'dependencies.lock.json').read_text())['sdk-tools-windows']
archive=cache/'pico-sdk-tools-2.2.0-x64-win.zip'
if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest()!=info['sha256']:
 urllib.request.urlretrieve(info['url'],archive)
if hashlib.sha256(archive.read_bytes()).hexdigest()!=info['sha256']:raise SystemExit('SDK tools SHA256 mismatch')
with zipfile.ZipFile(archive) as z:z.extractall(cache/'sdk-tools-2.2.0')
subprocess.run([str(cache/'sdk-tools-2.2.0/pioasm/pioasm.exe'),'--version'],check=True)
print('Pico 2 W dependencies ready. Run python tools/build_pico2w.py')
