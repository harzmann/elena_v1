"""Package the Windows branding update without replacing a running installation."""
from pathlib import Path
import hashlib,json,os,struct,tempfile,shutil,zipfile
import pefile

ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/software_v11_branding'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assets=ROOT/'pc/notruf_simulator/assets'
icon=(assets/'elena.ico').read_bytes()
expected=[]
for i in range(struct.unpack_from('<H',icon,4)[0]):
    w,h,_,_,_,_,size,offset=struct.unpack_from('<BBBBHHII',icon,6+16*i)
    expected.append((w or 256,h or 256,icon[offset:offset+size]))
assert icon==(ROOT/'simulator_rp2040/assets/elena.ico').read_bytes()
logo=(assets/'elena-logo.png').read_bytes()
assert logo==(ROOT/'simulator_rp2040/assets/elena-logo.png').read_bytes()
apps=[OUT/'ELENA-Konfiguration/ELENA-Konfiguration.exe',ROOT/'output/aufzugssimulator_pico2w_v15/Aufzug-Konfiguration.exe',ROOT/'output/aufzugssimulator_pico2w_v15/Aufzug-RTCSync.exe']
proof=[]
for app in apps:
    pe=pefile.PE(str(app));actual=[]
    for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if entry.id!=3:continue
        for resource in entry.directory.entries:
            for language in resource.directory.entries:
                data=language.data.struct;actual.append(pe.get_data(data.OffsetToData,data.Size))
    assert sorted(actual)==sorted(frame for _,_,frame in expected),app
    native_logo=logo in app.read_bytes() if app.parent.name!='ELENA-Konfiguration' else (app.parent/'_internal/elena_assets/elena-logo.png').read_bytes()==logo
    assert native_logo,app
    proof.append({'application':app.relative_to(ROOT).as_posix(),'sha256':digest(app),'exact_supplied_icon_frames':True,'native_logo_included':True})
assert json.loads((OUT/'GUI_Starttest.json').read_text())['gui']=='ok'
assert not json.loads((OUT/'EXE_Loopbacktest.json').read_text())['errors']
for role in ['zentrale','fahrkorb','maschinenraum']:
    for name in ['firmware.bin','bootloader.bin','partitions.bin']:
        rel=Path('firmware')/role/name
        assert digest(OUT/rel)==digest(ROOT/'output/software_v11'/rel)
        assert digest(OUT/rel)==digest(OUT/'ELENA-Konfiguration/_internal/firmware_bins'/role/name)
(OUT/'Branding_Pruefung.json').write_text(json.dumps({'applications':proof,'icon_sizes':[[w,h] for w,h,_ in expected],'icon_sha256':hashlib.sha256(icon).hexdigest(),'logo_sha256':hashlib.sha256(logo).hexdigest(),'visual_review':'Windows tool header and window icon inspected; full logo visible. Pico preview also inspected.','firmware_unchanged':True,'hardware_test_performed':False},ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'README.txt').write_text('''ELENA-Konfiguration V0.11.0 – Icons V3 und Original-Logo

Das ZIP vollständig in einen neuen Ordner entpacken.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten.
Der Ordner _internal gehört zur Anwendung und muss erhalten bleiben.

Diese Ausgabe verwendet unverändert die gelieferten Icons mit 16, 32 und
64 Pixeln für EXE und Fenster. Das Logo in der Kopfzeile stammt aus der
Originalgrafik (1109 x 1418 Pixel), wird proportional geglättet verkleinert
und mit Randabstand vollständig angezeigt.

Die Firmwaredateien entsprechen unverändert dem bisherigen V0.11-Stand.
Für die Icon-/Logo-Korrektur ist kein erneutes Flashen erforderlich.
Das laufende ältere Programm kann geschlossen und die neue EXE gestartet
werden. Gerätezugänge werden durch dieses Paket nicht geändert.

Einrichtung und Bedienung: Technische_Dokumentation.md und
Einrichtung_Webzentrale.md. Die jeweiligen Grenzen des V0.11-Standes gelten.
Prüfungen: GUI-Start, lokaler Simulator-Start und eingebettete Icon-Bilddaten;
die realen USB-/Audio-/Notrufwege wurden hierfür nicht erneut getestet.

Das Pico-Konfigurationstool und RTCSync verwenden dieselben Original-Icons
bereits im aktuellen Pico-1.5.2-Paket; deren EXE-Ressourcen wurden ebenfalls
gegen die gelieferten Icons geprüft.
''',encoding='utf-8-sig')
manifest={p.relative_to(OUT).as_posix():digest(p) for p in OUT.rglob('*') if p.is_file() and p.name not in ['SHA256.json','Paketnachweis.json'] and 'logs' not in p.relative_to(OUT).parts}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
target=ROOT/'output/ELENA_Labor_V011_Icons_V3.zip'
with tempfile.TemporaryDirectory(prefix='elena-icons-v3-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted([*manifest,'SHA256.json']):z.write(OUT/rel,'ELENA_Labor_V011_Icons_V3/'+rel)
    with zipfile.ZipFile(local) as z:
        assert z.testzip() is None
        for rel in ['ELENA-Konfiguration/ELENA-Konfiguration.exe','App_Logo_Pruefung.json','Branding_Pruefung.json','SHA256.json']:
            assert z.read('ELENA_Labor_V011_Icons_V3/'+rel)==(OUT/rel).read_bytes()
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(manifest)+1},indent=2),encoding='utf-8')
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'applications_verified':len(proof)}))
