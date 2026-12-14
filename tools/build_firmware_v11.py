"""Build all current touch roles locally; deliver flash images without flashing hardware."""
from pathlib import Path
import os,shutil,subprocess,sys,json,hashlib
from platformio.project.config import ProjectConfig
from provenance_gate import require_provenance, require_artifact
ROOT=Path(__file__).absolute().parents[1]
require_provenance(ROOT, "publish")
ROOT=Path(__file__).absolute().parents[1];OUT=Path(os.environ.get('ELENA_FIRMWARE_OUT',str(ROOT/'output/software_v11')));OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11';BUILD=LOCAL/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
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
shutil.copytree(ROOT/'build_support',LOCAL/'build_support',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copy2(ROOT/'build_identity.json',LOCAL/'build_identity.json')
core=Path(ProjectConfig(str(ROOT/'firmware/platformio.ini')).get('platformio','core_dir'))
core_python=core/('penv/Scripts/python.exe' if os.name=='nt' else 'penv/bin/python')
# The hybrid SDK starts a nested build in this environment. Use the same Core
# for the outer build so incompatible SCons packages cannot replace each other.
pio_python=str(core_python) if core_python.is_file() else sys.executable
with (OUT/'Firmware_Build.log').open('w',encoding='utf-8') as log:
    result=subprocess.run([pio_python,'-m','platformio','run','--project-dir',str(BUILD)],cwd=LOCAL,stdout=log,stderr=subprocess.STDOUT)
if result.returncode:
    print((OUT/'Firmware_Build.log').read_text(encoding='utf-8',errors='replace')[-7000:]);raise SystemExit(result.returncode)
for env,role in [('zentrale_43b','zentrale'),('fahrkorb_132','fahrkorb'),('maschinenraum_132','maschinenraum')]:
    dest=OUT/'firmware'/role;dest.mkdir(parents=True,exist_ok=True)
    for name in ('bootloader.bin','partitions.bin','firmware.bin'):shutil.copy2(BUILD/'.pio/build'/env/name,dest/name)
    require_artifact(ROOT, "firmware", dest/'firmware.bin', target=env)
    assert (dest/'firmware.bin').read_bytes()[3]>>4==(4 if role=='zentrale' else 3)
files={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'firmware').rglob('*.bin')}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print('V0.11: all three roles built successfully')
