"""Build the central with an actual SDK rebuild for flash-safe RGB refresh."""
from pathlib import Path
import os,shutil,subprocess,sys,json,hashlib
ROOT=Path(__file__).absolute().parents[1]
OUT=Path(os.environ.get('ELENA_CENTRAL_OUT',str(ROOT/'output/software_v11_speichern')));OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV115'
BUILD=LOCAL/'firmware';BUILD.mkdir(parents=True,exist_ok=True)
# Pinned pioarduino constructs a linker-generator shell command exceeding
# cmd.exe's 8191-character limit on Windows. Use a Python SCons action and
# JSON argument handoff, preserving ldgen's exact argument list and imports.
platform=Path.home()/'.codex/tmp/notruf-v115-display/.platformio/platforms/espressif32/builder/frameworks/espidf.py'
# Align the platform's SCons package with the bootstrap PIO 6.2 runtime.
# Otherwise it replaces its running 4.11 engine with 4.8 during the build.
manifest=platform.parents[2]/'platform.json'
metadata=json.loads(manifest.read_text(encoding='utf-8'))
metadata['packages']['tool-scons']['version']='https://github.com/pioarduino/scons/releases/download/4.11.1/scons-local-4.11.1.tar.gz'
metadata['packages']['tool-scons']['package-version']='4.41101.0'
manifest.write_text(json.dumps(metadata,indent=2),encoding='utf-8')
source=platform.read_text(encoding='utf-8')
old='env.VerboseAction(cmd, "Generating project linker script $TARGET")'
if old in source:
    marker='    ld_script = env.Command(\n'
    assert source.count(marker)==1
    action='''    # ELENA_WINDOWS_LDGEN_JSON: bypass cmd.exe command-length limitation.
    def elena_ldgen_action(target, source, env):
        import json, subprocess
        manifest = Path(BUILD_DIR) / "elena_ldgen_args.json"
        launcher = Path(BUILD_DIR) / "elena_ldgen_launcher.py"
        argv = [args["script"], "--input", str(source[0]),
                "--config", args["config"], "--fragments"]
        argv += [str(f) for f in linker_script_fragments]
        argv += ["--output", str(target[0]), "--kconfig", args["kconfig"],
                 "--env-file", env.subst(args["env_file"]),
                 "--libraries-file", args["libraries_list"],
                 "--objdump", args["objdump"]]
        manifest.write_text(json.dumps(argv), encoding="utf-8")
        launcher.write_text("import json,sys,runpy\\nfrom pathlib import Path\\nsys.argv=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))\\nsys.path.insert(0,str(Path(sys.argv[0]).parent))\\nrunpy.run_path(sys.argv[0],run_name='__main__')\\n", encoding="utf-8")
        child_env = dict(os.environ)
        child_env.update({str(k): str(v) for k,v in env["ENV"].items()})
        return subprocess.call([env.subst("$ESPIDF_PYTHONEXE"),str(launcher),str(manifest)], env=child_env)

'''
    source=source.replace(marker,action+marker).replace(old,'env.VerboseAction(elena_ldgen_action, "Generating project linker script $TARGET")')
    platform.write_text(source,encoding='utf-8')
assert 'ELENA_WINDOWS_LDGEN_JSON' in source
for name in ['include','src','boards']:
    shutil.copytree(ROOT/'firmware'/name,BUILD/name,dirs_exist_ok=True)
for name in ['platformio.ini','partitions.csv']:shutil.copy2(ROOT/'firmware'/name,BUILD/name)
lock=ROOT/'firmware/central_sdk.dependencies.lock'
if lock.exists():shutil.copy2(lock,BUILD/'dependencies.lock')
env=os.environ.copy();env['PYTHONIOENCODING']='utf-8';env['PYTHONUNBUFFERED']='1'
env['PLATFORMIO_CORE_DIR']=str(Path.home()/'.codex/tmp/notruf-v115-display/.platformio')
pio_python=Path.home()/'.codex/tmp/notruf-v115-display/.platformio/penv/Scripts/python.exe'
if not pio_python.exists():pio_python=Path(sys.executable)
with (OUT/'Firmware_Build.log').open('w',encoding='utf-8') as log:
    result=subprocess.run([str(pio_python),'-m','platformio','run','--project-dir',str(BUILD),'-e','zentrale_43b'],cwd=LOCAL,env=env,stdout=log,stderr=subprocess.STDOUT)
if result.returncode:
    print((OUT/'Firmware_Build.log').read_text(encoding='utf-8',errors='replace')[-6000:]);raise SystemExit(result.returncode)
dest=OUT/'firmware/zentrale';dest.mkdir(parents=True,exist_ok=True)
for name in ['bootloader.bin','partitions.bin','firmware.bin']:shutil.copy2(BUILD/'.pio/build/zentrale_43b'/name,dest/name)
assert (dest/'bootloader.bin').read_bytes()[2]==2
files={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'firmware').rglob('*.bin')}
(OUT/'Firmware_SHA256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print('Central SDK/firmware built; other role images not rebuilt')
