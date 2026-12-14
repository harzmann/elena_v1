"""Package V0.11.2 using the verified local Windows build to avoid UNC re-reads."""
from pathlib import Path
import hashlib,json,os,shutil,tempfile,types,zipfile
from PyInstaller.archive.readers import CArchiveReader

ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_wlan'
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11/dist/ELENA-Konfiguration'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert json.loads((OUT/'Pruefungen/Tests.json').read_text())['success']
assert json.loads((OUT/'Pruefungen/Hardware_Start.json').read_text())['success']
assert '3 succeeded' in (OUT/'Firmware_Build.log').read_text(encoding='utf-8')
assert json.loads((OUT/'GUI_Starttest.json').read_text())['gui']=='ok'
assert not json.loads((OUT/'EXE_Loopbacktest.json').read_text())['errors']
assert json.loads((OUT/'App_Logo_Pruefung.json').read_text())['version']=='0.11.2'
exe=OUT/'ELENA-Konfiguration/ELENA-Konfiguration.exe';assert digest(exe)==digest(LOCAL/'ELENA-Konfiguration.exe')
pyz=CArchiveReader(str(exe)).open_embedded_archive('PYZ.pyz')
code=pyz.extract('notruf_simulator.flash');program=next(c for c in code.co_consts if isinstance(c,types.CodeType) and c.co_name=='program')
assert 'dio' in program.co_consts and 'qio' not in program.co_consts
ui=pyz.extract('notruf_simulator.ui');app=next(c for c in ui.co_consts if isinstance(c,types.CodeType) and c.co_name=='App')
assert {'central_ip_state','use_central_ip','usb_result'}<={c.co_name for c in app.co_consts if isinstance(c,types.CodeType)}
pyz.extract('notruf_simulator.central_address')
images=json.loads((OUT/'Firmware_SHA256.json').read_text())
for rel,expected in images.items():assert digest(OUT/rel)==expected,rel
hardware=json.loads((OUT/'Pruefungen/Hardware_Start.json').read_text())
for name,expected in hardware['flashed_sha256'].items():assert digest(OUT/'firmware/zentrale'/name)==expected,name
for role in ['zentrale','fahrkorb','maschinenraum']:
    assert (OUT/'firmware'/role/'bootloader.bin').read_bytes()[2]==2
for target in [OUT/'ELENA-Konfiguration/_internal/firmware_bins',LOCAL/'_internal/firmware_bins']:shutil.copytree(OUT/'firmware',target,dirs_exist_ok=True)
proof=json.loads((OUT/'Vorschau/Bildnachweis.json').read_text());assert digest(ROOT/proof['source'])==proof['source_sha256']
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md']:shutil.copyfile(ROOT/name,OUT/name)
shutil.copyfile(ROOT/'docs/SOFTWARE_V11_2.md',OUT/'NEU_V011_2.md')
shutil.copyfile(ROOT/'docs/BOOTFIX_V011_1.md',OUT/'BOOTFIX.md')
shutil.copyfile(ROOT/'docs/SOFTWARE_V11.md',OUT/'Technische_Dokumentation.md')
shutil.copyfile(ROOT/'webzentrale/docs/INTERNET_TELEFONIE_V11.md',OUT/'Einrichtung_Webzentrale.md')
(OUT/'README.txt').write_text('''ELENA Labor V0.11.2 – WLAN-Symbol und Zentralen-IP-Vorschlag

ZIP vollständig in einen neuen Ordner entpacken. Windows-Programm:
ELENA-Konfiguration/ELENA-Konfiguration.exe; _internal beibehalten.

Zentrale: WLAN-Symbol auf allen Seiten. Grau = noch nicht eingerichtet,
Gelb = Verbindung/IP fehlt, Grün = verbunden, Bögen = Signalstärke.
Das Symbol zeigt nicht die Erreichbarkeit von Internet oder Notrufzentrale.

USB-Tool: Zentralen-IP-Zielfeld an der Zentrale gesperrt. Eine tatsächlich
ausgelesene, gültige Zentralen-IP wird für diese Programmsitzung gemerkt.
Bei neuen Sprechstellen wird sie vorgeschlagen. Vorhandene individuelle
Zieladressen bleiben erhalten; Übernehmen erfolgt bewusst über die Schaltfläche.
Erst Speichern + Neustart schreibt die Einstellung in eine Sprechstelle.

Die angeschlossene Zentrale wurde bereits auf V0.11.2 aktualisiert.
Alle drei aktuellen Firmwarevarianten liegen unter firmware/ und zugleich
im Flashdialog. DIO-Bootfix, Zeichenpuffer und DMA-Puffer bleiben enthalten.
Für spätere Flashvorgänge dieses aktuelle Tool verwenden.

Bedienung der Neuerungen: NEU_V011_2.md. Beispielansichten: Vorschau/.
Prüfungen: Pruefungen/. Die WLAN-Zustände wurden aus Beispielwerten gerendert;
vorhandene WLAN-Zugänge wurden dafür nicht geändert. Sprechstellen-Hardware
wurde bei diesem Update nicht geflasht oder neu geprüft.
''',encoding='utf-8-sig')
validation={'version':'0.11.2','host_tests':10,'roles_built':3,'windows_gui':'passed','windows_loopback':'passed','exe_dio_flash_code_verified':True,'exe_central_address_logic_verified':True,'physical_central_flashed_and_started':True,'physical_station_tested':False,'live_wifi_transition_tested':False,'icon_states':'actual drawing functions rendered with example values','central_ip_ui':'central field disabled, session cache, factory prefill, explicit adoption; existing destinations preserved','firmware_sha256':images,'exe_sha256':digest(exe)}
(OUT/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
# The app in LOCAL and OUT has the same verified executable/assets. Firmware data
# has just been synchronised to both. Read the many runtime files locally.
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
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');entries['SHA256.json']=OUT/'SHA256.json'
target=ROOT/'output/ELENA_Labor_V011_2_WLAN.zip';prefix='ELENA_Labor_V011_2_WLAN/'
with tempfile.TemporaryDirectory(prefix='elena-wlan-v112-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(entries.items()):z.write(p,prefix+rel)
    with zipfile.ZipFile(local) as z:
        for rel,expected in manifest.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
        for role in ['zentrale','fahrkorb','maschinenraum']:
            for name in ['bootloader.bin','partitions.bin','firmware.bin']:
                assert z.read(prefix+f'firmware/{role}/{name}')==z.read(prefix+f'ELENA-Konfiguration/_internal/firmware_bins/{role}/{name}')
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(entries)},indent=2),encoding='utf-8')
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'files':len(entries)}))
