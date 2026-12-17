"""Exercise the exact firmware crypto config against a real chain and HTTPS host.

Windows sockets and BCrypt replace the Pico radio and hardware RNG for this test.
No device credentials are used and no telemetry is inserted.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import http.client
import json
import os
import re
import subprocess
import ssl
import time
import ziglang

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent if ROOT.name == 'Quellcode' else ROOT.parent/'output/aufzugssimulator_pico2w_v16'
CACHE = Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim'
SDK = CACHE/'pico-sdk/lib/mbedtls'
PROBE = CACHE/'tls-regression'
PROBE.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
lock = json.loads((ROOT/'dependencies.lock.json').read_text(encoding='utf-8'))
revision = subprocess.check_output(['git', '-c', 'safe.directory=*', 'rev-parse', 'HEAD'], cwd=SDK, text=True).strip()
assert revision == lock['mbedtls']['revision']
if not (SDK/'framework/CMakeLists.txt').is_file():
    subprocess.run(['git', '-c', 'safe.directory=*', 'submodule', 'update', '--init', '--depth', '1', 'framework'], cwd=SDK, check=True)

configuration = (ROOT/'src/mbedtls_config.h').read_bytes()
(PROBE/'pico_tls_config.h').write_bytes(configuration)
(PROBE/'main.c').write_bytes((ROOT/'tests/tls_probe.c').read_bytes())
header = (ROOT/'src/elena_ca.h').read_text(encoding='utf-8')
ca = header[header.index('-----BEGIN CERTIFICATE-----'):header.index('-----END CERTIFICATE-----')+len('-----END CERTIFICATE-----')]
(PROBE/'probe_ca.h').write_text('static const char ca[]='+json.dumps(ca+'\n')+';\n', encoding='utf-8')
zig = Path(ziglang.__file__).parent/'zig.exe'
(PROBE/'CMakeLists.txt').write_text(f'''cmake_minimum_required(VERSION 3.16)
project(PicoTlsRegression C)
set(CMAKE_AR "{zig.as_posix()}")
set(CMAKE_C_ARCHIVE_CREATE "<CMAKE_AR> ar qc <TARGET> <OBJECTS>")
set(CMAKE_C_ARCHIVE_FINISH "<CMAKE_AR> ranlib <TARGET>")
set(ENABLE_PROGRAMS OFF CACHE BOOL "" FORCE)
set(ENABLE_TESTING OFF CACHE BOOL "" FORCE)
set(MBEDTLS_FATAL_WARNINGS OFF CACHE BOOL "" FORCE)
set(MBEDTLS_CONFIG_FILE "${{CMAKE_CURRENT_SOURCE_DIR}}/pico_tls_config.h" CACHE FILEPATH "" FORCE)
add_subdirectory("{SDK.as_posix()}" mbedtls-build EXCLUDE_FROM_ALL)
add_executable(pico_tls_probe main.c)
target_link_libraries(pico_tls_probe PRIVATE mbedtls mbedx509 mbedcrypto ws2_32 bcrypt)
''', encoding='utf-8')
with (OUT/'TLS_Hostbuild.log').open('w', encoding='utf-8') as log:
    for command in [
        ['cmake', '-S', str(PROBE), '-B', str(PROBE/'build'), '-G', 'Ninja', '-DCMAKE_C_COMPILER='+str(zig), '-DCMAKE_C_COMPILER_ARG1=cc', '-DCMAKE_BUILD_TYPE=Release'],
        ['cmake', '--build', str(PROBE/'build'), '-j', '6'],
    ]:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            raise SystemExit('TLS regression build failed; see TLS_Hostbuild.log')

exe = PROBE/'build/pico_tls_probe.exe'
fixture = ROOT/'tests/fixtures/tls-chain-2026-12-14.pem'
timestamp = lambda year, month, day: str(int(datetime(year, month, day, 12, tzinfo=timezone.utc).timestamp()))
cases = [
    ('valid_chain', ['--verify', str(fixture), 'elena.fleeton.info', timestamp(2026, 12, 14)], 0),
    ('wrong_hostname_rejected', ['--verify', str(fixture), 'wrong.example.invalid', timestamp(2026, 12, 14)], 0x04),
    ('future_certificate_rejected', ['--verify', str(fixture), 'elena.fleeton.info', timestamp(2026, 12, 12)], 0x200),
    ('expired_certificate_rejected', ['--verify', str(fixture), 'elena.fleeton.info', timestamp(2027, 3, 14)], 0x01),
]
results = []
for name, arguments, expected_flag in cases:
    result = subprocess.run([str(exe), *arguments], capture_output=True, text=True, timeout=30)
    output = result.stdout+result.stderr
    flags = re.search(r'flags=(\d+)', output)
    passed = flags is not None and (result.returncode == 0 and int(flags[1]) == 0 if expected_flag == 0 else result.returncode != 0 and int(flags[1]) & expected_flag != 0)
    results.append({'case': name, 'success': bool(passed), 'output': output.strip()})
    print(name+': '+('PASS' if passed else 'FAIL'))
live = subprocess.run([str(exe)], capture_output=True, text=True, timeout=45)
output = live.stdout+live.stderr
results.append({'case': 'live_tls12_https', 'success': live.returncode == 0 and 'verify=0' in output and 'HTTP/1.1 200' in output, 'output': output.strip()})
print(output)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
context.load_verify_locations(cadata=ca)
context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_2
context.set_ciphers('ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384')
connection = http.client.HTTPSConnection('elena.fleeton.info', context=context, timeout=10)
timings = []
try:
    connection.connect()
    socket = connection.sock
    for _ in range(5):
        started = time.monotonic()
        connection.request('GET', '/health/ready', headers={'Connection': 'keep-alive'})
        response = connection.getresponse()
        response.read()
        if response.status != 200 or connection.sock is not socket:
            raise RuntimeError('Server did not retain the verified TLS connection')
        timings.append(round((time.monotonic()-started)*1000, 1))
    results.append({'case': 'live_keepalive_server', 'success': True, 'requests_on_one_tls_socket': len(timings), 'request_ms': timings, 'transport': 'Python/OpenSSL, not Pico timing'})
    print('PASS server keep-alive: five HTTPS requests on one verified TLS connection')
except (OSError, RuntimeError, http.client.HTTPException) as error:
    results.append({'case': 'live_keepalive_server', 'success': False, 'error': str(error)})
finally:
    connection.close()
report = {
    'success': all(case['success'] for case in results),
    'mbedtls_revision': revision,
    'firmware_config_sha256': hashlib.sha256(configuration).hexdigest(),
    'fixture_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
    'cases': results,
    'scope': 'Exact pinned Mbed TLS and firmware crypto configuration; Windows transport/entropy. Certificate-chain, hostname/date rejection, live HTTPS. No Pico Wi-Fi/lwIP/SD hardware test.',
    'hardware_tested': False,
}
(OUT/'TLS_Testbericht.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
raise SystemExit(0 if report['success'] else 1)
