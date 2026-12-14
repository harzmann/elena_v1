"""Exercise the production sender state machine with deterministic transport faults."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent if ROOT.name == 'Quellcode' else ROOT.parent/'output/aufzugssimulator_pico2w_v15'
CACHE = Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim/network-runtime-tests'
CACHE.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
exe = CACHE/'runtime_network_tests.exe'
command = [sys.executable, '-m', 'ziglang', 'c++', '-std=c++17', '-O2', '-Wall', '-Wextra',
           '-I', str(ROOT/'tests/network_mocks'), '-I', str(ROOT/'tests/mocks'), '-I', str(ROOT/'src'),
           str(ROOT/'tests/runtime_network_tests.cpp'), '-o', str(exe)]
build = subprocess.run(command, capture_output=True, text=True, cwd=Path(sys.executable).parent)
(OUT/'Laufzeit_Netzwerk_Hostbuild.log').write_text(build.stdout+build.stderr, encoding='utf-8')
if build.returncode:
    print(build.stderr)
    raise SystemExit(build.returncode)
cases = ['reuse', 'rotation', 'partial_retry', 'rejected_retry', 'server_error', 'close_header',
         'fin_after_receipt', 'rst_after_receipt', 'http10', 'idle_fin', 'idle_rst', 'idle_timeout',
         'connection_age', 'stale_receipt', 'ack_backpressure', 'usb_stop', 'backpressure']
results = []
for case in cases:
    run = subprocess.run([str(exe), case], capture_output=True, text=True, timeout=30)
    output = run.stdout+run.stderr
    print(output.strip())
    results.append({'case': case, 'success': run.returncode == 0, 'output': output.strip()})
sources = [ROOT/'src/elena_runtime.cpp', ROOT/'src/elena_runtime.h', ROOT/'src/elena_http.h', ROOT/'src/elena_sample.h',
           ROOT/'tests/runtime_network_tests.cpp', ROOT/'tests/mocks/pico/stdlib.h']
sources += [p for p in (ROOT/'tests/network_mocks').rglob('*') if p.is_file()]
report = {
    'success': all(case['success'] for case in results), 'cases': results,
    'sources': {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
    'scope': 'Actual elena_runtime.cpp and HTTP parser; mocked radio/TLS callbacks and SD command scheduling. No physical Wi-Fi or cryptographic test; see separate TLS test.',
    'hardware_tested': False,
}
(OUT/'Laufzeit_Netzwerk_Testbericht.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
raise SystemExit(0 if report['success'] else 1)
