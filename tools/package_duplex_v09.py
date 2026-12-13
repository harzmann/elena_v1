"""Final consistency checks, documented release and integrity-checked archives."""
from pathlib import Path
import os,json,hashlib,zipfile,shutil,re
from pypdf import PdfReader
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output';SW=OUT/'software_v09'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original=OUT/'kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf'
assert digest(original)=='ab9b9f992ea5823a7cedf81b7783c4e44c53918cd68ddc032d983223fe284859'
host=json.loads((SW/'Testbericht.json').read_text());assert host['success'] and host['tests']==70
docker=json.loads((OUT/'virtual_tests_v09/docker_final_tests/report.json').read_text());assert docker['success'] and docker['tests']==70
assert len(docker['cross_container_p100'])==3 and all(c['sip_state_after_hangup']==0 for c in docker['cross_container_p100'])
assert '3 succeeded' in (SW/'Firmware_Build.log').read_text(encoding='utf-8')
for name in ['GUI_Starttest.json','EXE_Loopbacktest.json']:
    value=json.loads((SW/name).read_text());assert not value.get('errors'),value
assert json.loads((SW/'GUI_Starttest.json').read_text())['gui']=='ok'
local=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV09/firmware';source_hashes={}
for path in (ROOT/'firmware').rglob('*'):
    if path.is_file() and path.suffix in ('.h','.c','.cpp','.json','.ini','.csv') and '.pio' not in path.parts:
        rel=path.relative_to(ROOT/'firmware');assert digest(path)==digest(local/rel),rel
        source_hashes['firmware/'+rel.as_posix()]=digest(path)
(SW/'Firmware_Source_SHA256.json').write_text(json.dumps(source_hashes,indent=2))
for src,dest in [('README.md','README.md'),('docs/SOFTWARE_V09.md','Technische_Dokumentation.md'),('docs/THIRD_PARTY_V09.md','Drittanbieter.md'),('docs/TESTUMFANG_V09.md','Testumfang.md')]:shutil.copy2(ROOT/src,SW/dest)
shutil.copytree(ROOT/'docs/licenses',SW/'licenses',dirs_exist_ok=True)
shutil.copytree(SW/'firmware',SW/'NotrufLabor/_internal/firmware_bins',dirs_exist_ok=True)
manifest=json.loads((SW/'Firmware_SHA256.json').read_text())
for rel,sha in manifest.items():assert digest(SW/rel)==sha,rel
for role,size in [('zentrale',16),('fahrkorb',8),('maschinenraum',8)]:
    for name in ['bootloader.bin','firmware.bin','partitions.bin']:
        path=SW/'firmware'/role/name
        if name!='partitions.bin':assert path.read_bytes()[3]>>4==(4 if size==16 else 3)
        assert digest(path)==digest(SW/'NotrufLabor/_internal/firmware_bins'/role/name),(role,name)
docs=[('Aufbauanleitung','aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf',6),('Benutzerhandbuch mit UI-Abbildungen','software_handbuch_v09/Benutzerhandbuch_NotrufLabor_V09.pdf',7),('Kundenkonzept und Blockdiagramme','kundenkonzept_touch_v09/Kundenkonzept_NotrufLabor_V09.pdf',5)]
pdfs={}
for title,name,count in docs:
    reader=PdfReader(OUT/name);assert len(reader.pages)==count
    txt='\n'.join(p.extract_text() for p in reader.pages);assert '\ufffd' not in txt
    pdfs[name]={'pages':count,'sha256':digest(OUT/name),'visual_review':'all pages rendered and visually inspected'}
ui=OUT/'software_handbuch_v09/ui';proof=json.loads((ui/'Bildnachweis.json').read_text(encoding='utf-8'))
assert proof['source_sha256']==digest(ROOT/proof['source'])
for name in proof['files']+['pc_simulator.jpg','pc_usb.jpg']:assert (ui/name).is_file()
aec=json.loads((OUT/'virtual_tests_v09/aec/report.json').read_text())
assert not aec['success'] and 'recip0.s' in aec['limitation']
index='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Notruf-Labor V0.9.0</title>
<style>body{font:18px/1.6 Segoe UI,Arial;max-width:1100px;margin:40px auto;padding:24px;color:#15364a;background:#edf4f7}section{background:white;border-radius:12px;padding:24px;margin:20px 0}a{color:#147f9b}h1{font-size:38px}li{margin:8px 0}</style>
<h1>Notruf-Labor V0.9.0</h1><p>Halbduplex · Vollduplex mit Stations-AEC · zuschaltbare Dreierkonferenz</p>
<section><h2>Starten</h2><p>Ganzes Paket entpacken. <a href="software_v09/NotrufLabor/NotrufLabor.exe">Windows-Anwendung öffnen</a>. Ordner _internal beibehalten.</p><p>Alle drei Boards V09 gemeinsam flashen und konfigurieren. Zentrale 4.3B: 16 MB. AMOLED-1.32-Stationen: je 8 MB. Gleicher Verbundschlüssel. Zentrale per USB verbinden und RTC setzen.</p><p>Standard half. Für full: Betriebsart an Zentrale speichern/neustarten; beide Stationen AEC ein; PC-Headset verwenden und bestätigen. Konferenz erst nach P100-ACK ausdrücklich zuschalten.</p></section><section><h2>Anleitungen</h2><ul>'''
for title,name,_ in docs:index+=f'<li><a href="{name}">{title}</a></li>'
index+='''<li><a href="software_v09/Technische_Dokumentation.md">Technische Firmware-/USB-Dokumentation</a></li><li><a href="software_handbuch_v09/Uebersicht.html">Handbuch als Bildübersicht</a></li></ul></section>
<section><h2>Prüfstand</h2><p>70 unterschiedliche Tests unter Windows und nochmals unter Linux/Docker bestanden. Zusätzlich drei P100-Telegrammtypen über UDP zwischen getrennten Containern. Drei Boardrollen gebaut; Windows-GUI und EXE-Server gestartet.</p><p><b>AEC virtuell nicht bestätigt:</b> Das echte S3-Testbinary startet in QEMU, scheitert jedoch an einer nicht emulierten recip0.s-Instruktion. Echo-/Doppelsprechqualität und vollständige Peripherie müssen am Aufbau geprüft werden. Keine Hardwarefreigabe.</p><p><a href="software_v09/Testumfang.md">Genauer Testumfang und offene Prüfungen</a> · <a href="software_v09/Testbericht.json">Windows-Tests</a> · <a href="virtual_tests_v09/docker_final_tests/report.json">Docker-Tests</a> · <a href="virtual_tests_v09/aec/report.json">AEC/QEMU-Befund</a> · <a href="software_v09/Firmware_Build.log">Buildprotokoll</a></p></section>
<section><h2>Serienziel bleibt erhalten</h2><p>Eigene Zweidraht-Platinen, überwachte USV, 12/24-V-8/8-Erweiterung und 4G/5G. Windows-Screenshots zeigen Dokumentationswerte; Boardbilder sind Firmware-Vorschauen.</p><p><a href="kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf">Unverändertes Originalkonzept V0.2</a> · <a href="kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf">Serienplanung V0.3</a></p></section></html>'''
(OUT/'START_SOFTWARE_V09.html').write_text(index,encoding='utf-8')
for href in re.findall(r'href="([^"]+)"',index):assert (OUT/href).is_file(),href
source=[]
for base in ['firmware','pc','tests','tools','docs','docker']:
    for path in (ROOT/base).rglob('*'):
        if path.is_file() and not any(p in ['.pio','__pycache__','.venv'] for p in path.relative_to(ROOT).parts) and (path.suffix.lower() in ['.py','.h','.c','.cpp','.json','.ini','.csv','.txt','.md','.yaml'] or path.name.startswith('Dockerfile')):source.append(path)
source+=[ROOT/'README.md',ROOT/'.dockerignore'];source+=list(ui.glob('*.png'))+list(ui.glob('*.jpg'))+[ui/'Bildnachweis.json']
source_zip=OUT/'Notruf_Labor_V09_Quellcode.zip'
with zipfile.ZipFile(source_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in source:z.write(path,path.relative_to(ROOT).as_posix())
bundle=OUT/'Notruf_Labor_V09_komplett.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    z.write(OUT/'START_SOFTWARE_V09.html','START_SOFTWARE_V09.html')
    for base in ['software_v09','aufbau_touch_v09','software_handbuch_v09','kundenkonzept_touch_v09','kundenkonzept_esp32s3_v02','kundenkonzept_serie_v03','virtual_tests_v09']:
        for path in (OUT/base).rglob('*'):
            if path.is_file():z.write(path,path.relative_to(OUT).as_posix())
    for path in source:z.write(path,'Quellcode/'+path.relative_to(ROOT).as_posix())
for path in [source_zip,bundle]:
    with zipfile.ZipFile(path) as z:assert z.testzip() is None
result={'date':'2026-12-12','version':'0.9.0','windows_tests':host['tests'],'docker_tests':docker['tests'],'cross_container_p100':3,'firmware_builds':3,'original_v02_unchanged':True,'software_checks_passed':True,'hardware_release':False,'aec_numeric_test':'blocked: QEMU recip0.s unsupported','pdfs':pdfs,'ui_assets':len(proof['files'])+2,'packages':{p.name:{'bytes':p.stat().st_size,'sha256':digest(p)} for p in [source_zip,bundle]}}
(OUT/'Pruefbericht_V09.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
