"""A3 mechanical dossier, assembly instructions and printable exploded drawing.

Uses own vector machining drawings and native CAD-derived rendered views.
"""
from pathlib import Path
import json,sys,textwrap,math
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];O=R/'output/elena_sprechstelle_v01';P=O/'PDF';P.mkdir(exist_ok=True);E=R/'hardware/elena_sprechstelle_v01/engineering';ST=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\S_BoTouch');MM=72/25.4
cfg=json.loads((E/'Mechanik.json').read_text(encoding='utf-8'));d=f.open()
def txt(p,x,y,s,size=9,bold=False):p.insert_text((x*MM,y*MM),s,fontname='eb' if bold else 'ea',fontsize=size,color=(.045,.145,.24))
def lines(p,x,y,s,width=80,size=10,leading=5):
 for para in s.split('\n'):
  for line in textwrap.wrap(para,width=width) or ['']:txt(p,x,y,line,size);y+=leading
 return y
def page(title):
 p=d.new_page(width=420*MM,height=297*MM)
 for name,font in [('ea','arial.ttf'),('eb','arialbd.ttf')]:p.insert_font(fontname=name,fontfile='C:/Windows/Fonts/'+font)
 p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.76),width=.4)
 p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
 txt(p,27,15,'ELENA | Sprechstelle | '+title,15,True);txt(p,27,22,'Elevator Network Assistent · BOPLA BoTouch · Konstruktion S-V01 · A3 · 13.12.2026',8)
 txt(p,12,282,'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung · '+str(len(d)),8)
 txt(p,12,288,'Eigene Gehäuserekonstruktion nach Herstellerzeichnung; Passung am Gehäusemuster und Funktionsnachweise stehen aus.',7)
 return p
def img(p,name,x,y,w,h):p.insert_image(f.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),filename=str(O/'Bilder'/(name+'.png')),keep_proportion=True)
def vector(p,name,x,y,w,h):
 s=f.open(O/'CAD'/(name+'.svg'));pdf=f.open('pdf',s.convert_to_pdf());p.show_pdf_page(f.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),pdf,0);pdf.close();s.close()
def row(p,y,values,widths,x=14,h=10):
 for v,w in zip(values,widths):
  p.draw_rect(f.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),color=(.75,.8,.83),width=.35);txt(p,x+2,y+6.6,str(v),8);x+=w

p=page('Gesamtaufbau');img(p,'Produktbild',10,32,260,230)
y=lines(p,280,42,'BOPLA BTK 5.0-9005 FP Set\nBestellnummer 78010505.S2\n166 × 116 × 52,5 mm\nAluminiumfront 160,5 × 110,5 × 2 mm\nSchwarzer PC-V0-Rahmen\nEinbauausschnitt 148 × 98 mm / R2\nPlattenstärke 1–8 mm',38,11,6)
lines(p,280,y+8,'Bedienung gemäß freigegebener Vorgabe:\nPhysischer Notruftaster, kleines OLED-Statusdisplay, gelbe Rufanzeige und grüne Verbindungsanzeige. Kein 5-Zoll-Display.',40,10,5)
lines(p,280,213,'SPE mit PoDL-Versorgung. Isolierter DC/DC, ESP32-S3, ADIN1110, I²S-Mikrofon und BTL-Verstärker. USB-C für Service und Konfiguration.',40,9,5)

p=page('Frontplatte und Bearbeitung');vector(p,'Frontplatte_160_5x110_5',12,40,240.75,165.75)
txt(p,15,225,'Frontansicht · Maßstab 1,5:1 auf A3 · Alle Schnittmaße in CAD/DXF 1:1, mm.',9,True)
row(p,38,['Merkmal','X','Y','Bearbeitung'],[61,18,18,50],x=265)
for i,vals in enumerate([['OLED','112','28','24 × 13 / R1'],['Notruftaster','116','65','Ø19,2'],['Mikrofon','73','90','Ø1,0'],['Ruf gelb','96','90','Ø5,2'],['Verbindung grün','135','90','Ø5,2'],['Lautsprecher','42','65','Ø2 / Raster 3'],['Logo','5','2','9,385 × 12']]):row(p,48+i*11,vals,[61,18,18,50],x=265,h=11)
lines(p,265,143,'Bezug: linke obere Ecke der Frontplatte. Lautsprecherlochfeld: Bohrungsmittelpunkte innerhalb R21, Raster 3 mm; vollständige Koordinaten im DXF. Außenkontur 160,5 × 110,5 / R7,25 ist das vorhandene Standardteil.',47,9,5)
lines(p,265,190,'Die Frontplatte wird im Standardgehäuse verklebt. Bearbeitung und Druck vor dem Verkleben ausführen. Bohrungen entgraten. OLED mit klarer PMMA-Scheibe und Dichtung montieren. Keine Schutzart für die bearbeitete Baugruppe behauptet.',47,9,5)
lines(p,15,241,'Mikrofonplatine 22 × 14 mm: Schallloch deckungsgleich mit Frontbohrung, isolierende Dichtung 1,5 mm. Mikrofonfrontabstand zum nächsten LED-Halter >2 mm. Keine leitende Verbindung zur Aluminiumfront.',115,9,5)

p=page('Halteplatte und Einbautiefen');vector(p,'Halteplatte_FR4_136x84',12,40,244.8,151.2)
txt(p,15,205,'Kupferfreies FR4 · 136 × 84 × 2 mm · Maßstab 1,8:1 · DXF 1:1',9,True)
lines(p,265,40,'Gehäusebefestigung: 130 × 50 mm, Ø3,2 mm, KA3-Befestigung nach BOPLA. Halteplatte mittig im Gehäuse; Außenbezug (15 / 16) mm. Hauptplatine liegt um (7 / 2) mm versetzt auf der Halteplatte.',47,10,5)
lines(p,265,91,'Hauptplatinenbohrungen Ø2,7 mm:\n(10 / 7), (126 / 7), (62 / 69), (126 / 69), (10 / 78).\nFreistellungen: Lautsprecher Ø52 bei (29,75 / 51,75), Taster Ø28 bei (103,75 / 51,75).\nKabelschlitz 12 × 4 bei (73,75 / 69,75), LED-Freistellungen Ø6 bei (83,75 / 76,75) und (122,75 / 76,75).',47,9,5)
lines(p,265,190,'Hauptplatine: 122 × 80 × 1,6 mm, USB-C-Vorsprung x85–103 / y80–83. Fünf isolierende M2,5-Distanzhalter, Länge 8 mm. Schirmbond zu Front und Stahlhaube getrennt von Sekundär-GND führen.',47,9,5)
row(p,223,['Ebene / Bauteil','Z von Front (mm)','Material / Freiraum'],[98,65,215])
for i,vals in enumerate([['Frontplatte','0 bis −2','Aluminium, 2 mm'],['Lautsprecher','−3 bis −21','Zusätzlicher Lötfahnenraum bis −23,5'],['Halteplatte / Hauptplatine','−15 bis −17 / −25 bis −26,6','8-mm-Distanzhalter; F-Bestückung nach hinten'],['Rückhaube','Rückseite −52,5','Gesamttiefe inklusive 6,5-mm-Frontrahmen']]):row(p,233+i*10,vals,[98,65,215])

p=page('Anschlussausschnitte und Ansichten');vector(p,'Rueckhaube_Anschlussausschnitte',15,38,235,75)
txt(p,15,121,'Untere Haubenwand · Ansicht von außen · DXF 1:1 · Bezug links oben',9,True)
lines(p,265,42,'Haubenwand: Breite 140,6 mm, Höhe 45 mm. USB-C-Fenster 11 × 6 / R1, Mittelpunkt (103,3 / 21,2). SPE-Klemmenfenster 20 × 12 / R1, Mittelpunkt (32,3 / 23,6). Entgraten und Schnittkanten schützen.',47,10,5)
lines(p,265,100,'Die Ausschnitte sind Bearbeitungsmaße des eigenen Entwurfs. Lage der Biegelinien, Toleranzen und Bestückungshöhen am Originalgehäuse prüfen, bevor Serienwerkzeuge erstellt werden. Keine zusätzliche Frontbuchse oder lose USB-Verlängerung.',47,9,5)
img(p,'Rueckansicht',12,136,188,128);img(p,'Unten',215,136,190,128)

p=page('Explosionszeichnung');img(p,'Explosion',10,31,292,240)
anchorfile=O/'Bilder/Explosion_Anker.json'
if anchorfile.exists():
 # The render fills the width; preserve the screenshot aspect ratio when
 # converting normalized 3D projection positions to PDF callout endpoints.
 image_h=292*1550/2200;image_y=31+(240-image_h)/2
 for i,a in enumerate(json.loads(anchorfile.read_text(encoding='utf-8'))):
  left=i<7;cx=15 if left else 291;cy=42+(i if left else i-7)*29
  px=10+a['x']*292;py=image_y+a['y']*image_h
  p.draw_line(f.Point((cx+3 if left else cx-3)*MM,cy*MM),f.Point(px*MM,py*MM),color=(.17,.35,.45),width=.45)
  p.draw_circle(f.Point(cx*MM,cy*MM),2.6*MM,color=(.17,.35,.45),fill=(1,1,1),width=.6);txt(p,cx-1.6,cy+1,str(a['no']),7.5,True)
viewer=json.loads((O/'Viewer_Pruefung.json').read_text(encoding='utf-8'))
y=39
for item in viewer['parts']:
 txt(p,307,y,item['name'],8,True);y+=9
lines(p,307,180,'Explosionsdarstellung erklärt die Fertigung und Montage. Die verklebte Frontplatte bleibt bei der späteren Wartung eingesetzt. Zugang zur Elektronik von der Rückseite. Gehäuseklemmen erst nach der Montage in der Einbauplatte anziehen.',34,8.5,4.7)

p=page('Kabelbaum und Montage');row(p,36,['Kabel','Von / nach','Kontaktbelegung'],[35,105,238])
for i,vals in enumerate([
 ['W1 / 50 mm','J40 Hauptplatine ↔ J41 Mikrofon','1=3V3, 2=GND, 3=BCLK, 4=GND, 5=WS, 6=SD; 1:1 / GH6'],
 ['W2 / 100 mm','J10 GH4 ↔ OLED STEMMA QT SH4','J10 1→OLED 2 (V+), 2→1 (GND), 3→3 (SDA), 4→4 (SCL)'],
 ['W3 / 100 mm','J30 ↔ VISATON K 50 WP','1=SPK_P / Lautsprecher +, 2=SPK_N / −; verdrillt, BTL'],
 ['W4 / 100 mm','J31 ↔ APEM Notruftaster','1=BTN_EXT, 2=GND; potentialfreier NO-Kontakt'],
 ['Schirmbond','J1 Pin3 / CHASSIS ↔ Front / Haube','Eigene leitende Anschlusspunkte; kein Sekundär-GND-Bond']]):row(p,46+i*12,vals,[35,105,238],h=12)
txt(p,15,120,'Montagefolge',12,True)
steps=['Frontplatte bearbeiten, entgraten, reinigen und einfarbig bedrucken; Logo wie bei den anderen ELENA-Baugruppen.', 'Displayfenster, Lautsprecherdichtung und Ringhalter montieren. OLED und Taster befestigen; isolierende Montage zum Metall sicherstellen.', 'Mikrofonplatine auf zwei M2-Klebestutzen mit 1,5-mm-Abstand und akustischer Dichtung montieren. Schalllöcher fluchten lassen.', 'Halteplatte an die vier Gehäusebefestigungspunkte setzen. Nylon-Distanzhalter und Hauptplatine montieren. LED-Anschlussdrähte mit Isolierhülsen führen.', 'W1 durch getrennte Kabelschlitze führen, Kabel stecken und zugentlasten. OLED-Versorgungskreuzung mit Durchgangsprüfer prüfen.', 'CHASSIS an Front und Haube anschließen, Rückhaube setzen. Einbau in 148 × 98-mm-Ausschnitt, anschließend vier Stockklemmen befestigen.']
y=132
for i,s in enumerate(steps,1):y=lines(p,15,y,str(i)+'. '+s,146,10,5)+5
lines(p,15,254,'SPK_N ist ein Verstärkerausgang. Er darf weder an GND noch an die Frontplatte angeschlossen werden. OLED-Versorgung vor dem Einstecken am Zielstecker messen.',145,9,5)

p=page('Hauptkomponenten und Quellen');row(p,35,['Pos.','Teil','Bestellnummer / Ausführung','Menge'],[20,97,225,35])
items=[['1','Gehäusesatz','BOPLA 78010505.S2, BTK 5.0-9005 FP Set','1'],['2','Hauptplatine','ELENA S_Hauptplatine_V01, 122 × 80 / 6 Lagen','1'],['3','Mikrofonplatine','ELENA S_Mikrofon_V01, 22 × 14 / 2 Lagen','1'],['4','Display','Adafruit 326, STEMMA QT, Auto-Reset, 128 × 32','1'],['5','Lautsprecher','VISATON K 50 WP, 8 Ω, Art.2915, 2 W','1'],['6','Notruftaster','APEM AV09C703D240K, SPST-NO, vergoldet','1'],['7','Ruf / Verbindung','Kingbright L-53LYD gelb / L-53LGD grün','je 1'],['8','Halteplatte','Kupferfreies FR4 136 × 84 × 2 mm, eigene DXF','1'],['9','Abstandshalter','Nylon M2,5 / 8 mm + Nylon-Schrauben und Scheiben','5'],['10','Mikrofonbefestigung','M2-Klebestutzen, 1,5-mm-Distanz, Silikondichtung','2'],['11','Akustikhalter','Eigener Ring Ø54 / Ø48, Lautsprecherdichtung 1 mm','1'],['12','Kabelsatz','GH6 50 mm; GH4↔SH4 100 mm; zwei 2-adrige 100 mm','1']]
for i,v in enumerate(items):row(p,45+10*i,v,[20,97,225,35])
y=181
for title,url in [('BOPLA Maßzeichnung','https://www.bopla.de/fileadmin/product_data/Alle_BoTouch/78010505.S2_BTK-5.0-9005-FP.pdf'),('Adafruit Display','https://www.adafruit.com/product/326'),('VISATON Lautsprecher','https://www.visaton.de/sites/default/files/dd_product/K%2050%20WP_0.pdf'),('APEM Taster','https://www.apem.com/panel-switches/pushbutton-switches/av-19-tactile/av09c703d240k')]:
 txt(p,15,y,title,9,True);txt(p,15,y+5,url,7);p.insert_link({'kind':f.LINK_URI,'from':f.Rect(15*MM,(y-4)*MM,405*MM,(y+7)*MM),'uri':url});y+=17

p=page('Prüfstand und Entwicklung');
for i,(title,body) in enumerate([
 ('Elektrische Quellen','Vollständiger Stromlaufplan aus dem vorhandenen S-Schema mit unveränderten Kernnetzen. Ergänzt um Mikrofon-Kabelbaum und Frontgeräte. WROOM-1U als pin-kompatible Variante für die verdrahtete SPE-Sprechstelle; Funk deaktivieren, keine Antenne bestückt.'),
 ('Versorgung / Isolation','SPE/PoDL-Primärmasse PD_GND bleibt vom Audio-/MCU-GND getrennt. Strombudget des vorhandenen Konzepts: PD-Eingang maximal 7,7 W einschließlich Verlusten; 5-V-Last in Firmware etwa 5 W begrenzen. Lautsprecherpegel entsprechend begrenzen.'),
 ('Fertigungsnachweise','ERC- und DRC-JSON-Berichte liegen bei den Quellen. Nur Berichte ohne Regelverletzungen, offene Verbindungen und Schaltplanabweichungen gelten als bestanden. Keine DRC-Ausnahmen oder pauschale NC-Markierung zur Fehlerunterdrückung.'),
 ('Noch ausstehende Hardwareprüfungen','Gehäusemuster-Abgleich, PoDL-Start und Leistungsbudget, Temperatur, Störfestigkeit, USB, SPE-Strecke, Audiopegel, Echo-Unterdrückung, Rückkopplung, Taster und Anzeigezustände. Die 3D-Körper kleiner Bauteile sind vereinfacht; die Darstellung ist kein mechanischer Fertigungsnachweis.'),
 ('Software und Einsatzfreigabe','Diese Unterlagen entwickeln die Hardware und Mechanik. Betriebsfähige Notruf-Firmware, vollständige Sprachkommunikation und Zulassungs-/Systemprüfungen sind damit nicht nachgewiesen. Hardwarestand ist ein Prototyp, keine Serienfreigabe.')]):
 y=39+i*44;txt(p,15,y,title,11,True);lines(p,15,y+8,body,148,10,5)
d.set_metadata({'title':'ELENA Sprechstelle – BoTouch Konstruktion und Montage A3','author':'Jörg Harzmann'});d.save(P/'ELENA_Sprechstelle_Mechanik_A3_V01.pdf',garbage=4,deflate=True)
expl=f.open();expl.insert_pdf(d,from_page=4,to_page=4);expl.save(P/'ELENA_Sprechstelle_Explosion_A3_V01.pdf',deflate=True);d.close()
# Separate product-view volume matches the documents for the DIN modules.
d=f.open()
for title,names in [('Produkt und Vorderansicht',['Produktbild','Vorderansicht']),('Rückseite und Anschlüsse',['Rueckansicht','Unten']),('Seitenansichten',['Links','Rechts']),('Draufsicht und Einblick',['Oben','Transparent'])]:
 p=page(title)
 for i,name in enumerate(names):img(p,name,10+202*i,55,195,180);txt(p,14+202*i,248,name,10,True)
d.set_metadata({'title':'ELENA Sprechstelle – Produktbilder und Ansichten A3','author':'Jörg Harzmann'});d.save(P/'ELENA_Sprechstelle_Produktbilder_A3_V01.pdf',garbage=4,deflate=True);d.close()
print('Created eight A3 mechanical pages and printable A3 explosion')
