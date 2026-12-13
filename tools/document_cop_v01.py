"""A3 mounting, product views, exploded assembly and full technical guide."""
from pathlib import Path
import sys,json,textwrap,re,html
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
from reportlab.pdfgen import canvas
from reportlab.platypus import BaseDocTemplate,Frame,PageTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v01';P=O/'PDF';P.mkdir(exist_ok=True,parents=True);E=R/'hardware/elena_cop_v01/engineering';MM=72/25.4
for n,ff in [('Arial','arial.ttf'),('ArialBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+ff))
styles=getSampleStyleSheet();body=ParagraphStyle('Body',fontName='Arial',fontSize=9,leading=13,spaceAfter=5);h1=ParagraphStyle('H1',parent=body,fontName='ArialBold',fontSize=17,leading=22,spaceBefore=10);h2=ParagraphStyle('H2',parent=h1,fontSize=12,leading=16);small=ParagraphStyle('Small',parent=body,fontSize=7.6,leading=10)
def markup(s):
 s=html.escape(s);s=re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'<a href="\2" color="#155780">\1</a>',s);s=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',s);s=re.sub(r'`([^`]+)`',r'<font color="#155780">\1</font>',s);return s
story=[];lines=(R/'hardware/elena_cop_v01/README.md').read_text(encoding='utf-8-sig').splitlines();i=0
while i<len(lines):
 s=lines[i].strip();i+=1
 if not s:continue
 if s.startswith('|'):
  rows=[]
  while True:
   if not re.match(r'^\|[\s:|\-]+$',s):rows.append([Paragraph(markup(t.strip()),small) for t in s.strip('|').split('|')])
   if i>=len(lines) or not lines[i].strip().startswith('|'):break
   s=lines[i].strip();i+=1
  t=Table(rows,colWidths=[186*MM/len(rows[0])]*len(rows[0]),repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e6eef4')),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#bdcad4')),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.extend([t,Spacer(1,6)])
 else:story.append(Paragraph(markup(s.lstrip('# ')),h1 if s.startswith('# ') else h2 if s.startswith('## ') else body))
def header(c,doc):
 c.setFont('ArialBold',12);c.setFillColor(colors.HexColor('#10273d'));c.drawString(27*MM,282*MM,'ELENA COP-E / COP-XE · Technische Unterlagen COP-V01');c.drawImage(str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'),12*MM,274*MM,width=9.385049*MM,height=12*MM,mask='auto');c.setFont('Arial',7);c.drawString(12*MM,10*MM,'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung · 13.12.2026 · '+str(doc.page));c.line(12*MM,272*MM,408*MM,272*MM)
doc=BaseDocTemplate(str(P/'ELENA_COP_Technik_A3_V01.pdf'),pagesize=(420*MM,297*MM),title='ELENA COP technische Unterlagen',author='Jörg Harzmann');doc.addPageTemplates(PageTemplate(id='two',frames=[Frame(12*MM,18*MM,192*MM,250*MM,leftPadding=0,rightPadding=6,topPadding=0,bottomPadding=0),Frame(216*MM,18*MM,192*MM,250*MM,leftPadding=0,rightPadding=6,topPadding=0,bottomPadding=0)],onPage=header));doc.build(story)
for v in ['E','XE']:
 d=f.open()
 def txt(p,x,y,s,size=9,bold=False):p.insert_text((x*MM,y*MM),s,fontname='eb' if bold else 'ea',fontsize=size,color=(.045,.145,.24))
 def lines(p,x,y,s,width=80,size=10):
  for para in s.split('\n'):
   for line in textwrap.wrap(para,width=width) or ['']:txt(p,x,y,line,size);y+=5
  return y
 def page(title):
  p=d.new_page(width=420*MM,height=297*MM)
  for n,ff in [('ea','arial.ttf'),('eb','arialbd.ttf')]:p.insert_font(fontname=n,fontfile='C:/Windows/Fonts/'+ff)
  p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.76),width=.4);p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'));txt(p,27,15,'ELENA | COP-'+v+' | '+title,15,True);txt(p,27,22,'Elevator Network Assistent · COP-V01 · A3 · 13.12.2026 · Blatt '+str(len(d)),8);txt(p,12,282,'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung.',8);txt(p,12,288,'Eigener Entwicklungsentwurf nach öffentlichen Einbaumaßen; Originalmuster, Funktion, Thermik und EMV noch zu qualifizieren.',7);return p
 def img(p,n,x,y,w,h):p.insert_image(f.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),filename=str(O/'Bilder'/v/(n+'.png')),keep_proportion=True)
 def vector(p,n,x,y,w,h):
  s=f.open(O/'CAD'/(n+'.svg'));a=f.open('pdf',s.convert_to_pdf());p.show_pdf_page(f.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),a,0);a.close();s.close()
 p=page('SPE-Sprechstelle mit zentraler Versorgung');img(p,'Produktbild',10,30,260,235);lines(p,280,42,'Einbauziel: 2N '+('919640E' if v=='E' else '919640XE')+'\n65 × 130 × 24 mm\nVier M4 / Raster 57 × 122 mm\nSPE 10BASE-T1L + SPoE Class14\nNominell55V aus der Zentrale\nNotlichtanschluss12V / vorläufig3W\nKeine lokale Batterie\nUSB-C für Service',42,11);lines(p,280,102,'E: Lautsprecher, Mikrofon und LEDs im Modul.\nXE: dieselben Bauteile extern am1-m-Kabelsatz.\nGemeinsame sechslagige Hauptplatine, isolierte12V sowie5V /3,3V /1,8V.',42);lines(p,280,155,'Gleiche Einbaumaße werden angestrebt. Das endgültige1:1-Einbau- und Funktionsersatzversprechen setzt einen Originalmustervergleich und die vollständige Geräte-/Systemprüfung voraus.',42);lines(p,280,216,'Zentrale benötigt die dokumentierte ECO COP-PSE14. Bisherige Class13-Ausführung nicht für diese volle Last verwenden.',42,10)
 p=page('Einbaumaße / Bezug zur vorhandenen COP-Front');vector(p,'COP_Bohrschablone_1zu1',35,42,97.5,195);txt(p,36,249,'Maßstab1,5:1 · Ansichtsrichtung: Kabine auf COP',8)
 table=[('Gesamtbreite/-höhe/-tiefe','65 /130 /24mm'),('M4-Lochraster','57 ×122mm; BohrungØ4,5'),('M4-Zentren','(4/4),(61/4),(4/126),(61/126)'),('Lautsprecherzentrum','(32,5/27,5); Perforation≤Ø45'),('Mikrofonzentrum E','(32,5/123); COP-Öffnung≥Ø3'),('LED-Zentren E','(22,5/113),(42,5/113); Ø5,2'),('Lautsprecher–Mikrofon','95,5mm; XE mindestens90mm'),('Frontträger','1,6mm FR4'),('Distanzhülse / PCB','12 /1,2mm'),('PCB-Vorderseite z','13,6mm'),('Lautsprecherende z','10,2mm; Freiraum zum PCB3,4mm'),('Rückdeckel innen / außen z','23,4 /24,0mm'),('Anschluss hinten z max','22,9mm; Reserve0,5mm')]
 y=43
 for a,b in table:txt(p,165,y,a,10,True);txt(p,270,y,b,9);y+=12
 lines(p,165,216,'Die Zeichnung definiert das Einbauziel; Bolzenlänge, Toleranzen und die reale freie Bautiefe am COP prüfen. Vorhandene analoge Stecker durch die bezeichneten ELENA-Stecksysteme ersetzen.',108,10)
 p=page('1:1-Montageschablone');vector(p,'COP_Bohrschablone_1zu1',45,47,65,130);txt(p,45,190,'Tatsächliche Größe drucken, keine Seitenanpassung.',10,True);p.draw_line((45*MM,205*MM),(95*MM,205*MM),color=(0,0,0),width=.8);txt(p,45,214,'Kontrollstrecke exakt50mm',10);lines(p,150,55,'Schablone an vorhandenen vier M4-Stehbolzen ausrichten. Lautsprecher-, Mikrofon- und LED-Lage vergleichen. Die KreisflächeØ45 ist die maximal vorgesehene COP-Perforation, kein zusätzlicher Plattenausschnitt. Der ELENA-Träger besitztØ46 für den Lautsprecherkorb.\nXE: Nur die Elektronik verwendet das gemeinsame M4-Raster; externer Mikrofon-/Lautsprecherhalter wird gemäß dessen eigener Zeichnung montiert.\nAlle Schallübergänge zur Kabine abdichten. Keine neue Notruftaste nötig: vorhandenen potentialfreien Taster an J750 anschließen.',100,11)
 p=page('Ansichten');
 for n,x,y in [('Vorn',15,34),('Hinten',215,34),('Links',15,151),('Rechts',215,151)]:img(p,n,x,y,185,112)
 p=page('Druckbare Explosionszeichnung');img(p,'Explosion',10,30,290,237);lines(p,303,43,'M1 Frontträger\nM2–M5 isolierende12-mm-Distanzhülsen\nA1 Hauptplatine / sechs Lagen\nM4-Distanzmuttern / Deckelclips\nM6 rückseitiger Berührungsschutz\nLS1 Lautsprecher8Ohm\nMIC1 Elektretmikrofon\nD980 gelbe Ruf-LED\nD981 grüne Verbindungs-LED\nM8 Lautsprecher-Haltering\nM9 Lautsprecherdichtung\nM10 Mikrofon-Dichtung/Halter\nM11 XE-Lautsprecherträger',32,10);lines(p,303,145,'Explosionsabstände sind zur Darstellung vergrößert. Die verbindlichen Maße stehen auf dem Einbaublatt und in den SVG/DXF-Quellen. Der Deckel überdeckt die M4-Befestigungen; das Logo bleibt ohne Befestigungsloch.',32,9)
 p=page('Frontträger, Rückdeckel und externer Kabelsatz');vector(p,'COP_'+v+'_Fronttraeger_65x130',22,42,65,130);vector(p,'COP_'+v+'_Rueckdeckel_Druck',110,42,65,130);txt(p,22,187,'Vektorgeometrie1:1 / Quellen in CAD/',9);lines(p,201,44,'Montage: Vorhandene M4-Stehbolzen -> Frontträger ->12-mm-Isolierhülsen -> Hauptplatine -> rundeM4-Distanzmuttern -> Deckelclips -> Rückdeckel.\nLogo auf beiden Rückdeckeln links5 / oben2mm,9,385 ×12mm; rechts COP-'+v+'.\nE: kurze interne Leitungen, jeweils gegen Scheuern und Vibration sichern.\nXE: Lautsprecher2×AWG26 (0,13mm²) verdrillt, Mikrofon1×geschirmtes AWG28-Paar, LEDs je2×AWG28 (0,08mm²), Länge je1m. BTL-Ausgänge und Mikrofonleitung getrennt von Schalt-/Leistungskabeln führen. Schirm des Mikrofonkabels einseitig an lokales GND.\nAlle Kabel mit Zugentlastung und dokumentierter Pin1-Markierung ausführen. JST-GH-Gegenstücke für Audio/LEDs, PhoenixMC3,81-Gegenstücke für Feldanschlüsse.',90,10)
 if v=='XE':vector(p,'COP_XE_Mikrofonhalter_25x25',220,213,25,25);vector(p,'COP_XE_Lautsprecherhalter_60x60',275,200,60,60)
 p=page('Lautsprecher- und Mikrofonbefestigung');lines(p,15,45,'K50FL: umlaufende DichtungOD50/ID46 x0,5mm auf Fronttraeger. Lautsprecherfront z2,1mm; Randrueckseite z3,3mm. HalteringOD54, untenID50,4 bisz3,3mm, LippeID48,5 bisz4,5mm. DreiOhren bei Radius28mm: links, rechts und unten. SchraubenM1,6x6 mit Senkkopf und Muttern; Koepfe im ELENA-FR4-Traeger buendig versenken. Keine neuen Bohrungen im Kunden-COP.\n\nE: dreiØ1,8-Bohrungen bei (4,5/27,5),(60,5/27,5),(32,5/55,5)mm. XE: entsprechender Haltering auf eigenem60x60-Halter mit Schraubzentren (2/30),(58/30),(30/58)mm.\n\nMikrofon: SchalloeffnungØ3mm, DichtungOD9,5/ID3 x0,5mm; KapselØ9,7x4,5mm rueckseitig. HalteringOD12/ID9,9 x4mm mit elektroniktauglichem elastischem Klebstoff befestigen. Kein Klebstoff auf Schalloeffnung.\n\nEigene STL/JSON-Quellen enthalten geschlossene Volumenkoerper. Fertigungstoleranzen, Schraubenlaenge, Membranfreigang, Dichtwirkung, Klemmkraft und Vibrationsfestigkeit am Muster pruefen.\n\nRueckdeckel: PC0,6mm; vierTPU95A-CliphuelsenOD7,8/ID6,8 x3,2mm fuer runde M4-DistanzmutternOD7. Die definierte Interferenz muss mit dem Druckverfahren und Material abgestimmt werden.',155,11)
 p=page('Versorgungs- und Systemübersicht');
 blocks=[(15,55,80,40,'24-V-USV / Zentrale'),(120,55,80,40,'55-V-PSE / Class14'),(245,55,150,40,'COP: LTC9111 / isolierter12-V-Wandler'),(245,135,150,40,'Notlicht12V/3W + Piktogramme + AUX'),(15,135,185,40,'RJ45 / SIP / optional LTE-VoLTE')]
 for x,y,w,h,s in blocks:p.draw_rect(f.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),color=(.1,.3,.45),fill=(.92,.96,.98));txt(p,x+5,y+22,s,11,True)
 for a,b in [((95,75),(120,75)),((200,75),(245,75)),((320,95),(320,135)),((55,95),(55,135))]:p.draw_line(tuple(z*MM for z in a),tuple(z*MM for z in b),color=(.1,.3,.45),width=1.5)
 txt(p,202,65,'2 Adern',9);lines(p,15,204,'Beide Leiter übertragen SPE-Daten und Gleichstrom. Notbeleuchtung ist hardwareseitig eingeschaltet, solange12V anliegt. Die USV muss Zentrale, PSE und erforderlichen Netzwerkpfad versorgen. Keine lokale Batterie: Ein Ausfall dieser Versorgung lässt auch das Notlicht ausfallen.\nZentralen-ECO: Class14-Magnetik, passende PSE-Konfiguration, eigener abgesicherter24-V-Zweig des55-V-Wandlers, F2/Leiter/Strompfad prüfen. Rund17,9W Planungsaufnahme am PD; Class14 maximal20W. 25Ohm Schleifenwiderstand vorläufige DC-Grenze.',155,11)
 d.set_metadata({'title':'ELENA COP-'+v+' Einbau- und Konstruktionsdossier A3','author':'Jörg Harzmann'});d.save(P/('ELENA_COP_'+v+'_Mechanik_A3_V01.pdf'),garbage=4,deflate=True)
print('Created two A3 mechanical dossiers and complete common technical guide')
