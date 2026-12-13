"""Package the complete release, retaining pinned dependency license notices."""
from pathlib import Path
import os,hashlib,json,shutil,zipfile,struct
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_v01'
sdk=Path(os.environ['USERPROFILE'])/'.cache/aufzug-sim/pico-sdk'
licenses=ROOT/'licenses';licenses.mkdir(exist_ok=True)
for source,name in [(sdk/'LICENSE.TXT','pico-sdk.txt'),(sdk/'lib/tinyusb/LICENSE','tinyusb.txt'),(sdk/'src/rp2_common/pico_i2c_slave/i2c_slave.c','pico-i2c-slave-source-notice.txt'),(ROOT/'vendor/fatfs/LICENSE','fatfs-spi-apache-2.txt')]:
 shutil.copy2(source,licenses/name)
(licenses/'README.txt').write_text('Pico SDK: BSD-3-Clause and embedded component notices. TinyUSB: MIT.\nFatFs SPI driver: Apache-2.0; FatFs source contains its own permissive notice.\nKeep license headers in all vendored source files.\nSH1107 transfer sequence follows Waveshare public reference (link in manual).\nSimulator, glyphs, protocol and artwork are project implementations.\n',encoding='utf-8')
vendor=ROOT/'vendor/fatfs'
manifest={p.relative_to(vendor).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in vendor.rglob('*') if p.is_file() and '.git' not in p.relative_to(vendor).parts}
(ROOT/'vendor/fatfs-sha256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
dest=OUT/'Quellcode'
if dest.resolve()!=ROOT.resolve():shutil.copytree(ROOT,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
required=['aufzug_sim_rp2040.uf2','aufzug_sim_rp2040.elf','aufzug_sim_rp2040.bin','Benutzerhandbuch.pdf','Benutzerhandbuch.html','Testaufbau.pdf','Testaufbau.svg','Testaufbau.png','Displayuebersicht.png','Hochformat_Tuer_Last.png','Menue_Start_Stop.png','Displayablauf_Hochformat.gif','START_AUFZUGSSIMULATOR.html','Beispiellog.csv','Testbericht.json','Buildnachweis.json']
for name in required:
 if not (OUT/name).is_file():raise RuntimeError('Missing '+name)
report=json.loads((OUT/'Buildnachweis.json').read_text(encoding='utf-8'))
for name,value in report['sources'].items():
 if hashlib.sha256((dest/name).read_bytes()).hexdigest()!=value:raise RuntimeError('Firmware/source mismatch '+name)
for name,value in report['files'].items():
 if hashlib.sha256((OUT/name).read_bytes()).hexdigest()!=value:raise RuntimeError('Firmware hash mismatch '+name)
uf=(OUT/'aufzug_sim_rp2040.uf2').read_bytes();binary=(OUT/'aufzug_sim_rp2040.bin').read_bytes();chunks=[]
for i in range(len(uf)//512):
 b=uf[i*512:(i+1)*512];head=struct.unpack('<8I',b[:32]);assert head==(0x0a324655,0x9e5d5157,0x2000,0x10000000+i*256,256,i,len(uf)//512,0xe48bff56)
 assert struct.unpack('<I',b[508:512])[0]==0x0ab16f30;chunks.append(b[32:288])
assert b''.join(chunks)[:len(binary)]==binary
checks={'release':'1.2.0','display':'64x128 portrait, one-pixel black border, shaft, animated doors, load gauge and overload marker','uf2_family':'RP2040 / 0xe48bff56','uf2_reconstructs_binary':True,'build_source_match':True,'firmware_hash_match':True,'manual_pages':len(PdfReader(OUT/'Benutzerhandbuch.pdf').pages),'host_tests_pass':json.loads((OUT/'Testbericht.json').read_text())['success'],'physical_hardware_tested':False}
(OUT/'Lieferpruefung.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
(OUT/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(OUT).as_posix()+'\n' for p in files),encoding='utf-8')
archive=OUT.parent/'Aufzugssimulator_RP2040_V1_komplett.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for p in sorted(OUT.rglob('*')):
  if p.is_file():z.write(p,OUT.name+'/'+p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
shutil.copy2(archive,OUT.parent/'Aufzugssimulator_RP2040_V1_2_komplett.zip')
print('Release verified:',len(files)+1,'files;',archive.stat().st_size,'ZIP bytes')
