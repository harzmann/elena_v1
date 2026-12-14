"""Deliver the Windows-only taskbar correction; keep V0.11.2 firmware intact."""
from pathlib import Path
import hashlib,json,os,shutil,tempfile,types,zipfile
from PyInstaller.archive.readers import CArchiveReader
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_taskbar';BASE=ROOT/'output/software_v11_wlan'
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11/dist/ELENA-Konfiguration'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
gui=json.loads((OUT/'GUI_Starttest.json').read_text());brand=gui['windows_branding']
assert gui['gui']=='ok' and all(brand[k] for k in ['app_id_correct','large_window_icon_correct','small_window_icon_correct'])
assert json.loads((OUT/'Source_GUI_Starttest.json').read_text())['windows_branding']['app_id_correct']
assert not json.loads((OUT/'EXE_Loopbacktest.json').read_text())['errors']
assert json.loads((OUT/'Pruefungen/Tests.json').read_text())['success']
assert json.loads((OUT/'App_Logo_Pruefung.json').read_text())['exact_supplied_icon_frames']
exe=OUT/'ELENA-Konfiguration/ELENA-Konfiguration.exe';assert digest(exe)==digest(LOCAL/'ELENA-Konfiguration.exe')
pyz=CArchiveReader(str(exe)).open_embedded_archive('PYZ.pyz');code=pyz.extract('notruf_simulator.windows_branding')
assert 'EHSystemhaus.ELENA.Konfiguration' in code.co_consts
code=pyz.extract('notruf_simulator.flash');program=next(c for c in code.co_consts if isinstance(c,types.CodeType) and c.co_name=='program');assert 'dio' in program.co_consts and 'qio' not in program.co_consts
images=json.loads((BASE/'Firmware_SHA256.json').read_text())
for rel,expected in images.items():assert digest(OUT/rel)==expected,rel
for target in [OUT/'ELENA-Konfiguration/_internal/firmware_bins',LOCAL/'_internal/firmware_bins']:shutil.copytree(OUT/'firmware',target,dirs_exist_ok=True)
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md','NEU_V011_2.md','BOOTFIX.md','Technische_Dokumentation.md','Einrichtung_Webzentrale.md','Firmware_SHA256.json']:shutil.copyfile(BASE/name,OUT/name)
(OUT/'README.txt').write_text('''ELENA-Konfiguration V0.11.3 – ELENA-Symbol in der Taskleiste

ZIP vollständig in einen neuen Ordner entpacken. Die bisherige Anwendung
schließen und ELENA-Konfiguration/ELENA-Konfiguration.exe aus diesem Paket
starten. Der Ordner _internal gehört weiterhin zum Programm.

Korrigiert: eigene Windows-AppUserModelID statt Zuordnung zum Python-/Tk-
Interpreter. Das originale ELENA-Icon ist für EXE, Tk-Standardfenster und
beide nativen Fenster-Icon-Größen ausdrücklich gesetzt. App-Kennung und
native Symbole wurden in der gebauten EXE mit Windows-APIs geprüft.

Die Firmware bleibt unverändert auf V0.11.2. Kein erneutes Flashen nötig.
WLAN-Symbol, gepufferte Anzeige, DIO-Bootfix und IP-Vorschläge bleiben erhalten.

Konfiguration an das Gerät senden: Bei der ersten Einrichtung einmal
Verbundschlüssel erzeugen, anschließend Speichern + Neustart wählen.
Nach dem Neustart erneut Verbinden / Lesen anklicken. Den gemeinsamen
Verbundschlüssel auch in beiden Sprechstellen verwenden.

Prüfungen: GUI_Starttest.json enthält die Windows-App-Kennung und den
Vergleich beider nativen Fenster-Icon-Handles; App_Logo_Pruefung.json
bestätigt die originalen EXE-Icon-Bilddaten. Weitere Tests: Pruefungen/.
Die tatsächliche Darstellung eines bereits angehefteten alten Programmstarts
ist nicht durch diese API-Messung geprüft.
''',encoding='utf-8-sig')
validation={'desktop_version':'0.11.3','firmware_version':'0.11.2','firmware_unchanged':True,'windows_branding':brand,'original_exe_icons_verified':True,'host_tests':10,'gui_start':'passed','loopback_start':'passed','hardware_flashed_for_this_update':False,'taskbar_screenshot_inspected':False,'exe_sha256':digest(exe)}
(OUT/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
entries={}
for p in LOCAL.rglob('*'):
    if p.is_file():entries['ELENA-Konfiguration/'+p.relative_to(LOCAL).as_posix()]=p
for child in OUT.iterdir():
    if child.name in ['ELENA-Konfiguration','logs','SHA256.json','Paketnachweis.json']:continue
    if child.is_file():entries[child.name]=child
    else:
        for p in child.rglob('*'):
            if p.is_file():entries[p.relative_to(OUT).as_posix()]=p
manifest={rel:digest(p) for rel,p in sorted(entries.items())};(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2));entries['SHA256.json']=OUT/'SHA256.json'
target=ROOT/'output/ELENA_Labor_V011_3_Taskleiste.zip';prefix='ELENA_Labor_V011_3_Taskleiste/'
with tempfile.TemporaryDirectory(prefix='elena-taskbar-v113-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(entries.items()):z.write(p,prefix+rel)
    with zipfile.ZipFile(local) as z:
        for rel,expected in manifest.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
        for rel,expected in images.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(entries)},indent=2))
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'windows_branding':brand}))
