"""Build Pico 2 W/ST7789 (or check legacy Pico) using SDK-generated, official UF2."""
from pathlib import Path
import os,sys,subprocess,hashlib,json,shutil,struct,argparse
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--board',choices=['pico2_w','pico'],default='pico2_w');a=p.parse_args()
OUT=(ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_pico2w_v16') if a.board=='pico2_w' else ROOT.parent/'tmp/pico2w_port/legacy_build'
OUT.mkdir(exist_ok=True,parents=True)
if a.board=='pico2_w':
 if os.environ.get('ELENA_BUILD_ENTRY')!='1':raise SystemExit('Use python tools/build_firmware_v11.py --pico2w from the workspace root')
cache=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim';sdk=cache/'pico-sdk';tool_dir=cache/'picotool-2.2.0-a4/picotool'
if not (tool_dir/'picotool.exe').exists():raise SystemExit('Run python tools/setup_pico2w.py first')
lock=json.loads((ROOT/'dependencies.lock.json').read_text())
def rev(path):return subprocess.check_output(['git','-c','safe.directory=*','rev-parse','HEAD'],cwd=path,text=True).strip()
assert rev(sdk)==lock['pico-sdk']['revision'];assert rev(sdk/'lib/tinyusb')==lock['tinyusb']['revision']
if a.board=='pico2_w':
 for module in ('cyw43-driver','lwip','mbedtls'):assert rev(sdk/'lib'/module)==lock[module]['revision']
for name,value in json.loads((ROOT/'vendor/fatfs-sha256.json').read_text()).items():assert hashlib.sha256((ROOT/'vendor/fatfs'/name).read_bytes()).hexdigest()==value,name
build=cache/('build-'+a.board+'-'+hashlib.sha256(str(ROOT).lower().encode()).hexdigest()[:8]);env=dict(os.environ,PICO_SDK_PATH=str(sdk))
identity_options=[]
if a.board=='pico2_w':
 sys.path.insert(0,str(ROOT.parent))
 from build_support.binary_identity import identity,wrapped,verify
 for filename,target in [('Aufzug-Konfiguration.exe','pico-config-windows'),('Aufzug-RTCSync.exe','pico-rtcsync-windows')]:verify(ROOT.parent,'windows',OUT/filename,target)
 identity_file=cache/'pico-firmware-identity.cpp'
 record=wrapped(identity(ROOT.parent,'firmware','pico2_w'))
 identity_file.write_text('extern "C" { extern const char elena_pico_build_identity[] __attribute__((used)) = '+json.dumps(record)+'; }\n',encoding='utf-8')
 identity_options=['-DELENA_IDENTITY_SOURCE='+str(identity_file)]
log=OUT/'Firmwarebuild.log';log.write_text('',encoding='utf-8')
def run(cmd):
 r=subprocess.run(list(map(str,cmd)),env=env,capture_output=True,text=True,cwd=cache)
 with log.open('a',encoding='utf-8') as f:f.write(' '.join(map(str,cmd))+'\n'+r.stdout+r.stderr)
 if r.returncode:
  lines=(r.stdout+r.stderr).splitlines();errors=[line for line in lines if any(s in line for s in ['error:','CMake Error','undefined reference','ninja:'])]
  print('\n'.join(errors or lines[-15:]));print('Full build log:',log);sys.exit(r.returncode)
 return r.stdout
run(['cmake','-S',ROOT,'-B',build,'-G','Ninja','-DPICO_BOARD='+a.board,'-DPICO_NO_PICOTOOL=0','-Dpicotool_DIR='+str(tool_dir),'-DCMAKE_BUILD_TYPE=Release','-Dpioasm_DIR='+str(cache/'sdk-tools-2.2.0/pioasm')]+identity_options)
run(['cmake','--build',build,'-j','6'])
stem='aufzug_sim_pico2_w' if a.board=='pico2_w' else 'aufzug_sim_rp2040'
for ext in ['elf','bin','uf2']:shutil.copy2(build/('aufzug_sim.'+ext),OUT/(stem+'.'+ext))
info=run([tool_dir/'picotool.exe','info','-a',OUT/(stem+'.uf2')]);(OUT/'Picotool_Info.txt').write_text(info,encoding='utf-8')
uf=(OUT/(stem+'.uf2')).read_bytes();assert len(uf)%512==0
families=set()
for i in range(len(uf)//512):
 b=uf[i*512:(i+1)*512];h=struct.unpack('<8I',b[:32]);assert h[:2]==(0x0a324655,0x9e5d5157);assert struct.unpack('<I',b[508:])[0]==0x0ab16f30;families.add(h[7])
expected=0xe48bff59 if a.board=='pico2_w' else 0xe48bff56;assert expected in families
files=list((ROOT/'src').glob('*'))+[ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json']
report={'release':'1.6.0' if a.board=='pico2_w' else '1.4.0','board':a.board,'target':'RP2350 Arm Cortex-M33 / Pico 2 W / 4 MB / ST7789 240x240' if a.board=='pico2_w' else 'RP2040 / Pico H / SH1107','sdk':rev(sdk),'tinyusb':rev(sdk/'lib/tinyusb'),'fatfs':lock['fatfs']['revision'],'picotool':lock['picotool-windows'],'uf2_families':[hex(n) for n in sorted(families)],'uf2_blocks':len(uf)//512,'binary_bytes':(OUT/(stem+'.bin')).stat().st_size,'hardware_tested':False,'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in OUT.glob(stem+'.*')},'sources':{f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
(OUT/'Buildnachweis.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('Built',a.board,':',report['binary_bytes'],'bytes; UF2 family',hex(expected))
