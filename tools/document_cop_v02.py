"""A3 V02 dimensions, shared assembly, explosion and installation.
©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import json,sys,textwrap
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];O=R/'output/elena_cop_v02';MM=72/25.4
for v in (sys.argv[1:] or ['E','XE']):
 d=f.open();metrics=json.loads((R/f'hardware/elena_cop_v02/engineering/PCB_Metriken_{v}.json').read_text(encoding='utf-8'))
 def text(p,x,y,s,size=10,bold=False):p.insert_text((x*MM,y*MM),s,fontname='eb' if bold else 'ea',fontsize=size,color=(.04,.14,.24))
 def para(p,x,y,s,width=55,size=10):
  for line in textwrap.wrap(s,width):text(p,x,y,line,size);y+=5
  return y
 def page(title):
  p=d.new_page(width=420*MM,height=297*MM)
  for n,ff in [('ea','arial.ttf'),('eb','arialbd.ttf')]:p.insert_font(fontname=n,fontfile='C:/Windows/Fonts/'+ff)
  p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.76),width=.4)
  p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
  text(p,27,15,'ELENA COP-'+v+' | '+title,15,True);text(p,27,22,'Elevator Network Assistent · PCB V02 · A3 · 13.12.2026 · Blatt '+str(len(d)),8)
  text(p,12,281,'©2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung.',8)
  text(p,12,288,'Native PCB-Positionen; mechanischer Entwurf. Musterpassung, Funktion, Akustik und EMV sind noch praktisch zu prüfen.',7)
  return p
 def image(p,name,rect):p.insert_image(f.Rect(*(x*MM for x in rect)),filename=str(O/f'Bilder/{v}'/name),keep_proportion=True)
 p=page('Bestückung und Modul');image(p,'Produktbild.png',[10,30,285,270]);y=43
 for s in ['Platine 65 × 130 × 1,2 mm','Modul-Solltiefe 23,6 mm','Grenze: 65 × 130 × 24 mm','6 Lagen HDI 1+4+1','USB-C linke Kante / rückseitig','SPE + zentrale Speisung / Klasse14']:
  text(p,292,y,s,11,True);y+=10
 y=para(p,292,y+5,'COP-E: Mikrofon und LEDs direkt auf der PCB. K50FL im PCB-Korb, feste kurze Lötleitungen an J30.' if v=='E' else 'COP-XE: Lautsprecher, Mikrofon und LEDs abgesetzt über die vorhandenen Anschlussstecker.',42)
 y=para(p,292,y+12,'Kein separater FR4-Frontträger. Vier isolierende Distanzhülsen13,6 mm; vier runde M4-Muttern OD7 ×6 mm. Rückdeckel0,6 mm mit definierten Clipanschlägen.',42)
 para(p,292,y+12,'Gegenstecker, Kabelradien, frontseitige Lichtleiter und externe XE-Akustik benötigen zusätzlichen Einbauraum.',42)
 p=page('Maße und Bezüge / Blick von Kabine');sx=35;sy=43;scale=1.5
 def pt(x,y):return f.Point((sx+x*scale)*MM,(sy+y*scale)*MM)
 p.draw_rect(f.Rect(pt(0,0),pt(65,130)),color=(.05,.3,.38),width=1)
 for m in metrics['mounts']:p.draw_circle(pt(*m['center']),m['drill']/2*scale*MM,color=(0,0,0),width=.8)
 if v=='E':
  for x,y,r in [(32.5,28,20),(32.5,123,1),(22.5,113,1.9304),(42.5,113,1.9304)]:p.draw_circle(pt(x,y),r*scale*MM,color=(.7,.3,.1),width=.8)
 text(p,36,250,'1,5:1 · mm · PCB-Kontur; orange: Tableauöffnungen COP-E',8)
 y=45
 rows=[('PCB / Modulgrenze','65 ×130 ×1,2 /65 ×130 ×24'),('M4-Raster / Bohrung','57 ×122 / Ø4,5 NPTH'),('PCB-Lage z vorn / hinten','13,60 /14,80 mm'),('Rückdeckel innen / außen','23,00 /23,60 mm'),('Deckelgröße','64,8 ×129,8 ×0,6 mm'),('Höchste rückseitige Bauteile',f"z={metrics['highest_rear_component_z']:.2f} mm"),('Reserve innen nominal',f"{metrics['rear_cover_clearance_nominal']:.2f} mm"),('USB-C','linke Platinenkante / Öffnung −X')]
 if v=='E':rows += [('Lautsprecher / Mikrofon','(32,5;28) / (32,5;123)'),('Perforation / Mikrofonöffnung','Ø40 / Ø2 mm'),('LEDs / Lichtleiterbohrung','(22,5;113),(42,5;113) /Ø3,8608'),('M2-Board-Halterpunkte','(4,5;28),(60,5;28),(30;56)')]
 for a,b in rows:text(p,160,y,a,10,True);text(p,267,y,b,9);y+=12
 para(p,160,y+3,'Lichtleiterloch gemäß Bivar: Ø3,8608 +0/−0,1016 mm; Tableau1,1938..2,3622 mm. Bei2 mm Tableau nominal0,6 mm Abstand zur LED. Passung und Lichtausbeute am Muster prüfen.',95,9)
 p=page('Bautiefe / Toleranzkette');image(p,'Einbau/Modul_Bauhoehe_V02.png',[10,30,270,265]);y=46
 for a,b in [('Distanz','13,60 +0,05'),('PCB','1,20 +0,10'),('Rundmutter','6,00 +0,10'),('Anschlag bis außen','2,80 +0,10'),('Soll / rechnerisches Maximum','23,60 /23,95 mm')]:text(p,280,y,a,10,True);text(p,280,y+7,b,11);y+=25
 para(p,280,y+3,'Vorgegebene Fertigungstoleranzen, keine gemessenen Werte. Klebefuge ist im Anschlagmaß enthalten. Abweichende Muttern oder zusätzliche Klebedicke überschreiten möglicherweise24 mm.',49,10)
 p=page('Druckbare Explosionszeichnung');image(p,'Explosion.png',[10,30,292,271]);y=40
 for s in ['1 Tableau / kundenseitige vier M4-Stehbolzen.','2 Vier isolierende Hülsen13,6 mm.','3 PCB-Baugruppe, vier runde M4-Muttern6 mm.','4 E: zweiteiliger Lautsprecherkorb, Dichtung, drei isolierende M2×6.','5 E: direkt bestücktes Mikrofon mit elastischem Schallkanal und zwei LEDs.','6 Optionale Lichtleiter zur Tableaufront.','7 Vier Deckelclips mit Schulter, PC-Deckel0,6 mm.']:
  y=para(p,300,y,s,48,10)+9
 para(p,300,y,'Montierte Positionen entsprechen der Einbauansicht; die Abstände der Explosion dienen der Darstellung. STL-Teile unter CAD/Halter; Passung/Material am Muster qualifizieren.',48,9)
 p=page('Ansichten aus vier Richtungen')
 for name,rect in [('Vorn.png',[10,30,208,148]),('Hinten.png',[212,30,410,148]),('Links.png',[10,150,208,268]),('Rechts.png',[212,150,410,268])]:image(p,name,rect)
 p=page('Einbau und abgesetzte Bedienung');image(p,'Einbau/Einbau_Interaktiv.png',[10,30,277,265]);y=43
 for s in ['Montage hinter dem Aufzugstableau; COP-E-Akustik fluchtet mit den bemaßten Öffnungen.','Notruftaster und Notlicht sitzen abgesetzt bei Etagen-/Türtastern. Etagen- und Türfunktion bleiben bei der Aufzugsteuerung.','J750: potentialfreier Notrufkontakt. J850/1–2:12V-Notlicht, vorläufig maximal3W. SPE-Klasse14 aus der angepassten Zentrale erforderlich.','Die externe COP-XE-Akustikposition ist ein Einbaubeispiel; OEM-Halterbohrungen sind nicht nachgewiesen.','Interaktiv: ELENA_COP_'+v+'_Interaktiv.html?mode=installation; offline einschließlich3D-Bibliotheken.']:
  y=para(p,285,y,s,53,10)+12
 d.set_metadata({'title':'ELENA COP-'+v+' Mechanik V02 A3','author':'Jörg Harzmann'});d.save(O/f'PDF/ELENA_COP_{v}_Mechanik_A3_V02.pdf',garbage=4,deflate=True);print(v,len(d),'A3 mechanical pages')
