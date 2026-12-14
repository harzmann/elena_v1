"""Validate the built V0.10 delivery and create private-data-free archives."""
from pathlib import Path
import os,json,hashlib,shutil,tempfile,zipfile,re,xml.etree.ElementTree as ET
from pypdf import PdfReader
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output';SW=OUT/'software_v10';DOC=OUT/'software_handbuch_v10'
INSTALL=OUT/'inbetriebnahme_waveshare_v10'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
host=json.loads((ROOT/'tmp/software_v10_tests/report.json').read_text());assert host['success'] and host['tests']==88
api=ET.parse(SW/'ELENA_API_Tests.xml').getroot();suites=list(api.iter('testsuite'));assert sum(int(x.get('tests',0)) for x in suites)==2 and not api.findall('.//failure') and not api.findall('.//error')
queue=json.loads((SW/'Sendepuffer_Testbericht.json').read_text());assert queue['success']
assert '3 succeeded' in (SW/'Firmware_Build.log').read_text(encoding='utf-8')
assert json.loads((SW/'GUI_Starttest.json').read_text())['gui']=='ok'
assert not json.loads((SW/'EXE_Loopbacktest.json').read_text())['errors']
assert json.loads((SW/'App_Logo_Pruefung.json').read_text())['exe_has_icon_resources']
original=OUT/'kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf'
assert digest(original)=='ab9b9f992ea5823a7cedf81b7783c4e44c53918cd68ddc032d983223fe284859'
local=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV10/firmware'
firmware_sources={}
for path in (ROOT/'firmware').rglob('*'):
    if path.is_file() and '.pio' not in path.parts and path.suffix in ('.h','.cpp','.c','.json','.ini','.csv'):
        rel=path.relative_to(ROOT/'firmware');assert digest(path)==digest(local/rel),('built source mismatch',rel)
        firmware_sources['firmware/'+rel.as_posix()]=digest(path)
(SW/'Firmware_Source_SHA256.json').write_text(json.dumps(firmware_sources,indent=2),encoding='utf-8')
for rel,sha in json.loads((SW/'Firmware_SHA256.json').read_text()).items():assert digest(SW/rel)==sha,rel
app=SW/'ELENA-Konfiguration';shutil.copytree(SW/'firmware',app/'_internal/firmware_bins',dirs_exist_ok=True)
for role in ('zentrale','fahrkorb','maschinenraum'):
    for name in ('firmware.bin','bootloader.bin','partitions.bin'):assert digest(SW/'firmware'/role/name)==digest(app/'_internal/firmware_bins'/role/name)
for name in ('elena.ico','elena-ui.png'):
    assert digest(ROOT/'pc/notruf_simulator/assets'/name)==digest(ROOT/'simulator_rp2040/assets'/name)==digest(app/'_internal/elena_assets'/name)
proof=json.loads((DOC/'ui/Bildnachweis.json').read_text(encoding='utf-8'));assert proof['source_sha256']==digest(ROOT/proof['source'])
for name in proof['files']+['pc_network.png','pc_central.png','pc_simulator.png']:assert (DOC/'ui'/name).is_file()
pdf=DOC/'Benutzerhandbuch_ELENA_V010.pdf';reader=PdfReader(pdf);assert len(reader.pages)==14
text='\n'.join(p.extract_text() for p in reader.pages);assert '\ufffd' not in text and '88 Tests' in text
installation=PdfReader(INSTALL/'Installation_Waveshare_ELENA_V010.pdf');assert len(installation.pages)==12
installation_text='\n'.join(p.extract_text() for p in installation.pages)
assert '\ufffd' not in installation_text and '/api/v1/devices/GERAETE_ID/rotate-token' in installation_text
import csv
with (INSTALL/'Pruefprotokoll_V010.csv').open(encoding='utf-8-sig',newline='') as f:acceptance=list(csv.DictReader(f,delimiter=';'))
assert len(acceptance)==22 and all(x['Bewertung']=='offen' and not x['Ist-Ergebnis'] for x in acceptance)
for src,dest in [(ROOT/'docs/SOFTWARE_V10.md',SW/'Technische_Dokumentation.md'),(ROOT/'tmp/software_v10_tests/report.json',SW/'Testbericht.json'),(ROOT/'tmp/software_v10_tests/tests.log',SW/'Testprotokoll.txt'),(OUT/'aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf',SW/'Aufbauanleitung_NotrufLabor_V09.pdf')]:shutil.copy2(src,dest)
readme='''ELENA Labor V0.10.0 - 14.12.2026

START_SOFTWARE_V10.html oeffnen. Windows-Anwendung:
software_v10/ELENA-Konfiguration/ELENA-Konfiguration.exe
Den gesamten Ordner mit _internal verwenden. Keine Python-Installation fuer die EXE erforderlich.

Schritt-fuer-Schritt vom Flashen bis zum Portal-/P100-Funktionstest:
inbetriebnahme_waveshare_v10/Installation_Waveshare_ELENA_V010.pdf
Pruefprotokoll_V010.csv im selben Ordner am realen Aufbau ausfuellen.

Alle drei aktuellen Touch-Boards einzeln flashen und konfigurieren.
Zentrale: Waveshare ESP32-S3-Touch-LCD-4.3B, 16 MB.
Fahrkorb und Maschinenraum: Touch-AMOLED-1.32, je 8 MB.
DHCP ist die Vorgabe. Fest-IP: 192.168.77.1 / .11 / .12, Maske 255.255.255.0.
Beide Sprechstellen erhalten Zentralen-IP und gemeinsamen Verbundschluessel.
Lokaler Service ohne PC-/SIP-Ziel moeglich; aktuelle Schnittstelle bleibt WLAN.

Simulator nur an der Zentrale aktivieren. Schacht, Fahrkorb, Tueren, Lastbalken
unter den Tueren sowie Etagenanzeige mit Richtungspfeil. Echter Fahrkorb-Notruf
friert den Modellzustand ein; nach Rufende ausdruecklich Fortsetzen waehlen.
Modellbefehle wirken nie auf reale Ausgaenge.

ELENA: eigenen Geraetezugang vom Typ ELENA importieren, HTTPS aktivieren,
RTC setzen und Internet/Gateway/DNS sicherstellen. Keine Zugangsdaten im Paket.
P100/Audio bleibt separater SIP-Weg; standard_vpn benoetigt Standort-VPN/Routing.
Logo nur auf Zentralen-Touch; Windows-Tool mit Logo, Fenstersymbol und EXE-Icon.

Geprueft: 88 Hosttests, 2 isolierte API-Tests, gemeinsamer CRC-Pufferkern,
3 Firmware-Builds, Windows-Start, EXE-Serverstart, Iconressourcen und PDF-Seiten.
Physische WLAN-/TLS-/Flash-/USB-/Audio-/Akustiktests stehen noch aus.

Quellcode liegt im separaten, mitgelieferten ELENA_Labor_V010_Quellcode.zip.
Er enthaelt Firmware, PC-Tool, Tests, Dokumentgeneratoren und Benoetigtes des
Pico-Modells. Die bereits vorhandene ELENA-Webzentrale wird nicht neu deployed.
Die beiden API-Tests setzen die bestehende Backend-Testumgebung voraus.

Copyright (c) 2026 Joerg Harzmann. Projektbezogene Nutzungsbedingungen gelten.
'''
(SW/'LIESMICH.txt').write_text(readme,encoding='utf-8-sig')
index='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ELENA Labor V0.10</title>
<style>body{background:#edf4f7;color:#15364a;font:18px/1.6 Segoe UI,Arial;margin:auto;max-width:1180px;padding:32px}header{background:#15364a;color:white;padding:25px;border-radius:14px}section{background:white;border:1px solid #c9d8df;padding:24px;margin:22px 0;border-radius:12px}a{color:#147f9b}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:22px}.grid section{margin-bottom:0}img{max-width:100%;height:auto}li{margin:8px 0}</style>
<header><h1>ELENA Labor V0.10</h1><p>DHCP / feste IP · Fahrstuhlsimulator · ELENA-Webzentrale</p></header>
<section><h2>Starten</h2><p>ZIP vollstaendig entpacken. <a href="software_v10/ELENA-Konfiguration/ELENA-Konfiguration.exe">ELENA-Konfiguration.exe starten</a>. Den benachbarten Ordner _internal beibehalten.</p><p><a href="software_handbuch_v10/Benutzerhandbuch_ELENA_V010.pdf">Benutzerhandbuch mit 14 bebilderten Seiten</a> · <a href="software_v10/LIESMICH.txt">Kurzstart</a></p></section>
<div class="grid"><section><h2>Netzwerk</h2><p>DHCP oder feste Adressen. Vorgaben .1 / .11 / .12 im Netz 192.168.77.0/24. Vorhandene V09-/V08-Konfiguration wird uebernommen.</p><a href="software_handbuch_v10/ui/pc_network.png">Windows-Netzwerkeinstellungen</a></section><section><h2>Modell in der Zentrale</h2><p>Schacht und Fahrkorb, Tuerfluegel, Lastbalken unter den Tueren, Etage und Richtungspfeil. Echter Notruf friert das Modell ein.</p><a href="software_handbuch_v10/ui/zentrale_central_simulator_hold.png">Notrufhalt ansehen</a></section><section><h2>ELENA</h2><p>HTTPS-Telemetrie mit Zertifikatspruefung und bestaetigtem Flash-Sendepuffer. Eigener Geraetezugang erforderlich. P100/Audio ist ein separater SIP-Weg.</p><a href="software_handbuch_v10/ui/pc_central.png">Zentralenkonfiguration</a></section></div>
<section><h2>Grafische Simulatoransicht</h2><img src="software_handbuch_v10/ui/zentrale_central_simulator.png" alt="ELENA-Zentrale mit Schacht, Fahrkorb, Lastbalken, Etagenanzeige und Aufwaertspfeil"><p><a href="software_handbuch_v10/ui/zentrale_central_simulator_down.png">Abwaertsfahrt</a> · <a href="software_handbuch_v10/ui/zentrale_central_simulator_open.png">Tuer offen und Ueberlast</a></p><p>Firmware-Vorschau mit Beispielzustand, kein Foto eines Hardwaretests. Die Sprechstellen bleiben ohne Logo.</p></section>
<section><h2>Unterlagen und Quellen</h2><ul><li><a href="software_v10/Aufbauanleitung_NotrufLabor_V09.pdf">Bisherige Hardwareverdrahtung V09</a></li><li><a href="software_v10/Technische_Dokumentation.md">Technische Referenz: USB-Felder und Befehle</a></li><li><a href="software_handbuch_v10/Uebersicht.html">Handbuch als Bilduebersicht</a></li><li><a href="ELENA_Labor_V010_Quellcode.zip">Quellcode mit Build-/Testwerkzeugen</a></li><li><a href="software_v10/Lieferpruefung.json">Lieferpruefung und Grenzen</a></li></ul></section>
<section><h2>Pruefstand</h2><p>88 Hosttests, zwei isolierte ELENA-API-Tests und 1789 Checks des gemeinsamen Puffer-/Quittungskerns bestanden. Drei Firmwarevarianten gebaut. Windows-Anwendung und lokaler Serverstart geprueft.</p><p>Physische WLAN-/TLS-/Flash-/USB-/Audio- und Akustikpruefungen stehen aus. Keine Serien- oder Notruffreigabe. Aktive Schnittstelle ist WLAN; native Ethernet-/SPE-Anbindung bleibt separate Entwicklung.</p><p><a href="software_v10/Testprotokoll.txt">Softwaretests</a> · <a href="software_v10/Firmware_Build.log">Buildprotokoll</a></p></section><p>14.12.2026 · Copyright © 2026 Joerg Harzmann · Projektbezogene Nutzungsbedingungen gelten.</p></html>'''
installation_links='''<section><h2>Schritt-für-Schritt-Inbetriebnahme</h2><p><a href="inbetriebnahme_waveshare_v10/Installation_Waveshare_ELENA_V010.pdf">Installation und Funktionstest – 12 Seiten</a>: alle drei Boards flashen, BOOT/USB, WLAN und Stationskopplung, Kunde/Anlage/Gerät im Portal, Zugang importieren, lokale Tests, HTTPS und separater SIP/P100-Weg.</p><p><a href="inbetriebnahme_waveshare_v10/Pruefprotokoll_V010.csv">Ausfüllbares Prüfprotokoll mit 22 Prüfpositionen</a> · <a href="inbetriebnahme_waveshare_v10/Uebersicht.html">Bildübersicht</a></p></section>'''
index=index.replace('<div class="grid">',installation_links+'<div class="grid">',1)
(OUT/'START_SOFTWARE_V10.html').write_text(index,encoding='utf-8')
rootstart=ROOT/'START_HIER.txt';old=rootstart.read_text(encoding='utf-8-sig')
prefix='AKTUELL 14.12.2026: ELENA Labor V0.10\noutput/START_SOFTWARE_V10.html\nWindows-Tool, Firmware, grafischer Simulator, DHCP/Fest-IP und ELENA-HTTPS.\n\n'
if not old.startswith('AKTUELL 14.12.2026: ELENA Labor V0.10'):rootstart.write_text(prefix+old,encoding='utf-8-sig')
validation={'date':'2026-12-14','version':'0.10.0','host_tests':host['tests'],'elena_api_tests':2,'queue_test':queue,'firmware_roles_built':3,'firmware_matches_delivered_source':True,'windows_gui':'ok','windows_loopback':'ok','app_icon':'PE icon resources checked, same assets as Pico configuration','central_graphics':'shaft, car, door panels, load below doors, floor indicator and arrows; host rendered','notruf_model_hold':'host-tested: state frozen, commands blocked, manual resume','pdf_pages':len(reader.pages),'original_v02_sha256':digest(original),'hardware_tested':False,'live_elena_device_upload_tested':False}
validation.update({'installation_pdf_pages':len(installation.pages),'acceptance_template_checks':len(acceptance),'acceptance_template_results':'all open; no hardware/live portal test asserted'})
(SW/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
for page in (OUT/'START_SOFTWARE_V10.html',DOC/'Uebersicht.html',INSTALL/'Uebersicht.html'):
    for ref in re.findall(r'(?:href|src)="([^"]+)"',page.read_text(encoding='utf-8')):
        if not ref.startswith(('http:','https:','#','data:')) and not ref.endswith('_Quellcode.zip'):assert (page.parent/ref).exists(),(page,ref)
sources=[]
for base in ('firmware','pc','tests'):
    sources.extend(p for p in (ROOT/base).rglob('*') if p.is_file() and not any(x in ('.pio','__pycache__') for x in p.parts) and p.suffix.lower() in ('.h','.c','.cpp','.py','.json','.ini','.csv','.txt','.png','.ico'))
for name in ('README.md','LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md','docs/SOFTWARE_V10.md','docs/SOFTWARE_V09.md','docs/QEMU_AEC_V09.md','docs/THIRD_PARTY_V09.md','webzentrale/backend/tests/test_central_v10.py'):sources.append(ROOT/name)
for name in ('build_firmware_v10.py','build_windows_v10.py','run_network_elena_tests.py','generate_logo_v10.py','render_central_v10.py','preview_ui_v10.py','build_manual_v10.py','build_installation_v10.py','test_elena_queue_v10.py','package_elena_v10.py','requirements_build_v10.txt','doc_graphics.py','draw_customer_concept.py','build_illustrated_v07.py'):sources.append(ROOT/'tools'/name)
for name in ('sim.h','elena_config.h','elena_journal.h','elena_http.h','elena_sample.h','elena_ca.h','calendar.h'):sources.append(ROOT/'simulator_rp2040/src'/name)
sources.extend([ROOT/'simulator_rp2040/tests/network_tests.cpp',ROOT/'simulator_rp2040/assets/elena-ui.png',ROOT/'simulator_rp2040/assets/elena.ico'])
sources.extend(p for p in (ROOT/'docs/licenses').rglob('*') if p.is_file());sources.extend(p for p in (DOC/'ui').glob('*') if p.is_file())
sourcehashes={p.relative_to(ROOT).as_posix():digest(p) for p in sorted(set(sources))};(SW/'Quellcode_SHA256.json').write_text(json.dumps(sourcehashes,indent=2),encoding='utf-8')
def archive(name,entries):
    target=OUT/name
    with tempfile.TemporaryDirectory(prefix='elena-v010-') as td:
        z=Path(td)/name
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
            for path,arc in sorted(set(entries),key=lambda x:x[1]):out.write(path,arc)
        with zipfile.ZipFile(z) as test:assert test.testzip() is None
        shutil.copy2(z,target)
    print(json.dumps({'zip':str(target),'bytes':target.stat().st_size}),flush=True);return target
sourcezip=archive('ELENA_Labor_V010_Quellcode.zip',[(p,p.relative_to(ROOT).as_posix()) for p in set(sources)]+[(SW/'LIESMICH.txt','LIESMICH_V010.txt')])
entries=[(OUT/'START_SOFTWARE_V10.html','START_SOFTWARE_V10.html'),(sourcezip,sourcezip.name)]
for base in (SW,DOC,INSTALL):entries.extend((p,p.relative_to(OUT).as_posix()) for p in base.rglob('*') if p.is_file() and 'logs' not in p.relative_to(base).parts)
complete=archive('ELENA_Labor_V010_komplett.zip',entries)
(OUT/'ELENA_Labor_V010_SHA256.json').write_text(json.dumps({p.name:digest(p) for p in (sourcezip,complete)},indent=2),encoding='utf-8')
print('V0.10 delivery validation passed')
