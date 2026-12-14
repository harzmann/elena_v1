"""Validate the physically tested boot fix and package its Windows tool/firmware."""
from pathlib import Path
import hashlib,json,shutil,tempfile,types,zipfile
from PyInstaller.archive.readers import CArchiveReader

ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_bootfix';TEST=ROOT/'tmp/boot_investigation_v11'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
proof=json.loads((TEST/'root-cause.json').read_text());assert proof['readback_exactly_matches_wrong_qio_flash'] and proof['dio_flash_preserves_original']
assert json.loads((TEST/'regression-tests.json').read_text())['success']
assert json.loads((TEST/'hardware-start-test.json').read_text())['success']
display_test=json.loads((TEST/'buffered-display-hardware.json').read_text());assert display_test['success'] and display_test['dma_bounce_lines']==10
assert '3 succeeded' in (OUT/'Firmware_Build.log').read_text(encoding='utf-8')
assert json.loads((OUT/'GUI_Starttest.json').read_text())['gui']=='ok'
assert not json.loads((OUT/'EXE_Loopbacktest.json').read_text())['errors']
exe=OUT/'ELENA-Konfiguration/ELENA-Konfiguration.exe'
code=CArchiveReader(str(exe)).open_embedded_archive('PYZ.pyz').extract('notruf_simulator.flash')
program=next(c for c in code.co_consts if isinstance(c,types.CodeType) and c.co_name=='program')
assert 'dio' in program.co_consts and 'qio' not in program.co_consts
for rel,expected in json.loads((OUT/'Firmware_SHA256.json').read_text()).items():assert digest(OUT/rel)==expected,rel
for name,expected in json.loads((TEST/'v0111-flashed-files.json').read_text()).items():assert digest(OUT/'firmware/zentrale'/name)==expected,name
for role in ['zentrale','fahrkorb','maschinenraum']:
    boot=(OUT/'firmware'/role/'bootloader.bin').read_bytes();assert boot[2]==2 and boot[3]>>4==(4 if role=='zentrale' else 3)
shutil.copytree(OUT/'firmware',OUT/'ELENA-Konfiguration/_internal/firmware_bins',dirs_exist_ok=True)
results=OUT/'Pruefungen';results.mkdir(exist_ok=True)
for name in ['root-cause.json','regression-tests.json','regression-tests.log','hardware-start-test.json','buffered-display-hardware.json','dma-buffer-hardware.json','frozen-display-test.json','v0111-flashed-files.json','v0111-hardware-flash.log']:
    shutil.copyfile(TEST/name,results/name)
if (TEST/'visual-check.json').exists():shutil.copyfile(TEST/'visual-check.json',results/'visual-check.json')
shutil.copyfile(ROOT/'docs/BOOTFIX_V011_1.md',OUT/'BOOTFIX.md')
(OUT/'README.txt').write_text('''ELENA Labor V0.11.1 – Bootfix und gepufferte Anzeige

ZIP vollständig in einen neuen Ordner entpacken.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten; _internal beibehalten.

Behoben: Das frühere Flashprogramm setzte den Bootloader-Header fälschlich
auf QIO. Das verursachte die Neustartschleife mit ets_loader.c 78.
Das neue Programm flasht alle drei Rollen mit korrektem DIO-Bootheader.
Flashgrößen und QIO-/OPI-Laufzeitkonfiguration bleiben passend zu den Boards.

Die neue Zentralen-Firmware V0.11.1 zeichnet die Oberfläche zuerst in einen
separaten PSRAM-Bildpuffer. Die Display-DMA sieht dadurch nicht mehr das
Löschen und einzelne Aufbauen aller grafischen Elemente.
Zwei weitere Puffer mit jeweils zehn Bildzeilen im internen RAM stabilisieren
die RGB-Ausgabe bei gleichzeitigen PSRAM-Zugriffen während der Bildaktualisierung.

Beim verbundenen Versuchsträger wurden Bootloader und anschließend die neue
Zentralen-Firmware bereits aufgespielt und per USB geprüft. Für weitere
Flashvorgänge dieses neue Tool verwenden; ältere EXE-Dateien können den
QIO-Startfehler erneut erzeugen. Die bestehenden Gerätezugänge wurden nicht
zurückgesetzt. Keine zusätzliche vollständige Flash-Löschung durchführen.

Alle drei Firmwarevarianten liegen unter firmware/ und zugleich im Tool.
Details: BOOTFIX.md. Messungen und Testberichte: Pruefungen/.
Zentrale: Touch-LCD-4.3B; Stationen: Touch-AMOLED-1.32.
Icons V3 und das hochauflösende Original-Logo bleiben enthalten.
''',encoding='utf-8-sig')
validation={'desktop_version':'0.11.1','firmware_version':'0.11.1','actual_exe_dio_code_verified':True,'roles_built':3,'regression_tests':2,'rewrite_roles_tested':3,'physical_central_boot_verified':True,'physical_central_usb_verified':True,'physical_central_buffered_display_verified':True,'station_hardware_tested':False,'visual_confirmation':json.loads((TEST/'visual-check.json').read_text()) if (TEST/'visual-check.json').exists() else 'pending user confirmation','exe_sha256':digest(exe)}
(OUT/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
manifest={p.relative_to(OUT).as_posix():digest(p) for p in OUT.rglob('*') if p.is_file() and p.name not in ['SHA256.json','Paketnachweis.json'] and 'logs' not in p.relative_to(OUT).parts}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
target=ROOT/'output/ELENA_Labor_V011_1_Bootfix.zip'
with tempfile.TemporaryDirectory(prefix='elena-bootfix-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted([*manifest,'SHA256.json']):z.write(OUT/rel,'ELENA_Labor_V011_1_Bootfix/'+rel)
    with zipfile.ZipFile(local) as z:
        assert z.testzip() is None
        for role in ['zentrale','fahrkorb','maschinenraum']:
            for name in ['bootloader.bin','partitions.bin','firmware.bin']:
                assert z.read(f'ELENA_Labor_V011_1_Bootfix/firmware/{role}/{name}')==z.read(f'ELENA_Labor_V011_1_Bootfix/ELENA-Konfiguration/_internal/firmware_bins/{role}/{name}')
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(manifest)+1},indent=2),encoding='utf-8')
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'validation':validation}))
