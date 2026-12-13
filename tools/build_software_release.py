"""Build ESP32 images and a self-contained Windows folder. Does not flash devices."""
from pathlib import Path
import argparse,subprocess,sys,shutil,json,hashlib,os
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/software_v07';OUT.mkdir(parents=True,exist_ok=True)
TEMP=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV07';TEMP.mkdir(parents=True,exist_ok=True)
BUILD=TEMP/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
ROLES=('zentrale','fahrkorb','maschinenraum')
p=argparse.ArgumentParser();p.add_argument('--skip-firmware',action='store_true');p.add_argument('--skip-exe',action='store_true');a=p.parse_args()
if not a.skip_firmware:
    # Windows cmd cannot use UNC cwd. Compile an exact local source copy, then
    # deliver the binaries back into the shared workspace.
    for folder in ('src','include','boards'):shutil.copytree(ROOT/'firmware'/folder,BUILD/folder,dirs_exist_ok=True)
    for name in ('platformio.ini','partitions.csv'):shutil.copy2(ROOT/'firmware'/name,BUILD/name)
    result=subprocess.run([sys.executable,'-m','platformio','run','--project-dir',str(BUILD)],cwd=TEMP,capture_output=True,text=True,errors='replace')
    (OUT/'Firmware_Build.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:print(result.stdout[-6000:]+result.stderr);sys.exit(result.returncode)
firmware=OUT/'firmware';common=firmware/'common';common.mkdir(parents=True,exist_ok=True)
for role in ROLES:
    base=BUILD/'.pio/build'/role;dest=firmware/role;dest.mkdir(parents=True,exist_ok=True)
    for name in ('firmware.bin','firmware.elf'):shutil.copy2(base/name,dest/name)
    for name in ('bootloader.bin','partitions.bin'):
        if role==ROLES[0]:shutil.copy2(base/name,common/name)
        else:assert (base/name).read_bytes()==(common/name).read_bytes(),(role,name)
    header=(base/'firmware.bin').read_bytes()[:24];assert header[0]==0xe9 and header[3]>>4==4,(role,'expected 16MB flash header',header.hex())
shutil.copy2(ROOT/'README.md',OUT/'README.md');shutil.copy2(ROOT/'docs/SOFTWARE_V07.md',OUT/'Technische_Dokumentation.md')
report=ROOT/'tmp/software_v07_tests/report.json'
if report.exists():
    data=json.loads(report.read_text(encoding='utf-8'));assert data['success'],'Host tests failed';shutil.copy2(report,OUT/'Testbericht.json');shutil.copy2(report.with_name('tests.log'),OUT/'Testprotokoll.txt')
if not a.skip_exe:
    log=TEMP/'pyinstaller.log'
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name','NotrufLabor','--paths',str(ROOT/'pc'),'--distpath',str(TEMP/'dist'),'--workpath',str(TEMP/'work'),'--specpath',str(TEMP),'--collect-all','esptool','--collect-all','_sounddevice_data','--hidden-import','serial.tools.list_ports_windows','--add-data',str(firmware)+';firmware_bins',str(ROOT/'pc/launch.py')]
    with log.open('w',encoding='utf-8') as stream:result=subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode:print(log.read_text(encoding='utf-8')[-8000:]);sys.exit(result.returncode)
    shutil.copytree(TEMP/'dist/NotrufLabor',OUT/'NotrufLabor',dirs_exist_ok=True);shutil.copy2(log,OUT/'Windows_Build.log')
    exe=OUT/'NotrufLabor/NotrufLabor.exe'
    for args,dest in [(['--smoke-gui'],'GUI_Starttest.json'),(['--headless','--duration','1','--sip-port','0','--rtp-port','0'],'EXE_Loopbacktest.json')]:
        path=OUT/dest;run=subprocess.run([str(exe),*args,'--report',str(path)],timeout=45)
        assert run.returncode==0 and path.exists(),(dest,run.returncode)
        r=json.loads(path.read_text(encoding='utf-8'))
        if 'errors' in r:assert not r['errors'],r
files={str(f.relative_to(OUT)).replace('\\','/'):hashlib.sha256(f.read_bytes()).hexdigest() for f in firmware.rglob('*') if f.is_file()}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print(json.dumps({'output':str(OUT),'firmware_roles':ROLES,'windows_exe':str(OUT/'NotrufLabor/NotrufLabor.exe'),'firmware_files':len(files)},ensure_ascii=False))
