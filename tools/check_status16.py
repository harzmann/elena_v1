"""Check real portable display decisions without placing a call."""
from pathlib import Path
import os,subprocess,sys,json,hashlib
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/software_v11_statusanzeige/Pruefungen';OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufStatus16Tests';LOCAL.mkdir(exist_ok=True)
exe=LOCAL/'status16.exe';source=ROOT/'tests/native_status16.cpp'
cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-O1','-target','x86_64-windows-gnu','-I',str(ROOT/'firmware/include'),str(source),'-o',str(exe)]
result=subprocess.run(cmd,cwd=Path(sys.executable).parent,capture_output=True,text=True)
assert result.returncode==0,result.stderr
run=subprocess.run([str(exe)],capture_output=True,text=True);assert run.returncode==0,run.stdout+run.stderr
proof=json.loads(run.stdout);assert proof['checks']==30 and proof['success']
proof.update(scope='Actual C++ decision helpers: fresh telemetry acknowledgements, network/error priority, call origin and simulator hold states. No live emergency call.',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
(OUT/'Statusentscheidungen.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(proof,ensure_ascii=False))
