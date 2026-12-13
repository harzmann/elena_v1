"""Verify aggregated PDF pages render identically to reviewed individual source pages."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v01';P=O/'PDF';cache={};checks=[]
def pix(name,i):
 key=(name,i)
 if key not in cache:
  d=f.open(P/name);pm=d[i].get_pixmap(matrix=f.Matrix(.35,.35),alpha=False);cache[key]=hashlib.sha256(pm.samples).hexdigest();d.close()
 return cache[key]
for v in ['E','XE']:
 base='ELENA_COP_'+v;agg=base+'_Gesamt_A3_V01.pdf';offset=0
 for name in [base+'_Mechanik_A3_V01.pdf','ELENA_COP_Stromlauf_A3_V01.pdf',base+'_Layout_A3_V01.pdf','ELENA_COP_Technik_A3_V01.pdf']:
  d=f.open(P/name);count=len(d);d.close()
  for i in range(count):assert pix(agg,offset+i)==pix(name,i),(agg,offset+i,name,i)
  offset+=count
 assert pix(base+'_Explosion_A3_V01.pdf',0)==pix(base+'_Mechanik_A3_V01.pdf',4)
 checks.append({'variant':v,'aggregate_pages_identical_to_reviewed_sources':offset,'explosion_page_identical':True})
(O/'PDF_Paketabgleich.json').write_text(json.dumps(checks,indent=2),encoding='utf-8');report=json.loads((O/'PDF_Exportpruefung.json').read_text(encoding='utf-8'))
for rec in report:rec['manual_visual_review']='Kontaktbögen der vollständigen Einzelunterlagen geprüft; kritische Seiten zusätzlich vergrößert. Zusammengefügte Seiten per Pixelvergleich identisch.'
(O/'PDF_Exportpruefung.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(checks)
