"""Recheck the shared Pico/central journal under torn writes and reboot on the host."""
from pathlib import Path
import os,subprocess,sys,json,hashlib
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v10';LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV10';LOCAL.mkdir(parents=True,exist_ok=True)
for name in ('elena_journal.h','elena_http.h'):
    assert (ROOT/'firmware/include/lift'/name).read_bytes()==(ROOT/'simulator_rp2040/src'/name).read_bytes()
exe=LOCAL/'journal-tests.exe'
result=subprocess.run([sys.executable,'-m','ziglang','c++','-std=c++17','-O2','-I',str(ROOT/'simulator_rp2040/src'),str(ROOT/'simulator_rp2040/tests/network_tests.cpp'),'-o',str(exe)],cwd=Path(sys.executable).parent,capture_output=True,text=True)
if result.returncode:print(result.stderr);raise SystemExit(result.returncode)
run=subprocess.run([str(exe)],capture_output=True,text=True)
report={'success':run.returncode==0,'output':run.stdout+run.stderr,'scope':'Same CRC journal and receipt parser as central: FIFO, full buffer, reboot, wrong identity, torn header, failed sync and corrupt record. ESP32 LittleFS/flash hardware not emulated.','central_journal_sha256':hashlib.sha256((ROOT/'firmware/include/lift/elena_journal.h').read_bytes()).hexdigest()}
(OUT/'Sendepuffer_Testbericht.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report));raise SystemExit(run.returncode)
