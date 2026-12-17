"""Run the actual deterministic passenger world and collective controller."""
from pathlib import Path
import os,subprocess,sys,json,time
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('LIFT_RELEASE_DIR',str(ROOT.parent/'output/aufzugssimulator_pico2w_v16')))
OUT.mkdir(parents=True,exist_ok=True)
cache=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim/hosttests';cache.mkdir(parents=True,exist_ok=True)
exe=cache/'people_tests.exe';start=time.monotonic()
r=subprocess.run([sys.executable,'-m','ziglang','c++','-std=c++17','-O2','-Wall','-Wextra','-I',str(ROOT/'src'),str(ROOT/'tests/people_tests.cpp'),'-o',str(exe)],capture_output=True,text=True,cwd=Path(sys.executable).parent)
(OUT/'Personen_Hostbuild.log').write_text(r.stdout+r.stderr,encoding='utf-8')
if r.returncode:print(r.stderr);raise SystemExit(r.returncode)
r=subprocess.run([str(exe),str(OUT)],capture_output=True,text=True)
print(r.stdout+r.stderr);(OUT/'Personen_Tests.log').write_text(r.stdout+r.stderr,encoding='utf-8')
(OUT/'Personen_Testbericht.json').write_text(json.dumps({'success':r.returncode==0,'seconds':round(time.monotonic()-start,2),'checks':r.stdout.splitlines(),'hardware_tested':False,'scope':'Actual C++ person pool, button-only dispatcher, capacity, doors, lifecycle, DST and three 24h runs'},indent=2),encoding='utf-8')
raise SystemExit(r.returncode)
