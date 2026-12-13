"""Build the actual portable firmware core as a Windows DLL and test interoperability."""
from pathlib import Path
import subprocess,sys,unittest,json,time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'tmp/software_v07_tests';OUT.mkdir(parents=True,exist_ok=True)
native=OUT/'core.dll'
sources=[ROOT/'tests/native_core.cpp',ROOT/'firmware/include/lab_core.h',ROOT/'firmware/include/sip_lite.h']
if not native.exists() or any(p.stat().st_mtime>native.stat().st_mtime for p in sources):
    result=subprocess.run([sys.executable,'-m','ziglang','c++','-std=c++17','-shared','-O2','-target','x86_64-windows-gnu','-I',str(ROOT/'firmware/include'),str(sources[0]),'-o',str(native)],cwd=str(Path(sys.executable).parent),capture_output=True,text=True)
    (OUT/'native-build.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:print(result.stderr);sys.exit(result.returncode)
sys.path.insert(0,str(ROOT/'tests'));sys.path.insert(0,str(ROOT/'pc'))
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_software.py')
start=time.monotonic()
with (OUT/'tests.log').open('w',encoding='utf-8') as stream:
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report={'date':'2026-12-12','tests':result.testsRun,'failures':[(str(t),error) for t,error in result.failures],'errors':[(str(t),error) for t,error in result.errors],'seconds':round(time.monotonic()-start,2),'success':result.wasSuccessful(),'scope':'Host C++ firmware core + Windows Python simulator over loopback. No ESP32 hardware or acoustic validation.'}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print((OUT/'tests.log').read_text(encoding='utf-8'));print(json.dumps(report,ensure_ascii=False));sys.exit(0 if result.wasSuccessful() else 1)
