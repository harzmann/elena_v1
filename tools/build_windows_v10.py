"""Package the Windows tool with the same ELENA artwork as the Pico configuration app."""
from pathlib import Path
import subprocess,sys,os,shutil,json
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v10';TEMP=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV10';TEMP.mkdir(parents=True,exist_ok=True)
assets=ROOT/'pc/notruf_simulator/assets';name='ELENA-Konfiguration';version=TEMP/'version.txt'
version.write_text('''VSVersionInfo(ffi=FixedFileInfo(filevers=(0,10,0,0),prodvers=(0,10,0,0),mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('040704b0',[StringStruct('CompanyName','Jörg Harzmann'),StringStruct('FileDescription','ELENA USB-Konfiguration und P100-Testgegenstelle'),StringStruct('FileVersion','0.10.0'),StringStruct('ProductName','ELENA Konfiguration'),StringStruct('ProductVersion','0.10.0'),StringStruct('LegalCopyright','Copyright © 2026 Jörg Harzmann')])]),VarFileInfo([VarStruct('Translation',[1031,1200])])])''',encoding='utf-8')
cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name',name,'--icon',str(assets/'elena.ico'),'--version-file',str(version),'--paths',str(ROOT/'pc'),'--distpath',str(TEMP/'dist'),'--workpath',str(TEMP/'work'),'--specpath',str(TEMP),'--collect-all','esptool','--collect-all','_sounddevice_data','--hidden-import','serial.tools.list_ports_windows','--add-data',str(OUT/'firmware')+';firmware_bins','--add-data',str(assets)+';elena_assets',str(ROOT/'pc/launch.py')]
with (OUT/'Windows_Build.log').open('w',encoding='utf-8') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
if r.returncode:raise SystemExit(r.returncode)
shutil.copytree(TEMP/'dist'/name,OUT/name,dirs_exist_ok=True);exe=OUT/name/(name+'.exe')
for args,dest in [(['--smoke-gui'],'GUI_Starttest.json'),(['--headless','--duration','1','--sip-port','0','--rtp-port','0'],'EXE_Loopbacktest.json')]:
    result=subprocess.run([str(exe),*args,'--report',str(OUT/dest)],timeout=60);assert result.returncode==0
    report=json.loads((OUT/dest).read_text());assert not report.get('errors'),report
import pefile
pe=pefile.PE(str(exe));types={entry.id for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries};assert 3 in types and 14 in types,'PE icon missing'
(OUT/'App_Logo_Pruefung.json').write_text(json.dumps({'exe_has_icon_resources':True,'window_icon':'elena.ico','header_logo':'elena-ui.png','source_assets':'identical to Pico simulator configuration tool','version':'0.10.0'},indent=2),encoding='utf-8')
print('ELENA Windows build, icon resources and both smoke checks passed')
