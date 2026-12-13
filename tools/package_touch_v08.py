"""Validate/package the touch firmware, Windows app, illustrated docs and source."""
from pathlib import Path
import os,json,hashlib,zipfile,shutil,re
from pypdf import PdfReader
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output';SW=OUT/'software_v08'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original=OUT/'kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf'
assert digest(original)=='ab9b9f992ea5823a7cedf81b7783c4e44c53918cd68ddc032d983223fe284859'
report=json.loads((SW/'Testbericht.json').read_text(encoding='utf-8'));assert report['success'] and report['tests']==40
for name in ['GUI_Starttest.json','EXE_Loopbacktest.json']:
    value=json.loads((SW/name).read_text(encoding='utf-8'));assert not value.get('errors'),value
assert json.loads((SW/'GUI_Starttest.json').read_text())['gui']=='ok'
assert '3 succeeded' in (SW/'Firmware_Build.log').read_text(encoding='utf-8')
local=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV08/firmware';source_hashes={}
for path in (ROOT/'firmware').rglob('*'):
    if path.is_file() and path.suffix in ('.h','.c','.cpp','.json','.ini','.csv') and '.pio' not in path.parts:
        rel=path.relative_to(ROOT/'firmware');assert digest(path)==digest(local/rel),rel
        source_hashes['firmware/'+rel.as_posix()]=digest(path)
(SW/'Firmware_Source_SHA256.json').write_text(json.dumps(source_hashes,indent=2),encoding='utf-8')
for src,dest in [('README.md','README.md'),('docs/SOFTWARE_V08.md','Technische_Dokumentation.md'),('docs/THIRD_PARTY_V08.md','Drittanbieter.md')]:shutil.copy2(ROOT/src,SW/dest)
shutil.copytree(ROOT/'docs/licenses',SW/'licenses',dirs_exist_ok=True)
shutil.copy2(ROOT/'docs/TESTUMFANG_V082.md',SW/'Testumfang.md')
shutil.copy2(ROOT/'docs/VOLLDUPLEX_UND_VIRTUELLE_TESTS.md',SW/'Vollduplex_und_virtuelle_Tests.md')
shutil.copy2(ROOT/'docs/SOFTWARE_V07.md',SW/'SOFTWARE_V07.md')
docs=[('Aufbauanleitung','aufbau_touch_v08/Aufbauanleitung_Touch_NotrufLabor_V08.pdf',9),('Benutzerhandbuch mit UI-Abbildungen','software_handbuch_v08/Benutzerhandbuch_NotrufLabor_Touch_V08.pdf',17),('Kundenkonzept','kundenkonzept_touch_v08/Kundenkonzept_Touch_NotrufLabor_V08.pdf',5)]
pdfs={}
for title,name,count in docs:
    reader=PdfReader(OUT/name);assert len(reader.pages)==count
    txt='\n'.join(p.extract_text() for p in reader.pages);assert '\ufffd' not in txt and 'Zeit' in txt
    pdfs[name]={'pages':count,'sha256':digest(OUT/name)}
manifest=json.loads((SW/'Firmware_SHA256.json').read_text())
for rel,sha in manifest.items():assert digest(SW/rel)==sha,rel
for role,size in [('zentrale',16),('fahrkorb',8),('maschinenraum',8)]:
    for name in ['bootloader.bin','firmware.bin']:
        path=SW/'firmware'/role/name;assert path.read_bytes()[3]>>4==(4 if size==16 else 3)
        assert digest(path)==digest(SW/'NotrufLabor/_internal/firmware_bins'/role/name),(role,name)
ui=OUT/'software_handbuch_v08/ui';proof=json.loads((ui/'Bildnachweis.json').read_text(encoding='utf-8'))
assert proof['source_sha256']==digest(ROOT/proof['source'])
for name in proof['files']+['pc_simulator.png','pc_usb.png','pc_hilfe.png']:assert (ui/name).is_file()
index='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Notruf-Labor V0.8.2</title>
<style>body{font:18px/1.6 Segoe UI,Arial;max-width:1100px;margin:40px auto;padding:24px;color:#15364a;background:#edf4f7}section{background:white;border-radius:12px;padding:24px;margin:20px 0}a{color:#147f9b}h1{font-size:38px}li{margin:8px 0}</style>
<h1>Notruf-Labor V0.8.2</h1><p>4,3B-Zentrale · zwei 1,32-Zoll-AMOLED-Sprechstellen · WLAN · gemeinsame Zeit</p>
<section><h2>Starten</h2><p>Ganzes Paket entpacken. <a href="software_v08/NotrufLabor/NotrufLabor.exe">Windows-Anwendung öffnen</a>. Ordner _internal beibehalten.</p><p>Jedes Board einzeln über USB flashen und konfigurieren. Zentrale: 16 MB; Sprechstellen: 8 MB. Danach Zentrale verbinden und <b>RTC setzen</b>. Beide Stationen übernehmen die Zeit automatisch.</p></section><section><h2>Anleitungen</h2><ul>'''
for title,name,_ in docs:index+=f'<li><a href="{name}">{title}</a></li>'
index+='''<li><a href="aufbau_touch_v08/Verdrahtung_V08.csv">Verdrahtung als CSV</a></li><li><a href="software_v08/Technische_Dokumentation.md">Technische Firmware-/USB-Dokumentation</a></li><li><a href="software_handbuch_v08/Uebersicht.html">Handbuch als Bildübersicht</a></li></ul></section>
<section><h2>Prüfstand</h2><p>40 Hosttests bestanden, drei Firmware-Builds erfolgreich, Windows-GUI und SIP/RTP-Server über Loopback geprüft. Reale Flash-, Touch-, RTC-, SD- und Audioprüfung stehen aus.</p><p>Windows-Abbildungen sind echte Screenshots mit Beispielwerten. Board-Ansichten sind gekennzeichnete Firmware-Vorschauen, keine Hardwareaufnahmen.</p><p><a href="software_v08/Testbericht.json">Testbericht</a> · <a href="software_v08/Firmware_Build.log">Buildprotokoll</a></p></section>
<section><h2>Service und Testumfang</h2><p>Maschinenraum verbindet lokal zum Fahrkorb, ohne PC/P100. Fahrkorb-Notruf hat Vorrang. Aktuell Halbduplex, keine Vollduplex-AEC.</p><p><a href="virtual_tests_v082/run_02/tests/report.json">Erfolgreicher Docker-Test</a> · <a href="software_v08/Testumfang.md">Testumfang und offene Prüfungen</a></p></section><section><h2>Serienziel bleibt erhalten</h2><p>Eigene Zweidraht-Platine, überwachte USV, 12/24-V-8/8-Erweiterung und unabhängige Notruf-/P100-Prüfung.</p><p><a href="kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf">Unverändertes Originalkonzept V0.2</a> · <a href="kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf">Serienplanung V0.3</a></p></section></html>'''
(OUT/'START_SOFTWARE_V08.html').write_text(index,encoding='utf-8')
for href in re.findall(r'href="([^"]+)"',index):assert (OUT/href).is_file(),href
virtual=json.loads((OUT/'virtual_tests_v082/run_02/tests/report.json').read_text(encoding='utf-8'));assert virtual['success'] and virtual['tests']==40 and len(virtual['cross_container_p100'])==3
for call in virtual['cross_container_p100']:assert call['sip_state_after_hangup']==0
source=[]
for base in ['firmware','pc','tests','tools','docs','docker']:
    for path in (ROOT/base).rglob('*'):
        if path.is_file() and not any(p in ['.pio','__pycache__','.venv'] for p in path.relative_to(ROOT).parts) and (path.suffix.lower() in ['.py','.h','.c','.cpp','.json','.ini','.csv','.txt','.md','.yaml'] or path.name=='Dockerfile'):source.append(path)
source+=[ROOT/'README.md',ROOT/'START_HIER.txt',ROOT/'.dockerignore'];source+=list(ui.glob('*.png'))+[ui/'Bildnachweis.json']
source_zip=OUT/'Notruf_Labor_V08_Quellcode.zip'
with zipfile.ZipFile(source_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in source:z.write(path,path.relative_to(ROOT).as_posix())
bundle=OUT/'Notruf_Labor_V08_komplett.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    z.write(OUT/'START_SOFTWARE_V08.html','START_SOFTWARE_V08.html')
    for base in ['software_v08','aufbau_touch_v08','software_handbuch_v08','kundenkonzept_touch_v08','kundenkonzept_esp32s3_v02','kundenkonzept_serie_v03','virtual_tests_v082']:
        for path in (OUT/base).rglob('*'):
            if path.is_file():z.write(path,path.relative_to(OUT).as_posix())
    for path in source:z.write(path,'Quellcode/'+path.relative_to(ROOT).as_posix())
for path in [source_zip,bundle]:
    with zipfile.ZipFile(path) as z:assert z.testzip() is None
result={'date':'2026-12-12','version':'0.8.2','host_tests':report['tests'],'firmware_builds':3,'original_v02_unchanged':True,'pdfs':pdfs,'ui_assets':len(proof['files'])+3,'scope':'Host tests/builds/UI previews verified. Physical board commissioning still required.','packages':{p.name:{'bytes':p.stat().st_size,'sha256':digest(p)} for p in [source_zip,bundle]}}
(OUT/'Pruefbericht_V08.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
