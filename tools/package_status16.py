"""Package central status UI V0.11.6 with unchanged Windows tool V0.11.5."""
from pathlib import Path
import os,json,hashlib,shutil,tempfile,zipfile
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_statusanzeige';BASE=ROOT/'output/software_v11_speichern'
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11/dist/ELENA-Konfiguration'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hardware=json.loads((OUT/'Pruefungen/Hardware_Display.json').read_text());assert hardware['success'] and hardware['public_configuration_unchanged']
first_flash=json.loads((OUT/'Pruefungen/Hardware_Erstpruefung_USB_Timeout.json').read_text());assert first_flash['flashed'] and first_flash['flashed_sha256']==hardware['flashed_sha256']
last=hardware['samples'][-1];assert last['version']=='0.11.6' and last['status_icons']['call']=='RUHE'
tests=json.loads((OUT/'Pruefungen/Statusentscheidungen.json').read_text());assert tests['success'] and tests['checks']==30
proof=json.loads((OUT/'Vorschau/Bildnachweis.json').read_text());assert digest(ROOT/proof['source'])==proof['source_sha256']
assert digest(ROOT/proof['policy_source'])==proof['policy_sha256']
app='ELENA-Konfiguration';exe=OUT/app/(app+'.exe')
assert digest(exe)==digest(BASE/app/(app+'.exe'))==digest(LOCAL/(app+'.exe'))
assert json.loads((BASE/'Lieferpruefung.json').read_text())['desktop_version']=='0.11.5'
images=json.loads((OUT/'Firmware_SHA256.json').read_text());previous=json.loads((BASE/'Firmware_SHA256.json').read_text())
for rel,expected in images.items():
    assert digest(OUT/rel)==expected,rel
    if '/zentrale/' not in rel:assert previous[rel]==expected
for name,expected in hardware['flashed_sha256'].items():assert digest(OUT/'firmware/zentrale'/name)==expected,name
for role in ['zentrale','fahrkorb','maschinenraum']:assert (OUT/'firmware'/role/'bootloader.bin').read_bytes()[2]==2
for target in [OUT/app/'_internal/firmware_bins',LOCAL/'_internal/firmware_bins']:shutil.copytree(OUT/'firmware',target,dirs_exist_ok=True)
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md']:shutil.copyfile(ROOT/name,OUT/name)
for source,target in [('docs/SOFTWARE_V11_6.md','NEU_V011_6.md'),('docs/SOFTWARE_V11_5.md','NEU_V011_5.md'),('docs/SOFTWARE_V11_4.md','NEU_V011_4.md'),('docs/SOFTWARE_V11.md','Technische_Dokumentation.md'),('webzentrale/docs/INTERNET_TELEFONIE_V11.md','Einrichtung_Webzentrale.md')]:shutil.copyfile(ROOT/source,OUT/target)
(OUT/'README.txt').write_text('''ELENA Statusanzeige V0.11.6

Zentrale: V0.11.6. Windows-Tool: unverändert V0.11.5.
Fahrkorb und Maschinenraum: unverändert V0.11.4.

Neue Symbole oben rechts auf allen Zentralenseiten: WLAN, Telemetrie,
Notruf. Kurztexte und Farben unterscheiden aktivierte Telemetrie von
bestätigter Übertragung sowie Notruf, Service und Prüfmeldungen.
Auf der Statusseite steht rechts neben Datum/Uhrzeit der Simulatorstatus.

Die angeschlossene Zentrale wurde aktualisiert. Für spätere Updates das
vollständige Paket entpacken und das enthaltene Windows-Tool verwenden.
_internal gehört zur Anwendung. Rolle zentrale im Flashdialog wählen.
Die vorhandene gemeinsame Schaltfläche Speichern + Neustart bleibt erhalten.

Anleitung und Farblegende: NEU_V011_6.md. Vorschau/ enthält Beispielwerte
aus dem tatsächlichen Zeichencode, keine Fotos des Displays. Notrufzustände
wurden auf dem PC geprüft; kein echter Notruf wurde hierfür ausgelöst.
Pruefungen/Hardware_Display.json enthält die abschließende Geräteprüfung.
''',encoding='utf-8-sig')
validation={'central_version':'0.11.6','desktop_version':'0.11.5','desktop_executable_unchanged':True,'station_version':'0.11.4','station_firmware_unchanged':True,'status_decision_checks':30,'rendered_previews':len(proof['files']),'physical_central_flashed_and_started':True,'no_restart_during_load_test':hardware['no_restart_observed'],'telemetry_delivered':hardware['telemetry_delivered'],'usb_status_retries':hardware['usb_status_retries'],'live_emergency_call_placed':False,'firmware_sha256':images,'exe_sha256':digest(exe)}
(OUT/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
entries={}
for p in LOCAL.rglob('*'):
    if p.is_file():entries[app+'/'+p.relative_to(LOCAL).as_posix()]=p
for child in OUT.iterdir():
    if child.name in [app,'logs','SHA256.json','Paketnachweis.json']:continue
    if child.is_file():entries[child.name]=child
    else:
        for p in child.rglob('*'):
            if p.is_file():entries[p.relative_to(OUT).as_posix()]=p
manifest={rel:digest(p) for rel,p in sorted(entries.items())}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2));entries['SHA256.json']=OUT/'SHA256.json'
target=ROOT/'output/ELENA_Labor_V011_6_Statusanzeige.zip';prefix='ELENA_Labor_V011_6_Statusanzeige/'
with tempfile.TemporaryDirectory(prefix='elena-status16-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(entries.items()):z.write(p,prefix+rel)
    with zipfile.ZipFile(local) as z:
        for rel,expected in manifest.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
        for role in ['zentrale','fahrkorb','maschinenraum']:
            for name in ['bootloader.bin','partitions.bin','firmware.bin']:assert z.read(prefix+f'firmware/{role}/{name}')==z.read(prefix+f'{app}/_internal/firmware_bins/{role}/{name}')
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(entries)},indent=2))
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'checks':30}))
