"""Build all current touch roles locally; deliver flash images without flashing hardware."""
from pathlib import Path
import os,shutil,subprocess,sys,json,hashlib
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v10';OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV10';BUILD=LOCAL/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
for name in ('include','src','boards'):
    for source in (ROOT/'firmware'/name).rglob('*'):
        if source.is_file():
            dest=BUILD/source.relative_to(ROOT/'firmware');dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists() or dest.read_bytes()!=source.read_bytes():shutil.copy2(source,dest)
for name in ('platformio.ini','partitions.csv'):
    source=ROOT/'firmware'/name;dest=BUILD/name
    if not dest.exists() or dest.read_bytes()!=source.read_bytes():shutil.copy2(source,dest)
with (OUT/'Firmware_Build.log').open('w',encoding='utf-8') as log:
    result=subprocess.run([sys.executable,'-m','platformio','run','--project-dir',str(BUILD)],cwd=LOCAL,stdout=log,stderr=subprocess.STDOUT)
if result.returncode:
    print((OUT/'Firmware_Build.log').read_text(encoding='utf-8',errors='replace')[-7000:]);raise SystemExit(result.returncode)
for env,role in [('zentrale_43b','zentrale'),('fahrkorb_132','fahrkorb'),('maschinenraum_132','maschinenraum')]:
    dest=OUT/'firmware'/role;dest.mkdir(parents=True,exist_ok=True)
    for name in ('bootloader.bin','partitions.bin','firmware.bin'):shutil.copy2(BUILD/'.pio/build'/env/name,dest/name)
    assert (dest/'firmware.bin').read_bytes()[3]>>4==(4 if role=='zentrale' else 3)
files={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'firmware').rglob('*.bin')}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print('V0.10: all three roles built successfully')
