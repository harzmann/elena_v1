"""Build all current touch roles locally; deliver flash images without flashing hardware."""
from pathlib import Path
import os,shutil,subprocess,sys,json,hashlib,argparse
import yaml
from provenance_gate import require_provenance, require_artifact
ROOT=Path(__file__).absolute().parents[1]
require_provenance(ROOT, "publish")
if os.environ.get('ELENA_FIRMWARE_CORE'):
    # Separate stock station SDKs from the central's rebuilt RGB SDK.
    os.environ['PLATFORMIO_CORE_DIR']=str(Path(os.environ['ELENA_FIRMWARE_CORE']).absolute())
sys.path.insert(0,str(ROOT))
if '--pico2w' in sys.argv:
    subprocess.run([sys.executable,str(ROOT/'tools/build_windows_v11.py'),'--pico-tools'],check=True)
    env=dict(os.environ,ELENA_BUILD_ENTRY='1')
    subprocess.run([sys.executable,str(ROOT/'simulator_rp2040/tools/build_pico2w.py')],check=True,env=env)
    dest=ROOT/'output/aufzugssimulator_pico2w_v16'
    checked=require_artifact(ROOT,'firmware',dest/'aufzug_sim_pico2_w.bin',target='pico2_w')
    (dest/'Identitaetspruefung.json').write_text(json.dumps(checked,indent=2),encoding='utf-8')
    raise SystemExit(0)
from platformio.project.config import ProjectConfig
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--target',action='append',choices=['zentrale_43b','fahrkorb_132','maschinenraum_132','fahrkorb_132_pcm256','fahrkorb_132_direct98','fahrkorb_132_seq99','fahrkorb_132_pcma101','fahrkorb_132_sip102_reference','fahrkorb_s3_synthetic104','fahrkorb_s3_synthetic105','mini_wifi_ping','fahrkorb_132_timeline106','fahrkorb_132_timeline107','fahrkorb_s3_synthetic107c','fahrkorb_s3_synthetic107d','fahrkorb_s3_w5500_probe108','fahrkorb_s3_w5500_fix109','fahrkorb_s3_wlan_compare110'])
targets=parser.parse_args().target or ['zentrale_43b','fahrkorb_132','maschinenraum_132']
if 'fahrkorb_s3_synthetic104' in targets:
    if targets!=['fahrkorb_s3_synthetic104']:parser.error('Build the isolated SIP reference alone')
    cache=Path(os.environ.get('ELENA_SIP102_CACHE',str(Path.home()/'.codex/tmp/elena-sip102-reference')))
    sdk_env=json.loads((cache/'build-env-paths.json').read_text(encoding='utf-8'))
    command=[str(Path(sdk_env['IDF_PYTHON_ENV_PATH'])/'Scripts/python.exe'),str(ROOT/'firmware/scripts/voip_synthetic104/delivery.py'),
             '--root',str(ROOT),'--output',os.environ.get('ELENA_FIRMWARE_OUT',str(ROOT/'output/software_v11')),
             '--local',os.environ.get('ELENA_FIRMWARE_LOCAL',str(Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11'))]
    raise SystemExit(subprocess.run(command,env=dict(os.environ,ELENA_BUILD_ENTRY='1')).returncode)
if 'fahrkorb_132_sip102_reference' in targets:
    if targets!=['fahrkorb_132_sip102_reference']:parser.error('Build the isolated SIP reference alone')
    cache=Path(os.environ.get('ELENA_SIP102_CACHE',str(Path.home()/'.codex/tmp/elena-sip102-reference')))
    sdk_env=json.loads((cache/'build-env-paths.json').read_text(encoding='utf-8'))
    command=[str(Path(sdk_env['IDF_PYTHON_ENV_PATH'])/'Scripts/python.exe'),str(ROOT/'firmware/scripts/voip_reference102/delivery.py'),
             '--root',str(ROOT),'--output',os.environ.get('ELENA_FIRMWARE_OUT',str(ROOT/'output/software_v11')),
             '--local',os.environ.get('ELENA_FIRMWARE_LOCAL',str(Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11'))]
    raise SystemExit(subprocess.run(command,env=dict(os.environ,ELENA_BUILD_ENTRY='1')).returncode)
ROOT=Path(__file__).absolute().parents[1];OUT=Path(os.environ.get('ELENA_FIRMWARE_OUT',str(ROOT/'output/software_v11')));OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ.get('ELENA_FIRMWARE_LOCAL',str(Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11')));BUILD=LOCAL/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
for name in ('include','src','boards','scripts'):
    for stale in (BUILD/name).rglob('*'):
        if stale.is_file() and not (ROOT/'firmware'/stale.relative_to(BUILD)).exists():
            assert stale.resolve().is_relative_to(BUILD.resolve())
            stale.unlink()
    for source in (ROOT/'firmware'/name).rglob('*'):
        if source.is_file():
            dest=BUILD/source.relative_to(ROOT/'firmware');dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists() or dest.read_bytes()!=source.read_bytes():shutil.copy2(source,dest)
for name in ('platformio.ini','partitions.csv'):
    source=ROOT/'firmware'/name;dest=BUILD/name
    if not dest.exists() or dest.read_bytes()!=source.read_bytes():shutil.copy2(source,dest)
lock=ROOT/'firmware/central_sdk.dependencies.lock'
if lock.is_file():shutil.copy2(lock,BUILD/'dependencies.lock')
build_environment=dict(os.environ)
locked_sdk=None
if any(t in targets for t in ('zentrale_43b','fahrkorb_132_direct98')):
    # Manifest regeneration must not silently update the tested RGB/audio SDK.
    locked_sdk=yaml.safe_load(lock.read_text(encoding='utf-8'))
    build_environment['IDF_COMPONENT_CONSTRAINTS']=';'.join(
        name+'=='+item['version'] for name,item in locked_sdk['dependencies'].items()
        if item.get('source',{}).get('type')=='service')
    build_environment['IDF_COMPONENT_CHECK_NEW_VERSION']='0'
    build_environment.setdefault('IDF_COMPONENT_API_TIMEOUT','15')
shutil.copytree(ROOT/'build_support',LOCAL/'build_support',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copy2(ROOT/'build_identity.json',LOCAL/'build_identity.json')
from build_support.binary_identity import source_inventory
# The deterministic firmware inventory also covers shared Pico inputs and the
# canonical build tools. Stage those exact sources before computing an ID.
inventory=source_inventory(ROOT,'firmware')
for item in inventory:
    source=ROOT/item['path'];dest=LOCAL/item['path'];dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists() or dest.read_bytes()!=source.read_bytes():shutil.copy2(source,dest)
assert source_inventory(LOCAL,'firmware')==inventory,'Staged firmware inventory differs from the source tree'
core=Path(ProjectConfig(str(ROOT/'firmware/platformio.ini')).get('platformio','core_dir'))
core_python=core/('penv/Scripts/python.exe' if os.name=='nt' else 'penv/bin/python')
# The hybrid SDK starts a nested build in this environment. Use the same Core
# for the outer build so incompatible SCons packages cannot replace each other.
pio_python=str(core_python) if core_python.is_file() else sys.executable
with (OUT/'Firmware_Build.log').open('w',encoding='utf-8') as log:
    arguments=[pio_python,'-m','platformio','run','--project-dir',str(BUILD)]
    for selected in targets:arguments+=['-e',selected]
    result=subprocess.run(arguments,cwd=LOCAL,env=build_environment,stdout=log,stderr=subprocess.STDOUT)
if result.returncode:
    print((OUT/'Firmware_Build.log').read_text(encoding='utf-8',errors='replace')[-7000:]);raise SystemExit(result.returncode)
if locked_sdk:
    # The hybrid builder removes dependencies.lock after rebuilding the SDK.
    # Verify the installed component hashes even when that temporary file is gone.
    checked_components={}
    for name,item in locked_sdk['dependencies'].items():
        if item.get('source',{}).get('type')!='service':continue
        component=BUILD/'managed_components'/name.replace('/','__')
        actual=(component/'.component_hash').read_text(encoding='utf-8').strip()
        assert actual==item['component_hash'],'Central SDK component differs from the approved lock: '+name
        checked_components[name]={'version':item['version'],'component_hash':actual}
    if (BUILD/'dependencies.lock').is_file():
        resolved=yaml.safe_load((BUILD/'dependencies.lock').read_text(encoding='utf-8'))
        assert resolved['dependencies']==locked_sdk['dependencies'],'Central SDK dependencies differ from the approved lock'
    (OUT/'SDK_Component_Verification.json').write_text(json.dumps(checked_components,indent=2),encoding='utf-8')
for env,role in [('zentrale_43b','zentrale'),('fahrkorb_132','fahrkorb'),('maschinenraum_132','maschinenraum'),('fahrkorb_132_pcm256','fahrkorb_pcm256'),('fahrkorb_132_direct98','fahrkorb_direct98'),('fahrkorb_132_seq99','fahrkorb_seq99'),('fahrkorb_132_pcma101','fahrkorb_pcma101'),('fahrkorb_132_timeline106','fahrkorb_timeline106'),('fahrkorb_132_timeline107','fahrkorb_timeline107'),('fahrkorb_s3_synthetic105','fahrkorb_synthetic105'),('mini_wifi_ping','mini_wifi_ping'),('fahrkorb_s3_synthetic107c','fahrkorb_synthetic107c'),('fahrkorb_s3_synthetic107d','fahrkorb_synthetic107d'),('fahrkorb_s3_w5500_probe108','fahrkorb_w5500_probe108'),('fahrkorb_s3_w5500_fix109','fahrkorb_w5500_fix109'),('fahrkorb_s3_wlan_compare110','fahrkorb_wlan_compare110')]:
    if env not in targets:continue
    dest=OUT/'firmware'/role;dest.mkdir(parents=True,exist_ok=True)
    for name in ('bootloader.bin','partitions.bin','firmware.bin'):shutil.copy2(BUILD/'.pio/build'/env/name,dest/name)
    require_artifact(ROOT, "firmware", dest/'firmware.bin', target=env)
    assert (dest/'firmware.bin').read_bytes()[3]>>4==(4 if role=='zentrale' else 2 if role in ('fahrkorb_synthetic105','mini_wifi_ping','fahrkorb_synthetic107c','fahrkorb_synthetic107d','fahrkorb_w5500_probe108','fahrkorb_w5500_fix109','fahrkorb_wlan_compare110') else 3)
files={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'firmware').rglob('*.bin')}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print('V0.11: selected roles built successfully: '+', '.join(targets))
