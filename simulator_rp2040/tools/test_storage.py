"""Exercise the actual FatFs/storage service and MSC callbacks on a RAM-backed card."""
from pathlib import Path
import os,subprocess,sys,json,concurrent.futures,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_pico2w_v16'
CACHE=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim/storage_tests';CACHE.mkdir(exist_ok=True,parents=True)
FF=ROOT/'vendor/fatfs/FatFs_SPI/ff15/source';logs=[]
inputs=list((ROOT/'src').glob('*'))+list((ROOT/'tests/mocks').rglob('*.h'))+[ROOT/'tests/storage_tests.cpp',ROOT/'tests/network_worker_mock.cpp']+[FF/name for name in ['ff.c','ff.h','ffconf.h','ffsystem.c','ffunicode.c','diskio.h']]
source_hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs if p.is_file()}
def compile_c(name):
 obj=CACHE/(name+'.o');r=subprocess.run([sys.executable,'-m','ziglang','cc','-std=c11','-O2','-I',str(FF),'-c',str(FF/name),'-o',str(obj)],capture_output=True,text=True,cwd=Path(sys.executable).parent)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return obj,r.stdout+r.stderr
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_c,['ff.c','ffsystem.c','ffunicode.c']))
sources=[ROOT/'tests/storage_tests.cpp',ROOT/'src/storage_service.cpp',ROOT/'src/usb_msc.cpp',ROOT/'src/fatfs_clock.cpp',ROOT/'src/elena_storage.cpp',ROOT/'tests/network_worker_mock.cpp']
exe=CACHE/'storage_tests.exe'
cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-O2','-DSIM_PICO2W_LCD=1','-I',str(ROOT/'tests/mocks'),'-I',str(ROOT/'src'),'-I',str(FF)]+list(map(str,sources))+[str(p) for p,_ in objects]+['-o',str(exe)]
r=subprocess.run(cmd,capture_output=True,text=True,cwd=Path(sys.executable).parent);(OUT/'Storage_Hostbuild.log').write_text(r.stdout+r.stderr+''.join(log for _,log in objects),encoding='utf-8')
if r.returncode:print(r.stdout+r.stderr);sys.exit(r.returncode)
results=[]
for case in ['normal','same','recover','replace','network','persons','full','unformatted','missing','writefail','hosterror']:
 r=subprocess.run([str(exe),case],capture_output=True,text=True);print(case+': '+r.stdout+r.stderr)
 results.append({'scenario':case,'success':r.returncode==0,'output':r.stdout+r.stderr})
assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in source_hashes.items()),'Source changed during storage tests'
report={'success':all(r['success'] for r in results),'cases':results,'scope':'Actual FatFs C code + actual storage service + actual MSC callbacks, mocked RAM block device; no physical USB bus or SD hardware','hardware_tested':False,'sources':source_hashes}
(OUT/'Storage_Testbericht.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
sys.exit(0 if report['success'] else 1)
