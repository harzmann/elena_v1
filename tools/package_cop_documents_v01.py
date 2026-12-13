"""Per-variant complete A3 dossiers, printable explosion sheets and file index."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v01';P=O/'PDF';meta=[]
for v in ['E','XE']:
 base='ELENA_COP_'+v;d=f.open();toc=[]
 for title,name in [('Mechanik und Montage',base+'_Mechanik_A3_V01.pdf'),('Vollständiger Stromlauf und Details','ELENA_COP_Stromlauf_A3_V01.pdf'),('Native Platinenlayouts',base+'_Layout_A3_V01.pdf'),('Technik und Funktionsmatrix','ELENA_COP_Technik_A3_V01.pdf')]:
  src=f.open(P/name);toc.append([1,title,len(d)+1]);d.insert_pdf(src);src.close()
 d.set_toc(toc);d.set_metadata({'title':'ELENA COP-'+v+' vollständige A3-Unterlagen COP-V01','author':'Jörg Harzmann'});d.save(P/(base+'_Gesamt_A3_V01.pdf'),garbage=4,deflate=True);meta.append({'variant':v,'pages':len(d),'all_a3':True,'toc':toc});src=f.open(P/(base+'_Mechanik_A3_V01.pdf'));e=f.open();e.insert_pdf(src,from_page=4,to_page=4);e.set_metadata({'title':'ELENA COP-'+v+' druckbare Explosionszeichnung A3','author':'Jörg Harzmann'});e.save(P/(base+'_Explosion_A3_V01.pdf'),garbage=4,deflate=True)
(O/'Paketindex.json').write_text(json.dumps({'packages':meta,'copyright':'©2026 Jörg Harzmann','license':'LicenseRef-ELENA-NC-1.0','files':[{'file':str(p.relative_to(O)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(O.rglob('*')) if p.is_file() and p.name!='Paketindex.json']},ensure_ascii=False,indent=2),encoding='utf-8');print(meta)
