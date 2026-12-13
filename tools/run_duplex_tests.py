"""Compile shared protocol/UI decisions and run Windows loopback + touch tests."""
from pathlib import Path
import subprocess,sys,unittest,json,time,os
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'tmp/software_v09_tests';OUT.mkdir(parents=True,exist_ok=True)
native=OUT/'core.dll'
result=subprocess.run([sys.executable,'-m','ziglang','c++','-std=c++17','-shared','-O2','-target','x86_64-windows-gnu','-I',str(ROOT/'firmware/include'),str(ROOT/'tests/native_core.cpp'),'-o',str(native)],cwd=str(Path(sys.executable).parent),capture_output=True,text=True)
(OUT/'native-build.log').write_text(result.stdout+result.stderr,encoding='utf-8')
if result.returncode:print(result.stderr);sys.exit(result.returncode)
os.environ['NOTRUF_NATIVE_DLL']=str(native);sys.path.insert(0,str(ROOT/'tests'));sys.path.insert(0,str(ROOT/'pc'))
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');start=time.monotonic()
with (OUT/'tests.log').open('w',encoding='utf-8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report={'date':'2026-12-12','tests':result.testsRun,'failures':[(str(t),error) for t,error in result.failures],'errors':[(str(t),error) for t,error in result.errors],'seconds':round(time.monotonic()-start,2),'success':result.wasSuccessful(),'scope':'Shared C++ P100/SIP/media policy/mix-minus/wire protocol + Windows PC simulator. No full firmware/peripheral or acoustic emulation.'}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print((OUT/'tests.log').read_text(encoding='utf-8'));print(json.dumps(report,ensure_ascii=False));sys.exit(0 if result.wasSuccessful() else 1)
