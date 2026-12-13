"""Amazon-selected hardware guide, with original drawings and a current cart manifest."""
from pathlib import Path
from html import escape
import json, ast, math, shutil, base64, textwrap, re
from decimal import Decimal
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/amazon_ethernet_v04'
ASSETS=OUT/'bilder';ASSETS.mkdir(parents=True,exist_ok=True)
PAGES=OUT/'seiten';PAGES.mkdir(exist_ok=True)
W,H=1600,1131
NAVY='#203E52';BLUE='#19789B';GREEN='#228565';ORANGE='#C78029';PURPLE='#78629C'
INK='#253C49';MUTED='#586E7A';BORDER='#B8CBD5';PALE='#EDF4F7';LIGHT='#F6F9FB'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:
    pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))

items=[]
for line in (ROOT/'tools/amazon_v04_items.txt').read_text(encoding='utf-8').splitlines():
    if not line or line.startswith('#'):continue
    a,q,p,t,u,im,status=line.split('|')
    items.append(dict(asin=a,qty=int(q),price=float(p),title=t,use=u,image=im,status=status,url='https://www.amazon.de/dp/'+a))
cart=[i for i in items if i['status']=='Warenkorb']
stock=[i for i in items if i['status']!='Warenkorb']
total=sum(Decimal(str(i['price']))*i['qty'] for i in cart)
assert len(cart)==35 and sum(i['qty'] for i in cart)==41 and total==Decimal('614.10')
manifests=[Path(r'C:\Users\HARZMA~1.EH-\AppData\Local\Temp\browser-use\assets\aad86605-6a70-4b7b-9b2e-7a440c9de5c1\manifest.json'),Path(r'C:\Users\HARZMA~1.EH-\AppData\Local\Temp\browser-use\assets\b56c2ee6-1fbe-412d-92fe-b8f2c4642509\manifest.json')]
assets=[a for f in manifests for a in json.loads(f.read_text())['assets']]
for i in items:
    a=next(a for a in assets if a['name'].startswith(i['image']+'.'))
    im=Image.open(a['path']).convert('RGB');im.save(ASSETS/(i['asin']+'.png'))
    i['photo']='bilder/'+i['asin']+'.png';i['photo_source']=a['url']
(OUT/'Amazon_Warenkorb.json').write_text(json.dumps(dict(date='2026-12-12',status='Warenkorb befüllt; keine Bestellung',positions=len(cart),order_units=sum(i['qty'] for i in cart),goods_total_eur=str(total),shipping_included=False,items=cart,reused_confirmed_by_user=stock),ensure_ascii=False,indent=2),encoding='utf-8')
byasin={i['asin']:i for i in items}
def eur(v):return f'{float(v):.2f}'.replace('.',',')+' €'
css='body{font:15px/1.5 Arial;color:#203e52;max-width:1250px;margin:32px auto;padding:0 20px}a{color:#19789b}table{width:100%;border-collapse:collapse}th,td{padding:9px;border-bottom:1px solid #b8cbd5;text-align:left;vertical-align:top}th{background:#edf4f7}td img{width:64px;height:64px;object-fit:contain}small{display:block;color:#586e7a}.note{background:#edf4f7;padding:15px}tr{break-inside:avoid}@media print{body{font-size:10px}td img{width:40px;height:40px}}'
html=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Amazon-Einkaufsliste V0.4</title><style>{css}</style><h1>Amazon-Einkaufsliste</h1><p>Abgeglichen am 12.12.2026: <b>35 Positionen / 41 Bestelleinheiten / {eur(total)} Warenwert</b>. Versandkosten zusätzlich. Kein Bestellabschluss durch den Assistenten. Packungen sind Bestelleinheiten, nicht einzelne enthaltene Bauteile.</p><p><a href="https://www.amazon.de/cart">Amazon-Warenkorb öffnen</a> · <a href="Aufbauanleitung_ESP32S3_Ethernet_V04.pdf">Bebilderte Aufbauanleitung</a> · <a href="Aufbauanleitung.html">Anleitung als Bildseiten</a></p><table><tr><th>Bild</th><th>Menge</th><th>Artikel / Amazon-Link</th><th>Für den Aufbau</th><th>Einheit</th><th>Summe</th></tr>'
for i in cart:
    html+=f'<tr><td><img src="{i["photo"]}" alt="{escape(i["title"])}"></td><td>{i["qty"]}</td><td><a href="{i["url"]}">{escape(i["title"])}</a><small>{i["asin"]}</small></td><td>{escape(i["use"])}</td><td>{eur(i["price"])}</td><td>{eur(i["qty"]*i["price"])}</td></tr>'
html+=f'</table><p><b>Warenwert {eur(total)}</b></p><p>Preise und Verfügbarkeit sind die beim Auswählen beobachteten Angaben, keine Reservierung. Der Kunde hat die entfernten Standardmaterialien als vorhanden bestätigt. Sie stehen deshalb nicht in dieser Einkaufsliste. Produktabbildungen: jeweilige Amazon-Angebote, nur zur Zuordnung der ausgewählten Teile.</p></html>'
(OUT/'Einkaufsliste_Nur_Amazon.html').write_text(html,encoding='utf-8')

class Page(Scene):
    def __init__(self,title,subtitle=''):
        super().__init__();self.title=title;self.photos=[];self.rich=[]
        self.text(45,53,title,31,NAVY,True);self.text(45,88,subtitle,17,MUTED)
        self.line([(45,108),(1555,108)],BORDER,1)
    def para(self,x,y,w,text,size=18,color=INK,bold=False):
        ps=ParagraphStyle('p',fontName='CustomerBold' if bold else 'Customer',fontSize=size,leading=size*1.35,textColor=HexColor(color))
        p=Paragraph(text,ps);_,h=p.wrap(w,1000);self.rich.append((p,x,y,w,h));assert y+h<1070,(self.title,y,h,text[:60]);return y+h+14
    def table(self,x,y,widths,heads,rows,size=17):
        assert x+sum(widths)<=1555,(self.title,'table width',x,sum(widths))
        ps=ParagraphStyle('t',fontName='Customer',fontSize=size,leading=size*1.2,textColor=HexColor(INK))
        hb=ParagraphStyle('th',parent=ps,fontName='CustomerBold')
        data=[[Paragraph(escape(str(v)),hb) for v in heads]]+[[Paragraph(str(v),ps) for v in row] for row in rows]
        t=Table(data,colWidths=widths);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor(PALE)),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),10),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8),('LINEBELOW',(0,0),(-1,-1),.6,HexColor(BORDER))]))
        _,h=t.wrap(sum(widths),1000);assert y+h<1070,(self.title,'table',y,h);self.rich.append((t,x,y,sum(widths),h));return y+h+14
    def photo(self,asin,x,y,w=130,h=130):
        self.photos.append((ASSETS/(asin+'.png'),x,y,w,h))
    def card(self,asin,x,y,w=350,h=360):
        i=byasin[asin];self.rect(x,y,w,h,'white',BORDER,1,10)
        self.photo(asin,x+(w-145)/2,y+15,145,145)
        self.para(x+15,y+175,w-30,i['title'],18,bold=True)
        self.para(x+15,y+240,w-30,i['use'],16,MUTED)
        self.text(x+15,y+h-18,asin,14,BLUE)
    def draw(self,c,n):
        self.pdf(c)
        for path,x,y,w,h in self.photos:
            c.drawImage(str(path),x,H-y-h,width=w,height=h,preserveAspectRatio=True,anchor='c',mask='auto')
        for p,x,y,w,h in self.rich:p.drawOn(c,x,H-y-h)
        c.setFillColor(HexColor(MUTED));c.setFont('Customer',13)
        c.drawString(45,25,'ESP32-S3 / Ethernet-Versuchsaufbau V0.4 | 12.12.2026 | Konstruktionsplan, noch nicht physisch erprobt')
        c.drawRightString(1555,25,str(n))

pages=[]
def add(title,sub=''):
    p=Page(title,sub);pages.append(p);return p
def note(p,y,text):return p.para(55,y,1490,text,18)

# A compact PDF of just the Amazon cart, with no second supplier.
shopping=[]
for off in range(0,len(cart),7):
    p=Page('Amazon-Einkaufsliste',f'Nur Warenkorbpositionen | Stand 12.12.2026 | Warenwert insgesamt {eur(total)} zzgl. Versand')
    rows=[]
    for i in cart[off:off+7]:rows.append([i['qty'],f'<b>{escape(i["title"])}</b><br/>{i["asin"]}<br/>{escape(i["use"])}',eur(i['price']),eur(i['qty']*i['price'])])
    p.table(50,145,[90,1090,160,160],['Menge','Artikel / Packung / Verwendung','Einheit','Summe'],rows,18)
    p.para(55,985,1470,'Direkte Produktlinks und Artikelbilder stehen in Einkaufsliste_Nur_Amazon.html. Bestandsmaterial ist nach Kundenbestätigung herausgenommen. Die Bestellung wird vom Kunden abgeschlossen.',17,MUTED)
    shopping.append(p)
def pdf_pages(path,ps,paper=(841.89,595.276)):
    c=canvas.Canvas(str(path),pagesize=paper);c.setTitle(path.stem);c.setAuthor('EH-Systemhaus / Hardwareplanung')
    for n,p in enumerate(ps,1):c.saveState();c.scale(paper[0]/W,paper[1]/H);p.draw(c,n);c.restoreState();c.showPage()
    c.save()
pdf_pages(OUT/'Einkaufsliste_Nur_Amazon.pdf',shopping)

left=['3V3 (MCU)','EN',4,5,6,7,15,16,17,18,8,3,46,9,10,11,12,13,14,'5V (USB-Netz)']
right=[43,44,1,2,42,41,40,39,38,37,36,35,0,45,48,47,21,20,19,'GND']
pos={v:f'{s}{k+1:02}' for s,ls in [('L',left),('R',right)] for k,v in enumerate(ls) if isinstance(v,int)}
central=[('SPI2 SCK',12,'W5500 SCK + OLED CLK / Kontakt 14'),('SPI2 MOSI',11,'W5500 MOSI/MO + OLED DIN / Kontakt 15'),('SPI2 MISO',13,'W5500 MISO/MI'),('Ethernet CS',10,'W5500 SCS/CS; 10k Pull-up'),('Ethernet IRQ',9,'W5500 INT'),('SD SCK',14,'SD SCK/CLK, eigener SPI3-Bus'),('SD MOSI',15,'SD MOSI/DI'),('SD MISO',16,'SD MISO/DO'),('SD CS',17,'SD CS; 10k Pull-up nach 3V3_PER'),('I2C SDA',7,'RTC + SGTL5000 + MCP 0x20 + I/O 0x21'),('I2C SCL',8,'wie SDA; zunächst 100 kHz'),('I2S BCLK',4,'SGTL5000 Pad 21'),('I2S LRCLK',5,'SGTL5000 Pad 20'),('I2S TX',6,'SGTL5000 DIN / Pad 7'),('I2S RX',18,'SGTL5000 DOUT / Pad 8'),('I2S MCLK',21,'SGTL5000 Pad 23'),('Modem UART TX',1,'HAT physischer Pin 8 / RXD'),('Modem UART RX',42,'HAT physischer Pin 10 / TXD')]
station=[('W5500 SCK',12,'SCK'),('W5500 MOSI',11,'MOSI / MO'),('W5500 MISO',13,'MISO / MI'),('W5500 CS',10,'SCS / CS; 10k nach 3V3_PER'),('W5500 IRQ',9,'INT'),('W5500 Reset',14,'RST; 10k nach 3V3_PER'),('Audio BCLK',4,'Mikrofon SCK + Verstärker BCLK'),('Audio LRCLK',5,'Mikrofon WS + Verstärker LRC'),('Audio TX',6,'Verstärker DIN'),('Audio RX',18,'Mikrofon SD'),('Verstärkerfreigabe',15,'über 1k an SD; SD zusätzlich 1k nach GND'),('Ruftaster',16,'Taster nach GND; 10k Pull-up + 100nF'),('LED gelb',17,'1k zur LED-Anode; Kathode an GND'),('LED grün',21,'1k zur LED-Anode; Kathode an GND')]
assert len({r[1] for r in central})==len(central) and len({r[1] for r in station})==len(station)
assert not({r[1] for r in central+station}&{0,2,3,19,20,35,36,37,43,44,45,46,48})

p=add('Drei ESP32-S3: der Ethernet-Testaufbau','Zentrale, Fahrkorb und Maschinenraum | Bestehende Tiny-Bauteile werden weiterverwendet')
for x,title,sub in [(60,'ZENTRALE','OLED · SD · RTC · 4G'),(565,'FAHRKORB','Mikrofon · Lautsprecher · Ruftaster'),(1070,'MASCHINENRAUM','Mikrofon · Lautsprecher · Ruftaster')]:
    p.parent(x,155,470,260,title,sub);p.block(x+22,230,200,75,'ESP32-S3','auf FNK0091');p.block(x+250,230,195,75,'W5500','RJ45 Ethernet')
    p.line([(x+222,267),(x+250,267)],BLUE);p.text(x+235,350,'Lokale 5-V-Versorgung',18,ORANGE,True,'middle')
p.block(570,550,450,100,'5-Port-Switch','TP-Link TL-SG105, eigenes Netzteil')
for x,mid in [(405,640),(910,795),(1415,950)]:p.line([(x,305),(x,470),(mid,470),(mid,550)],BLUE,4)
p.text(280,510,'3 × Standard-Patchkabel',20,BLUE,True)
p.block(1110,565,400,80,'PC / Testsoftware','vierter Switch-Port, falls benötigt',PURPLE)
p.line([(1020,600),(1110,600)],PURPLE,3)
p.block(60,550,360,100,'8/8-I/O-Karte','8 Schalter + 16 LEDs',ORANGE)
p.line([(235,415),(235,550)],ORANGE,3);p.text(250,475,'10 Adern / J_IO',17,ORANGE)
note(p,735,'<b>Ja: Zweidraht kann beim ersten Aufbau entfallen.</b> Alle drei Knoten sprechen Ethernet über je ein W5500-Modul. Der ESP32-S3 besitzt selbst keine RJ45-Ethernet-Schnittstelle. Ein gewöhnlicher 5-Port-Switch reicht aus; ein Linux-Rechner ist für die drei Geräteknoten nicht erforderlich.')
note(p,850,'Über die Netzwerkkabel läuft im ersten Aufbau nur Datenverkehr. Jeder Knoten benötigt seine eigene 5-V-Versorgung. Später kommen je Sprechstelle zwei passende Zweidraht-Ethernet-Extender zwischen die vorhandenen RJ45-Anschlüsse.')
note(p,965,'Dies ist eine Hardware-Aufbauanleitung für den Laborprototyp. Notrufsoftware, P100, Echo-Unterdrückung und USB-Konfigurationsprogramm sind noch zu entwickeln und zu prüfen; der Aufbau ist noch kein betriebsfertiges Aufzugnotrufgerät.')

p=add('Die wichtigsten neuen Module erkennen','Artikelbilder aus den tatsächlich ausgewählten Amazon-Angeboten; Pinbeschriftung am gelieferten Modul bleibt maßgeblich')
for asin,x,y in [('B0FRRH9NCP',45,145),('B0CD2512JV',430,145),('B0B775X737',815,145),('B00A128S24',1200,145),('B0CH2TYXCZ',45,575),('B01K5GCFA6',430,575),('B07F1NSGQ8',815,575),('B07Z6NW913',1200,575)]:p.card(asin,x,y,355,385)

p=add('Versorgung: 5 V und 24 V sauber verteilen','Die entfernten Netzteile und Standardmaterialien sind laut Kunde vorhanden; Werte vor Anschluss abgleichen')
p.block(60,160,330,75,'Je Knoten: USB-C-Netzteil','geregelt 5,0-5,1 V / mindestens 3 A',ORANGE)
p.block(60,285,330,90,'YG003 USB-C-Buchse','CC-Rd bereits bestückt; nur VBUS/GND',ORANGE)
p.line([(225,235),(225,285)],ORANGE,4)
p.block(460,285,210,90,'F1A + J_RUN','1 A flink; abziehbare Brücke',ORANGE)
p.line([(390,330),(460,330)],ORANGE,4)
p.block(750,200,340,80,'5V_LOCAL','470 µF / 16 V + 100 nF',ORANGE)
p.line([(670,330),(710,330),(710,240),(750,240)],ORANGE,4)
p.block(1180,170,345,70,'ESP32-S3 5V-Pad','L20 / FNK MCU-Sockel P1.20')
p.block(1180,290,345,70,'Direkt zum Verbraucher','AMP VIN bzw. zentrales SD-VCC',ORANGE)
p.line([(1090,240),(1135,240),(1135,205),(1180,205)],ORANGE,3)
p.line([(1135,240),(1135,325),(1180,325)],ORANGE,3)
p.block(750,400,340,80,'FNK0091 eigener 3,3-V-Regler','Ausgänge P15/P16 = +3V3',ORANGE)
p.line([(1355,240),(1355,440),(1090,440)],ORANGE,2)
p.block(1180,435,345,90,'3V3_PER','W5500, Mikrofon bzw. zentrale Peripherie',ORANGE)
p.line([(1090,440),(1135,440),(1135,480),(1180,480)],ORANGE,3)
p.photo('B0GS5WZR74',75,410,220,170)
p.para(410,530,1110,'<b>J_RUN:</b> Zwei Kontakte in Reihe im Plusleiter: Kontakt1 von der Sicherung, Kontakt2 zu 5V_LOCAL. Eine abziehbare, isolierte Drahtbrücke verbindet beide Kontakte. Dafür die mitgelieferten 2,54-mm-Stift-/Buchsenleisten nutzen. GND niemals auf diese Brücke legen.',17)
p.para(60,610,700,'<b>Alle GND-Leitungen innerhalb eines Knotens verbinden.</b> Die Hilfsschiene +3V3 des FNK0091 und das 3V3-Pad L01 des ESP32-S3 sind getrennte Reglerausgänge: nicht parallel verbinden. FNK-DC-Buchse und VCC-5V/5V0 bleiben frei.',18)
p.block(60,795,470,95,'Nur I/O: 24-V-Bestandsnetzteil','geschlossene SELV-Versorgung → F0,25A',ORANGE)
p.block(650,795,330,95,'Zentrale J_IO','Pin 9 = +24 V; Pin 10 = GND',ORANGE)
p.block(1100,795,420,95,'I/O-Karte','3,3 V zusätzlich an J_IO Pin 7',ORANGE)
p.line([(530,842),(650,842)],ORANGE,3);p.line([(980,842),(1100,842)],ORANGE,3)
p.para(820,610,700,'<b>Modem separat:</b> geregeltes 5,0-5,1-V-Micro-USB-Netzteil mit mindestens 2,5 A direkt an den Modem-USB-Port. 2 × 470 µF parallel zwischen HAT 5V und GND. Modem-GND mit Zentralen-GND verbinden; positive 5-V-Schienen bleiben getrennt.',18)
note(p,950,'<b>Vor PC-USB:</b> externe Knotenversorgung ausschalten, J_RUN abziehen und zuerst S3 allein auf dem Breakout flashen. Beim Service Audio-/Ethernet-Peripherie abstecken bzw. eine definierte stromarme Servicekonfiguration verwenden. Nie zwei USB-Stromquellen parallel an denselben S3 anschließen. Niemals 24 V an FNK-DC, 5V oder GPIO anlegen.')

p=add('ESP32-S3 und FNK0091 richtig orientieren','Draufsicht: Antenne oben, USB unten. L01/R01 sind Positionsnamen dieser Anleitung, keine GPIO-Nummern')
p.parent(575,165,450,760,'FREENOVE S3 LITE N16R8','40-polig, nicht durch einen anderen DevKit-Typ ersetzen')
p.rect(660,235,280,90,'#D6E4E6',NAVY,1,4);p.text(800,290,'ANTENNE',25,NAVY,True,'middle')
for k,(a,b) in enumerate(zip(left,right)):
    y=355+k*24;p.circle(620,y-5,4,'#D9B656',ORANGE,1);p.circle(980,y-5,4,'#D9B656',ORANGE,1)
    p.text(605,y,f'L{k+1:02}  {a}',17,INK,False,'end');p.text(995,y,f'R{k+1:02}  {b}',17)
p.block(690,855,220,45,'USB-BUCHSEN',None)
p.photo('B0CD2512JV',65,180,330,280)
p.para(65,510,390,'1. S3-Lite passend und ohne Versatz in den S3-Sockel stecken.<br/><br/>2. GPIO am FNK-Signalanschluss verwenden. Sternmarkierungen und mehrere Boardfamilien auf dem Breakout beachten.<br/><br/>3. Versorgung L20/5V und R20/GND vor dem Einschalten durchmessen.',19)
p.para(1170,180,350,'<b>In diesem Aufbau frei halten:</b><br/>GPIO0, 3, 45, 46: Boot-Straps.<br/><br/>GPIO35-37: bei N16R8 für PSRAM reserviert.<br/><br/>GPIO19/20: native USB-Verbindung.<br/><br/>GPIO43/44: USB-UART.<br/><br/>GPIO2/48: Board-LEDs.',19)
note(p,975,'Die reguläre 3V3-Klemme in der S-Signalreihe ist nicht der gleiche Reglerausgang wie die zusätzlichen +3V3-Hilfsausgänge P15/P16. Der Einspeisepunkt für 5V_LOCAL ist das gemessene L20-/P1.20-Netz; nicht blind eine benachbarte 5V0-Klemme verwenden.')

p=add('Ethernet: an allen drei Knoten gleich anschließen','W5500 Lite aus ASIN B0B775X737 | Signalnamen sind verbindlich; Stiftpositionen je Modulbeschriftung prüfen')
p.photo('B0B775X737',80,160,210,200)
p.table(330,150,[230,220,650],['Funktion','ESP32-S3','W5500-Modul'],[(t,f'GPIO{g} / {pos[g]}',v) for t,g,v in station[:6]],18)
p.para(60,555,720,'<b>Versorgung:</b> W5500 VCC/3V3 → 3V3_PER, GND → lokale GND. Nur 3,3-V-Logik verwenden. Eine Werbeangabe „3,3/5 V“ erlaubt keine 5-V-GPIO-Signale. NC-, Link- und Active-Pins bleiben frei. Je Modul 100 nF nahe VCC/GND ergänzen.',19)
p.para(840,555,700,'<b>Abweichung in der Zentrale:</b> W5500 RST wird vom MCP23017 0x20, GPA3 / Pin24 gesteuert. GPIO14 ist dort bereits SD-SCK. An beiden Sprechstellen steuert GPIO14 den W5500-Reset direkt. CS und RST erhalten je 10k nach 3V3_PER.',19)
p.block(60,795,370,75,'Zentrale RJ45','Switch Port 1');p.block(610,795,370,75,'Fahrkorb RJ45','Switch Port 2');p.block(1160,795,370,75,'Maschinenraum RJ45','Switch Port 3')
note(p,930,'Standard-Cat5e/Cat6-Kabel mit 8 Adern / 4 Paaren verwenden; 100BASE-TX nutzt davon 2 Paare. An diesen RJ45-Verbindungen wird kein Strom eingespeist. SPI-Leitungen kurz halten (Ziel 10 cm), zunächst z.B. 8 MHz testen; nach Bedarf 22-Ohm-Serienwiderstand nahe SCK einplanen, erst nach Signalmessung erhöhen.')

p=add('Sprechstelle: Mikrofon, Sprache und Status','Diese Baugruppe wird zweimal identisch aufgebaut: Fahrkorb und Maschinenraum')
p.parent(610,170,380,650,'ESP32-S3 AUF FNK0091','5V_LOCAL an L20, 3V3_PER vom FNK')
p.block(60,170,400,180,'INMP441 MIKROFON',['VDD = 3V3_PER; GND und L/R = GND','SCK ← GPIO4; WS ← GPIO5','SD → GPIO18'],GREEN)
p.microphone(260,410);p.text(260,465,'Schallöffnung frei lassen',18,GREEN,False,'middle')
p.line([(460,245),(610,245)],GREEN,3);p.text(480,225,'I2S RX',18,GREEN)
p.block(1100,170,430,200,'ADAFRUIT MAX98357A',['VIN = 5V_LOCAL; GND = lokale GND','BCLK ← GPIO4; LRC ← GPIO5','DIN ← GPIO6; GAIN bleibt offen','SD ← GPIO15 über 1k'],GREEN)
p.line([(990,245),(1100,245)],GREEN,3)
p.speaker(1310,440);p.text(1310,500,'Visaton FR77 / 8 Ω',20,GREEN,True,'middle')
p.line([(1230,370),(1230,415)],GREEN,2);p.line([(1410,370),(1410,415)],GREEN,2)
p.block(1100,575,430,130,'STUMMSCHALTUNG',['GPIO15 — 1k — SD','SD — 1k — GND','LOW = stumm; HIGH = freigegeben'],GREEN)
p.block(60,590,400,145,'RUFTASTER',['GPIO16 — Taster — GND','10k von GPIO16 nach 3V3_PER','100nF von GPIO16 nach GND'])
p.line([(460,660),(610,660)],BLUE,2)
p.block(60,825,400,100,'STATUS-LEDS',['GPIO17 — 1k — gelb — GND','GPIO21 — 1k — grün — GND'])
p.line([(460,875),(520,875),(520,755),(610,755)],BLUE,2)
note(p,975,'<b>Adafruit-spezifisch:</b> Der bestückte 1-MOhm-Pull-up am SD-Eingang macht den bisherigen 100k-Pulldown als sichere Start-Stummschaltung ungeeignet. Hier deshalb 1k nach GND. Der Lautsprecher hängt ausschließlich zwischen OUT+ und OUT−; keine Lautsprecherader an GND. Erst mit kleinem Pegel testen.')

p=add('Sprechstelle: vollständige Anschlussliste','Dieselbe GPIO-Belegung an beiden S3; kurze, beschriftete Leitungen verwenden')
p.table(50,145,[380,240,880],['Verbindung','S3 / Position','Ziel / Zusatz'],[(t,f'GPIO{g} / {pos[g]}',v) for t,g,v in station],18)
note(p,820,'<b>10k-Pull-ups aus dem Sortiment:</b> Pro Sprechstelle ein zusätzliches gebusstes 10k-SIP9-Netzwerk einsetzen: gemeinsamer Pin1 an 3V3_PER, drei Abgriffe an W5500-CS, W5500-RST und Ruftaster. Übrige Abgriffe offen lassen. Das spart Einzelwiderstände für die Zentrale; RN1/RN2 der I/O-Karte bleiben zusätzlich bestückt.')
note(p,905,'Zusätzlich: INMP441 VDD und W5500 VCC an 3V3_PER; beide GND an lokale GND. MAX98357A VIN an die direkte 5V_LOCAL-Verteilung. Am Verstärker liegen 470µF und 100nF nahe der Versorgung. Mikrofon-L/R fest an GND: linker I2S-Slot.')
note(p,1000,'Geplantes Audioformat: 16kHz, 32-Bit-Slots, Mikrofon liefert 24 gültige Bits. Linken Slot auswerten, für Netzwerk auf 16-Bit-PCM umsetzen; beide Wiedergabeslots identisch befüllen. Zunächst mit wechselnder Sprechrichtung prüfen, danach Echo-Unterdrückung integrieren.')

p=add('Zentrale: Module und Datenwege','Ein ESP32-S3 verarbeitet Ethernet-Sprache, Mobilfunk, Konfiguration und den Datenlogger')
p.parent(600,365,420,260,'ESP32-S3 / FNK0091','5V_LOCAL; zentraler Knoten');p.text(810,490,'USB-CDC / Konfiguration',22,PURPLE,True,'middle');p.text(810,535,'Logger und Audio-Firmware',22,BLUE,True,'middle')
blocks=[(60,160,390,100,'W5500 / RJ45','SPI2: GPIO12/11/13; CS10; IRQ9',BLUE),(60,390,390,100,'Tiny OLED SH1107','SPI2 + MCP 0x20',BLUE),(60,645,390,100,'RTC DS3231','I2C GPIO7/8; Adresse 0x68',BLUE),(60,870,390,100,'Vorhandenes microSD-Modul','SPI3 GPIO14/15/16; CS17',BLUE),(1120,160,420,100,'SGTL5000 Audio-Codec','I2S GPIO4/5/6/18/21 + I2C',GREEN),(1120,390,420,100,'2 getrennte Audioisolatoren','analoger Sende- und Empfangspfad',GREEN),(1120,645,420,100,'SIM7600E-H 4G-HAT','UART GPIO1/42 + eigener 5-V-Zweig',GREEN),(1120,870,420,100,'8/8-I/O-Karte','I2C GPIO7/8; Adresse 0x21',ORANGE)]
for x,y,w,h,t,s,col in blocks:
    p.block(x,y,w,h,t,s,col)
    mid=x+w if x<600 else x;dest=600 if x<600 else 1020;yy=y+h/2
    p.line([(mid,yy),(520 if x<600 else 1070,yy),(520 if x<600 else 1070,415+(y//200)*40),(dest,415+(y//200)*40)],col,2)
note(p,1010,'Zusatz-MCP23017 0x20 in der Zentrale steuert OLED-CS/D-C/Reset und W5500-Reset. Die I/O-Karte besitzt einen eigenen MCP23017 0x21. Der SD-Sockel des Teensy-Audioadapters bleibt unbenutzt.')

p=add('Zentrale: vollständige GPIO-Zuordnung','Diese Belegung ersetzt die früheren Nano- und RP2040-Tabellen für diesen Ethernet-Test')
p.table(50,140,[320,240,940],['Funktion','ESP32-S3','Ziel'],[(t,f'GPIO{g} / {pos[g]}',v) for t,g,v in central],17)
note(p,1010,'W5500-Reset: MCP0x20 GPA3/Pin24. GND des Modems, der I/O-Versorgung und der gesamten Zentralenlogik verbinden. Positive 5-V-Ausgänge der getrennten Netzteile niemals verbinden.')

p=add('OLED-Hilfscontroller und I/O-Stecker','Beide MCP23017 sind DIP28 mit 7,62-mm-Reihenabstand; Kerbe und Pin 1 markieren')
p.table(50,145,[380,640,480],['MCP0x20 Anschluss','Ziel / Verbindung','Hinweis'],[
('Pin9 / VDD; Pin10 / VSS','3V3_PER; GND; 100nF direkt dazwischen','10µF zusätzlich nahe der Platine'),('Pin13 / SDA; Pin12 / SCL','S3 GPIO7; GPIO8','I2C zunächst 100kHz'),('Pins15,16,17 / A0,A1,A2','alle an GND','ergibt Adresse 0x20'),('Pin18 / RESET','10k nach 3V3_PER','kein Anschluss an 24V'),('Pin21 / GPA0','OLED CS / Pico-Steckkontakt12','10k Pull-up nach 3V3_PER'),('Pin22 / GPA1','OLED D/C / Kontakt11','Ausgang'),('Pin23 / GPA2','OLED RESET / Kontakt16','Ausgang'),('Pin24 / GPA3','W5500 RST','10k Pull-up nach 3V3_PER'),('Pin1 / GPB0; Pin2 / GPB1','OLED KEY0 Kontakt20; KEY1 Kontakt22','Eingänge mit Pull-up'),('Pins11,14 / NC','offen lassen','übrige freie GPIO/INT offen lassen')],18)
p.para(55,820,1480,'<b>OLED-Leiste:</b> Kontakt14 CLK → GPIO12; Kontakt15 DIN → GPIO11; Kontakt36 → 3V3_PER; Kontakt38 → GND. Die Kontaktnummern bezeichnen die physische Pico-Leiste am vorhandenen OLED, nicht die GPIO-Nummer eines ESP32 oder Raspberry-Pi-HATs.',19)
p.para(55,940,1480,'<b>Startfolge der Firmware:</b> MCP erreichbar machen, OLATA=0x0D vor der Ausgangsrichtung setzen, danach IODIRA=0xF0. Damit OLED-CS, OLED-Reset und W5500-Reset zunächst HIGH sind. Netzwerk-Reset anschließend ausdrücklich pulsen. MCP0x21 der I/O-Karte bekommt eigene Initialisierung mit allen Ausgängen AUS.',19)

p=add('Tiny-Bestand: RTC, OLED und SD-Karte übernehmen','Pico H, Pico-To-HAT und MAX3232 werden für diesen Aufbau nicht benötigt und bleiben als Reserve')
p.table(50,145,[330,770,400],['Bestandsbaugruppe','Neue Verbindung zur Zentrale','Vor dem Einschalten'],[
('Waveshare Pico-OLED-1.3 / SH1107','SPI-Werkseinstellung behalten; Anschluss über OLED-Steckkontakte laut vorheriger Seite','Keine 5V auf das OLED geben'),('DS3231 VCC / GND','3V3_PER / GND','SDA/SCL-Pull-ups nur nach 3,3V'),('DS3231 SDA / SCL','GPIO7 / GPIO8; Adresse 0x68','SQW und 32K offen'),('DS3231 Batterie','Vorhandene geeignete Pufferbatterie','CR2032 nur ohne aktive Ladefunktion'),('5-V-SPI-SD-Modul VCC / GND','5V_LOCAL / GND; 100nF + 10µF am Modul','Nur die dokumentierte 5-V-Modulvariante'),('SD SCK / MOSI / MISO / CS','GPIO14 / GPIO15 / GPIO16 / GPIO17','3,3-V-Signale; CS mit 10k Pull-up'),('microSDHC 8-32GB','FAT32; vor Umwidmung vorhandene Daten sichern','Audio-Shield-SD bleibt unbenutzt')],18)
p.block(100,755,360,100,'DS3231','UTC-Zeit + Gültigkeitsstatus')
p.block(615,755,360,100,'ESP32-S3 Logger','Ereignisse + Zeitqualität')
p.block(1130,755,360,100,'SD-Karte','rotierende Dateien + Wiederanlauf')
p.line([(460,805),(615,805)],BLUE,3);p.line([(975,805),(1130,805)],BLUE,3)
note(p,930,'Die Tiny-Unterlagen belegen die vorhandenen Modularten. Vor Wiederverwendung Betriebsspannung, Beschriftung und Ladebeschaltung am tatsächlichen Teil prüfen. Logger-Format und die ESP32-S3-USB-Software sind neue Firmwarearbeit; eine Pico-UF2 kann nicht auf dem ESP32 verwendet werden.')

p=add('4G-HAT: Versorgung, UART und Antennen','Waveshare SIM7600E-H, ausgewähltes Angebot B07F1NSGQ8; HAT liegt separat, nicht auf FNK0091 stecken')
p.photo('B07F1NSGQ8',55,165,380,325)
p.table(500,145,[370,650],['Verbindung','Verdrahtung'],[
('UART vom ESP zum Modem','GPIO1 / R03 → HAT physischer Pin8 / RXD'),('UART vom Modem zum ESP','GPIO42 / R05 ← HAT physischer Pin10 / TXD'),('Bezugspotential','S3 GND / R20 → HAT physischer Pin6 / GND'),('Logikpegel am HAT','VCCIO auf HAT-eigene 3,3V-Auswahl setzen'),('UART-Wahlbrücken','Raspberry-Pi/UART-Weg B wählen; konkurrierenden USB-UART-Weg A/C trennen'),('Versorgung','Eigenes 5,0-5,1V / mindestens2,5A Netzteil an Modem-USB, nicht USB-to-UART'),('Puffer direkt am HAT','2x470µF parallel (940µF) zwischen HAT5V (z.B.Pin2) und GND; Pluspol beachten'),('Mobilfunk','Mitgelieferte LTE-Hauptantenne anschließen; AUX nach Lieferumfang; GNSS separat/optional')],18)
note(p,755,'<b>Revision abgleichen:</b> Beschriftungen des gelieferten HAT und die Auswahlbrücken mit dessen Handbuch vergleichen. Modem-UART-Signale an den HAT-Pegelanpassern verwenden; nicht direkt an den 1,8-V-Pins des nackten SIM7600-Moduls. Keine RS232-/MAX3232-Verbindung.')
note(p,865,'Sprachfähige SIM mit freigeschalteter VoLTE-Funktion bereitstellen. Erst AT-Kommunikation (typisch115200Baud), SIM-PIN, Netzregistrierung und einen normalen Sprachanruf mit Headset prüfen. Bei VoLTE hängt die Funktion zusätzlich von Modem-Firmware und Netzbetreiberprofil ab. SIM-Tarif wurde nicht gebucht.')
note(p,985,'Während die feste Modemversorgung angeschlossen ist, keinen zweiten speisenden PC-USB-Port an das HAT anschließen. Zur separaten Modem-Diagnose erst das Netzteil abziehen; die UART-GND-Verbindung bleibt Bezug für die Zentralensteuerung.')

p=add('Audio-Codec der Zentrale: digitale Seite','Teensy-4-Audioadapter Rev D / D2 mit SGTL5000; betrieben als Codec am ESP32, ohne Teensy-MCU')
p.photo('B07Z6NW913',75,160,330,290)
p.table(500,145,[380,640],['ESP32-S3 / Versorgung','Pad am Audioadapter'],[
('GPIO4 / I2S BCLK','Pad21 / BCLK'),('GPIO5 / I2S LRCLK','Pad20 / LRCLK'),('GPIO6 / I2S TX','Pad7 / DIN'),('GPIO18 / I2S RX','Pad8 / DOUT'),('GPIO21 / I2S MCLK','Pad23 / MCLK'),('GPIO7 / I2C SDA','Pad18 / SDA'),('GPIO8 / I2C SCL','Pad19 / SCL'),('3V3_PER / GND','3.3V-Pad / digitales GND-Pad'),('Nicht benutzt','SD-Sockel, Speicherchip und Vol-Potentiometeranschluss')],19)
note(p,790,'ESP32 erzeugt die Audiotakte. Geplant: zentral48kHz / 32-Bit-Stereoslots; MCLK=12,288MHz und BCLK=3,072MHz. Netzwerk und Sprechstellen:16kHz. Zwischen beiden Domänen ist gefilterte Abtastratenwandlung nötig, keine einfache Auslassung jedes dritten Samples.')
note(p,905,'SGTL5000 über I2C-Adresse0x0A initialisieren, Line-In links als Eingang und Kopfhörer links als Ausgang verwenden. Leitungen kurz führen. Die Teensy-Padnummern in der rechten Spalte sind keine ESP32-GPIOs. SD-Karte und SPI-Pads des Audioadapters bleiben vollständig frei.')

p=add('Audio zum Modem: zwei getrennte Übertragungswege','XH-M372 aus dem Zweierpack: jeweils nur linken Kanal verwenden; rechter Kanal bleibt offen')
p.block(45,170,320,110,'CODEC HP-L / TIP','Rückleiter = HP_VGND / Sleeve',GREEN)
p.block(435,170,265,110,'C_HP = 5µF','5 × 1µF MKT parallel',GREEN)
p.block(775,170,335,110,'XH-M372 NR.1','IN-L/G → OUT-L/G',GREEN)
p.block(1190,170,360,110,'PEGEL → MODEM MIC','22k + RV1=1k + C_MIC=1µF',GREEN)
for a,b in [(365,435),(700,775),(1110,1190)]:p.line([(a,225),(b,225)],GREEN,3,arrow=True)
p.block(45,410,320,110,'MODEM EAR-P / EAR-N','EAR-N bleibt eigener Rückleiter',GREEN)
p.block(435,410,335,110,'XH-M372 NR.2','IN-L/G → OUT-L/G',GREEN)
p.block(860,410,290,110,'RV2 = 10k','Ausgangswischer → LINEIN-L',GREEN)
p.block(1230,410,320,110,'CODEC LINEIN-L','LINE-GND als Rückleiter',GREEN)
for a,b in [(365,435),(770,860),(1150,1230)]:p.line([(a,465),(b,465)],GREEN,3,arrow=True)
p.table(50,590,[280,1220],['Pfad','Lötverbindungen'],[
('Senden / Richtung Modem','HP-L → C_HP5µF → Isolator1 IN-L; HP_VGND → IN-G. OUT-L → 22k → RV1 oberes Ende; OUT-G → RV1 unteres Ende + Modem-AGND. RV1-Wischer → C_MIC1µF → Modem-MIC-P.'),('Empfangen / vom Modem','Modem-EAR-P → Isolator2 IN-L; Modem-EAR-N → IN-G. OUT-L → RV2 oberes Ende; OUT-G → RV2 unteres Ende + Codec-LINE-GND. RV2-Wischer → Codec-LINEIN-L.'),('TRS-Adapter','Je Buchse links: TIP = L, SLEEVE = G; RING bleibt unbenutzt. Insgesamt5 TRS-Adapter: Codec-HP und4 Isolatorbuchsen.')],18)
note(p,900,'<b>Keine Massefehler:</b> HP_VGND niemals mit digitalem GND, LINE-GND oder Modem-AGND brücken. EAR-N niemals an Modem-GND legen. Beide Wege benötigen getrennte Isolatorplatinen, weil die zwei Kanäle einer XH-M372-Platine gemeinsame Audiobezugspunkte besitzen können. Kein Netzspannungs-Isolationsbauteil.')
note(p,1010,'Der Lieferant belegt hier keinen garantierten P100-Frequenzgang. Die XH-M372 sind Laborersatz für die früheren Bourns-Übertrager; Übertragungspegel, Verzerrung und sämtliche DTMF-Töne müssen gemessen werden.')

p=add('Audio prüfen und Klinkenkontakte sicher zuordnen','Die Bezeichnungen auf einem TRRS-Klemmenadapter sind keine Garantie für die Signalbelegung des HAT')
p.table(50,145,[330,620,550],['Modemsignal','Identifikation am HAT-Familienschaltplan Rev02','Ziel im Aufbau'],[
('MIC-P','Netz an PJ1-Pad1, hinter dem Mikrofoneingangsnetzwerk','C_MIC / 1µF von RV1-Wischer'),('EAR-P','Netz an PJ1-Pad3','Isolator2 IN-L / TIP'),('EAR-N','Netz an PJ1-Pad2','Isolator2 IN-G / SLEEVE'),('AGND','Netz an PJ1-Pad4','Isolator1 OUT-G + RV1 unten'),('PJ1-Pads5/6','Schaltkontakte, nicht zusätzliche Audiokanäle','nicht verwenden')],19)
note(p,565,'<b>Kontaktprüfung spannungslos:</b> Vierpoligen Stecker einstecken. Mit dem Multimeter jede Schraubklemme bis zum bezeichneten HAT-Lötpad durchmessen und MIC-P, EAR-P, EAR-N, AGND direkt am Adapter beschriften. Ein eventuelles CTIA-/OMTP-Etikett ersetzt diese Messung nicht. Bei abweichender Revision erst den passenden Schaltplan prüfen.')
p.table(50,720,[390,1110],['Prüfung','Erwartung / Vorgehen'],[
('Isolator allein','Zwischen IN-G und OUT-G kein DC-Durchgang; bei leitender Verbindung Modul nicht in diesem Plan einsetzen.'),('Pegelsteller','RV1 und RV2 zunächst auf minimale Ausgangsspannung stellen, Wischerlage mit Ohmmeter prüfen.'),('Erster Audiotest','1000-Hz-Ton mit kleinem Pegel; dann Sprache. Modem-Mikrofonpegel und Codec-Linepegel gemäß jeweiligem Datenblatt einhalten, Clipping am Oszilloskop ausschließen.'),('P100-Vorprüfung','Alle16 DTMF-Symbole prüfen, inklusive A/B/C/D; anschließend vollständige Protokollsequenz mit einer Testleitstelle. Ein normaler Sprachanruf genügt dafür nicht.')],18)

p=add('I/O-Lochraster: mit den Amazon-Teilen bestücken','Die detaillierten V0.4-Zeichnungen und sämtliche Lötverbindungen liegen im Unterordner io_detail')
p.photo('B07H3PQGRZ',55,155,220,190);p.photo('B09W8VCN2Q',320,155,220,190);p.photo('B0G7H2S89H',585,155,220,190);p.photo('B07DK2T7MY',850,155,220,190);p.photo('B0972DL7JW',1115,155,220,190)
p.table(50,405,[380,1120],['Bauteilgruppe','Festlegung im neuen Plan'],[
('Platine','100x220mm, 80x38 Einzelpads. Ab oberstem linken regulären Loch ein Feld61x37 zählen. Die übrigen19 Spalten und die letzte Reihe bleiben frei; nicht nach gedruckten Herstellerbuchstaben zählen.'),('Eingänge','8-fach-DIP-Schalter mit16 Pins; 8x1,2k/1W, 8x1N4736A6,8V, 8xgelbe3mm-LED, 8x1N4148, 2xLTV847.'),('Ausgänge','MCP23017 → ULN2803A; 8xrote3mm-LED als Testlast, je4,7k/1W. Keine externen Lasten im ersten Aufbau.'),('Anpassung C1','100nF jetzt zwischen C47R24 und C49R24, passend zum5,08-mm-Kondensator. Nicht die alte C48R24-Position verwenden.'),('Anpassung R9-R16','Je Kanal nun R27 bis R33 statt R27 bis R32: 15,24mm Anschlussabstand für die1-W-Bauform.'),('R17-R19 / Fassungen','Die großen1-W-Widerstände hier bei Bedarf stehend mit isoliertem Rückleiter einsetzen. Vorhandene Sockel: DIP28 schmal7,62mm, DIP16/18; alternativ passende Rundkontakt-Fassungsleisten.')],18)
note(p,965,'Vor Beginn io_detail/IO_Bestueckung_Verdrahtung_A3.pdf und die V0.4-Lötverbindungsliste öffnen. Alte V0.3-Koordinaten von C1 und R9-R16 sind durch diese Fassung ersetzt. Die I/O-Schaltung und die Anschlussbelegung bleiben logisch gleich.')

p=add('I/O: ein Eingang und ein Ausgang als Schaltbild','Acht identische Eingangskanäle und acht identische LED-Testausgänge auf einer Karte')
p.block(50,170,240,95,'+24V_IO','über F0,25A',ORANGE);p.block(340,170,230,95,'SW1.x','DIP-Schalter',ORANGE)
p.block(620,170,230,95,'R1.x = 1,2k','1W',ORANGE);p.block(900,170,230,95,'Z1.x = 6,8V','Kathode Richtung +24V',ORANGE)
p.block(1180,170,350,95,'Gelbe LED → Opto-LED','Reihenschaltung → GND',ORANGE)
for a,b in [(290,340),(570,620),(850,900),(1130,1180)]:p.line([(a,218),(b,218)],ORANGE,3)
p.para(80,330,1450,'1N4148 antiparallel über gelbe LED plus Opto-LED: Kathode an gelbe Anode, Anode an GND. Opto-Ausgang: Kollektor an MCP-GPBx und10k Pull-up nach3,3V, Emitter an GND. Aktivierter Eingang erscheint als LOW, Software invertiert.',20)
p.block(50,525,300,110,'MCP GPAx','100k Pulldown an GND',BLUE);p.block(440,525,300,110,'ULN2803A INx','OUTx zieht nach GND',BLUE)
p.block(850,525,300,110,'Rote LED als Last','Kathode → ULN OUTx',ORANGE);p.block(1260,525,270,110,'4,7k / 1W','von +24V zur Anode',ORANGE)
p.line([(350,580),(440,580)],BLUE,3);p.line([(740,580),(850,580)],ORANGE,3);p.line([(1150,580),(1260,580)],ORANGE,3)
p.para(60,705,1470,'ULN Pin9 an GND, Pin10/COM an +24V_IO. Die LEDs zeigen den tatsächlichen Stromfluss im jeweiligen Kanal. Erwartung bei24V: pro aktiver Eingang ungefähr12mA, pro Ausgangs-LED etwa4,5mA; zusammen bei allen Kanälen ungefähr130mA.',20)
p.para(60,845,1470,'Die Optokoppler entkoppeln den Signalweg und übernehmen die Pegeltrennung. Weil die Masse in diesem Versuchsaufbau gemeinsam ist, besteht keine vollständige galvanische Potentialtrennung zwischen24V und MCU. Die24V-Leitung darf ausschließlich an die dafür vorgesehenen I/O-Netze.',20)
note(p,985,'Auf dem Tisch nur nominal24V verwenden, passend zur Schaltlastangabe des DIP-Schalters. Der F0,25A-Zweig ist auf den reinen LED-Test dimensioniert. Externe Relais, Ventile oder andere Lasten erfordern eine neue Leistungs- und Schutzdimensionierung.')

p=add('J_IO: zehn Adern von der Zentrale zur I/O-Karte','Draufsicht auf die Stifte: ungerade links, gerade rechts. Rote Kabelkante ist erst nach Durchgangstest Pin1')
p.parent(85,170,500,630,'J_IO AUF DER I/O-KARTE','Pin1 = C47R32; Header-Ausrichtung vor Löten prüfen')
jrows=[(1,'frei / +5V Reserve',2,'GND'),(3,'SDA / GPIO7',4,'GND'),(5,'SCL / GPIO8',6,'GND'),(7,'3V3_PER',8,'GND'),(9,'+24V_IO',10,'GND / Feldrückleiter')]
for k,(a,ta,b,tb) in enumerate(jrows):
    y=295+95*k;p.circle(200,y,14,'white',BLUE,2);p.circle(470,y,14,'white',BLUE,2)
    p.text(200,y+6,str(a),18,BLUE,True,'middle');p.text(470,y+6,str(b),18,BLUE,True,'middle')
    p.text(200,y+37,ta,17,INK,False,'middle');p.text(470,y+37,tb,17,INK,False,'middle')
p.table(660,180,[90,430,370],['Pin','Zentralenadapter','I/O-Karte'],[(a,ta,'gleich nummerierter Pin') for a,ta,b,tb in jrows]+[(b,tb,'gleich nummerierter Pin') for a,ta,b,tb in jrows],18)
p.para(670,800,860,'Am Zentralenadapter dieselbe Belegung auf einen zweiten2x5-Header löten. 30cm-IDC-Kabel1:1 dazwischen. Pin1 bleibt unbeschaltet. Pin9 kommt von der separat abgesicherten24V-Verteilung, niemals vom FNK0091. Alle GND-Pins miteinander verbinden.',20)
note(p,965,'Keine I/O-Karte in den MCU-Sockel des FNK0091 stecken. Für diesen Versuchsaufbau ist der kurze IDC-Adapter vorgesehen; eine mechanische Direkt-Aufsteckplatine kann später aus derselben Schnittstellenbelegung entstehen. I2C-Gesamt-Pull-ups prüfen; nur nach3,3V.')

p=add('Aufbaufolge: erst Versorgung, dann jedes Modul einzeln','Lötstation, Multimeter, strombegrenzbare Quelle und für die Audioabnahme ein Oszilloskop bereithalten')
p.table(50,145,[90,460,950],['Nr.','Arbeitsschritt','Prüfkriterium vor dem nächsten Schritt'],[
(1,'Bestand und Lieferung prüfen','Drei identische N16R8, drei FNK0091 insgesamt; Modulaufdrucke, Spannungen und GPIO-Zuordnung abgleichen. SD-Daten sichern.'),(2,'S3 allein auf FNK testen','Ohne Peripherie über PC flashen, USB/UART und PSRAM erkennen. Keine Pico-UF2 verwenden.'),(3,'Lokale Versorgung aufbauen','YG003 → F1A → J_RUN →5V_LOCAL. Ohne ICs/Module5V und3,3V messen. Kein Kurzschluss oder Reglerausgang parallel.'),(4,'Drei Ethernetknoten','Pro Knoten nur S3, FNK undW5500. Drei unterschiedliche MAC/IP-Adressen. Link und UDP/TCP in beide Richtungen prüfen.'),(5,'Sprechstellen nacheinander','Ruftaster/LED zuerst, Mikrofonaufnahme danach, Lautsprecher zuletzt mit kleiner Lautstärke. SD-Pin muss beim Start sicher stumm sein.'),(6,'Zentrale ergänzen','MCP0x20, OLED, RTC undSD einzeln prüfen. Danach SGTL5000 und Resampling. Fehler protokollieren.'),(7,'I/O-Platine verdrahten','Sockel ohne IC prüfen; nur3,3V, dann abgesicherte24V. Acht Eingänge und acht rote LEDs einzeln testen.'),(8,'4G und Analog-Audio','Erst normaler Testanruf mit Headset. Danach zwei Isolatoren mit gemessenen Kontakten und minimalen Pegeln integrieren.'),(9,'Gesamtsystem prüfen','Audio-Latenz, Logging während Sprache, Spannungsabfall beiLTE-Senden, Kabelunterbrechung und Neustart kontrollieren.')],18)
note(p,1010,'Die Firmware ist Voraussetzung für die Funktionsprüfungen. Diese Anleitung liefert den Hardwareplan und Prüfziele; ein fertiges Flash-Image oder USB-Konfigurationsprogramm ist nicht Bestandteil des aktuellen Standes.')

p=add('Prüfliste für I/O, Logger und USB-Konfiguration','Erwartete Firmwarefunktionen und messbare Ergebnisse; noch keine Zusage vollständiger P100-Unterstützung')
p.table(50,145,[400,1100],['Prüfung','Erwartetes Ergebnis'],[
('I/O-Adresse','I2C0x21 antwortet. OLATA zuerst0x00, dann IODIRA0x00; IODIRB0xFF. U1 Pin18 mit Pull-up.'),('Eingänge','Alle Schalter AUS: GPIOB=0xFF. Nur Schalter1 EIN:0xFE. Nur Schalter8 EIN:0x7F. Alle EIN:0x00; gelbe LEDs passend.'),('Ausgänge','OLATA0x01: nur LR1 rot;0x80: nur LR8;0xAA/0x55: wechselnd;0xFF: alle. Nach Test0x00.'),('RTC / Logger','Gültige RTC-Zeit und OSF auswerten; UTC + Zeitqualität loggen. SD-Fehler, Neustartgrund, Eingangswechsel und Notrufzustände erfassen.'),('USB-Bus-Konfiguration','Geplant: native USB-CDC-Schnittstelle mit versionierten Befehlen, Leseprüfung und atomarer Parameterablage. Zu entwickeln sind PC-Software und Gerätefirmware.'),('SD-Dateizugriff','Dateien per CDC übertragen oder Logger sauber stoppen und SD aushängen. PC undMCU dürfen dieselbe FAT32-Karte nicht gleichzeitig als Laufwerk beschreiben.'),('P100 / NSL','Offizielle Protokollspezifikation und Leitstellenparameter beschaffen; Identifikation, DTMF inklusiveA-D, Quittungen, Wiederholungen, Zeitüberwachung und Sprachumschaltung implementieren.'),('Ende-zu-Ende','Mit der tatsächlichen Notruf-Testzentrale und eingesetzterSIM/VoLTE-Verbindung prüfen. Audioqualität und einzelne DTMF-Töne allein beweisen keine vollständigeP100-Kompatibilität.')],18)
note(p,975,'Vor einem Einsatz als reales Aufzugnotrufsystem fehlen unter anderem nachgewiesene Notstromfunktion, Leitungsüberwachung, Fehlerreaktionen und die anwendungsbezogene Prüfung. Der aktuelle Einkauf dient der Entwicklung auf dem Tisch.')

p=add('Später: Ethernet über genau ein Aderpaar','Pro Sprechstelle ein eigener Zweidraht-Link; die drei W5500-Ethernetanschlüsse können erhalten bleiben')
p.block(45,210,280,90,'SWITCH','RJ45 / 100BASE-TX')
p.block(425,210,310,90,'EXTENDER A','Ethernet → Zweidraht')
p.block(925,210,310,90,'EXTENDER B','Zweidraht → Ethernet')
p.block(1325,210,235,90,'SPRECHSTELLE','W5500 / RJ45')
p.line([(325,255),(425,255)],BLUE,3);p.pair([(735,255),(925,255)],ORANGE,9);p.line([(1235,255),(1325,255)],BLUE,3)
p.text(830,205,'2 Adern',22,ORANGE,True,'middle')
p.block(425,490,310,90,'EXTENDER A2','zweiter Switch-Port')
p.block(925,490,310,90,'EXTENDER B2','zweiter Zweidraht-Link')
p.block(1325,490,235,90,'SPRECHSTELLE2','W5500 / RJ45')
p.line([(180,300),(180,535),(425,535)],BLUE,3);p.pair([(735,535),(925,535)],ORANGE,9);p.line([(1235,535),(1325,535)],BLUE,3)
note(p,685,'Geeignet sind zusammenpassende Kupfer-Zweidraht-Ethernet-Extender, beispielsweise auf SPE-/10BASE-T1L- oder VDSL-Basis. Ein gewöhnlicher Glasfaser-Medienwandler ist kein Ersatz. Für die spätere Auswahl müssen Leitungstyp, Länge, Störungen und Latenz bekannt sein.')
note(p,815,'<b>Mitversorgung über dasselbe Aderpaar:</b> Beide Enden müssen die passende Energieübertragung unterstützen, z.B. kompatibles SPoE mit PSE undPD. Am entfernten Ende wird ein geregelter5-V-Ausgang für die Sprechstelle benötigt. Ein reiner Datenextender ersetzt das lokale Netzteil nicht.')
note(p,945,'Das ist ein zukünftiger Ausbau und nicht Teil des aktuellen Warenkorbs. Bei externen RJ45-zu-Zweidraht-Extendern bleibt die Ethernet-Anbindung des ESP32 erhalten. Die früheren direkt perSPI angeschlossenen CN0575-Boards sind eine andere Hardwarevariante und werden im jetzigen Aufbau nicht verdrahtet.')

p=add('Bestand, Unterlagen und technische Grenzen','Stand 12.12.2026 | Kunde bestätigt die entfernten Standardmaterialien als vorhanden')
p.table(50,145,[490,1010],['Vorhanden / wiederverwenden','Erforderliche Eigenschaft'],[
('1 × FNK0091','Zusätzlich zu den2 neu eingelegten Breakouts'),('Tiny OLED + SD-Modul/SD-Karte + DS3231','Genau die dokumentierten Bestandsmodule; RTC-Batterie undSD-Spannung prüfen'),('3 Knoten-Netzteile','5,0-5,1V geregelt, mindestens3A, USB-C oder passend zurYG003-Einspeisung'),('1 Modem-Netzteil','5,0-5,1V geregelt, mindestens2,5A, passenderMicro-USB-Anschluss'),('1 I/O-Netzteil / DC-Anschluss','24V SELV, mindestens0,3A für denLED-Test; passende Buchse/Kabel undF0,25A'),('Draht, Isolierung, IC-Fassungen','Draht etwa0,14-0,25mm², isolierte Lötstellen; MCP-DIP28-Fassung schmal7,62mm'),('Arbeitsmittel','Lötwerkzeug, Multimeter, Beschriftung, nichtleitende Unterlage; Oszilloskop fürAudioprüfung'),('Mobilfunk und Leitstelle','SprachfähigeSIM und Testleitstelle; keineSIM-Bestellung, kein Vertrag abgeschlossen')],18)
note(p,860,'<b>Aktueller Einkauf:</b>35 Positionen,41 Bestelleinheiten,614,10€ Warenwert. Zuzüglich der bei der Bestellung angezeigten Versandkosten. Alle ausgewählten Positionen wurden als lieferbar angezeigt; einige Spezialteile voraussichtlich erst21.-23.Dezember. Der Kunde sendet die Bestellung selbst ab.')
note(p,990,'Die Artikelbilder dienen zur Identifikation. Amazon-Modulangebote und ihre Herkunft sind kein Nachweis einer industriellen Serienfreigabe. Für die spätere Produktplatine sind benannte Herstellerteile, Temperaturbereich, Schutzbeschaltung und Lebenszyklus separat festzulegen.')

p=add('Technische Quellen und Dateien zum Nachschlagen','Produktbilder: beobachtete Amazon-Angebote. Verdrahtungszeichnungen: eigene Darstellungen nach den genannten Unterlagen')
sources=[('Freenove S3 Lite FNK0099: Pinout / Unterlagen','https://github.com/Freenove/Freenove_ESP32_S3_WROOM_Board_Lite'),('FNK0091-Schaltplan, USB-5V und eigener3,3V-Regler','https://github.com/Freenove/Freenove_Breakout_Board_for_ESP32/blob/main/Freenove_Breakout_Board_for_ESP32_Schematic.pdf'),('Adafruit MAX98357: SD-Pull-up, Ausgang und Versorgung','https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts'),('PJRC SGTL5000-Audioadapter: RevD/D2-Anschlüsse','https://www.pjrc.com/store/teensy3_audio.html'),('Waveshare SIM7600E-H: Handbuch und Hardwarewahl','https://files.waveshare.com/upload/6/6d/SIM7600E-H-4G-HAT-Manual-EN.pdf'),('HAT-Familienschaltplan Rev02; tatsächlicheE-H-Revision prüfen','https://files.waveshare.com/upload/6/63/SIM7600G-H-4G-HAT-schematic.pdf'),('Microchip MCP23017: DIP28-Pinbelegung','https://ww1.microchip.com/downloads/en/DeviceDoc/21952a.pdf'),('Liteon LTV847 / ST ULN2803A','https://www.st.com/resource/en/datasheet/uln2803a.pdf')]
y=145
for name,url in sources:y=p.para(55,y,1490,f'<b>{escape(name)}</b><br/><link href="{escape(url)}" color="#19789B">{escape(url)}</link>',17)
y=p.para(55,y+15,1490,'<b>Lokale Tiny-Bestandsunterlagen:</b><br/>Z:/Entwicklung/dtco_download/dtco_download_pico/docs/TESTAUFBAU_PICO_H.md<br/>Z:/Entwicklung/dtco_download/dtco_download_pico/docs/TESTAUFBAU_DEBUG_RTC_USB.md',17)
p.para(55,y+15,1490,'<b>Zum Paket gehören:</b> Einkaufsliste_Nur_Amazon.html/PDF, Amazon_Warenkorb.json, dieseAufbauanleitung, die Bildseiten und io_detail mit A3-Bestückungs-/Lötzeichnungen, vollständiger Lötverbindungsliste und maschinenlesbarer Netzliste. Die V0.4-Dateien gelten gemeinsam.',18)

pdf_pages(OUT/'Aufbauanleitung_ESP32S3_Ethernet_V04.pdf',pages)
(OUT/'Seitenindex.json').write_text(json.dumps([dict(page=k+1,title=p.title) for k,p in enumerate(pages)],ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(output=str(OUT),guide_pages=len(pages),shopping_pages=len(shopping),positions=len(cart),goods=str(total)),ensure_ascii=False))
