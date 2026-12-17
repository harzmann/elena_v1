"""Export checked OPT05 native CAD, uniform A3 and 25-piece fabrication packages.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Local export only. Never uploads, orders, publishes or waives checks.
"""
from pathlib import Path
import subprocess,shutil,json,csv,hashlib,zipfile,sys,argparse
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--variants',nargs='+',choices=['Z','E','XE','M'],default=['Z','E','XE','M']);ap.add_argument('--prepare-only',action='store_true');a=ap.parse_args()
LAB=Path.home()/'AppData/Local/Temp/notruf-pcb-elektrisch-v02';S=LAB/'OPT5';OUT=ROOT/'output/elena_kosten_v05';HW=ROOT/'hardware/elena_kosten_v05/KiCad';N={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G-LTE'}
scripts={'manufacturing':'export_elena_smt04_manufacturing.py','assembly':'export_elena_smt04_assembly.py','process':'audit_elena_opt05_process.py','stackup':'export_elena_smt04_stackup.py','layout_pdf':'export_elena_smt04_layout_pdf.py','schematic_pdf':'export_elena_smt04_schematic_pdf.py'}
for key,name in scripts.items():
 text=(ROOT/'tools'/name).read_text(encoding='utf-8-sig').replace('/work/SMT4','/work/OPT5').replace('SMT04','OPT05').replace('SMT-04','OPT-05')
 if key=='schematic_pdf':
  text=text.replace("n=2 if v=='M' else","n=1 if v=='M' else")
  old=" for i in range(n):page=out.new_page(width=w,height=h);page.show_pdf_page(page.rect,doc,0,clip=fitz.Rect(i*w,0,(i+1)*w,h))"
  assert old in text
  text=text.replace(old,''' for i in range(n):
  page=out.new_page(width=w,height=h);page.show_pdf_page(page.rect,doc,0,clip=fitz.Rect(i*w,0,(i+1)*w,h));MM=72/25.4
  # Uniform document frame; native circuit geometry is neither moved nor scaled.
  page.draw_rect(fitz.Rect(0,0,w,24*MM),color=None,fill=(1,1,1),overlay=True)
  page.draw_rect(fitz.Rect(0,287*MM,w,h),color=None,fill=(1,1,1),overlay=True)
  page.insert_font(fontname='arial',fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');page.insert_font(fontname='bold',fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
  page.insert_text((12*MM,12*MM),'ELENA | '+names[v]+' | OPT-05 | Stromlaufplan',fontname='bold',fontsize=13)
  page.insert_text((12*MM,20*MM),f'A3 quer | Blatt {i+1}/{n} | native Anordnung, Maßstab 1:1 | KiCad ERC: 0',fontname='arial',fontsize=9)
  page.insert_text((12*MM,291*MM),'© 2026 Jörg Harzmann | Kommerzielle Nutzung nur mit vorheriger Zustimmung.',fontname='arial',fontsize=8)
  page.insert_text((350*MM,291*MM),f'Blatt {i+1}/{n}',fontname='arial',fontsize=8)
 out.set_metadata({'title':'ELENA '+names[v]+' OPT05 Stromlaufplan A3','author':'Jörg Harzmann'})''')
 if key=='manufacturing':
  text=text.replace("g=out/'Gerber';g.mkdir(exist_ok=True);layers=", "g=out/'Gerber';g.mkdir(exist_ok=True)\n assert g.resolve()==(S/v/'Manufacturing/Gerber').resolve()\n for stale in g.iterdir():\n  assert stale.is_file(),stale\n  stale.unlink()\n layers=")
 if key=='stackup':
  text=text.replace('Native KiCad layer order and thickness. If no explicit dielectric stack is stored, the manufacturer standard stack must be agreed. Supplier must confirm material, dielectric thickness, copper weight, filled/capped through vias and impedance before CAM approval.','Nominal KiCad design reference. Order standard FR-4 at the specified overall thickness, four copper layers, ENIG and green solder mask. Mechanical through vias are tented both sides, outside open solderable areas. No custom laminate, filling, capping or individual process approval specified.')
 if key=='assembly':
  text=text.replace("if ref.startswith('J'):","if ref.startswith('J') or (v=='E' and ref=='MIC1'):")
  text=text.replace('Supplier model rotation approval is a separate step.','Documented pin-1 coordinates support normal online component mapping.')
  text=text.replace('Align supplier model with Pad_Mapping.csv before assembly approval','Use Pad_Mapping.csv and pin-1 coordinates for standard online component mapping')
 if key=='layout_pdf':
  text=text.replace('for layer in layers:', 'for page_no,layer in enumerate(layers,1):')
  text=text.replace("q.insert_text((12*MM,279*MM)","q.insert_text((350*MM,279*MM),f'Blatt {page_no}/{len(layers)}',fontname='arial',fontsize=8);q.insert_text((12*MM,279*MM)")
 compile(text,name,'exec')
 (LAB/('export_opt05_'+key+'.py')).write_text(text,encoding='utf-8')
shutil.copy2(ROOT/'tools/check_elena_opt05.py',LAB/'tools/check_elena_opt05.py')
shutil.copy2(ROOT/'tools/audit_elena_opt05_standard.py',LAB/'tools/audit_elena_opt05_standard.py')
if a.prepare_only:raise SystemExit(0)
for v in a.variants:
 name=N[v];dest=OUT/name;dest.mkdir(parents=True,exist_ok=True)
 for key in scripts:subprocess.run(['docker','exec','notruf-pcb-v02','python3','/work/export_opt05_'+key+'.py',v],check=True)
 subprocess.run(['docker','exec','notruf-pcb-v02','python3','/work/tools/audit_elena_opt05_standard.py',v],check=True)
 subprocess.run(['docker','exec','notruf-pcb-v02','python3','/work/tools/check_elena_opt05.py',v],check=True)
 proof=json.loads((S/v/'OPT05_Native_Check.json').read_text());assert proof['all_native_counts_zero']
 source=S/v;h=HW/v;h.mkdir(parents=True,exist_ok=True)
 for q in source.iterdir():
  if q.suffix in ['.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_sym'] or q.name in ['sym-lib-table','fp-lib-table'] or q.name in ['OPT05_Native_Check.json','OPT05_Cost_Inventory.json'] or q.name in ['Updated_ERC.json','Updated_DRC.json']:shutil.copy2(q,h/q.name)
 old_gerbers=dest/'Fertigungsdaten/Gerber'
 if old_gerbers.exists():
  assert old_gerbers.resolve().is_relative_to(OUT.resolve())
  for stale in old_gerbers.iterdir():
   assert stale.is_file(),stale
   stale.unlink()
 shutil.copytree(source/'Manufacturing',dest/'Fertigungsdaten',dirs_exist_ok=True)
 shutil.copy2(source/'OPT05_Native_Check.json',dest/'Pruefstand.json')
 for q in (LAB/'OPT5_PDF').glob('ELENA_'+name+'_*OPT05*'):shutil.copy2(q,dest/q.name)
 with (source/'Manufacturing/BOM.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 groups={}
 for r in rows:
  key=(r['Manufacturer'],r['MPN']);g=groups.setdefault(key,dict(Manufacturer=key[0],MPN=key[1],Designator=[],Footprint=set(),Per_board=0,For_25_assembled_boards=0,LCSC=set()));g['Designator'].append(r['Designator']);g['Footprint'].add(r['Footprint']);g['LCSC'].add(r['LCSC Part #']);g['Per_board']+=1;g['For_25_assembled_boards']+=25
 data=[];jlc=[]
 for g in groups.values():
  r=dict(g,Designator=','.join(g['Designator']),Footprint='; '.join(sorted(g['Footprint'])),LCSC='; '.join(sorted(g['LCSC'])));data.append(r)
  jlc.append({'Comment':r['MPN'],'Designator':r['Designator'],'Footprint':r['Footprint'],'LCSC Part #':r['LCSC'],'Manufacturer Part Number':r['MPN'],'Manufacturer':r['Manufacturer']})
 for filename,records in [('Beschaffung_25_Stueck.csv',data),('JLC_BOM.csv',jlc)]:
  with (dest/filename).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 shutil.copy2(source/'Manufacturing/JLC_CPL.csv',dest/'JLC_CPL.csv')
 with zipfile.ZipFile(dest/('ELENA_'+name+'_OPT05_Gerber.zip'),'w',zipfile.ZIP_DEFLATED) as z:
  for q in sorted((source/'Manufacturing/Gerber').iterdir()):z.write(q,q.name)
 print(v,'checked CAD, A3, BOM/CPL and Gerber exported',flush=True)
for q in S.iterdir():
 if q.is_dir() and q.name.endswith('.pretty'):shutil.copytree(q,HW/q.name,dirs_exist_ok=True)
 elif q.suffix=='.kicad_sym':shutil.copy2(q,HW/q.name)
for v in a.variants:
 dest=OUT/N[v]
 with zipfile.ZipFile(dest/('ELENA_'+N[v]+'_OPT05_KiCad.zip'),'w',zipfile.ZIP_DEFLATED) as z:
  for q in sorted(HW.rglob('*')):
   if q.is_file() and (q.relative_to(HW).parts[0] not in N or q.relative_to(HW).parts[0]==v):z.write(q,'KiCad/'+q.relative_to(HW).as_posix())
 manifest={q.relative_to(dest).as_posix():hashlib.sha256(q.read_bytes()).hexdigest() for q in dest.rglob('*') if q.is_file() and q.name!='Manifest_SHA256.json'}
 (dest/'Manifest_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
