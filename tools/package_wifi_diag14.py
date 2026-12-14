"""Deliver verified V0.11.4 Windows app and all three firmware variants."""
from pathlib import Path
import hashlib,json,os,shutil,tempfile,types,zipfile
from PyInstaller.archive.readers import CArchiveReader
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_wlan_diagnose'
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11/dist/ELENA-Konfiguration'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

tests=json.loads((OUT/'Pruefungen/Tests.json').read_text());assert tests['success']
hardware=json.loads((OUT/'Pruefungen/Hardware_WLAN.json').read_text());assert hardware['success']
assert hardware['public_configuration_unchanged']
assert '3 succeeded' in (OUT/'Firmware_Build.log').read_text(encoding='utf-8')
gui=json.loads((OUT/'GUI_Starttest.json').read_text());brand=gui['windows_branding']
assert gui['gui']=='ok' and all(brand[k] for k in ['app_id_correct','large_window_icon_correct','small_window_icon_correct'])
assert not json.loads((OUT/'EXE_Loopbacktest.json').read_text())['errors']
icons=json.loads((OUT/'App_Logo_Pruefung.json').read_text());assert icons['exact_supplied_icon_frames'] and icons['version']=='0.11.4'
exe=OUT/'ELENA-Konfiguration/ELENA-Konfiguration.exe';assert digest(exe)==digest(LOCAL/'ELENA-Konfiguration.exe')
pyz=CArchiveReader(str(exe)).open_embedded_archive('PYZ.pyz')
code=pyz.extract('notruf_simulator.flash');program=next(c for c in code.co_consts if isinstance(c,types.CodeType) and c.co_name=='program')
assert 'dio' in program.co_consts and 'qio' not in program.co_consts
ui=pyz.extract('notruf_simulator.ui');app=next(c for c in ui.co_consts if isinstance(c,types.CodeType) and c.co_name=='App')
assert {'central_ip_state','use_central_ip','usb_result'}<={c.co_name for c in app.co_consts if isinstance(c,types.CodeType)}
def constants(code):
    for c in code.co_consts:
        if isinstance(c,types.CodeType):yield from constants(c)
        else:yield c
assert 'wifi_diagnose' in set(c for c in constants(app) if isinstance(c,str))
assert 'EHSystemhaus.ELENA.Konfiguration' in pyz.extract('notruf_simulator.windows_branding').co_consts
images=json.loads((OUT/'Firmware_SHA256.json').read_text())
for rel,expected in images.items():assert digest(OUT/rel)==expected,rel
for name,expected in hardware['flashed_sha256'].items():assert digest(OUT/'firmware/zentrale'/name)==expected,name
for role in ['zentrale','fahrkorb','maschinenraum']:assert (OUT/'firmware'/role/'bootloader.bin').read_bytes()[2]==2
for target in [OUT/'ELENA-Konfiguration/_internal/firmware_bins',LOCAL/'_internal/firmware_bins']:shutil.copytree(OUT/'firmware',target,dirs_exist_ok=True)
proof=json.loads((OUT/'Vorschau/Bildnachweis.json').read_text());assert digest(ROOT/proof['source'])==proof['source_sha256']
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md']:shutil.copyfile(ROOT/name,OUT/name)
for source,target in [('docs/SOFTWARE_V11_4.md','NEU_V011_4.md'),('docs/SOFTWARE_V11_2.md','NEU_V011_2.md'),('docs/BOOTFIX_V011_1.md','BOOTFIX.md'),('docs/SOFTWARE_V11.md','Technische_Dokumentation.md'),('webzentrale/docs/INTERNET_TELEFONIE_V11.md','Einrichtung_Webzentrale.md')]:shutil.copyfile(ROOT/source,OUT/target)
(OUT/'README.txt').write_text('''ELENA Labor V0.11.4 – WLAN-Diagnose

Paket vollständig in einen neuen Ordner entpacken. Alte Anwendung schließen.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten; _internal beibehalten.

Firmware und Windows-Tool: V0.11.4. Neue Displayfunktion auf der Zentrale:
Diagnose -> WLAN Diagnose. Anzeige von SSID, Anmeldung, IP, Gateway, DNS,
Empfang, Kanal und Fehlerhinweisen. Keine Ausgabe von Kennwörtern/Schlüsseln.
Die Prüfung läuft asynchron bis zu 18 Sekunden. Rufe haben Vorrang.
USB-Tool: WLAN-Diagnose starten, danach Status lesen für den Befund.

Korrigiert: Ein fehlender Sprechstellen-Verbundschlüssel blockiert nicht mehr
den WLAN-Start. Für die Kopplung der Sprechstellen wird er weiter benötigt.
Es wird kein Schlüssel automatisch angelegt, vorhandene Konfiguration bleibt.

Bedienung und Installation: NEU_V011_4.md. Alle drei Firmwarevarianten sind
im Flashdialog enthalten. Die angeschlossene Zentrale wurde aktualisiert;
Sprechstellen-Hardware wurde nicht geflasht. DIO-Bootfix, DMA-Bildpuffer,
Zentralen-IP-Vorschlag und natives ELENA-App-Icon bleiben enthalten.

Prüfungen: Pruefungen/. Der Hardwarebericht enthält den gemessenen WLAN-
Befund. Die Grafiken unter Vorschau/ verwenden beispielhafte Statuswerte.
WLAN mit IP bestätigt nicht automatisch Internet, ELENA oder P100.
''',encoding='utf-8-sig')
validation={'desktop_version':'0.11.4','firmware_version':'0.11.4','host_tests':tests['tests'],'roles_built':3,'windows_branding':brand,'original_exe_icons_verified':True,'gui_start':'passed','loopback_start':'passed','physical_central_flashed_and_started':True,'physical_station_tested':False,'live_wifi_diagnosis':hardware['wlan_connected'],'internet_elena_tested':False,'firmware_sha256':images,'exe_sha256':digest(exe)}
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
target=ROOT/'output/ELENA_Labor_V011_4_WLANDiagnose.zip';prefix='ELENA_Labor_V011_4_WLANDiagnose/'
with tempfile.TemporaryDirectory(prefix='elena-wlan-v114-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(entries.items()):z.write(p,prefix+rel)
    with zipfile.ZipFile(local) as z:
        for rel,expected in manifest.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
        for role in ['zentrale','fahrkorb','maschinenraum']:
            for name in ['bootloader.bin','partitions.bin','firmware.bin']:assert z.read(prefix+f'firmware/{role}/{name}')==z.read(prefix+f'ELENA-Konfiguration/_internal/firmware_bins/{role}/{name}')
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(entries)},indent=2))
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'host_tests':tests['tests'],'wlan_connected':hardware['wlan_connected']}))
