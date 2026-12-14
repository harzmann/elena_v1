"""Ship the tested central/stations with the compatible ELENA Windows tool."""
from pathlib import Path
import os,json,hashlib,shutil,tempfile,zipfile
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11_rtc_station'
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV11/dist/ELENA-Konfiguration';app='ELENA-Konfiguration'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hardware=json.loads((OUT/'Pruefungen/Zentrale_Hardware.json').read_text(encoding='utf-8'));assert hardware['success'] and hardware['flashed']
assert hardware['public_configuration_unchanged'] and hardware['samples'][-1]['version']=='0.11.8'
station=json.loads((OUT/'Pruefungen/fahrkorb_Hardware.json').read_text(encoding='utf-8'));assert station['success'] and station['visual_confirmation']
longrun=json.loads((OUT/'Pruefungen/Zentrale_Langlauf.json').read_text(encoding='utf-8'));assert longrun['success']
shadow=Path(os.environ['LOCALAPPDATA'])/'NotrufLaborBuildV115/firmware'
sources={}
for folder in ['src','include','boards']:
    for source in (ROOT/'firmware'/folder).rglob('*'):
        if source.is_file():
            rel=source.relative_to(ROOT/'firmware');assert digest(source)==digest(shadow/rel),str(rel)
            sources[rel.as_posix()]=digest(source)
(OUT/'Build_Quellen_SHA256.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
for role,proof in [('zentrale',hardware),('fahrkorb',station)]:
    for name,expected in proof['flashed_sha256'].items():assert digest(OUT/'firmware'/role/name)==expected
images=json.loads((OUT/'Firmware_SHA256.json').read_text());assert len(images)==9
for rel,expected in images.items():assert digest(OUT/rel)==expected
for role in ['zentrale','fahrkorb','maschinenraum']:assert (OUT/'firmware'/role/'bootloader.bin').read_bytes()[2]==2
tests=[json.loads((OUT/'Pruefungen'/n).read_text()) for n in ['Zeitsperren.json','NTP_Zustandsautomat.json','Hosttests.json']];assert all(t['success'] for t in tests)
render=json.loads((OUT/'Vorschau/Bildnachweis.json').read_text());assert digest(ROOT/render['source'])==render['source_sha256'] and digest(ROOT/render['policy_source'])==render['policy_sha256']
shutil.copytree(LOCAL,OUT/app,dirs_exist_ok=True)
assert digest(OUT/app/(app+'.exe'))==digest(ROOT/'output/software_v11_speichern'/app/(app+'.exe'))
for folder in [OUT/app/'_internal/firmware_bins',LOCAL/'_internal/firmware_bins']:shutil.copytree(OUT/'firmware',folder,dirs_exist_ok=True)
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md']:shutil.copy2(ROOT/name,OUT/name)
doc=(ROOT/'docs/SOFTWARE_V11_8.md').read_text(encoding='utf-8').replace('../output/software_v11_rtc_station/Vorschau/','Vorschau/')
(OUT/'NEU_V011_8.md').write_text(doc,encoding='utf-8')
for source,target in [('docs/SOFTWARE_V11.md','Technische_Dokumentation.md'),('docs/SOFTWARE_V11_5.md','Windows_Bedienung_V011_5.md'),('webzentrale/docs/INTERNET_TELEFONIE_V11.md','Einrichtung_Webzentrale.md')]:shutil.copy2(ROOT/source,OUT/target)
(OUT/'README.txt').write_text('''ELENA Labor: Zentrale V0.11.8 / Sprechstellen V0.11.7

Windows-Konfiguration: kompatible V0.11.5, mit aktualisierten Firmwaredateien.
Das komplette Paket entpacken; _internal gehoert zur Anwendung.

Neu: Internet-Zeitabgleich der RTC, Simulator- und Telemetrie-Zeitsperre,
ELENA-Hinweise und SD-Diagnoseereignisse. USB-Antworten der Zentrale werden
bei einem kurzen Treiber-Verbindungswechsel nicht mehr verworfen.
Sprechstellen: Bildpuffer gegen Flackern, WLAN-Icon, WLAN ohne Verbundschluessel.

Anleitung: NEU_V011_8.md. Zentrale und Fahrkorb sind aktualisiert und geprueft.
Maschinenraum-Firmware gebaut; mangels Modul nicht physisch geprueft.
Pruefungen/ enthaelt Hardware- und Softwareberichte und den USB-SD-Log-Auszug.
SD-Log: USB verbinden, SD-Log exportieren, CSV mit Semikolon-Trennung oeffnen.
Vorschau/ zeigt gerenderte Beispielwerte, keine Fotos des Geraets.

Vorhandene undatierte Telemetrie wird nicht automatisch geloescht oder datiert.
Bei PUFFER ZEITFEHLER bitte zuerst den Diagnosehinweis in der Anleitung lesen.
''',encoding='utf-8-sig')
validation={'central_version':'0.11.8','station_version':'0.11.7','desktop_version':'0.11.5','desktop_executable_unchanged':True,'firmware_sha256':images,'central_flashed_and_tested':True,'central_visual_confirmation':longrun.get('visual_confirmation',False),'central_final_uptime_s':longrun['samples'][-1]['uptime_ms']//1000,'longrun_no_restart':longrun['no_restart_observed'],'rtc_ntp_sync_verified':hardware['rtc_synced'],'sd_export_verified':hardware['sd_export_verified'],'telemetry_delivered':hardware['telemetry_delivered'],'central_usb_retries':hardware['usb_status_retries'],'fahrkorb_flashed_and_visual_confirmed':True,'maschinenraum_physical_test':False,'new_native_checks':sum(t['checks'] for t in tests[:2]),'host_tests':tests[2]['tests'],'rendered_previews':len(render['files']),'live_emergency_call_placed':False}
(OUT/'Lieferpruefung.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
entries={}
for child in OUT.iterdir():
    if child.name in ['logs','SHA256.json','Paketnachweis.json']:continue
    if child.is_file():entries[child.name]=child
    else:
        for p in child.rglob('*'):
            if p.is_file():entries[p.relative_to(OUT).as_posix()]=p
manifest={rel:digest(p) for rel,p in sorted(entries.items())}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2));entries['SHA256.json']=OUT/'SHA256.json'
target=ROOT/'output/ELENA_Labor_V011_8_RTC_Sprechstellen.zip';prefix='ELENA_Labor_V011_8_RTC_Sprechstellen/'
with tempfile.TemporaryDirectory(prefix='elena-time18-') as td:
    local=Path(td)/target.name
    with zipfile.ZipFile(local,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(entries.items()):z.write(p,prefix+rel)
    with zipfile.ZipFile(local) as z:
        for rel,expected in manifest.items():assert hashlib.sha256(z.read(prefix+rel)).hexdigest()==expected,rel
        for role in ['zentrale','fahrkorb','maschinenraum']:
            for name in ['bootloader.bin','partitions.bin','firmware.bin']:assert z.read(prefix+f'firmware/{role}/{name}')==z.read(prefix+f'{app}/_internal/firmware_bins/{role}/{name}')
    shutil.copyfile(local,target)
(OUT/'Paketnachweis.json').write_text(json.dumps({'archive':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'files':len(entries)},indent=2))
print(json.dumps({'archive':str(target),'bytes':target.stat().st_size,'checks':validation['new_native_checks']}))
