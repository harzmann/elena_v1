"""A3 page checks, Poppler rendering and visual-review contact sheets.
©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import sys,subprocess,json,math
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v02';T=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP2\PDF_Review');T.mkdir(exist_ok=True)
pop=r'C:\Users\harzmann.EH-SYSTEMHAUS\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\poppler\Library\bin\pdftoppm.exe'
reports=json.loads((T/'PDF_Check.json').read_text()) if (T/'PDF_Check.json').exists() else []
for p in (O/'PDF').glob('*.pdf'):
 if len(sys.argv)>1 and sys.argv[1] not in p.name:continue
 doc=f.open(p);folder=T/p.stem;folder.mkdir(exist_ok=True);outside=[]
 for n,page in enumerate(doc):
  dims=sorted([page.rect.width*25.4/72,page.rect.height*25.4/72]);assert all(abs(a-b)<.1 for a,b in zip(dims,[297,420])),(p,n,dims)
  assert 'Jörg Harzmann' in ' '.join(page.get_text().split()),(p,n,'copyright missing')
  for block in page.get_text('dict')['blocks']:
   if block['type']:continue
   for line in block['lines']:
    for s in line['spans']:
     if not page.rect.contains(f.Rect(s['bbox'])):outside.append((n+1,s['text']))
 assert not outside,(p,outside)
 subprocess.run([pop,'-r','72','-png',str(p),str(folder/'page')],check=True,capture_output=True)
 imgs=sorted(folder.glob('page-*.png'));assert len(imgs)==len(doc)
 for offset in range(0,len(imgs),16):
  sheet=Image.new('RGB',(1400,4*275),'#cdd3d8');draw=ImageDraw.Draw(sheet)
  for i,q in enumerate(imgs[offset:offset+16]):
   img=Image.open(q);img.thumbnail((340,250));x=(i%4)*350;y=(i//4)*275;sheet.paste(img,(x+(350-img.width)//2,y+20));draw.text((x+10,y+3),f'{p.stem} / {offset+i+1}',fill='black')
  sheet.save(T/f'{p.stem}_contact_{offset//16+1}.png')
 reports=[q for q in reports if q['file']!=p.name];reports.append({'file':p.name,'pages':len(doc),'a3':True,'text_inside_page':True,'copyright_all_pages':True,'renderer':'Poppler pdftoppm72dpi','rendered_pages':len(imgs)})
(T/'PDF_Check.json').write_text(json.dumps(reports,indent=2)+'\n');print(reports)
