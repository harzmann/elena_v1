"""Shared vector drawing helpers, loaded without executing the historical document generator."""
from pathlib import Path
from html import escape
import ast,math,subprocess
from PIL import Image,ImageDraw
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
ROOT=Path(__file__).absolute().parents[1]
W,H=1600,1131
NAVY='#15364A';BLUE='#147F9B';GREEN='#218568';ORANGE='#BF762C';PURPLE='#78609C';INK='#263F4B';MUTED='#58727E';BORDER='#C9D8DF';PALE='#EDF4F7';LIGHT='#F6F9FB';RED='#B85243'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf'),('Mono','consola.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))
tree=ast.parse((ROOT/'tools/build_illustrated_v07.py').read_text(encoding='utf-8-sig'))
names={'Page','pict','label','wire','lcd','resistor','gnd','led','link'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names],type_ignores=[]),'Graphics','exec'))

def export(folder,name,pages,footer,paper=(841.89,595.276),scale=1800,date='12.12.2026'):
    folder.mkdir(parents=True,exist_ok=True);pdf=folder/name;c=canvas.Canvas(str(pdf),pagesize=paper);c.setTitle(name[:-4]);c.setAuthor('Notruf-Labor / Entwicklungsunterlagen')
    for n,p in enumerate(pages,1):
        c.bookmarkPage('page'+str(n));c.addOutlineEntry(p.title,'page'+str(n),level=0)
        c.saveState();c.scale(paper[0]/W,paper[1]/H);p.pdf(c)
        for path,x,y,w,h in p.photos:c.drawImage(str(path),x,H-y-h,width=w,height=h,preserveAspectRatio=True,anchor='c',mask='auto')
        for obj,x,y,w,h in p.rich:obj.drawOn(c,x,H-y-h)
        c.setFillColor(HexColor(MUTED));c.setFont('Customer',13);c.drawString(45,24,footer+' | '+date);c.drawRightString(1555,24,f'{n:02} / {len(pages):02}');c.restoreState();c.showPage()
    c.save();dest=folder/'seiten';dest.mkdir(exist_ok=True)
    subprocess.run(['pdftoppm','-scale-to',str(scale),'-png',str(pdf),str(dest/'seite')],check=True,capture_output=True)
    imgs=sorted(dest.glob('seite-*.png'));assert len(imgs)==len(pages)
    review=ROOT/'tmp/software_v07_review';review.mkdir(parents=True,exist_ok=True)
    for start in range(0,len(imgs),4):
        sheet=Image.new('RGB',(1800,1360),'#D4E1E8');dr=ImageDraw.Draw(sheet)
        for k,f in enumerate(imgs[start:start+4]):
            im=Image.open(f);im.thumbnail((884,625));x=8+(k%2)*900;y=30+(k//2)*680;sheet.paste(im,(x,y));dr.text((x,y-20),f'{folder.name} – {start+k+1}',fill='black')
        sheet.save(review/f'{folder.name}_{start//4+1:02}.png')
    css='body{font:17px/1.5 Arial;color:#15364a;max-width:1450px;margin:25px auto;padding:20px;background:#edf4f7}a{color:#147f9b}section{background:white;padding:15px;margin:25px 0;border-radius:12px}img{width:100%;height:auto}'
    html=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>{escape(footer)}</title><style>{css}</style><h1>{escape(footer)}</h1><p><a href="{name}">PDF öffnen</a></p>'
    for n,(p,f) in enumerate(zip(pages,imgs),1):html+=f'<section><h2>{n}. {escape(p.title)}</h2><a href="seiten/{f.name}"><img loading="lazy" src="seiten/{f.name}" alt="{escape(p.title)}"></a></section>'
    (folder/'Uebersicht.html').write_text(html,encoding='utf-8');return pdf
