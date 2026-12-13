"""Validate built V0.7 deliverables and package source + Windows lab. No device access."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote
import hashlib,json,os,shutil,tempfile,zipfile
from pypdf import PdfReader

ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output';SW=OUT/'software_v07'
ORIGINAL='ab9b9f992ea5823a7cedf81b7783c4e44c53918cd68ddc032d983223fe284859'
ROLES=('zentrale','fahrkorb','maschinenraum')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
test=json.loads((SW/'Testbericht.json').read_text(encoding='utf-8'))
assert test['success'] and test['tests']==21 and not test['errors'] and not test['failures']
assert json.loads((SW/'GUI_Starttest.json').read_text())['gui']=='ok'
assert not json.loads((SW/'EXE_Loopbacktest.json').read_text())['errors']
build=(SW/'Firmware_Build.log').read_text(encoding='utf-8')
for role in ROLES:assert role in build
assert '3 succeeded' in build
for name,digest in json.loads((SW/'Firmware_SHA256.json').read_text()).items():assert sha(SW/name)==digest,name
original=OUT/'kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf'
assert sha(original)==ORIGINAL,'Original concept changed'
pdfs={
    'software_handbuch_v07/Benutzerhandbuch_NotrufLabor_Software_V07.pdf':15,
    'breadboard_io_v07/Breadboard_MCP23017_8Taster_8LED_V07.pdf':6,
    'aufbau_firmenwlan_v07/Aufbauanleitung_ESP32S3_FirmenWLAN_V07.pdf':14,
    'kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf':10,
}
for rel,count in pdfs.items():
    doc=PdfReader(OUT/rel);assert len(doc.pages)==count,rel
    assert '\ufffd' not in ''.join(p.extract_text() or '' for p in doc.pages),rel
net=json.loads((OUT/'breadboard_io_v07/Netzlistenpruefung.json').read_text(encoding='utf-8'))
assert all(net[k] for k in ('one_breadboard','no_power_short','no_double_occupied_holes','all_channels_match_firmware'))

start='''Aktueller Stand 12.12.2026 - Notruf-Labor V0.7

START: output/START_SOFTWARE_V07.html
Windows: output/software_v07/NotrufLabor/NotrufLabor.exe
Den gesamten Ordner NotrufLabor mit _internal beibehalten.

1. Firmware, P100-Simulator und USB-Konfiguration fuer alle drei ESP32-S3
   output/software_v07/firmware/{zentrale,fahrkorb,maschinenraum}
   output/software_v07/Technische_Dokumentation.md
   21 Hosttests bestanden; drei Firmware-Builds und Windows-Starttests erfolgreich.
   Physische Flash-/USB-/Audio-/LCD-/RTC-/SD-Tests stehen noch aus.
   Eigenes dokumentiertes P100-Laborprofil; echte Leitstelle separat pruefen.

2. Bebildertes Software-Benutzerhandbuch (15 Seiten A4 quer)
   output/software_handbuch_v07/Benutzerhandbuch_NotrufLabor_Software_V07.pdf
   P100-Funktionen, Fehlerfaelle, Headset, USB, Konfiguration, LCD und Datenlogger.

3. I/O-Simulation auf GENAU EINEM Steckbrett (6 Seiten A3 quer)
   output/breadboard_io_v07/Breadboard_MCP23017_8Taster_8LED_V07.pdf
   output/breadboard_io_v07/Breadboard_Gesamtansicht.svg
   output/breadboard_io_v07/Drahtliste_Breadboard_V07.csv
   output/breadboard_io_v07/Bauteilpositionen_V07.csv
   MCP23017 B08YD61LFZ, acht Taster, acht LEDs, 3,3 V.

4. Hardware-Aufbau V0.7 (14 Seiten A4 quer)
   output/aufbau_firmenwlan_v07/Aufbauanleitung_ESP32S3_FirmenWLAN_V07.pdf
   Firmen-WLAN WPA2-Personal, PC-Gegenstelle, drei ESP32-S3,
   LCD1602 ueber I2C-Pegelwandler, SD/RTC. Die fruehere Aussage zum noch
   fehlenden Software-Lieferumfang wird durch diese Softwarelieferung ergaenzt.
   Historische Verdrahtungsplaene gelten nicht zusaetzlich zur V0.7.

5. Eigenstaendiges Serienkonzept V0.3 (10 Seiten A3 quer)
   output/kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf
   Zweidraht mit Versorgung, USV, 12/24-V-8/8-Feldkarte, 4G/VoLTE.
   Entwicklungsziel; keine Serienfreigabe oder Konformitaetszusage.

Original V0.2 unveraendert:
   output/kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf
   SHA256: '''+ORIGINAL+'''

Weitergabe: output/Notruf_Labor_V07_komplett.zip
Quellcode: output/Notruf_Labor_V07_Quellcode.zip
'''
(ROOT/'START_HIER.txt').write_text(start,encoding='utf-8-sig')

cards=[
 ('Windows-Anwendung','Simulator, USB-Konfiguration und Flashen in einer Anwendung.','software_v07/NotrufLabor/NotrufLabor.exe','Anwendung starten'),
 ('Software-Benutzerhandbuch','15 bebilderte Seiten zu Konfiguration, Testbetrieb, P100, LCD und Logger.','software_handbuch_v07/Benutzerhandbuch_NotrufLabor_Software_V07.pdf','Handbuch öffnen'),
 ('Genau ein Steckbrett','MCP23017, acht Taster und acht LEDs: Gesamtbild, Bauteilpositionen und Verdrahtung.','breadboard_io_v07/Breadboard_MCP23017_8Taster_8LED_V07.pdf','Aufbauplan öffnen'),
 ('Hardware-Aufbau V0.7','Zentrale und beide Sprechstellen im Firmen-WLAN, Versorgung und Pinbelegung.','aufbau_firmenwlan_v07/Aufbauanleitung_ESP32S3_FirmenWLAN_V07.pdf','Hardwareanleitung öffnen'),
 ('Serienkonzept V0.3','Separates Produktziel mit Zweidraht, USV und 12/24-V-Feld-I/O.','kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf','Kundenkonzept öffnen'),
 ('Entwicklungsunterlagen','USB-JSON-Befehle, Protokollprofil, Pinbelegung und Grenzen des Laboraufbaus.','software_v07/Technische_Dokumentation.md','Technische Beschreibung'),
]
html='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Notruf-Labor V0.7</title>
<style>body{margin:0;background:#edf4f7;color:#15364a;font:17px/1.6 Arial,sans-serif}main{max-width:1180px;margin:auto;padding:35px}header{background:#15364a;color:white;padding:25px;border-radius:14px}h1{margin:0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px;margin-top:25px}article{background:white;border:1px solid #c9d8df;padding:22px;border-radius:12px}article h2{margin-top:0;font-size:23px}a{color:#147f9b}nav{background:#fff;padding:22px;margin-top:25px;border-radius:12px}img{width:100%;height:auto}.status{border-left:6px solid #218568;background:#fff;padding:16px;margin-top:25px}small{color:#58727e}</style>
<main><header><h1>Notruf-Labor V0.7</h1><p>Drei ESP32-S3 · Windows-Testgegenstelle · USB-Konfiguration · ein Steckbrett</p></header>
<div class="status"><b>Geprüfter Softwarestand:</b> 21 Hosttests bestanden, drei Firmware-Varianten gebaut, Windows-GUI und lokaler Serverstart geprüft. Tests mit den tatsächlichen Geräten und einer unabhängigen Leitstelle stehen aus.</div>
<p>Das komplette ZIP zuerst entpacken. <b>NotrufLabor.exe</b> benötigt den benachbarten Ordner <b>_internal</b>. Am besten zuerst das Softwarehandbuch lesen, dann jedes Gerät einzeln per USB flashen und konfigurieren.</p><div class="grid">'''
for title,body,url,label in cards:html+=f'<article><h2>{title}</h2><p>{body}</p><a href="{url}">{label}</a></article>'
html+='''</div><nav><h2>Steckbrett: Zeichnung und Listen</h2><p><a href="breadboard_io_v07/Breadboard_Gesamtansicht.svg">Vergrößerbare SVG-Gesamtansicht</a> · <a href="breadboard_io_v07/Drahtliste_Breadboard_V07.csv">Drahtliste</a> · <a href="breadboard_io_v07/Bauteilpositionen_V07.csv">Bauteilpositionen</a></p><a href="breadboard_io_v07/Breadboard_Gesamtansicht.svg"><img src="breadboard_io_v07/seiten/seite-1.png" alt="Ein Steckbrett mit MCP23017, acht Tastern und acht LEDs"></a></nav>
<nav><h2>Prüfberichte und Original</h2><p><a href="software_v07/Testprotokoll.txt">21 Softwaretests</a> · <a href="software_v07/Firmware_Build.log">Drei Firmware-Builds</a> · <a href="software_v07/Lieferpruefung.json">Lieferprüfung</a> · <a href="kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf">Unverändertes Original V0.2</a></p><p><a href="../README.md">Entwicklerstart und Funktionsumfang</a></p></nav><p><small>12.12.2026 · Laborprototyp. Die Hardwareanleitung bleibt als Stand der Planung erhalten; ihr damals offener Softwareumfang wird mit dieser Lieferung ergänzt. Das Serienkonzept ist ein eigenständiges Entwicklungsziel.</small></p></main></html>'''
# Poppler uses one-digit page indices for this six-page drawing.
image=next((OUT/'breadboard_io_v07/seiten').glob('seite-*1.png'))
html=html.replace('seiten/seite-1.png','seiten/'+image.name)
(OUT/'START_SOFTWARE_V07.html').write_text(html,encoding='utf-8')
shutil.copy2(ROOT/'README.md',SW/'README.md')

class Links(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):self.urls.extend(v for k,v in attrs if k in ('href','src') and v)
sources=[ROOT/'README.md',ROOT/'START_HIER.txt',ROOT/'docs/SOFTWARE_V07.md']
for folder in ('firmware/src','firmware/include','firmware/boards','pc','tests'):
    sources.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.cpp','.h','.json','.txt'))
sources.extend(ROOT/'firmware'/s for s in ('platformio.ini','partitions.csv'))
sources.extend(ROOT/'tools'/s for s in ('requirements_build.txt','build_software_release.py','run_software_tests.py','package_software_v07.py','build_software_manual.py','build_breadboard_v07.py','doc_graphics.py','draw_customer_concept.py','build_illustrated_v07.py'))
sources.extend([OUT/'breadboard_io_v07/MCP23017_B08YD61LFZ.png',ROOT/'tmp/software_v07_tests/report.json',ROOT/'tmp/software_v07_tests/tests.log'])
assert all(p.is_file() for p in sources)
# Tie the successful local firmware build to the exact delivered source snapshot.
local=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV07/firmware'
for p in sources:
    if p.is_relative_to(ROOT/'firmware'):assert sha(p)==sha(local/p.relative_to(ROOT/'firmware')),p
source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(set(sources))}
(SW/'Quellcode_SHA256.json').write_text(json.dumps(source_hashes,indent=2),encoding='utf-8')
validation={'date':'2026-12-12','host_tests':test['tests'],'host_success':test['success'],'firmware_roles_built':list(ROLES),'windows_gui_start':'ok','windows_loopback_server_start':'ok','pdf_page_counts':pdfs,'breadboard':net,'original_v02_sha256':sha(original),'firmware_matches_delivered_source':True,'physical_hardware_tests':'ausstehend','independent_emergency_centre_interoperability':'ausstehend','html_links':'ok'}
(SW/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
for h in [OUT/'START_SOFTWARE_V07.html',OUT/'breadboard_io_v07/Uebersicht.html',OUT/'software_handbuch_v07/Uebersicht.html']:
    parser=Links();parser.feed(h.read_text(encoding='utf-8'))
    for url in parser.urls:
        if not url.startswith(('http:','https:','#','data:')):assert (h.parent/unquote(url)).exists(),(h,url)

def archive(name,files):
    paths=sorted(set(files));target=OUT/name
    # Compress locally to avoid excessive small writes to the network share.
    with tempfile.TemporaryDirectory(prefix='notruf-v07-package-') as td:
        z=Path(td)/name
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
            for f in paths:out.write(f,f.relative_to(ROOT).as_posix())
        with zipfile.ZipFile(z) as check:assert check.testzip() is None
        shutil.copy2(z,target)
    print(json.dumps({'zip':str(target),'files':len(paths),'bytes':target.stat().st_size}),flush=True)
    return target

source=archive('Notruf_Labor_V07_Quellcode.zip',sources+[SW/'Quellcode_SHA256.json'])
files=sources+[OUT/'START_SOFTWARE_V07.html']
for folder in (SW,OUT/'software_handbuch_v07',OUT/'breadboard_io_v07',OUT/'aufbau_firmenwlan_v07',OUT/'kundenkonzept_serie_v03'):
    files.extend(p for p in folder.rglob('*') if p.is_file() and 'logs' not in p.relative_to(folder).parts)
files.append(original)
complete=archive('Notruf_Labor_V07_komplett.zip',files)
hashes={p.name:sha(p) for p in (source,complete)}
(OUT/'Notruf_Labor_V07_SHA256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
print(json.dumps({'validation':'passed','tests':test['tests'],'original_preserved':True,'one_breadboard':True}))
