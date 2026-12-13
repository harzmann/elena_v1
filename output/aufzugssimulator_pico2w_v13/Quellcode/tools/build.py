"""Build RP2040 binary with pinned Pico SDK 2.2.0, then package a family-tagged UF2."""
from pathlib import Path
import subprocess,os,sys,struct,json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_v01'
CACHE=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim'
SDK=CACHE/'pico-sdk'
lock=json.loads((ROOT/'dependencies.lock.json').read_text())
def rev(p):return subprocess.check_output(['git','-c','safe.directory=*','rev-parse','HEAD'],cwd=p,text=True).strip()
if rev(SDK)!=lock['pico-sdk']['revision'] or rev(SDK/'lib/tinyusb')!=lock['tinyusb']['revision']:raise SystemExit('Run tools/setup.py: dependency mismatch')
manifest=ROOT/'vendor/fatfs-sha256.json'
if manifest.exists():
 for name,value in json.loads(manifest.read_text()).items():
  p=ROOT/'vendor/fatfs'/name
  if hashlib.sha256(p.read_bytes()).hexdigest()!=value:raise SystemExit('FatFs differs: '+name)
elif rev(ROOT/'vendor/fatfs')!=lock['fatfs']['revision']:raise SystemExit('FatFs revision mismatch')
env=dict(os.environ,PICO_SDK_PATH=str(SDK))
BUILD=CACHE/('build-'+hashlib.sha256(str(ROOT).lower().encode()).hexdigest()[:8])
OUT.mkdir(parents=True,exist_ok=True)
def run(cmd):
 r=subprocess.run(cmd,env=env,capture_output=True,text=True)
 with (OUT/'Firmwarebuild.log').open('a',encoding='utf-8') as f:f.write(' '.join(map(str,cmd))+'\n'+r.stdout+r.stderr)
 if r.returncode:print(r.stdout+r.stderr);sys.exit(r.returncode)
(OUT/'Firmwarebuild.log').write_text('',encoding='utf-8')
run(['cmake','-S',str(ROOT),'-B',str(BUILD),'-G','Ninja','-DPICO_BOARD=pico','-DPICO_NO_PICOTOOL=1','-DCMAKE_BUILD_TYPE=Release'])
run(['cmake','--build',str(BUILD),'-j','6'])
for ext in ('bin','elf'):shutil.copy2(BUILD/f'aufzug_sim.{ext}',OUT/f'aufzug_sim_rp2040.{ext}')
binary=(OUT/'aufzug_sim_rp2040.bin').read_bytes()
n=(len(binary)+255)//256
with (OUT/'aufzug_sim_rp2040.uf2').open('wb') as f:
 for i in range(n):
  data=binary[i*256:(i+1)*256].ljust(256,b'\0')
  block=struct.pack('<8I',0x0a324655,0x9e5d5157,0x2000,0x10000000+i*256,256,i,n,0xe48bff56)+data+bytes(220)+struct.pack('<I',0x0ab16f30)
  assert len(block)==512;f.write(block)
source_files=list((ROOT/'src').glob('*'))+[ROOT/'CMakeLists.txt',ROOT/'dependencies.lock.json']
report={'target':'Raspberry Pi Pico H / RP2040 / 2MB','sdk':rev(SDK),'tinyusb':rev(SDK/'lib/tinyusb'),'fatfs':lock['fatfs']['revision'],'binary_bytes':len(binary),'uf2_blocks':n,'uf2_family':'0xe48bff56','hardware_tested':False,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('aufzug_sim_rp2040.*')},'sources':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},'compiler':subprocess.check_output(['arm-none-eabi-gcc','--version'],text=True).splitlines()[0]}
(OUT/'Buildnachweis.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('Firmware built:',len(binary),'bytes;',n,'UF2 blocks')
