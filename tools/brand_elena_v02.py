from pathlib import Path
import json,shutil,io,hashlib,html,csv,re
from PIL import Image
from pypdf import PdfReader,PdfWriter,Transformation
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(r'Z:\Entwicklung\pico_notruf_datenlogger'); STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02'); OUT=ROOT/'output/elena_v02'; OUT.mkdir(exist_ok=True)
for d in ['Logo','PDF','Unterlagen','Interaktiv','Bilder','KiCad']: (OUT/d).mkdir(exist_ok=True)
LOGO=OUT/'Logo/ELENA_Logo_Original.webp';shutil.copyfile(Path(r'D:\Downloads\cbfd81bf-9672-4d46-828e-eb49a5e10159.webp'),LOGO)
im=Image.open(LOGO).convert('RGB');im.save(OUT/'Logo/ELENA_Logo_Original.png')
# Preserve original pixels; crop only surrounding white for compact placement.
import PIL.ImageChops as ic
bbox=ic.difference(im,Image.new('RGB',im.size,'white')).point(lambda v:255 if v>50 else 0).getbbox();bbox=(max(0,bbox[0]-20),max(0,bbox[1]-20),min(im.width,bbox[2]+20),min(im.height,bbox[3]+20))
im.crop(bbox).save(OUT/'Logo/ELENA_Logo_Druck.png');logo=ImageReader(str(OUT/'Logo/ELENA_Logo_Transparent.png'))
(OUT/'Logo/Quelle.json').write_text(json.dumps({'product':'ELENA','expansion':'Elevator Network Assistent','source_url':'https://share.gemini.google/gw5AaSC2ZrjI','downloaded_original_size':im.size,'original_sha256':hashlib.sha256(LOGO.read_bytes()).hexdigest(),'print_variant':'Original pixels, white margin cropped only','copyright_documents':'© 2026 Jörg Harzmann'},ensure_ascii=False,indent=2),encoding='utf-8')
pdfmetrics.registerFont(TTFont('AR',r'C:\Windows\Fonts\arial.ttf'));pdfmetrics.registerFont(TTFont('AB',r'C:\Windows\Fonts\arialbd.ttf'));MM=72/25.4

def brand_pdf(src,dst,historical=True):
 import sys
 sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
 import pymupdf as fitz
 r=fitz.open(stream=src.read_bytes(),filetype='pdf');d=fitz.open()
 for i,p in enumerate(r):
  W,H=p.rect.width,p.rect.height;banner=12*MM;pg=d.new_page(width=W,height=H);sc=(H-banner)/H;left=(W-W*sc)/2
  pg.show_pdf_page(fitz.Rect(left,banner,left+W*sc,H),r,i)
  pg.insert_image(fitz.Rect(5*MM,.7*MM,14.5*MM,10.2*MM),filename=str(OUT/'Logo/ELENA_Logo_Transparent.png'),keep_proportion=True)
  pg.insert_font(fontname='ea',fontfile=r'C:\Windows\Fonts\arial.ttf');pg.insert_font(fontname='eb',fontfile=r'C:\Windows\Fonts\arialbd.ttf')
  pg.insert_text((17*MM,5.5*MM),'ELENA',fontsize=11,fontname='eb',color=(.043,.145,.27));pg.insert_text((17*MM,9.3*MM),'Elevator Network Assistent',fontsize=7.4,fontname='ea',color=(.043,.145,.27))
  pg.insert_textbox(fitz.Rect(W-150*MM,2*MM,W-5*MM,10*MM),'© 2026 Jörg Harzmann',fontsize=6.3,fontname='ea',align=2)
  label='Quellstand: '+src.stem if historical else 'Entwicklung V02 / 13.12.2026'
  pg.insert_textbox(fitz.Rect(75*MM,7.2*MM,W-5*MM,11.8*MM),label,fontsize=5.8,fontname='ea',align=2)
  pg.draw_line((5*MM,banner),(W-5*MM,banner),color=(.7,.75,.8),width=.4)
 d.set_metadata({'title':'ELENA | '+src.stem,'author':'Jörg Harzmann','subject':'ELENA – Elevator Network Assistent; technischer Quellstand gemäß Dateiname'})
 dst.parent.mkdir(parents=True,exist_ok=True);d.save(dst,garbage=4,deflate=True);count=len(d)
 for pg in d: assert 'ELENA' in pg.get_text() and 'Jörg Harzmann' in pg.get_text().replace('\xa0',' ')
 d.close();r.close();return count

def docs():
 manifest=[]
 for src in (ROOT/'output').rglob('*.pdf'):
  rel=src.relative_to(ROOT/'output')
  if any(t in rel.parts for t in ['archive','_sicherung_vor_copyright_20261213','elena_v02']):continue
  dest=OUT/'Unterlagen'/rel;count=brand_pdf(src,dest);print(str(rel),count,flush=True);manifest.append({'source':str(rel).replace('\\','/'),'output':str(dest.relative_to(OUT)).replace('\\','/'),'pages':count,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
 (OUT/'Unterlagen/Verzeichnis.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');print('Branded',len(manifest),'PDFs,',sum(x['pages'] for x in manifest),'pages',flush=True)

def labels():
 dest=OUT/'PDF/ELENA_Gehaeusebeschriftung_A3.pdf';c=canvas.Canvas(str(dest),pagesize=(420*MM,297*MM));c.setTitle('ELENA | Gehäusebeschriftung A3');c.setAuthor('Jörg Harzmann')
 for b,name,length,cover in [('Z','ZENTRALE',208.55,'CNC 210.0 F / 65621210'),('I','8 DI / 8 DO',208.55,'CNC 210.0 F-G / 65622210'),('M','4G LTE / VoLTE',101.6,'CNC 105.0 F / 65621105')]:
  c.setFillColorRGB(.043,.145,.27);c.setFont('AB',19);c.drawString(12*MM,279*MM,'ELENA | '+name);c.setFont('AR',10);c.drawString(12*MM,269*MM,'Elevator Network Assistent · Beschriftungsentwurf · A3 / 100 % drucken');c.setFont('AR',9);c.drawString(12*MM,255*MM,cover+' · Deckelnennmaß '+str(length)+' × 41,15 mm')
  for y,scale in [(184,1),(76,1.5)]:
   x=20;h=41.15;c.setStrokeColorRGB(.35,.45,.55);c.setDash(2,2);c.rect(x*MM,y*MM,length*scale*MM,h*scale*MM);c.setDash();c.drawImage(logo,(x+(178 if b=='I' else 4)*scale)*MM,(y+(7 if b=='I' else 4)*scale)*MM,(27 if b=='I' else 33.15)*scale*MM,(27 if b=='I' else 33.15)*scale*MM,preserveAspectRatio=True,anchor='c',mask='auto')
   tx=x+(10 if b=='I' else 42)*scale;c.setFont('AB',9*scale);c.drawString(tx*MM,(y+25*scale)*MM,name);c.setFont('AR',5.5*scale);c.drawString(tx*MM,(y+18*scale)*MM,'© 2026 Jörg Harzmann');c.setFont('AR',5.5*scale);c.drawString(tx*MM,(y+12*scale)*MM,'ELENA-'+b+' | Entwicklung V02');c.setFont('AR',8);c.drawString(x*MM,(y-6)*MM,('1:1 · Originalgröße' if scale==1 else '1,5:1 · vergrößerte Ansicht'))
  c.setFont('AR',9);c.drawString(12*MM,48*MM,'Bedruckung innerhalb der Deckelfläche; kein seitlicher Stecker- oder Klemmenausschnitt im Druckbild.');c.drawString(12*MM,40*MM,'I/O: Druck auf transparenter Abdeckung darf die DI-/DO-Anzeigen nicht verdecken; LED-Lichtführung am Muster festlegen.');c.drawString(12*MM,32*MM,'Kontur und Druckposition vor Siebdruck / Laserbeschriftung an Originaldeckel und Bestückungsmuster abgleichen.');c.setFont('AR',8);c.drawString(12*MM,12*MM,'© 2026 Jörg Harzmann | Logo: unverändertes Kundenoriginal, nur Weißrand beschnitten | 13.12.2026');c.showPage()
 c.save();print(dest,flush=True)

if __name__=='__main__':
 import sys
 if '--docs' in sys.argv:docs()
 if '--labels' in sys.argv:labels()
