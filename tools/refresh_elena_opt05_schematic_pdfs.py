"""Refresh uniform schematic PDF frames without changing checked native CAD.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil
R=Path(__file__).resolve().parents[1]
L=Path.home()/'AppData/Local/Temp/notruf-pcb-elektrisch-v02'
O=R/'output/elena_kosten_v05'
names={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G-LTE'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
subprocess.run([sys.executable,str(R/'tools/export_elena_opt05.py'),'--prepare-only'],check=True)
for v in sys.argv[1:] or ['E','XE','M']:
    dest=O/names[v]
    manifest=json.loads((dest/'Manifest_SHA256.json').read_text())
    assert all(sha(dest/f)==h for f,h in manifest.items()),v
    native=L/'OPT5'/v
    proof=json.loads((native/'OPT05_Native_Check.json').read_text())
    assert proof['all_native_counts_zero']
    subprocess.run(['docker','exec','notruf-pcb-v02','python3','/work/export_opt05_schematic_pdf.py',v],check=True)
    pdf=L/'OPT5_PDF'/f'ELENA_{names[v]}_Stromlaufplan_A3_OPT05.pdf'
    audit=pdf.with_name(pdf.stem+'_Audit.json')
    report=json.loads(audit.read_text())
    sch=next(native.glob('*.kicad_sch'))
    assert report['schematic_sha256']==sha(sch)==proof['source_sha256'][sch.name]
    for file in [pdf,audit]:
        shutil.copy2(file,dest/file.name);manifest[file.name]=sha(dest/file.name)
    (dest/'Manifest_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(v,'uniform A3 document frame refreshed; native schematic and routing unchanged',flush=True)
