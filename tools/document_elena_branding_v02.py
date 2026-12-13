from pathlib import Path
import json,base64,html,itertools,math,io
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import Image
R=Path(__file__).resolve().parents[1];O=R/'output/elena_v02';S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02');D=json.loads((O/'Logo/Gehaeuse_Druckpositionen.json').read_text());MM=72/25.4
for n,f in [('AR','arial.ttf'),('AB','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,str(Path(r'C:\Windows\Fonts')/f)))
logo=ImageReader(str(O/'Logo/ELENA_Logo_Transparent.png'))
# A native SVG wrapper enforces one solid print ink; the alpha silhouette remains unchanged.
b64=base64.b64encode((O/'Logo/ELENA_Logo_Transparent.png').read_bytes()).decode();svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1109 1418"><title>ELENA – Elevator Network Assistent</title><defs><filter id="navy" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"><feFlood flood-color="#0B2545" result="ink"/><feComposite in="ink" in2="SourceAlpha" operator="in"/></filter></defs><image width="1109" height="1418" filter="url(#navy)" xlink:href="data:image/png;base64,{b64}"/></svg>''';(O/'Logo/ELENA_Logo_Einfarbig_Transparent.svg').write_text(svg,encoding='utf-8')

def txt(c,t,x,y,size=9,bold=False):c.setFillColorRGB(.043,.145,.27);c.setFont('AB' if bold else 'AR',size);c.drawString(x*MM,y*MM,t)
def frame(c,title,p,n):
 c.setStrokeColorRGB(.68,.74,.79);c.rect(5*MM,5*MM,410*MM,287*MM);txt(c,title,12,278,18,True);txt(c,'ELENA – Elevator Network Assistent | 13.12.2026 | A3 | '+str(p)+'/'+str(n),12,268,9);txt(c,'© 2026 Jörg Harzmann | Entwicklungsentwurf / Musterabgleich vor Gehäusebearbeitung',12,10,8)
def plot(c,b,x,y,sc,checks=False):
 q=D[b];L,H=q['panel'];c.setFillColorRGB(.94,.96,.96);c.setStrokeColorRGB(.5,.6,.65);c.rect(x*MM,y*MM,L*sc*MM,H*sc*MM,fill=1)
 for h in q.get('holes',[]):
  a,z,w,d=h;c.setFillColorRGB(1,1,1);c.circle((x+(L/2+a)*sc)*MM,(y+(H/2+z)*sc)*MM,w/2*sc*MM,fill=1)
 a,z,w,h=q['logo'];c.drawImage(logo,(x+(L/2+a-w/2)*sc)*MM,(y+(H/2+z-h/2)*sc)*MM,w*sc*MM,h*sc*MM,mask='auto')
 for key,t,fs in [('title',q['label'],4*MM),('copyright','© 2026 Jörg Harzmann',1.8*MM),('main','MAIN',2*MM),('aux','AUX',2*MM)]:
  if key not in q:continue
  a,z,w,h=q[key];c.setFillColorRGB(.043,.145,.27);c.setFont('AR',fs*sc);c.drawCentredString((x+(L/2+a)*sc)*MM,(y+(H/2+z)*sc)*MM-fs*sc*.34,t)
 if checks and b=='I':
  ps=json.loads((S/'I/placement_v02.json').read_text());refs={f'D{223+20*i}' for i in range(8)}|{f'D{522+20*i}' for i in range(8)};c.setStrokeColorRGB(.1,.6,.3);c.setLineWidth(.3)
  for p in ps:
   if p['ref'] not in refs:continue
   a,z=p['center'];xx=a-210.2/2;yy=86.1/2-z
   if -H/2<yy<H/2:
    c.circle((x+(L/2+xx)*sc)*MM,(y+(H/2+yy)*sc)*MM,1.8*sc*MM,fill=0)

def labels():
 c=canvas.Canvas(str(O/'PDF/ELENA_Gehaeusebeschriftung_A3.pdf'),pagesize=(420*MM,297*MM));c.setTitle('ELENA | Einheitliche Gehäusebeschriftung');c.setAuthor('Jörg Harzmann')
 for i,(b,q) in enumerate(D.items(),1):
  frame(c,'ELENA | '+q['label'],i,3);txt(c,'Frontabdeckung '+str(q['panel'][0])+' × 41,15 mm · unverzerrtes, transparentes Logo',12,253,10)
  plot(c,b,20,190,1);txt(c,'Originalgröße 1:1 · bei A3-Druck 100 % / Tatsächliche Größe wählen',20,181,9)
  sc=1.65 if b!='M' else 2.5;plot(c,b,20,78,sc,checks=True);txt(c,'Vergrößerte Kontrollansicht · grün = projizierte LED-Bereiche beim I/O-Modul',20,69,9)
  txt(c,'Einheitlich auf allen drei Modulen:',20,53,10,True);txt(c,'Logo 9,39 × 12,00 mm · links 5,00 mm · oben 2,00 mm · Zusatz rechts, Abstand 6,00 mm',20,45,9)
  txt(c,'Kein weißes Logo-Rechteck. Die Gehäusefläche bzw. die transparente Abdeckung bleibt sichtbar.',20,36,9)
  txt(c,'Kollisionsprüfung gegen Deckelrand, Aufdrucke, LTE-Buchsen und projizierte I/O-LED-Körper.',20,27,9);txt(c,'Ausschnitte sind Entwurfsmaße. Dies ist eine Druckvorlage, keine freigegebene Bohrschablone.',20,19,8);c.showPage()
 c.save()
 # Editable layout SVGs use the same positions and single-color alpha mask.
 for b,q in D.items():
  L,H=q['panel'];a,z,w,h=q['logo'];X=L/2+a-w/2;Y=H/2-z-h/2;body=f'<image x="{X}" y="{Y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" filter="url(#navy)" xlink:href="data:image/png;base64,{b64}"/>'
  for key,text,fs in [('title',q['label'],4),('copyright','© 2026 Jörg Harzmann',1.8),('main','MAIN',2),('aux','AUX',2)]:
   if key not in q:continue
   a,z,w,h=q[key];body+=f'<text x="{L/2+a}" y="{H/2-z+fs*.34}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{fs}" fill="#0B2545">{html.escape(text)}</text>'
  defs=svg[svg.index('<defs>'):svg.index('</defs>')+7];(O/'Logo'/('ELENA_'+b+'_Front_Druck.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{L}mm" height="{H}mm" viewBox="0 0 {L} {H}">{defs}{body}</svg>',encoding='utf-8')

def imagespdf():
 defs=[('ELENA_Produktbilder_Ansichten_A3.pdf',[['System_Produktbild'],['Zentrale_Produktbild','IO_Produktbild','LTE_Produktbild'],['System_Draufsicht'],['System_Front','System_Rueckansicht'],['System_Links','System_Rechts']]),('ELENA_Explosionszeichnungen_A3.pdf',[[k] for k in ['System_Explosion','Zentrale_Explosion','IO_Explosion','LTE_Explosion']])]
 for name,pages in defs:
  c=canvas.Canvas(str(O/'PDF'/name),pagesize=(420*MM,297*MM));c.setTitle(name[:-4]);c.setAuthor('Jörg Harzmann')
  for i,items in enumerate(pages,1):
   frame(c,'ELENA | '+('Explosionszeichnung' if 'Explosion' in name else 'Produktansichten'),i,len(pages));W=(396-8*(len(items)-1))/len(items)
   for j,n in enumerate(items):
    im=Image.open(O/'Bilder'/(n+'.png')); iw,ih=im.size;s=min(W/iw,237/ih);ww,hh=iw*s,ih*s;c.drawImage(ImageReader(im),(12+j*(W+8)+(W-ww)/2)*MM,(24+(237-hh)/2)*MM,ww*MM,hh*MM);txt(c,n.replace('_',' '),12+j*(W+8),20,8)
    if 'Explosion' in name:
     anchors=json.loads((O/'Bilder'/(n+'_Anker.json')).read_text());
     for a in anchors:
      xx=12+(W-ww)/2+a['x']*ww;yy=24+(237-hh)/2+(1-a['y'])*hh;c.setFillColorRGB(1,1,1);c.setStrokeColorRGB(.043,.145,.27);c.circle(xx*MM,yy*MM,2.4*MM,fill=1);txt(c,a['number'],xx-.8,yy-1,8,True)
   if 'Explosion' in name:txt(c,'1 DIN-Boden / Rastclip   2 Gehäusekörper   3 Bestückte Leiterplatte   4 Frontabdeckung',80,20,8)
   c.showPage()
  c.save()

def check():
 def box(v):x,y,w,h=v;return[x-w/2,y-h/2,x+w/2,y+h/2]
 def sep(a,b):return max(b[0]-a[2],a[0]-b[2],b[1]-a[3],a[1]-b[3])
 reports={}
 for b,q in D.items():
  L,H=q['panel'];shapes={n:box(q[n]) for n in ['logo','title','copyright']};obs={n:box(h) for n,h in enumerate(q.get('holes',[]))}
  if b=='I':
   ps=json.loads((S/'I/placement_v02.json').read_text());refs={f'D{223+20*i}' for i in range(8)}|{f'D{522+20*i}' for i in range(8)}
   for p in ps:
    if p['ref'] in refs:a,z,r,t=p['courtyard'];obs[p['ref']]=[a-105.1,43.05-t,r-105.1,43.05-z]
  gaps=[]
  for n,a in shapes.items():
   assert a[0]>=-L/2+2-1e-6 and a[2]<=L/2-2+1e-6 and a[1]>=-H/2+2-1e-6 and a[3]<=H/2-2+1e-6,(b,n,a)
   for nn,z in obs.items():gap=sep(a,z);assert gap>=2-1e-6,(b,n,nn,gap);gaps.append(gap)
  for (n,a),(nn,z) in itertools.combinations(shapes.items(),2):assert sep(a,z)>2,(b,n,nn)
  reports[b]={'name':q['label'],'logo_width_mm':q['logo'][2],'logo_height_mm':q['logo'][3],'left_mm':5,'top_mm':2,'min_obstacle_clearance_mm':round(min(gaps),3) if gaps else None,'no_print_overlap':True,'obstacles':'LTE Ø7 cutouts; I/O actual KiCad LED courtyards projected onto lid; lid edges'}
 (O/'Logo/Kollisionspruefung.json').write_text(json.dumps({'product':'ELENA','date':'2026-12-13','model_check':reports,'limit':'Geometrischer Entwicklungsstand; Deckel-/LED-Toleranzen und Musterabgleich nicht freigegeben'},ensure_ascii=False,indent=2),encoding='utf-8');print(reports)

if __name__=='__main__':labels();check();imagespdf()
