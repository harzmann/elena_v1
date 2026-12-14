"""Run actual portable firmware config/HTTP/journal code on the Windows host."""
from pathlib import Path
import json
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_pico2w_v15'
OUT.mkdir(parents=True,exist_ok=True)
cache=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim/network-tests'
cache.mkdir(parents=True,exist_ok=True)
exe=cache/'network_tests.exe'
cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-O2','-Wall','-Wextra','-I',str(ROOT/'src'),str(ROOT/'tests/network_tests.cpp'),'-o',str(exe)]
r=subprocess.run(cmd,capture_output=True,text=True,cwd=Path(sys.executable).parent)
(OUT/'Netzwerk_Hostbuild.log').write_text(r.stdout+r.stderr,encoding='utf-8')
if r.returncode:print(r.stderr);raise SystemExit(r.returncode)
r=subprocess.run([str(exe),str(OUT/'Netzwerk_Beispiel.json')],capture_output=True,text=True)
report={'success':r.returncode==0,'output':r.stdout+r.stderr,'scope':'Actual firmware configuration, receipt parser and persistent queue; simulated torn writes/reboot. No physical Wi-Fi/TLS/SD test.','hardware_tested':False}
(OUT/'Netzwerk_Testbericht.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(r.stdout+r.stderr)
if r.returncode:raise SystemExit(r.returncode)
sample=json.loads((OUT/'Netzwerk_Beispiel.json').read_text(encoding='utf-8'))
assert sample['metrics']['position_mm']==4250 and sample['metrics']['speed_mm_s']==-750
assert sample['quality']=='simulated' and sample['source']=='simulator'
