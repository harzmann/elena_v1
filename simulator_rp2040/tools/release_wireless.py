"""Package the verified wireless release; only explicit public files are allowed."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent if ROOT.name == 'Quellcode' else ROOT.parent / 'output/aufzugssimulator_pico2w_v15'
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
build = json.loads((OUT/'Buildnachweis.json').read_text(encoding='utf-8'))
assert build['board'] == 'pico2_w' and build['release'] == '1.5.2'
for name, value in build['files'].items():
    assert digest(OUT/name) == value, name
for name, value in build['sources'].items():
    assert digest(ROOT/name) == value, name
for name in ['Testbericht.json', 'Storage_Testbericht.json', 'Netzwerk_Testbericht.json', 'TLS_Testbericht.json', 'Laufzeit_Netzwerk_Testbericht.json']:
    assert json.loads((OUT/name).read_text(encoding='utf-8'))['success'], name
tls_report = json.loads((OUT/'TLS_Testbericht.json').read_text(encoding='utf-8'))
assert tls_report['firmware_config_sha256'] == digest(ROOT/'src/mbedtls_config.h')
runtime_report = json.loads((OUT/'Laufzeit_Netzwerk_Testbericht.json').read_text(encoding='utf-8'))
for source, value in runtime_report['sources'].items():
    assert digest(ROOT/source) == value, source
for name, payload in [('Konfiguration_Nachweis.json', 'src/config_payload.h'), ('RTCSync_Nachweis.json', 'src/rtcsync_payload.h')]:
    report = json.loads((OUT/name).read_text(encoding='utf-8'))
    assert report['self_test'] and digest(OUT/report['name']) == report['sha256']
    assert digest(ROOT/payload) == report['payload_sha256']
    for source, value in report['sources'].items():
        assert digest(ROOT/source) == value, source
for source, target in [('elena_splash', 'Splash_ELENA'), ('elena_network', 'Netzwerk_LCD')]:
    Image.open(OUT/'raw_lcd'/f'{source}.ppm').save(OUT/f'{target}.png')
preview = Image.new('RGB', (1020, 292), '#edf3f5')
draw = ImageDraw.Draw(preview)
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
for index, title in enumerate(['AUS / USB', 'VERBINDEN', 'VERBUNDEN', 'GETRENNT']):
    x = 12 + index * 252
    draw.text((x, 7), title, font=font, fill='#123347')
    preview.paste(Image.open(OUT/'raw_lcd'/f'wifi_{index}.ppm'), (x, 32))
draw.text((12, 274), 'LCD-Framebuffer: Vorschau, keine Hardwareaufnahme', font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 12), fill='#526b77')
preview.save(OUT/'WLAN_Anzeige.png')
shutil.copy2(ROOT/'docs/START_ELENA.html', OUT/'START_ELENA.html')
shutil.copy2(ROOT/'assets/elena-ui.png', OUT/'elena-logo.png')

names = ['aufzug_sim_pico2_w.uf2', 'aufzug_sim_pico2_w.bin', 'aufzug_sim_pico2_w.elf',
         'Aufzug-Konfiguration.exe', 'Aufzug-RTCSync.exe', 'START_ELENA.html', 'elena-logo.png',
         'Konfiguration_0.png', 'Konfiguration_1.png', 'Konfiguration_2.png', 'RTCSync_Fenster.png', 'Splash_ELENA.png', 'Netzwerk_LCD.png', 'WLAN_Anzeige.png',
         'Buildnachweis.json', 'Picotool_Info.txt', 'Testbericht.json', 'Storage_Testbericht.json',
         'Netzwerk_Testbericht.json', 'TLS_Testbericht.json', 'Laufzeit_Netzwerk_Testbericht.json', 'Konfiguration_Nachweis.json', 'RTCSync_Nachweis.json',
         'Konfiguration_Selbsttest.txt', 'RTCSync_Selbsttest.txt']
public = {name: OUT/name for name in names}
for name in ['Branding_Pruefung.json', 'Win32_Icon_Pruefung.json']:
    if (OUT/name).is_file():
        public[name] = OUT/name
for folder in ['src', 'tests', 'tools', 'docs', 'assets', 'licenses', 'vendor']:
    for path in (ROOT/folder).rglob('*'):
        if path.is_file() and not any(part in {'.git', '__pycache__', 'node_modules'} for part in path.parts):
            public['Quellcode/'+path.relative_to(ROOT).as_posix()] = path
for name in ['CMakeLists.txt', 'dependencies.lock.json', 'README.md']:
    public['Quellcode/'+name] = ROOT/name
for name in ['LICENSE', 'COPYRIGHT.md', 'THIRD_PARTY_NOTICES.md']:
    if (ROOT.parent/name).is_file():
        public[name] = ROOT.parent/name
for name in public:
    assert not any(word in name.lower() for word in ['geraetezugang', 'elena.cfg', 'elena.bak', 'netqueue.bin', 'dev.env']), name
checksums = ''.join(f'{digest(path)}  {name}\n' for name, path in sorted(public.items()))
(OUT/'SHA256SUMS.txt').write_text(checksums, encoding='utf-8')
public['SHA256SUMS.txt'] = OUT/'SHA256SUMS.txt'
target = OUT.parent/'Aufzugssimulator_Pico2W_ELENA_V1_5_2_KeepAlive_komplett.zip'
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for name, path in sorted(public.items()):
        archive.write(path, name)
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    for name, path in public.items():
        assert hashlib.sha256(archive.read(name)).hexdigest() == digest(path), name
report = {'release': '1.5.2', 'archive': target.name, 'bytes': target.stat().st_size,
          'sha256': digest(target), 'files': len(public), 'private_credentials_included': False,
          'hardware_tested': False}
(OUT/'Release_Nachweis.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report))
