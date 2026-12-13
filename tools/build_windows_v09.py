"""Build PC application while firmware builds independently; package checks bins later."""
from pathlib import Path
import subprocess,sys,os,shutil,json
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v09';TEMP=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV09'
bins=OUT/'firmware';bins.mkdir(parents=True,exist_ok=True)
cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name','NotrufLabor','--paths',str(ROOT/'pc'),'--distpath',str(TEMP/'dist'),'--workpath',str(TEMP/'work'),'--specpath',str(TEMP),'--collect-all','esptool','--collect-all','_sounddevice_data','--hidden-import','serial.tools.list_ports_windows','--add-data',str(bins)+';firmware_bins',str(ROOT/'pc/launch.py')]
with (OUT/'Windows_Build.log').open('w',encoding='utf-8') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
if r.returncode:raise SystemExit(r.returncode)
shutil.copytree(TEMP/'dist/NotrufLabor',OUT/'NotrufLabor',dirs_exist_ok=True)
exe=OUT/'NotrufLabor/NotrufLabor.exe'
for args,name in [(['--smoke-gui'],'GUI_Starttest.json'),(['--headless','--duration','1','--sip-port','0','--rtp-port','0'],'EXE_Loopbacktest.json')]:
    dest=OUT/name;r=subprocess.run([str(exe),*args,'--report',str(dest)],timeout=45);assert r.returncode==0
    result=json.loads(dest.read_text(encoding='utf-8'));assert not result.get('errors'),result
print('Windows build and smoke checks passed')
