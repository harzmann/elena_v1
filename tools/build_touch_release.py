"""Build the exact 4.3B/1.32 touch roles and self-contained Windows V0.8 tool."""
from pathlib import Path
import argparse,subprocess,sys,shutil,json,hashlib,os
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v08';OUT.mkdir(parents=True,exist_ok=True)
TEMP=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV08';BUILD=TEMP/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
ROLES={'zentrale':('zentrale_43b',16,'ESP32-S3-Touch-LCD-4.3B'),'fahrkorb':('fahrkorb_132',8,'ESP32-S3-Touch-AMOLED-1.32'),'maschinenraum':('maschinenraum_132',8,'ESP32-S3-Touch-AMOLED-1.32')}
p=argparse.ArgumentParser();p.add_argument('--skip-firmware',action='store_true');p.add_argument('--skip-exe',action='store_true');a=p.parse_args()
if not a.skip_firmware:
    for folder in ('src','include','boards'):shutil.copytree(ROOT/'firmware'/folder,BUILD/folder,dirs_exist_ok=True)
    for name in ('platformio.ini','partitions.csv'):shutil.copy2(ROOT/'firmware'/name,BUILD/name)
    with (OUT/'Firmware_Build.log').open('w',encoding='utf-8') as stream:r=subprocess.run([sys.executable,'-m','platformio','run','--project-dir',str(BUILD)],cwd=TEMP,stdout=stream,stderr=subprocess.STDOUT)
    if r.returncode:print((OUT/'Firmware_Build.log').read_text(encoding='utf-8')[-8000:]);sys.exit(r.returncode)
elif not (OUT/'Firmware_Build.log').exists() and (ROOT/'tmp/touch_v08_build.log').exists():shutil.copy2(ROOT/'tmp/touch_v08_build.log',OUT/'Firmware_Build.log')
firmware=OUT/'firmware';manifest={}
for role,(env,size,model) in ROLES.items():
    base=BUILD/'.pio/build'/env;dest=firmware/role;dest.mkdir(parents=True,exist_ok=True)
    for name in ('firmware.bin','firmware.elf','bootloader.bin','partitions.bin'):shutil.copy2(base/name,dest/name)
    for name in ('firmware.bin','bootloader.bin'):
        header=(dest/name).read_bytes()[:24];assert header[0]==0xe9 and header[3]>>4==(4 if size==16 else 3),(role,name,header.hex())
    manifest[role]={'board':model,'flash_mb':size,'environment':env,'offsets':{'bootloader.bin':'0x0','partitions.bin':'0x8000','firmware.bin':'0x10000'}}
(OUT/'Boardprofile.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
for src,dest in [('README.md','README.md'),('docs/SOFTWARE_V08.md','Technische_Dokumentation.md'),('docs/THIRD_PARTY_V08.md','Drittanbieter.md')]:
    if (ROOT/src).exists():shutil.copy2(ROOT/src,OUT/dest)
report=ROOT/'tmp/software_v08_tests/report.json'
if report.exists():
    data=json.loads(report.read_text(encoding='utf-8'));assert data['success'];shutil.copy2(report,OUT/'Testbericht.json');shutil.copy2(report.with_name('tests.log'),OUT/'Testprotokoll.txt')
if not a.skip_exe:
    log=TEMP/'pyinstaller.log'
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name','NotrufLabor','--paths',str(ROOT/'pc'),'--distpath',str(TEMP/'dist'),'--workpath',str(TEMP/'work'),'--specpath',str(TEMP),'--collect-all','esptool','--collect-all','_sounddevice_data','--hidden-import','serial.tools.list_ports_windows','--add-data',str(firmware)+';firmware_bins',str(ROOT/'pc/launch.py')]
    with log.open('w',encoding='utf-8') as stream:r=subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT)
    if r.returncode:print(log.read_text(encoding='utf-8')[-8000:]);sys.exit(r.returncode)
    shutil.copytree(TEMP/'dist/NotrufLabor',OUT/'NotrufLabor',dirs_exist_ok=True);shutil.copy2(log,OUT/'Windows_Build.log')
    exe=OUT/'NotrufLabor/NotrufLabor.exe'
    for args,dest in [(['--smoke-gui'],'GUI_Starttest.json'),(['--headless','--duration','1','--sip-port','0','--rtp-port','0'],'EXE_Loopbacktest.json')]:
        path=OUT/dest;r=subprocess.run([str(exe),*args,'--report',str(path)],timeout=45);assert r.returncode==0 and path.exists();result=json.loads(path.read_text(encoding='utf-8'));assert not result.get('errors')
if a.skip_exe and (OUT/'NotrufLabor/_internal').exists():
    shutil.copytree(firmware,OUT/'NotrufLabor/_internal/firmware_bins',dirs_exist_ok=True)
files={f.relative_to(OUT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in firmware.rglob('*') if f.is_file()}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print(json.dumps({'output':str(OUT),'roles':manifest,'firmware_files':len(files)},ensure_ascii=False))
