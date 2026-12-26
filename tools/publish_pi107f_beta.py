"""Freeze the already tested Pi107f beta and archive other firmware; never rebuild or deploy.
Copyright (c) 2026 Joerg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
import argparse,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
from datetime import datetime,timezone
from provenance_gate import require_provenance,require_artifact
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_support.binary_identity import source_inventory,identity,firmware_record

APPROVED='831b5282a90042ccdf6b3b8304cd3b0074b9add1e848490221c73a79df33e4ee'
TARGET='fahrkorb_s3_w5500_fix109'
NAMES=('bootloader.bin','partitions.bin','firmware.bin')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def source_files(root):return {x['path']:root/x['path'] for x in source_inventory(root,'firmware')}
def safe_name(name):
    p=Path(name)
    assert not p.is_absolute() and '..' not in p.parts
    assert 'AGENTS.md' not in p.parts and not any(x in ('.git','.codex','private','originals','events') for x in p.parts)
    assert '.private.' not in name and not p.name.startswith('.env')
def archive(path,files,metadata,notes):
    assert not path.exists(),'Archive already exists; preserve the frozen version'
    manifest={}
    path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in sorted(files.items()):
            safe_name(name);z.write(p,name);manifest[name]=sha(p)
        z.writestr('MANIFEST.json',json.dumps({**metadata,'files_sha256':manifest},ensure_ascii=False,indent=2)+'\n')
        z.writestr('README.txt',notes)
    assert path.stat().st_size<90*1024*1024,'Split archive before publication'
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for n,digest in manifest.items():assert hashlib.sha256(z.read(n)).hexdigest()==digest
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path),'status':metadata['status'],'file_count':len(files)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approved-source',type=Path,required=True,help='Exact tested source tree for the mandatory provenance/artifact check; never copied')
    args=parser.parse_args();exact=args.approved_source
    require_provenance(ROOT,'publish');require_provenance(exact,'publish')
    stage=Path('C:/ElenaMini107f');assert identity(stage,'firmware',TARGET)['build']==APPROVED
    assert source_inventory(stage,'firmware')==source_inventory(exact,'firmware')
    bins=stage/'firmware/.pio/build'/TARGET
    require_artifact(exact,'firmware',bins/'firmware.bin',target=TARGET,phase='deploy')
    out=ROOT/'output/firmware_beta';tests=ROOT/'output/archive/firmware_tests'
    qualification=json.loads((ROOT/'tmp/service_web23/pi107f/summary.json').read_text(encoding='utf-8'))
    public_test={'test':'Pi107f','scope':'synthetic Mini/W5500 -> Pi LAN -> Hetzner, PCMA64; no acoustic/AEC acceptance','phases':qualification['phases'],'p100_controls':qualification['controls'],'restarts':[{'kind':r['kind'],'verified':True} for r in qualification['restarts']]}
    write(out/'Pi107f_Qualifikation.json',public_test)
    approved_files={'source/'+n:p for n,p in source_files(stage).items()}
    approved_files.update({'firmware/'+n:bins/n for n in NAMES})
    approved_files['qualification.json']=out/'Pi107f_Qualifikation.json'
    for n in ('LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md'):approved_files['licenses/'+n]=ROOT/n
    notes='''PI107f ETHERNET - FREIGEGEBENE MINI-BETA
Version 0.13.5-w5500-fix109; exact tested application, no rebuild.
ESP32-S3FH4R2 Mini: 4 MiB flash, 2 MiB PSRAM; USR-ES1/W5500.
Flash offsets: bootloader.bin 0x0, partitions.bin 0x8000, firmware.bin 0x10000.
No complete device flash, NVS backup, passwords or deployed station key included.

REQUIRED BEFORE OPERATION: SPI 4 MHz, Ethernet only, WiFi off.
The immutable tested binary stores SPI speed in NVS and starts at 1 MHz if no setting exists.
While idle, before provisioning a valid station configuration, issue via USB:
  {"id":1,"cmd":"bench_spi","mhz":4}
The Mini reboots; confirm ethernet.spi_mhz=4 in its status.
Then provision your own station/network key and configuration using the existing USB tool.
The current configuration schema also requires nonempty WLAN fields although WiFi remains off;
retain the installation's existing configuration rather than shipping credentials in this package.
Required media: PCMA64/protocol4/full duplex, reserves 21/17/22, source priority5.
W5500 wiring: SCK4 MOSI5 MISO6 CS7 RESET8; INT not connected.

Firmware development paused until an SPE central/cabin prototype is available.
All other firmware versions are archived tests. No other variant inherits this beta approval.
This beta approval covers the documented synthetic Mini test, not an acoustic/AEC or series approval.
The source directory contains public canonical build inputs from the official build stage.
Private provenance configuration, registers, originals and event archives are not included.
Do not treat a rebuild from the current development tree as this tested binary.
'''
    approved=archive(out/'Pi107f_Ethernet_Beta.zip',approved_files,{'status':'approved_beta','test':'Pi107f','target':TARGET,'version':'0.13.5-w5500-fix109','build':APPROVED,'source_inventory':source_inventory(stage,'firmware'),'required_spi_mhz':4},notes)
    # Validate the actual transfer archive, not just its build directory.
    with tempfile.TemporaryDirectory(prefix='elena-pi107f-transfer-') as td:
        td=Path(td)
        with zipfile.ZipFile(out/'Pi107f_Ethernet_Beta.zip') as z:
            for n in NAMES:(td/n).write_bytes(z.read('firmware/'+n))
        require_artifact(exact,'firmware',td/'firmware.bin',target=TARGET,phase='deploy')
        assert all(sha(td/n)==sha(bins/n) for n in NAMES)
    archived=[]
    for folder,label in [('ElenaMini105','Mini105_TEST'),('ElenaMini107c','Pi107c_WLAN_TEST'),('ElenaMini107d','Pi107d_SPI1_TEST'),('ElenaMini107dDiag','Pi107d2_SPI4_TEST'),('ElenaMini107e','Pi107e_Diagnose_TEST'),('ElenaMini107g','Pi107g_WLAN_TEST')]:
        src=Path('C:/')/folder
        if not src.is_dir():continue
        fs={'source/'+n:p for n,p in source_files(src).items()}
        identities=[]
        for env in (src/'firmware/.pio/build').iterdir():
            if not all((env/n).exists() for n in NAMES):continue
            fs.update({'firmware/'+env.name+'/'+n:env/n for n in NAMES})
            try:identities.append(firmware_record((env/'firmware.bin').read_bytes()))
            except ValueError:identities.append({'target':env.name,'identity':'legacy-unidentified'})
        for n in ('LICENSE','COPYRIGHT.md','THIRD_PARTY_NOTICES.md'):fs['licenses/'+n]=ROOT/n
        archived.append(archive(tests/(label+'.zip'),fs,{'status':'archived_test','label':label,'identities':identities},'ARCHIVIERTE TESTVERSION - NICHT FREIGEGEBEN.\nNo operational or beta approval. Source/BIN snapshots are preserved; see MANIFEST.json.\n'))
        print('ARCHIVED_TEST',label,flush=True)
    current={'source/'+n:p for n,p in source_files(ROOT).items()}
    archived.append(archive(tests/'Aktueller_Entwicklungsstand_TEST.zip',current,{'status':'archived_test','development':'paused','source_inventory':source_inventory(ROOT,'firmware')},'ARCHIVIERTER ENTWICKLUNGS-/TESTSTAND.\nDevelopment paused pending SPE central/cabin prototype. Rebuilds are not Pi107f beta approval.\n'))
    # Only public finished application/boot/partition files; never NVS/full-device backups.
    legacy=sorted({p.parent for p in (ROOT/'output').glob('software*/firmware/*/*.bin') if p.name in NAMES})
    excluded_legacy = {'output/software_v10/firmware/zentrale/firmware.bin': 'b7cc0c120206ae76996a91778849af5a864f484e42d201241ffa9c7f74a04f48', 'output/software_v11/firmware/zentrale/firmware.bin': '367264e52232d2d64132f218f0991413505891c0b1899d8d58bd338ba149ab54', 'output/software_v11_10_callfix/firmware/zentrale/firmware.bin': 'c6be9818d6a86ab17f3ffba6442189c2ce53ab2cda4e8526e9ee881436fc269e', 'output/software_v11_11_callstate/firmware/zentrale/firmware.bin': '74f9f420925a2dd3fb7004befefc8b360e7b52585da3668f5aa86cd7a167b6ea', 'output/software_v11_12_callstate/firmware/zentrale/firmware.bin': 'c818a88a0252f98282c75c9f09bd2c7f3d4f191f2c51e3881f9cfcaf203190a5', 'output/software_v11_9_usb/firmware/zentrale/firmware.bin': '829179d930dee1e7893cad9061b9bc1afa2cfb6cc0a65e1db1def03e2aa461a7', 'output/software_v11_bootfix/firmware/zentrale/firmware.bin': '8bef6154276d537428af04efe93e19c5cb6a3a66798934f296a805f37b029553', 'output/software_v11_branding/firmware/zentrale/firmware.bin': '367264e52232d2d64132f218f0991413505891c0b1899d8d58bd338ba149ab54', 'output/software_v11_rtc_station/firmware/zentrale/firmware.bin': '1008b0459f77b95f0620befcc9b928f65dbf5169f128c8e3aaf64a064d3f3e47', 'output/software_v11_service_web/firmware/zentrale/firmware.bin': 'd13966ffec130270bd30b3136adb0ed09e722ce598c732515879d67baddb0c77', 'output/software_v11_speichern/firmware/zentrale/firmware.bin': 'ccd6d0412bdd22008b8bc15d43b69efd131ee0abcbcc52d96d1e6c0ad871afdb', 'output/software_v11_sprechstellen/firmware/zentrale/firmware.bin': '58dd142a7fd31e66d434ada56a6ba813e26f60023eb9e0bd683fa3fd0bf5ee1d', 'output/software_v11_statusanzeige/firmware/zentrale/firmware.bin': '58dd142a7fd31e66d434ada56a6ba813e26f60023eb9e0bd683fa3fd0bf5ee1d', 'output/software_v11_taskbar/firmware/zentrale/firmware.bin': '9209b616c64beef5fb267eda5b7eb69f1bd100de136f1e960fc9b9ae2578d6a9', 'output/software_v11_wlan/firmware/zentrale/firmware.bin': '9209b616c64beef5fb267eda5b7eb69f1bd100de136f1e960fc9b9ae2578d6a9', 'output/software_v11_wlan_diagnose/firmware/zentrale/firmware.bin': 'ecb9ac433430c54aac001d82d3cd84a31142a14a0d0ff3f8819ee20b29060feb'}
    for index in range(0,len(legacy),24):
        fs={}
        # Never publish historical central images containing embedded installation credentials.
        excluded_legacy=set()
        for folder in legacy[index:index+24]:
            for n in NAMES:
                rel=folder.relative_to(ROOT).as_posix()+'/'+n
                if rel in excluded_legacy:
                    excluded.append({'path':rel,'sha256':excluded_legacy[rel],'reason':'embedded installation credentials; retained only in private archive'})
                elif (folder/n).exists():fs[rel]=folder/n
        archived.append(archive(tests/f'Historische_Firmware_TEST_{index//24+1:02d}.zip',fs,{'status':'archived_test','historic':True,'omitted_credentials':excluded,'identity_verification':'Historical preservation only; no new build or release approval.'},'HISTORISCHE FIRMWARE - ARCHIVIERTE TESTVERSIONEN, NICHT FREIGEGEBEN.\nChecksums preserve the existing public files; they do not establish qualification.\n'))
    status={'schema':1,'development':{'state':'paused','resume_condition':'SPE-Versuchstraeger fuer Zentrale und Fahrkorb verfuegbar'},'mini_beta':{'name':'Pi107f Ethernet Beta','status':'approved_beta','version':'0.13.5-w5500-fix109','target':TARGET,'build':APPROVED,'required_runtime':{'ethernet_spi_mhz':4,'wifi':'off','codec':'PCMA64','protocol':4,'duplex':'full','prefill_frames':[21,17,22]},'package':approved},'other_firmware':{'status':'archived_test','approval':False,'scope':'All other Mini, Waveshare, ESP32 central and legacy firmware versions; source target names alone do not confer approval.'},'test_archives':archived,'hardware_scope':'Mini synthetic Ethernet beta; not a new SPE/acoustic/AEC/series qualification','no_firmware_rebuild':True}
    write(ROOT/'FIRMWARE_STATUS.json',status)
    write(tests/'catalog.json',{'status':'archived_test','approved_package':'../../firmware_beta/Pi107f_Ethernet_Beta.zip','archives':archived})
    print(json.dumps({'approved':approved,'test_archives':len(archived),'legacy_sets':len(legacy),'archived_bytes':sum(x['bytes'] for x in archived)},indent=2))
if __name__=='__main__':main()
