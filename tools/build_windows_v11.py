"""Package the Windows tool with the same ELENA artwork as the Pico configuration app."""
from pathlib import Path
import subprocess,sys,os,shutil,json,hashlib,struct
from provenance_gate import require_provenance, require_artifact
ROOT=Path(__file__).absolute().parents[1]
require_provenance(ROOT, "publish")
sys.path.insert(0,str(ROOT))
if '--pico-tools' in sys.argv:
    env=dict(os.environ,ELENA_BUILD_ENTRY='1',LIFT_RELEASE_DIR=str(ROOT/'output/aufzugssimulator_pico2w_v16'))
    subprocess.run([sys.executable,str(ROOT/'simulator_rp2040/tools/build_branding.py')],check=True,env=env)
    for name in ('build_config.py','build_rtcsync.py'):
        subprocess.run([sys.executable,str(ROOT/'simulator_rp2040/tools'/name)],check=True,env=env)
    raise SystemExit(0)
from build_support.binary_identity import identity, wrapped, verify as verify_identity
ROOT=Path(__file__).absolute().parents[1];OUT=Path(os.environ.get('ELENA_WINDOWS_OUT',str(ROOT/'output/software_v11')));OUT.mkdir(parents=True,exist_ok=True);TEMP=Path(os.environ.get('ELENA_WINDOWS_LOCAL',str(Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11')));TEMP.mkdir(parents=True,exist_ok=True)
assets=ROOT/'pc/notruf_simulator/assets';name='ELENA-Konfiguration';version=TEMP/'version.txt'
resource=TEMP/'binary-identity.txt'
resource.write_text(wrapped(identity(ROOT,"windows","windows-x64")),encoding='utf-8')
for environment,role in [('zentrale_43b','zentrale'),('fahrkorb_132','fahrkorb'),('maschinenraum_132','maschinenraum')]:
    require_artifact(ROOT,"firmware",OUT/'firmware'/role/'firmware.bin',target=environment)
version.write_text('''VSVersionInfo(ffi=FixedFileInfo(filevers=(0,11,22,0),prodvers=(0,11,22,0),mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('040704b0',[StringStruct('CompanyName','Jörg Harzmann'),StringStruct('FileDescription','ELENA USB-Konfiguration und P100-Testgegenstelle'),StringStruct('FileVersion','0.11.22'),StringStruct('ProductName','ELENA Konfiguration'),StringStruct('ProductVersion','0.11.22'),StringStruct('LegalCopyright','Copyright © 2026 Jörg Harzmann')])]),VarFileInfo([VarStruct('Translation',[1031,1200])])])''',encoding='utf-8')
cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name',name,'--icon',str(assets/'elena.ico'),'--version-file',str(version),'--paths',str(ROOT/'pc'),'--distpath',str(TEMP/'dist'),'--workpath',str(TEMP/'work'),'--specpath',str(TEMP),'--collect-all','esptool','--collect-all','_sounddevice_data','--hidden-import','serial.tools.list_ports_windows','--add-data',str(OUT/'firmware')+';firmware_bins','--add-data',str(assets)+';elena_assets',str(ROOT/'pc/launch.py')]
cmd += ['--resource',str(resource)+',10,4242,0']
if '--reuse-build' not in sys.argv:
    with (OUT/'Windows_Build.log').open('w',encoding='utf-8') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise SystemExit(r.returncode)
embedded=TEMP/'dist'/name/'_internal'/'firmware_bins'
assert embedded.resolve().is_relative_to((TEMP/'dist'/name).resolve()),'Bundled firmware path escaped the build directory'
if embedded.exists():shutil.rmtree(embedded)
shutil.copytree(OUT/'firmware',embedded)
shutil.copytree(TEMP/'dist'/name,OUT/name,dirs_exist_ok=True);exe=OUT/name/(name+'.exe')
verify_identity(ROOT,"windows",exe)
from build_support.binary_identity import file_inventory
assert file_inventory(OUT/name/'_internal/firmware_bins')==file_inventory(OUT/'firmware'),'Bundled firmware differs from the verified release inputs'
for environment,role in [('zentrale_43b','zentrale'),('fahrkorb_132','fahrkorb'),('maschinenraum_132','maschinenraum')]:
    require_artifact(ROOT,"firmware",OUT/name/'_internal/firmware_bins'/role/'firmware.bin',target=environment)
for args,dest in [(['--smoke-gui'],'GUI_Starttest.json'),(['--headless','--duration','1','--sip-port','0','--rtp-port','0'],'EXE_Loopbacktest.json')]:
    result=subprocess.run([str(exe),*args,'--report',str(OUT/dest)],timeout=60);assert result.returncode==0
    report=json.loads((OUT/dest).read_text());assert not report.get('errors'),report
import pefile
pe=pefile.PE(str(exe));types={entry.id for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries};assert 3 in types and 14 in types,'PE icon missing'
icon=(assets/'elena.ico').read_bytes();count=struct.unpack_from('<H',icon,4)[0]
expected=[]
for i in range(count):
    width,height,_,_,_,_,size,offset=struct.unpack_from('<BBBBHHII',icon,6+16*i)
    expected.append((width or 256,height or 256,icon[offset:offset+size]))
actual=[]
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id==3:
        for resource in entry.directory.entries:
            for language in resource.directory.entries:
                data=language.data.struct;actual.append(pe.get_data(data.OffsetToData,data.Size))
assert len(actual)==len(expected) and sorted(actual)==sorted(frame for _,_,frame in expected),'EXE icon differs from supplied ICO'
from PIL import Image
with Image.open(assets/'elena-logo.png') as image:source_size=list(image.size)
assert source_size==[1109,1418]
for name in ['elena.ico','elena-logo.png']:
    assert (assets/name).read_bytes()==(app:=OUT/'ELENA-Konfiguration'/'_internal'/'elena_assets'/name).read_bytes(),app
(OUT/'App_Logo_Pruefung.json').write_text(json.dumps({'exe_has_icon_resources':True,'exact_supplied_icon_frames':True,'icon_sizes':[[w,h] for w,h,_ in expected],'icon_sha256':hashlib.sha256(icon).hexdigest(),'window_icon':'elena.ico','header_logo':'elena-logo.png','logo_source_pixels':source_size,'logo_rendering':'full original, aspect fit, Lanczos, DPI-aware sizing and padding','source_assets':'same supplied artwork as Pico simulator configuration tool','version':'0.11.22'},indent=2),encoding='utf-8')
require_artifact(ROOT,"windows",exe)
print('ELENA Windows build, icon resources and both smoke checks passed')
