from pathlib import Path
import subprocess, sys, os, unittest, json, time
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'tmp/internet_v11';OUT.mkdir(parents=True,exist_ok=True)
native=OUT/'sip11.dll'
cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-shared','-O1','-target','x86_64-windows-gnu','-I',str(ROOT/'firmware/include'),str(ROOT/'tests/native_sip11.cpp'),'-o',str(native)]
r=subprocess.run(cmd,cwd=Path(sys.executable).parent,capture_output=True,text=True)
(OUT/'sip-build.log').write_text(r.stdout+r.stderr,encoding='utf-8')
if r.returncode:print(r.stderr);raise SystemExit(r.returncode)
os.environ['NOTRUF_SIP11_DLL']=str(native);sys.path.insert(0,str(ROOT/'tests'))
suite=unittest.defaultTestLoader.loadTestsFromName('test_sip_account_v11');start=time.monotonic()
with (OUT/'sip-tests.log').open('w',encoding='utf-8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report={'tests':result.testsRun,'success':result.wasSuccessful(),'seconds':round(time.monotonic()-start,2)}
(OUT/'sip-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print((OUT/'sip-tests.log').read_text(encoding='utf-8'));raise SystemExit(0 if result.wasSuccessful() else 1)
