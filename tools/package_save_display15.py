"""Package the shared save toolbar and the central's rebuilt RGB SDK."""
from pathlib import Path
import hashlib,json,os,shutil,tempfile,types,zipfile
from PyInstaller.archive.readers import CArchiveReader
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_speichern';BASE=ROOT/'output/software_v11_wlan_diagnose'
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11/dist/ELENA-Konfiguration'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
gui=json.loads((OUT/'GUI_Starttest.json').read_text());brand=gui['windows_branding']
assert gui['gui']=='ok' and all(brand[k] for k in ['app_id_correct','large_window_icon_correct','small_window_icon_correct'])
assert not json.loads((OUT/'EXE_Loopbacktest.json').read_text())['errors']
icons=json.loads((OUT/'App_Logo_Pruefung.json').read_text());assert icons['exact_supplied_icon_frames'] and icons['version']=='0.11.5'
layout=json.loads((OUT/'Pruefungen/Speicherleiste_UI.json').read_text());assert layout['single_save_button']==1 and len(layout['checks'])==6
for name in ['Adress_UI_Tests.log','Flash_Tests.log']:assert (OUT/'Pruefungen'/name).read_text(encoding='utf-8-sig').rstrip().endswith('OK')
hardware=json.loads((OUT/'Pruefungen/Hardware_Display.json').read_text());assert hardware['success'] and hardware['public_configuration_unchanged']
exe=OUT/'ELENA-Konfiguration/ELENA-Konfiguration.exe';assert digest(exe)==digest(LOCAL/'ELENA-Konfiguration.exe')
pyz=CArchiveReader(str(exe)).open_embedded_archive('PYZ.pyz')
def constants(code):
    for c in code.co_consts:
        if isinstance(c,types.CodeType):yield from constants(c)
        else:yield c
ui=pyz.extract('notruf_simulator.ui');app=next(c for c in ui.co_consts if isinstance(c,types.CodeType) and c.co_name=='App')
usb=next(c for c in app.co_consts if isinstance(c,types.CodeType) and c.co_name=='_usb_ui')
assert 'Speichern + Neustart' in usb.co_consts
for method in ['_network_ui','_central_ui']:
    code=next(c for c in app.co_consts if isinstance(c,types.CodeType) and c.co_name==method)
    assert 'Alle Einstellungen speichern + Neustart' not in code.co_consts
previous=CArchiveReader(str(BASE/'ELENA-Konfiguration/ELENA-Konfiguration.exe')).open_embedded_archive('PYZ.pyz')
old=next(c for c in previous.extract('notruf_simulator.ui').co_consts if isinstance(c,types.CodeType) and c.co_name=='App')
old_save=next(c for c in old.co_consts if isinstance(c,types.CodeType) and c.co_name=='save_config')
new_save=next(c for c in app.co_consts if isinstance(c,types.CodeType) and c.co_name=='save_config')
assert old_save.co_code==new_save.co_code and list(constants(old_save))==list(constants(new_save))
program=next(c for c in pyz.extract('notruf_simulator.flash').co_consts if isinstance(c,types.CodeType) and c.co_name=='program')
assert 'dio' in program.co_consts and 'qio' not in program.co_consts
assert 'EHSystemhaus.ELENA.Konfiguration' in pyz.extract('notruf_simulator.windows_branding').co_consts
images=json.loads((OUT/'Firmware_SHA256.json').read_text())
old_images=json.loads((BASE/'Firmware_SHA256.json').read_text())
for rel,expected in images.items():
    assert digest(OUT/rel)==expected,rel
    if '/zentrale/' not in rel:assert expected==old_images[rel]
for name,expected in hardware['flashed_sha256'].items():assert digest(OUT/'firmware/zentrale'/name)==expected,name
for role in ['zentrale','fahrkorb','maschinenraum']:assert (OUT/'firmware'/role/'bootloader.bin').read_bytes()[2]==2
for target in [OUT/'ELENA-Konfiguration/_internal/firmware_bins',LOCAL/'_internal/firmware_bins']:shutil.copytree(OUT/'firmware',target,dirs_exist_ok=True)
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md']:shutil.copyfile(ROOT/name,OUT/name)
for source,target in [('docs/SOFTWARE_V11_5.md','NEU_V011_5.md'),('docs/SOFTWARE_V11_4.md','NEU_V011_4.md'),('docs/SOFTWARE_V11_2.md','NEU_V011_2.md'),('docs/BOOTFIX_V011_1.md','BOOTFIX.md'),('docs/SOFTWARE_V11.md','Technische_Dokumentation.md'),('webzentrale/docs/INTERNET_TELEFONIE_V11.md','Einrichtung_Webzentrale.md')]:shutil.copyfile(ROOT/source,OUT/target)
(OUT/'README.txt').write_text('''ELENA Labor V0.11.5 – Gemeinsame Speicherleiste und RGB-SDK

Paket vollständig in einen neuen Ordner entpacken. Alte Anwendung schließen.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten; _internal beibehalten.

Die gemeinsame Schaltfläche Speichern + Neustart steht oben rechts neben
Trennen, oberhalb aller Einstellungs-Tabs. Sie überträgt alle Einstellungen
für das angeschlossene Gerät zusammen. Danach erneut verbinden.

Windows-Tool und Zentrale: V0.11.5. Sprechstellen: unverändert V0.11.4.
Die neue Speicherleiste benötigt keinen Firmwarewechsel. Die Anzeigeänderung
der Zentrale benötigt die neue Zentralen-Firmware aus diesem Paket.

RGB-Anzeige: SDK neu gebaut mit PSRAM-XIP und internem RGB-Interruptpfad,
damit interne Flash-Schreibvorgänge den Bildspeicher nicht mehr sperren.
TLS-Speicher im externen RAM entlastet den internen Speicher.
Der HTTPS-Telemetrieworker läuft auf Kern 1 und gibt regelmäßig Rechenzeit
frei. Der Watchdog bleibt eingeschaltet.
Simulator, Telemetrie und Displayaktualisierung bleiben eingeschaltet.
Kein vollständiges Löschen von Flash oder Konfiguration erforderlich.

Bedienung: NEU_V011_5.md. Nachweise: Pruefungen/. Der Hardwarebericht
belegt Laufzeit und tatsächlich aktive SDK-Optionen. Das ruhige Display
wurde zusätzlich vom Anwender bei laufender Telemetrie bestätigt.
DIO-Bootfix, WLAN-Diagnose, IP-Vorschläge und ELENA-App-Icon bleiben erhalten.
''',encoding='utf-8-sig')
validation={'desktop_version':'0.11.5','central_version':'0.11.5','station_version':'0.11.4','station_firmware_unchanged':True,'layout_checks':6,'regression_tests':5,'save_handler_bytecode_unchanged':True,'windows_branding':brand,'original_exe_icons_verified':True,'physical_central_flashed_and_started':True,'physical_station_tested':False,'visual_confirmation':hardware.get('visual_confirmation',False),'firmware_sha256':images,'exe_sha256':digest(exe)}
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
manifest={rel:digest(p) for rel,p in sorted(entries.items())}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2));entries['SHA256.json']=OUT/'SHA256.json'
target=ROOT/'output/ELENA_Labor_V011_5_Speicherleiste_Display.zip';prefix='ELENA_Labor_V011_5_Speicherleiste_Display/'
with tempfile.TemporaryDirectory(prefix='elena-v115-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(entries.items()):z.write(p,prefix+rel)
    with zipfile.ZipFile(local) as z:
        for rel,expected in manifest.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
        for role in ['zentrale','fahrkorb','maschinenraum']:
            for name in ['bootloader.bin','partitions.bin','firmware.bin']:assert z.read(prefix+f'firmware/{role}/{name}')==z.read(prefix+f'ELENA-Konfiguration/_internal/firmware_bins/{role}/{name}')
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(entries)},indent=2))
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'save_handler_unchanged':True}))
