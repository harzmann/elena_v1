"""Build native firmware configuration + model and run the complete current host suite."""
from pathlib import Path
import subprocess,sys,unittest,json,time,os
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'tmp/software_v10_tests';OUT.mkdir(parents=True,exist_ok=True)
native=OUT/'core.dll'
arduino=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV10/firmware/.pio/libdeps/zentrale_43b/ArduinoJson/src'
if not arduino.exists():arduino=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV09/firmware/.pio/libdeps/zentrale_43b/ArduinoJson/src'
for role in range(3):
    cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-shared','-O1','-target','x86_64-windows-gnu',f'-DNODE_ROLE={role}','-DLAB_TOUCH_V08=1','-DLAB_DUPLEX_V09=1','-I',str(ROOT/'tests/config_stubs'),'-I',str(ROOT/'firmware/include'),'-I',str(arduino),str(ROOT/'tests/native_config10.cpp'),'-o',str(OUT/f'config-{role}.dll')]
    result=subprocess.run(cmd,cwd=Path(sys.executable).parent,capture_output=True,text=True);(OUT/f'config-build-{role}.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:print(result.stderr);raise SystemExit(result.returncode)
cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-shared','-O2','-target','x86_64-windows-gnu','-I',str(ROOT/'firmware/include'),str(ROOT/'tests/native_core.cpp'),'-o',str(native)]
result=subprocess.run(cmd,cwd=Path(sys.executable).parent,capture_output=True,text=True);(OUT/'native-build.log').write_text(result.stdout+result.stderr,encoding='utf-8')
if result.returncode:print(result.stderr);raise SystemExit(result.returncode)
os.environ['NOTRUF_NATIVE_DLL']=str(native);os.environ['NOTRUF_CONFIG_DLL_DIR']=str(OUT);sys.path.insert(0,str(ROOT/'tests'));sys.path.insert(0,str(ROOT/'pc'))
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');start=time.monotonic()
with (OUT/'tests.log').open('w',encoding='utf-8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report={'date':'2026-12-14','tests':result.testsRun,'failures':[(str(t),error) for t,error in result.failures],'errors':[(str(t),error) for t,error in result.errors],'seconds':round(time.monotonic()-start,2),'success':result.wasSuccessful(),'scope':'Actual C++ configuration/legacy migration with fake NVS, IP policy, Pico model, telemetry encoder, receipt parsing and previous SIP/RTP/media host tests. No physical Wi-Fi/TLS/flash tests.'}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print((OUT/'tests.log').read_text(encoding='utf-8'));print(json.dumps(report,ensure_ascii=False));sys.exit(0 if result.wasSuccessful() else 1)
