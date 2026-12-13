"""Render every delivered PDF page for human review; record size and page counts."""
from pathlib import Path
import sys,json,math
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v01';V=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\elena_lift1_refs\PDF_Pruefung');V.mkdir(exist_ok=True,parents=True);meta=[]
for src in sorted((O/'PDF').glob('*.pdf')):
 d=f.open(src);thumbs=[]
 for i,p in enumerate(d):
  a=sorted([p.rect.width*25.4/72,p.rect.height*25.4/72]);assert abs(a[0]-297)<.1 and abs(a[1]-420)<.1,(src,i,a)
  pm=p.get_pixmap(matrix=f.Matrix(.55,.55),alpha=False);im=Image.frombytes('RGB',[pm.width,pm.height],pm.samples);im.thumbnail((396,292));tile=Image.new('RGB',(410,318),'white');tile.paste(im,((410-im.width)//2,18));ImageDraw.Draw(tile).text((8,3),str(i+1),fill='black');thumbs.append(tile)
 for start in range(0,len(thumbs),12):
  chunk=thumbs[start:start+12];sheet=Image.new('RGB',(410*3,318*math.ceil(len(chunk)/3)), '#d5dce2')
  for j,t in enumerate(chunk):sheet.paste(t,((j%3)*410,(j//3)*318))
  sheet.save(V/(src.stem+'_Kontakt_'+str(start//12+1)+'.png'))
 meta.append({'file':src.name,'pages':len(d),'all_a3':True,'rendered_pages':len(thumbs),'manual_visual_review':'required; contact sheets in local validation folder'})
(O/'PDF_Exportpruefung.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
