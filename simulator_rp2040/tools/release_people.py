"""Package the current passenger release after mandatory finished-artifact gates."""
from pathlib import Path
import hashlib,json,sys,zipfile,re
from PIL import Image
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];WORKSPACE=ROOT.parent
sys.path.insert(0,str(WORKSPACE))
from tools.provenance_gate import require_provenance,require_artifact
from build_support.binary_identity import verify
require_provenance(WORKSPACE,'publish')
OUT=WORKSPACE/'output/aufzugssimulator_pico2w_v16'
digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
verified={}
for component,filename,target in [('firmware','aufzug_sim_pico2_w.bin','pico2_w'),('windows','Aufzug-Konfiguration.exe','pico-config-windows'),('windows','Aufzug-RTCSync.exe','pico-rtcsync-windows')]:
 verified[target]=require_artifact(WORKSPACE,component,OUT/filename,target=target)
build=json.loads((OUT/'Buildnachweis.json').read_text(encoding='utf-8'));assert build['release']=='1.6.0'
for name,value in build['sources'].items():assert digest(ROOT/name)==value,name
for name,value in build['files'].items():assert digest(OUT/name)==value,name
for name in ['Testbericht.json','Personen_Testbericht.json','Storage_Testbericht.json','Netzwerk_Testbericht.json','TLS_Testbericht.json','Laufzeit_Netzwerk_Testbericht.json']:
 assert json.loads((OUT/name).read_text(encoding='utf-8'))['success'],name
storage=json.loads((OUT/'Storage_Testbericht.json').read_text(encoding='utf-8'))
for name,value in storage['sources'].items():assert digest(ROOT/name)==value,name
tls=json.loads((OUT/'TLS_Testbericht.json').read_text(encoding='utf-8'));assert tls['firmware_config_sha256']==digest(ROOT/'src/mbedtls_config.h')
runtime=json.loads((OUT/'Laufzeit_Netzwerk_Testbericht.json').read_text(encoding='utf-8'))
for name,value in runtime['sources'].items():assert digest(ROOT/name)==value,name
binary=(OUT/'aufzug_sim_pico2_w.bin').read_bytes()
for name,payload in [('Konfiguration_Nachweis.json','config_payload.h'),('RTCSync_Nachweis.json','rtcsync_payload.h')]:
 report=json.loads((OUT/name).read_text(encoding='utf-8'));assert report['self_test'] and report['sha256']==digest(OUT/report['name'])
 assert report['payload_sha256']==digest(ROOT/'src'/payload)
 for rel,value in report['sources'].items():assert digest(ROOT/rel)==value,rel
 assert (OUT/report['name']).read_bytes() in binary
for path in (OUT/'display').glob('*.png'):
 im=Image.open(path).convert('RGB');assert im.size==(240,240)
 for n in range(240):assert im.getpixel((n,0))==im.getpixel((n,239))==im.getpixel((0,n))==im.getpixel((239,n))==(0,0,0)
for target in re.findall(r'(?:href|src)="([^"]+)"',(OUT/'START_ELENA.html').read_text(encoding='utf-8')):
 if not target.startswith(('https:','http:','#')):assert (OUT/target).is_file(),target
pdf=PdfReader(OUT/'Benutzerhandbuch_Pico2W_V1_6.pdf');assert len(pdf.pages)==10
links=[a.get_object().get('/A',{}).get('/URI','') for page in pdf.pages for a in page.get('/Annots',[])]
assert any('siamhitachi.com' in url for url in links)
(OUT/'Identitaetspruefung.json').write_text(json.dumps(verified,indent=2),encoding='utf-8')
names=['aufzug_sim_pico2_w.uf2','aufzug_sim_pico2_w.bin','aufzug_sim_pico2_w.elf','Buildnachweis.json','Picotool_Info.txt','Identitaetspruefung.json',
 'Aufzug-Konfiguration.exe','Aufzug-RTCSync.exe','Konfiguration_0.png','Konfiguration_1.png','Konfiguration_2.png','RTCSync_Fenster.png',
 'Konfiguration_Nachweis.json','RTCSync_Nachweis.json','Konfiguration_Selbsttest.txt','RTCSync_Selbsttest.txt',
 'START_ELENA.html','Benutzerhandbuch_Pico2W_V1_6.pdf','Benutzerhandbuch.md','Personen_Vorschau.png','SD_USB_Vorschau.png',
 'Testbericht.json','Personen_Testbericht.json','Storage_Testbericht.json','Netzwerk_Testbericht.json','TLS_Testbericht.json','Laufzeit_Netzwerk_Testbericht.json',
 'Personen_Beispiel.csv','Personen_Auswertung.json']
public={name:OUT/name for name in names}
for path in (OUT/'display').glob('*.png'):public['display/'+path.name]=path
for folder in ['src','tools','tests','docs','assets','licenses','vendor']:
 for path in (ROOT/folder).rglob('*'):
  if path.is_file() and not any(part in {'.git','__pycache__','node_modules'} for part in path.parts) and path.suffix!='.pyc':public['Quellcode/simulator_rp2040/'+path.relative_to(ROOT).as_posix()]=path
for name in ['README.md','CHANGELOG.md','CMakeLists.txt','dependencies.lock.json']:public['Quellcode/simulator_rp2040/'+name]=ROOT/name
for name in ['build_identity.json','build_support/__init__.py','build_support/binary_identity.py','build_support/identity.mjs','build_support/pe_identity.py','tools/build_firmware_v11.py','tools/build_windows_v11.py','tools/provenance_gate.py','tools/verify_build_artifacts.py']:
 public['Quellcode/'+name]=WORKSPACE/name
for name in ['LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md']:
 if (WORKSPACE/name).is_file():public[name]=WORKSPACE/name
note=OUT/'QUELLCODE_HINWEIS.txt';note.write_text('Die Projektquellen unter Quellcode werden in den vorhandenen vollständigen ELENA-Arbeitsbaum übernommen. Zum Bauen sind dessen übrige Quellen und lokale externe Prüfkonfiguration erforderlich. Private Register, Guards, Originalkopien, Zugangsdaten und Ereignisarchive sind nicht Bestandteil dieses Pakets. Build: python tools/build_firmware_v11.py --pico2w.\n',encoding='utf-8');public[note.name]=note
for name in public:
 assert not any(term in name.lower() for term in ['elena.cfg','elena.bak','netqueue.bin','current.json','geraetezugang','dev.env','private/']),name
checksums=''.join(digest(path)+'  '+name+'\n' for name,path in sorted(public.items()));(OUT/'SHA256SUMS.txt').write_text(checksums,encoding='utf-8');public['SHA256SUMS.txt']=OUT/'SHA256SUMS.txt'
archive=OUT.parent/'Aufzugssimulator_Pico2W_PERSONEN_V1_6_0.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as package:
 for name,path in sorted(public.items()):package.write(path,name)
with zipfile.ZipFile(archive) as package:
 assert package.testzip() is None
 for name,path in public.items():assert hashlib.sha256(package.read(name)).hexdigest()==digest(path),name
report={'release':'1.6.0','archive':archive.name,'bytes':archive.stat().st_size,'sha256':digest(archive),'files':len(public),'manual_pages':10,'hitachi_link_in_pdf':True,'black_display_border_verified':True,'finished_artifact_provenance_verified':True,'physical_hardware_tested':False,'private_data_included':False}
(OUT/'Release_Nachweis.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
