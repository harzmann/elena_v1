from pathlib import Path
import sys,shutil,json,hashlib,importlib.util
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02');T=S/'elena_a3';T.mkdir(exist_ok=True);SRC=T/'src';(SRC/'PDF').mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'hardware/elena_v02/engineering/Schaltplan_Geometrie.json',T/'report_geometry.json');D=json.loads((S/'qualified_model.json').read_text());(SRC/'Schaltungsmodell_V03.json').write_text(json.dumps(D,ensure_ascii=False),encoding='utf-8');audit={'erc_errors':0,'erc_warnings':0,'boards':[]}
for b in 'ZSIM':
 p=S/b/('ELENA_'+b+'_Stromlauf_V02.pdf');q=SRC/'PDF'/(b+'_Stromlauf_V03.pdf');shutil.copyfile(p,q);erc=json.loads((S/b/(b+'_ERC_V02.json')).read_text());assert not any(sh.get('violations') for sh in erc.get('sheets',[])),b
 audit['boards'].append({'board':b,'parts':sum(len(s['parts']) for s in D[b]['sheets']),'pins':sum(len(p['pins']) for s in D[b]['sheets'] for p in s['parts']),'pdf_sha256':hashlib.sha256(q.read_bytes()).hexdigest()})
(SRC/'Pruefbericht_ERC_V03.json').write_text(json.dumps(audit),encoding='utf-8')
s=(R/'tools/export_a3_baugruppen_v03.py').read_text(encoding='utf-8');s=s.replace("'NOTRUF | '","'ELENA | '").replace("'A3 | V03 | ","'A3 | V02 | ").replace('Quelle: KiCad V03','Quelle: KiCad ELENA V02').replace('Notruf - ','ELENA - ').replace("'electrical_change':False","'electrical_change':True");p=T/'export.py';p.write_text(s,encoding='utf-8');spec=importlib.util.spec_from_file_location('elena_export',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.ROOT=R;m.STAGE=T;m.SRC=SRC;m.NAMES={b:'ELENA_'+{'Z':'Zentrale','S':'Sprechstelle','I':'IO_Board','M':'4G_LTE_Board'}[b]+'_Stromlauf_A3_V02.pdf' for b in 'ZSIM'};m.analyze();m.build();O=R/'output/elena_v02/PDF'
for b in 'ZSIM':shutil.copyfile(T/m.NAMES[b],O/m.NAMES[b])
shutil.copyfile(T/'Pruefbericht_A3_V03.json',O/'Pruefbericht_Stromlauf_A3_V02.json')
print('ELENA native schematics recomposed as 4 readable A3 PDFs')
