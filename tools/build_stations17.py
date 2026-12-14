"""Build both QSPI stations with stock SDK in a separate build directory.

Do not reset or replace the central's customised RGB SDK.
"""
from pathlib import Path
import os,shutil,subprocess,sys,json,hashlib
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_sprechstellen'
OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufStationsBuildV117';BUILD=LOCAL/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
for name in ['include','src','boards']:shutil.copytree(ROOT/'firmware'/name,BUILD/name,dirs_exist_ok=True)
shutil.copy2(ROOT/'firmware/partitions.csv',BUILD/'partitions.csv')
config=(ROOT/'firmware/platformio.ini').read_text(encoding='utf-8')
config=config.replace('core_dir = ${sysenv.USERPROFILE}/.codex/tmp/notruf-v115-display/.platformio','core_dir = ${sysenv.USERPROFILE}/.codex/tmp/notruf-pio-v09')
(BUILD/'platformio.ini').write_text(config,encoding='utf-8')
env=os.environ.copy();env['PYTHONIOENCODING']='utf-8';env['PYTHONUNBUFFERED']='1';env['PLATFORMIO_CORE_DIR']=str(Path.home()/'.codex/tmp/notruf-pio-v09')
with (OUT/'Firmware_Build.log').open('w',encoding='utf-8') as log:
    result=subprocess.run([sys.executable,'-m','platformio','run','--project-dir',str(BUILD),'-e','fahrkorb_132','-e','maschinenraum_132'],cwd=LOCAL,env=env,stdout=log,stderr=subprocess.STDOUT)
if result.returncode:
    print((OUT/'Firmware_Build.log').read_text(encoding='utf-8',errors='replace')[-6000:]);raise SystemExit(result.returncode)
for target,role in [('fahrkorb_132','fahrkorb'),('maschinenraum_132','maschinenraum')]:
    dest=OUT/'firmware'/role;dest.mkdir(parents=True,exist_ok=True)
    for name in ['bootloader.bin','partitions.bin','firmware.bin']:shutil.copy2(BUILD/'.pio/build'/target/name,dest/name)
    assert (dest/'bootloader.bin').read_bytes()[2]==2
    assert (dest/'firmware.bin').read_bytes()[3]>>4==3
proof={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'firmware').rglob('*.bin')}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
print('Both station roles built; central image unchanged')
