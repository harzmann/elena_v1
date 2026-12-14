"""Compile and execute the actual C++ plant and framebuffer renderer on Windows."""
from pathlib import Path
import subprocess,sys,json,time,struct,csv,argparse
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--pico2w',action='store_true');args=parser.parse_args()
OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/('output/aufzugssimulator_pico2w_v15' if args.pico2w else 'output/aufzugssimulator_v01')
OUT.mkdir(parents=True,exist_ok=True)
if args.pico2w:(OUT/'raw_lcd').mkdir(exist_ok=True)
TEST_TMP=Path(__import__('os').environ['USERPROFILE'])/'.cache/aufzug-sim/hosttests'
TEST_TMP.mkdir(exist_ok=True,parents=True)
exe=TEST_TMP/('core_tests_lcd.exe' if args.pico2w else 'core_tests.exe')
cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-O2','-Wall','-Wextra','-I',str(ROOT/'tests/mocks'),'-I',str(ROOT/'src'),str(ROOT/'tests/core_tests.cpp'),'-o',str(exe)]
if args.pico2w:
 cmd.insert(4,'-DSIM_PICO2W_LCD=1');cmd.extend(['-I',str(ROOT/'vendor/fatfs/FatFs_SPI/ff15/source'),str(ROOT/'src/fatfs_clock.cpp')])
start=time.monotonic()
build=subprocess.run(cmd,capture_output=True,text=True,cwd=Path(sys.executable).parent)
(OUT/'Hostbuild.log').write_text(build.stdout+build.stderr,encoding='utf-8')
if build.returncode:print(build.stderr);sys.exit(build.returncode)
run=subprocess.run([str(exe),str(OUT)],capture_output=True,text=True)
(OUT/'Hosttests.log').write_text(run.stdout+run.stderr,encoding='utf-8')
print(run.stdout+run.stderr)
if run.returncode:sys.exit(run.returncode)
frames=OUT/'display_frames';frames.mkdir(exist_ok=True)
for path in OUT.glob('anim_*.pbm'):path.replace(frames/path.name)
# Independent Python decoder: no use of firmware CRC or struct conversion functions.
b=(OUT/'i2c_fixture.bin').read_bytes();crc=0
for val in b[:31]:
    crc^=val
    for _ in range(8):crc=((crc<<1)^7 if crc&128 else crc<<1)&255
assert len(b)==32 and crc==b[31]
assert struct.unpack_from('<h',b,22)[0]==-750
assert struct.unpack_from('<I',b,6)[0]==0x12345678
assert struct.unpack_from('<H',b,20)[0]==4250
with (OUT/'Beispiellog.csv').open(newline='') as f: rows=list(csv.DictReader(f))
assert len({r['state'] for r in rows})==20
assert all(int(r['flags'])&2 and int(r['door_pct'])==0 for r in rows if int(r['speed_mm_s'])!=0)
report={'date':'2026-12-12','success':True,'checks':run.stdout.strip().splitlines(),'independent_packet_decoder':True,'csv_rows':len(rows),'seconds':round(time.monotonic()-start,2),'scope':'Actual C++ simulator, 24-hour normal + 40-minute demo, actual display framebuffer; no physical RP2040/OLED/RTC/SD/I2C tests','hardware_tested':False}
if args.pico2w:report.update(profile='pico2_w_lcd',scope='Actual C++ simulator: 24-hour normal + 40-minute demo, RTC on I2C0, FAT timestamp adapter, native 240x240 RGB565 renderer and legacy display/menu checks. No physical RP2350/LCD/RTC/SD/I2C tests.')
(OUT/'Testbericht.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print('Independent Python packet and CSV checks passed')
