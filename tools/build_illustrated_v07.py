"""Illustrated lab guide and separate product architecture; vector PDF + PNG + CSV.
No firmware, provisioning or network changes are performed by this generator.
"""
from pathlib import Path
from html import escape
import ast, math, json, csv, hashlib, shutil, subprocess, zipfile
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from pypdf import PdfReader

ROOT=Path(__file__).absolute().parents[1]
LAB=ROOT/'output/aufbau_firmenwlan_v07'
SER=ROOT/'output/kundenkonzept_serie_v03'
REVIEW=ROOT/'tmp/illustrated_v07_review'
for d in [LAB,SER,REVIEW]: d.mkdir(parents=True,exist_ok=True)
ORIGINAL=ROOT/'output/kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf'
ORIGINAL_HASH=hashlib.sha256(ORIGINAL.read_bytes()).hexdigest()
W,H=1600,1131
NAVY='#15364A'; BLUE='#147F9B'; GREEN='#218568'; ORANGE='#BF762C'; PURPLE='#78609C'
INK='#263F4B'; MUTED='#58727E'; BORDER='#C9D8DF'; PALE='#EDF4F7'; LIGHT='#F6F9FB'
RED='#B85243'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf'),('Mono','consola.ttf')]:
    pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))

class Page(Scene):
    def __init__(self,title,subtitle,kind='lab'):
        super().__init__();self.title=title;self.kind=kind;self.rich=[];self.photos=[]
        self.rect(0,0,W,112,NAVY,NAVY,0,0)
        self.rect(0,109,1600,5,BLUE if kind=='lab' else GREEN,BLUE,0,0)
        self.text(44,48,title,31,'white',True)
        self.text(46,83,subtitle,17,'#CDE2EB')
    def para(self,x,y,w,t,size=20,color=INK,bold=False):
        p=Paragraph(t,ParagraphStyle('p',fontName='CustomerBold' if bold else 'Customer',fontSize=size,leading=size*1.32,textColor=HexColor(color)))
        _,h=p.wrap(w,2000)
        assert y+h<1070,(self.title,'paragraph',y,h,t[:70])
        self.rich.append((p,x,y,w,h));return y+h+14
    def table(self,x,y,widths,heads,rows,size=19):
        assert x+sum(widths)<=1555
        ps=ParagraphStyle('t',fontName='Customer',fontSize=size,leading=size*1.22,textColor=HexColor(INK))
        ph=ParagraphStyle('h',parent=ps,fontName='CustomerBold',textColor=HexColor(NAVY))
        data=[[Paragraph(escape(str(v)),ph) for v in heads]]+[[Paragraph(str(v),ps) for v in row] for row in rows]
        t=Table(data,colWidths=widths)
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),HexColor(PALE)),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('white'),HexColor('#F7FAFC')]),('LEFTPADDING',(0,0),(-1,-1),12),('RIGHTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),10),('LINEBELOW',(0,0),(-1,-1),.6,HexColor(BORDER))]))
        _,h=t.wrap(sum(widths),2000)
        assert y+h<1070,(self.title,'table',y,h)
        self.rich.append((t,x,y,sum(widths),h));return y+h+18
    def box(self,x,y,w,h,title,body='',color=BLUE,icon=None):
        self.rect(x,y,w,h,'white',BORDER,1.3,12)
        self.rect(x,y,6,h,color,color,0,0)
        tx=x+22
        if icon:
            pict(self,icon,x+50,y+44,color,.7);tx=x+92
        title_width=w-(tx-x)-18
        longest=max(pdfmetrics.stringWidth(v,'CustomerBold',23) for v in title.split())
        title_size=min(23,23*(title_width-2)/longest)
        title_end=self.para(tx,y+21,title_width,title,title_size,color,True)-14
        if body:
            end=self.para(x+22,max(y+76,title_end+15),w-44,body,19)-14
            assert end<=y+h-10,(self.title,title,'card overflow',end,y+h)
    def note(self,y,t,color=BLUE):
        p=Paragraph(t,ParagraphStyle('n',fontName='Customer',fontSize=19,leading=25,textColor=HexColor(INK)))
        _,h=p.wrap(1450,2000);y=min(y,1065-h-32)
        self.rect(45,y,1510,h+32,PALE,PALE,0,10);self.rich.append((p,67,y+15,1450,h));return y+h+48
    def draw(self,c,n,total):
        self.pdf(c)
        for path,x,y,w,h in self.photos:
            c.drawImage(str(path),x,H-y-h,width=w,height=h,preserveAspectRatio=True,anchor='c',mask='auto')
        for p,x,y,w,h in self.rich:p.drawOn(c,x,H-y-h)
        c.setFillColor(HexColor(MUTED));c.setFont('Customer',13)
        label='Aufbau V0.7 · Labor / WLAN' if self.kind=='lab' else 'Kundenkonzept V0.3 · Produktentwicklung'
        c.drawString(45,24,label+' | 12.12.2026 | Planung, noch nicht am Gerät erprobt')
        c.drawRightString(1555,24,f'{n:02} / {total:02}')

def pict(p,kind,x,y,col=BLUE,s=1):
    def ln(pts,sw=3):p.line([(x+a*s,y+b*s) for a,b in pts],col,sw*s)
    def rc(a,b,w,h,r=4):p.rect(x+a*s,y+b*s,w*s,h*s,'white',col,2*s,r*s)
    if kind=='cpu':
        rc(-24,-24,48,48);rc(-13,-13,26,26)
        for i in [-16,0,16]:
            ln([(-34,i),(-24,i)]);ln([(24,i),(34,i)]);ln([(i,-34),(i,-24)]);ln([(i,24),(i,34)])
    elif kind=='wifi':
        for width,hi in [(62,28),(42,17),(22,7)]:ln([(-width/2,-hi),(0,-hi-12),(width/2,-hi)])
        p.circle(x,y+5*s,4*s,col,col)
    elif kind=='pc':rc(-34,-26,68,46);ln([(0,20),(0,34),(-22,34),(22,34)])
    elif kind=='battery':
        rc(-31,-22,62,44);rc(31,-9,7,18,1);ln([(-20,0),(-8,0)]);ln([(10,0),(23,0)]);ln([(16,-7),(16,7)])
    elif kind=='sd':
        ln([(-25,29),(-25,-14),(-10,-29),(25,-29),(25,29),(-25,29)])
        for k in range(4):rc(-13+k*9,-21,5,15,0)
        ln([(-14,12),(15,12)])
    elif kind=='clock':
        p.circle(x,y,30*s,'white',col,2*s);ln([(0,-20),(0,0),(16,9)])
    elif kind=='lcd':
        rc(-38,-25,76,50);rc(-29,-16,58,27,1)
        for i in [-22,-10,2,14,26]:ln([(i,26),(i,34)],2)
    elif kind=='io':
        for yy in [-20,0,20]:p.circle(x-25*s,y+yy*s,5*s,'white',col,2*s);ln([(-19,yy),(25,yy)])
    elif kind=='lift':
        rc(-33,-39,66,78);rc(-24,-21,48,52);ln([(0,-21),(0,31)]);ln([(-17,-31),(-12,-37),(-7,-31)]);ln([(7,-37),(12,-31),(17,-37)])
    elif kind=='mic':p.microphone(x,y)
    elif kind=='speaker':p.speaker(x,y)
    elif kind=='usb':rc(-20,-26,40,52);rc(-10,-35,20,9,1);ln([(0,26),(0,41)])
    elif kind=='shield':ln([(-28,-28),(0,-38),(28,-28),(25,9),(0,36),(-25,9),(-28,-28)]);ln([(-15,0),(-3,12),(17,-13)])
    elif kind=='cell':
        ln([(0,38),(0,-18),(-17,38),(17,38)]);p.circle(x,y-20*s,4*s,col,col)
        for d in [17,30]:ln([(-d,-37),(-d-8,-20),(-d,-3)]);ln([(d,-37),(d+8,-20),(d,-3)])
    elif kind=='button':p.button(x,y)
    elif kind=='camera':rc(-34,-22,68,44);p.circle(x,y,15*s,'white',col,2*s);rc(-22,-30,20,8,1)
    else:rc(-25,-25,50,50)

def label(p,x,y,t,col=BLUE,size=19):
    width=pdfmetrics.stringWidth(t,'CustomerBold',size)+22
    p.rect(x-width/2,y-22,width,32,'white','white',0,3);p.text(x,y,t,size,col,True,'middle')

def wire(p,x1,y1,x2,y2,t,col=BLUE):
    p.line([(x1,y1),(x2,y2)],col,3,arrow=True)
    if t:label(p,(x1+x2)/2,(y1+y2)/2-9,t,col,17)

def lcd(p,x,y,w,row1,row2):
    assert len(row1)<=16 and len(row2)<=16,(row1,row2)
    h=w*.34;p.rect(x,y,w,h,'#2C765C','#205F49',2,9)
    for xx in [x+12,x+w-12]:
        for yy in [y+12,y+h-12]:p.circle(xx,yy,4,'white','#205F49')
    p.rect(x+28,y+20,w-56,h-40,'#162E4D','#11263E',1,3)
    for k,t in enumerate([row1.ljust(16),row2.ljust(16)]):
        for i,ch in enumerate(t):p.text(x+39+i*(w-78)/16,y+47+k*(h-50)/2,ch,(w-78)/16*1.3,'#CFEFFF',False)
    return h

def resistor(p,x,y,col=ORANGE,horiz=True):
    if horiz:
        p.line([(x-30,y),(x-18,y)],col);p.rect(x-18,y-6,36,12,'white',col,1.5,0);p.line([(x+18,y),(x+30,y)],col)
    else:
        p.line([(x,y-24),(x,y-14)],col);p.rect(x-6,y-14,12,28,'white',col,1.5,0);p.line([(x,y+14),(x,y+24)],col)

def gnd(p,x,y):
    p.line([(x,y-12),(x,y)],MUTED,2)
    for yy,ww in [(0,14),(6,9),(12,4)]:p.line([(x-ww,y+yy),(x+ww,y+yy)],MUTED,2)

def led(p,x,y,col=GREEN):
    p.circle(x,y,10,'#D9EFE4',col,2);p.line([(x+13,y-8),(x+23,y-18)],col,1.5,arrow=True)

def link(url,title):return f'<link href="{escape(url)}" color="{BLUE}">{escape(title)}</link>'

lab=[];ser=[]
def add(title,sub='',product=False):
    p=Page(title,sub,'product' if product else 'lab');(ser if product else lab).append(p);return p

# 01 – lab overview
p=add('Aufbauanleitung · drei ESP32-S3 im Firmen-WLAN','Zentrale + Fahrkorb + Maschinenraum | WPA2 mit gemeinsamem Schlüssel | PC als P100-Testgegenstelle')
for x,name,desc,ic in [(45,'FAHRKORB','Mikrofon · Lautsprecher · Ruftaster','lift'),(565,'ZENTRALE','LCD 2×16 · RTC · SD · 8/8-Simulation','cpu'),(1085,'MASCHINENRAUM','Mikrofon · Lautsprecher · Ruftaster','speaker')]:
    p.box(x,155,470,235,name,desc,BLUE,ic)
    p.rect(x+75,290,320,63,PALE,PALE,0,8);p.text(x+235,330,'ESP32-S3 + Breakout',21,NAVY,True,'middle')
    p.text(x+235,420,'jeweils lokale 5-V-Versorgung',18,ORANGE,True,'middle')
p.box(570,530,460,160,'WLAN ACCESSPOINT','Vorhandener AP im Firmennetz. Kein zusätzlicher Router nötig.',BLUE,'wifi')
for xx,end in [(280,650),(800,800),(1320,950)]:p.line([(xx,390),(xx,480),(end,480),(end,530)],BLUE,3,True)
p.box(570,810,460,165,'ENTWICKLUNGSRECHNER','P100-Simulator · SIP/RTP · Headset · Testprotokoll',GREEN,'pc')
p.line([(800,690),(800,810)],BLUE,4);label(p,800,762,'Firmennetz: LAN oder WLAN')
p.box(45,680,440,280,'WAS WIR ERPROBEN','Anrufen, P100-Telegramme, Gegensprechen, Statusanzeige und Datenlogger. Die beiden Sprechstellen melden sich an der Zentrale an.',GREEN,'shield')
p.box(1110,680,445,280,'DAS SERIENZIEL','Zweidraht + Energie, USV und 12/24-V-I/O stehen im separaten Kundenkonzept V0.3.',ORANGE,'battery')
p.note(995,'<b>Stand:</b> Diese Unterlage beschreibt Hardware und Prüfschritte. Gerätesoftware und SIP/RTP-fähiger P100-Simulator sind Voraussetzung; im Projektordner liegt dafür noch keine lauffähige Implementierung vor.')

# 02 – inventory with module illustrations
p=add('01 · Teile zuordnen und vorbereiten','GPIO-Nummern beziehen sich auf die Boardbeschriftung; die Zeichnungen sind Funktionsansichten, keine maßstäblichen Pinlayouts')
cards=[('cpu','3× ESP32-S3 + Breakout','Ulegqin N16R8, 44-polig. Zwei Zweiersets liefern vier Controller mit Breakout; einer bleibt Reserve.',BLUE),('mic','2× INMP441','Je ein I²S-Mikrofon pro Sprechstelle. Versorgung ausschließlich 3,3 V.',GREEN),('speaker','2× MAX98357A','Je ein Verstärker pro Sprechstelle. Vorhandene 4–8-Ω-Lautsprecher.',GREEN),('lcd','1× ARCELI LCD1602','Vorhanden: B0CK1JBMGS, 5 V, I²C-Adapter, Angebotsadresse 0x27.',BLUE),('io','1× MCP23017','8 Taster + 8 LEDs auf vorhandenem Experimentierboard. Nur 3,3-V-Simulation.',BLUE),('clock','RTC + SD aus Tiny DLTNG','DS3231 und dokumentierte 5-V-SD-Modulvariante; OLED bleibt in Reserve.',ORANGE)]
for k,(ic,t,body,col) in enumerate(cards):p.box(45+(k%3)*510,145+(k//3)*280,490,250,t,body,col,ic)
p.table(45,735,[300,1190],['Herkunft','Benötigte Standardteile'],[
('Vorhanden','3 lokale 5-V-/USB-C-Netzteile, USB-Datenkabel, Taster, LEDs, Widerstände, Kondensatoren, Jumperkabel und Experimentierboard. Für beide Sprechstellen zusätzlich je 1 Ruftaster und 2 Status-LEDs einplanen.'),
('Zusätzlich prüfen','1 bidirektionales I²C-Pegelwandlermodul 3,3↔5 V, z. B. BSS138-Modul mit LV/HV und zwei freien Kanälen. Kein TXB0108. Dazu 4-poliges LCD-Kabel, ggf. Stiftleisten und passende 5,5/2,5-mm-DC-Buchsen.')],19)
p.para(60,990,1480,'Vor dem Stecken: Headerbreite des gelieferten 44-Pin-Boards prüfen, Beschriftung abgleichen und Antenne freihalten. FNK0091 ist für diese Controller nicht vorgesehen. W5500, Mobilfunkmodem und Ethernet-Switch werden im WLAN-Laboraufbau nicht benötigt.',18)

# 03 – power
p=add('02 · Versorgung zuerst aufbauen','Je Knoten ein vorhandenes 5-V-Netzteil | Alle GND-Leitungen innerhalb eines Knotens verbinden')
p.box(45,155,360,200,'5 V GEREGELT','USB-C oder Hohlstecker 5,5/2,5 mm. Polarität vor Anschluss messen.',ORANGE,'battery')
p.box(590,155,420,200,'5-V-STERNPUNKT','Am Sprechstellen-Breakout: 220–470 µF / ≥10 V und 100 nF nahe dem Verstärker.',ORANGE,'io')
wire(p,405,255,590,255,'5 V / GND',ORANGE)
p.box(1155,155,400,200,'ESP32-S3','5V/VIN und GND. Boardregler erzeugt 3,3 V für Mikrofon und Logik.',BLUE,'cpu')
wire(p,1010,255,1155,255,'5 V',ORANGE)
p.box(590,500,420,175,'MAX98357A','VIN = 5 V · GND gemeinsam. Lautsprecherstrom direkt am Sternpunkt abnehmen.',GREEN,'speaker')
p.pair([(800,355),(800,500)],ORANGE);label(p,800,448,'eigener Versorgungszweig',ORANGE,17)
p.box(1155,500,400,175,'INMP441 / LOGIK','3,3 V vom ESP32-Board. Kurze Leitungen und 100 nF nahe jedem Modul.',BLUE,'mic')
p.pair([(1355,355),(1355,500)],ORANGE);label(p,1355,448,'3,3 V + GND',ORANGE,17)
p.table(45,740,[350,1140],['Prüfung','So durchführen'],[
('Ohne Module','Netzteilspannung und Polung messen. Auf 5V/VIN ca. 5 V, auf 3V3 ca. 3,3 V. Widerstands-/Durchgangsprüfung nur spannungsfrei.'),
('PC-USB / Netzteil','Vor dem Anstecken eines speisenden PC-USB-Kabels die externe 5-V-Zufuhr abziehen. Zwei 5-V-Quellen nur mit nachgewiesenem Power-OR verbinden.'),
('Leistungsreserve','Mit kleiner Lautstärke beginnen. Beim WLAN-Senden und Sprechen darf kein Brownout auftreten. 12-V-Netzteile niemals direkt an den passiven Breakout anschließen.')],19)
p.para(60,1010,1470,'Zentrale: 5 V zusätzlich für LCD und vorhandenes SD-Modul; 3,3 V für RTC, MCP und die LV-Seite des Pegelwandlers. Es gibt keine Versorgungsleitung zwischen den drei WLAN-Knoten.',18,ORANGE)

# 04 – central topology
p=add('03 · Zentrale verdrahten','Ein ESP32-S3 | zwei getrennte I²C-Busse | separater SPI-Bus für die SD-Karte')
p.parent(50,150,470,480,'ZENTRALE / ESP32-S3','Nur die GPIO-Aufdrucke am gelieferten Board verwenden')
p.box(85,250,400,230,'STEUERUNG','WLAN, SIP/P100, USB-Konfiguration, Zustände und Zeitstempel.',BLUE,'cpu')
p.box(735,155,385,175,'RTC DS3231','3,3 V · Adresse 0x68',ORANGE,'clock')
p.box(1170,155,385,175,'MCP23017','3,3 V · Adresse 0x20',BLUE,'io')
p.line([(520,265),(650,265),(650,370),(1360,370),(1360,330)],BLUE,3)
p.line([(930,370),(930,330)],BLUE,3);label(p,1010,396,'I²C0: SDA 7 / SCL 8',BLUE)
p.box(735,465,820,170,'LCD 2×16 MIT PEGELWANDLER','I²C1: SDA GPIO9 / SCL GPIO10. LCD-Seite 5 V; MCU-Seite 3,3 V.',BLUE,'lcd')
wire(p,520,550,735,550,'I²C1',BLUE)
p.table(50,690,[270,180,1040],['Funktion','GPIO','Anschluss'],[
('RTC + I/O','7 / 8','SDA / SCL an RTC und MCP. Pull-ups nur nach 3,3 V. Zum Start 100 kHz.'),
('LCD über Wandler','9 / 10','LV1 / LV2; HV1 / HV2 weiter nach LCD SDA / SCL. Details auf Blatt 5.'),
('SD-Karte / SPI','14 / 15 / 16 / 17','SCK / MOSI / MISO / CS. CS zusätzlich 10 kΩ nach 3,3 V. SD-VCC nach Tiny-Modultyp.'),
('USB / Reserve','19 / 20','Für natives USB reserviert. Kein Audioshield und kein Modem im WLAN-Aufbau.')],19)
p.para(60,1000,1480,'Boot-/Speicherpins GPIO0/3/45/46 und GPIO35–37 nicht verwenden. GPIO43/44 für Debug-UART frei halten; GPIO38/48 können eine Board-LED belegen. Die aktuelle Zuordnung ist unabhängig vom alten OLED-/Ethernet-Plan.',18)

# 05 – LCD schematic
p=add('04 · Vorhandenes LCD1602 sicher anschließen','ARCELI B0CK1JBMGS | Angebot: 5 V, 0x27 | Zwei I²C-Signale plus Versorgung und GND')
p.parent(45,155,350,400,'ESP32-S3 / 3,3 V')
p.parent(595,155,410,400,'I²C-PEGELWANDLER','bidirektional, Open-Drain geeignet')
p.parent(1205,155,350,400,'LCD-ADAPTER / 5 V')
signals=[('GPIO9', 'LV1','HV1','SDA',270,BLUE),('GPIO10','LV2','HV2','SCL',340,BLUE),('3V3','LV','HV','VCC',410,ORANGE),('GND','GND','GND','GND',480,MUTED)]
for a,b,c,d,yy,col in signals:
    p.text(75,yy+7,a,23,col,True);p.text(620,yy+7,b,22,col,True);p.text(915,yy+7,c,22,col,True);p.text(1470,yy+7,d,22,col,True,'end')
    p.line([(225,yy),(595,yy)],col,3)
    if a not in ['3V3']:p.line([(1005,yy),(1370,yy)],col,3)
    if a in ['GPIO9','GPIO10']:p.line([(700,yy),(900,yy)],col,2,True)
p.line([(1080,410),(1370,410)],ORANGE,3);p.line([(1080,410),(1080,600)],ORANGE,3);p.text(1080,630,'5 V',22,ORANGE,True,'middle')
p.line([(1080,410),(1005,410)],ORANGE,3)
p.text(800,595,'LV-Pull-ups → 3,3 V',19,BLUE,True,'middle');p.text(1300,595,'HV-Pull-ups → 5 V',19,ORANGE,True,'middle')
p.table(45,690,[310,1180],['Schritt','Anschluss / Prüfung'],[
('1 · spannungsfrei','Wandler LV an 3,3 V, HV an 5 V und beide GND an die zentrale Masse. Nicht alle als „Level Converter“ beworbenen Module eignen sich für I²C.'),
('2 · vier LCD-Adern','LCD VCC → 5 V, GND → GND, SDA → HV1, SCL → HV2. MCU GPIO9 → LV1 und GPIO10 → LV2. Zusätzliche Pull-ups nur nach Prüfung des Moduls.'),
('3 · messen / scannen','MCU-seitig SDA/SCL im Ruhezustand ca. 3,3 V, displayseitig ca. 5 V. I²C1 mit 100 kHz scannen; 0x27 erwartet, tatsächlich gefundene Adresse verwenden.'),
('4 · Text anzeigen','HD44780-kompatiblen 16×2-Treiber mit passender PCF8574-Pinbelegung initialisieren. Kontrastpoti langsam einstellen; bei getrennter Adapterplatine zuerst 16-polig passend verlöten.')],18)
p.para(60,1015,1480,'5-V-I²C-Pull-ups gehören hinter den Pegelwandler. Ein direkter Anschluss an ESP32-GPIOs ist für diesen Aufbau nicht vorgesehen. Der zweite Bus verhindert auch eine mögliche Adresskollision mit dem MCP23017.',18,RED)

# 06 – station schematic
p=add('05 · Eine Sprechstelle aufbauen – zweimal identisch','F = Fahrkorb / M = Maschinenraum | gleiche Verdrahtung, unterschiedliche Gerätekennung in der Konfiguration')
p.box(45,160,385,180,'INMP441','VDD = 3,3 V · GND = GND · L/R = GND (linker Slot)',GREEN,'mic')
p.box(610,160,380,495,'ESP32-S3','BCLK = GPIO4<br/>WS = GPIO5<br/>Audio TX = GPIO6<br/>Audio RX = GPIO18<br/><br/>WLAN zur Zentrale',BLUE,'cpu')
p.box(1170,160,385,180,'MAX98357A','VIN = 5 V · GND gemeinsam · GAIN offen. Lautsprecher nur an OUT+ / OUT−.',GREEN,'speaker')
p.line([(430,230),(520,230),(520,390),(610,390)],GREEN,3);label(p,515,370,'SD → GPIO18',GREEN,17)
p.line([(990,390),(1075,390),(1075,230),(1170,230)],GREEN,3);label(p,1080,370,'GPIO6 → DIN',GREEN,17)
p.line([(240,340),(240,440),(610,440)],BLUE,3)
p.line([(1360,340),(1360,440),(990,440)],BLUE,3)
label(p,800,700,'BCLK GPIO4 und WS GPIO5 gemeinsam an beide Audiomodule',BLUE,19)
p.box(45,535,385,230,'RUFTASTER','GPIO16 → Taster → GND.<br/>10 kΩ von GPIO16 nach 3,3 V.<br/>Optional 100 nF nach GND.',BLUE,'button')
p.box(1170,535,385,230,'STATUS-LEDs','Gelb: GPIO17 → 1 kΩ → A.<br/>Grün: GPIO21 → 1 kΩ → A.<br/>Beide Kathoden nach GND.',GREEN,'io')
wire(p,430,635,610,635,'GPIO16',BLUE);wire(p,990,635,1170,635,'17 / 21',GREEN)
p.table(45,825,[350,1140],['Freigabe / Audio','Verbindliche Einstellung im Versuch'],[
('Verstärker SD','GPIO15 über 1 kΩ an SD; SD zusätzlich 1 kΩ nach GND. Am gelieferten Modul messen: Reset/Aus &lt;0,05 V; Ein &gt;1,5 V. Ggf. vorhandenen Pull-up berücksichtigen.'),
('Takt / Daten','I²S: 16 kHz, 32-Bit-Slots, INMP441 mit 24 gültigen Bits passend auf 16-Bit-PCM skalieren. Wiedergabe in beiden Slots gleich. Kleine Lautstärke, dann Echo prüfen.')],19)
p.para(60,1015,1480,'Die Audioleitungen möglichst unter 10–15 cm halten. Mikrofonöffnung frei lassen und Lautsprecher mechanisch entkoppeln. Für verständliches Freisprechen muss die Firmware Echo-Unterdrückung oder zunächst gesteuerten Halbduplex bereitstellen.',18)

# 07 – station point to point
p=add('06 · Sprechstellen: Punkt-für-Punkt-Verdrahtung','Pro Knoten dieselbe Liste abarbeiten | Erst Durchgang prüfen, dann versorgen')
station_rows=[('3V3','INMP441 VDD','3,3 V; 100 nF direkt am Modul'),('GND','INMP441 GND + L/R','linker Mikrofonkanal'),('GPIO4','INMP441 SCK + MAX98357A BCLK','gemeinsamer Bit-Takt'),('GPIO5','INMP441 WS + MAX98357A LRC','gemeinsamer Wort-/Rahmentakt'),('GPIO6','MAX98357A DIN','Audiodaten zum Lautsprecher'),('GPIO18','INMP441 SD','Audiodaten vom Mikrofon'),('GPIO15','1 kΩ → MAX98357A SD','SD zusätzlich 1 kΩ → GND; Einschaltpegel messen'),('5V / GND','MAX98357A VIN / GND','5-V-Sternpunkt, 220–470 µF plus 100 nF'),('OUT+ / OUT−','Lautsprecher + / −','beide Lautsprecheradern nur am Verstärkerausgang'),('GPIO16','Ruftaster → GND','10 kΩ → 3,3 V; optional 100 nF → GND'),('GPIO17 / 21','je 1 kΩ → LED A','gelb / grün; beide LED K → GND')]
p.table(45,145,[230,680,580],['ESP32 / Quelle','Ziel','Hinweis'],station_rows,19)
p.note(930,'<b>Vor dem Einschalten:</b> 5 V und 3,3 V dürfen keine direkte Verbindung haben. Lautsprecher-OUT− ist kein Masseanschluss. Taster mit vier Beinen vorher durchmessen: je zwei Beine können intern dauerhaft verbunden sein.')

# 08 – I/O illustration
p=add('07 · 8 Eingänge und 8 Ausgänge auf dem Experimentierboard','Tischsimulation mit 3,3 V | GPA7 und GPB7 sind ausschließlich als Ausgänge eingeplant')
p.parent(45,150,1510,580,'MCP23017 · VCC = 3,3 V · GND gemeinsam · A0/A1/A2 = GND → 0x20','RESET über 10 kΩ nach 3,3 V · 100 nF an VCC/GND · SDA GPIO7 · SCL GPIO8')
inp=['GPA0','GPA1','GPA2','GPA3','GPA4','GPA5','GPA6','GPB0'];out=['GPA7','GPB1','GPB2','GPB3','GPB4','GPB5','GPB6','GPB7']
for k in range(8):
    xx=130+k*185
    p.text(xx,265,'T'+str(k+1),22,NAVY,True,'middle');p.text(xx,295,inp[k],19,BLUE,True,'middle')
    p.circle(xx,340,4,BLUE,BLUE)
    p.button(xx,397);p.line([(xx+22,397),(xx+50,397),(xx+50,430)],BLUE,2);gnd(p,xx+50,442)
    # actual switch series connection enters left contact
    p.line([(xx,340),(xx-40,340),(xx-40,397),(xx-22,397)],BLUE,2)
    p.line([(xx,340),(xx-55,340),(xx-55,290)],ORANGE,2);resistor(p,xx-55,265,ORANGE,False)
    p.text(xx-55,228,'3V3',13,ORANGE,True,'middle');p.text(xx-72,317,'10k',13,ORANGE)
    p.text(xx,515,'LED'+str(k+1),21,NAVY,True,'middle');p.text(xx,545,out[k],19,GREEN,True,'middle')
    p.line([(xx,558),(xx,580)],GREEN,2);resistor(p,xx,602,GREEN,False);p.line([(xx,626),(xx,638)],GREEN,2);led(p,xx,649);p.line([(xx,659),(xx,680)],GREEN,2);gnd(p,xx,691)
    p.text(xx+15,607,'1k',14,GREEN)
p.table(45,770,[300,1190],['Firmware / Prüfung','Festlegung'],[
('Startzustand','BANK=0: erst OLATA (0x14)=0 und OLATB (0x15)=0, dann IODIRA (0x00)=0x7F und IODIRB (0x01)=0x01. LEDs zunächst aus.'),
('Eingangsbyte','(GPIOA &amp; 0x7F) | ((GPIOB &amp; 1) &lt;&lt; 7). Offen = 0xFF; nur T1 gedrückt = 0xFE; nur T8 gedrückt = 0x7F. Entprellung ca. 20–50 ms vorsehen.'),
('Ausgangsbyte D','OLATA = (D &amp; 1) &lt;&lt; 7; OLATB = D &amp; 0xFE. Lauflicht 1→8 prüfen. Bei 1-kΩ-Vorwiderstand fließen je nach LED etwa 1–2 mA.')],18)
p.para(60,1010,1470,'An dieses Experimentierboard werden keine 12-/24-V-Signale und keine Lasten angeschlossen. Die geschützte 8/8-Feldkarte ist Bestandteil des separaten Serienkonzepts.',18,RED)

# 09 – logger
p=add('08 · Tiny-DLTNG-Bauteile weiterverwenden','SD-Modul und RTC werden auf ESP32-S3 umverdrahtet; ursprüngliche Pico-Pinnummern gelten hier nicht')
p.box(45,155,470,250,'RTC / DS3231','SDA → GPIO7<br/>SCL → GPIO8<br/>VCC → 3,3 V · GND → GND<br/>Adresse 0x68',ORANGE,'clock')
p.box(565,155,470,250,'SD-KARTENMODUL','SCK → GPIO14 · MOSI → GPIO15<br/>MISO → GPIO16 · CS → GPIO17<br/>VCC → 5 V nur bei der dokumentierten Modulvariante.',BLUE,'sd')
p.box(1085,155,470,250,'LOGDATEI','Zeit · Ereignis · Knoten · Eingänge · Ausgänge · P100-Ergebnis · Ursache. Keine WLAN-Schlüssel protokollieren.',GREEN,'shield')
p.table(45,460,[330,1160],['Bauteil / Funktion','Vorbereitung und erwartetes Verhalten'],[
('RTC-Pufferbatterie','CR2032 nicht laden. Vor Einsetzen die Ladebeschaltung des tatsächlich vorhandenen DS3231-Moduls prüfen und ggf. deaktivieren. RTC zuerst per USB setzen, dann Reset-/Netzausfalltest.'),
('SD-Signalpegel','Vorhandenes Tiny-Modul mit Regler/Pegelbeschaltung verwenden; MISO muss ESP32-kompatibel sein. Bei abweichendem Modul erst Schaltung und Ausgangspegel prüfen. Nicht jede „5-V-SD-Platine“ ist gleich.'),
('Karte / Betrieb','SDHC 8–32 GB, FAT32. Mit niedriger SPI-Taktrate beginnen. CS mit 10 kΩ nach 3,3 V. Ereignisse puffern, zusammenhängend schreiben; Karte nur nach sauberem Stop entnehmen.'),
('Zeit fehlt / SD fehlt','Fehler auf LCD/USB melden. Bei ungültiger RTC zusätzliche Boot-ID und monotone Laufzeit speichern. Notrufbearbeitung darf durch defekte oder volle SD nicht blockiert werden.'),
('Beispielspalten','timestamp;boot_id;uptime_ms;node;event;inputs_hex;outputs_hex;p100_state;error. USB-Export ohne gleichzeitigen unkoordinierten Dateisystemzugriff.')],19)
p.note(970,'Quellen im Bestand: Tiny-DLTNG-Dokumente TESTAUFBAU_PICO_H.md und TESTAUFBAU_DEBUG_RTC_USB.md. Der dortige OLED-Aufbau wird für diesen Versuch durch das vorhandene LCD1602 ersetzt.')

# 10 – Wi-Fi
p=add('09 · Firmen-WLAN und PC-Verbindung einrichten','Bestätigt: SSID + gemeinsamer WPA2-Schlüssel | ESP32-S3 benötigt 2,4 GHz')
p.box(45,150,460,210,'DREI WLAN-KNOTEN','Kennungen: ZENTRALE, FAHRKORB, MASCHINENRAUM. Jeweils dieselbe freigegebene SSID konfigurieren.',BLUE,'wifi')
p.box(570,150,460,210,'FIRMENNETZ / ACCESSPOINT','DHCP oder freigegebene feste Adressen. PC darf über LAN oder WLAN angeschlossen sein.',BLUE,'shield')
p.box(1095,150,460,210,'ENTWICKLUNGSRECHNER','PC-IP und SIP-Zielport in der Zentrale hinterlegen. Simulator bindet die freigegebene Netzwerkschnittstelle.',GREEN,'pc')
wire(p,505,255,570,255,'',BLUE);wire(p,1030,255,1095,255,'',BLUE)
p.table(45,420,[330,1160],['Parameter','Konkrete Festlegung für die Inbetriebnahme'],[
('Anmeldung','WPA2-Personal / PSK, SSID und WLAN-Schlüssel lokal über USB hinterlegen. Kein Benutzerkonto und kein Clientzertifikat erforderlich. Schlüssel in der Anleitung und in Logs nicht abdrucken.'),
('Erreichbarkeit','Zwischen den drei Knoten und dem PC muss Verkehr erlaubt sein. Keine blockierende Client-/Gastnetz-Isolation. Bei getrennten VLANs müssen Routing und passende ACL vorhanden sein; gleiche SSID allein genügt nicht.'),
('Adressen','DHCP-Adressen notieren oder durch IT reservieren. Je Knoten IP, MAC, Gerätekennung und Firmwarestand erfassen. Bei DHCP-Wechsel Ziel-PC-Adresse erneut prüfen.'),
('Ports – Planung','Zentrale SIP UDP 5070; PC SIP UDP 5080. RTP: Zentrale UDP 40000–40031; PC UDP 41000–41031. Interner Stationsverkehr: UDP 42000 je Knoten, Gegenstellen über IP unterscheiden.'),
('Freigabe mit IT','Portwerte sind ein vorgeschlagenes Profil, keine bereits implementierten Softwarevorgaben. Firmware, PC-Software und Firewall darauf abstimmen. Freigaben nur für Testgeräte/PC und passende Netzprofile; Firewall nicht pauschal deaktivieren.')],19)
p.note(970,'Für diesen Aufbau ist kein Internet erforderlich. Der Accesspoint stellt das WLAN bereit; SIP und P100 laufen zwischen der Zentrale und dem PC. Es werden hier keine Einstellungen im Firmennetz automatisch verändert.')

# 11 – PC simulator
p=add('10 · P100-Gegenstelle auf dem PC prüfen','Die Gegenstelle muss SIP/RTP und P100 beherrschen – ein reiner Text-/TCP-Simulator reicht für den Audiotest nicht')
nodes=[(45,'RUFTASTER','Fahrkorb oder Maschinenraum',BLUE),(440,'ZENTRALE','SIP-Anruf + P100 über Audio',BLUE),(835,'PC-SIMULATOR','DTMF / Prüfsumme / Quittung',GREEN),(1230,'SPRACHPHASE','Headset am PC',GREEN)]
for xx,t,b,c in nodes:p.box(xx,155,325,200,t,b,c)
for xx in [370,765,1160]:wire(p,xx,255,xx+70,255,'',BLUE)
p.table(45,425,[340,1150],['Prüfbereich','Erwarteter Nachweis'],[
('SIP / Audio zuerst','Direkte SIP-Adresse sip:PC-IP:5080 bei entsprechend konfiguriertem Simulator. G.711 A-law (PCMA), 8 kHz, 20-ms-RTP-Pakete. Interne Stationsdaten 16 kHz mit Filter auf 8 kHz umsetzen.'),
('P100-Töne','Inband-DTMF digital aus empfangenem RTP dekodieren und als RTP zurücksenden. Alle 16 DTMF-Zeichen unterstützen. P100-Töne ohne VAD, Rauschfilter oder Echoeingriff auf dem Signalisierungspfad.'),
('Protokollfunktionen','Kennung, Meldungsart, Datenlänge und Prüfsumme auswerten; Bestätigung und Wiederholungsanforderung nach gewählter P100-Spezifikation. Zeitparameter und optionale Herstellererweiterungen explizit dokumentieren.'),
('Negativtests','Falsche Prüfsumme, fehlende/verspätete Quittung, Wiederholung, Anrufabbruch und Gegenstelle nicht erreichbar. Reaktion am LCD, USB und im SD-Log muss zusammenpassen.'),
('Sprache / Auswahl','Nach Quittung Gegensprechen mit Fahrkorb prüfen, danach Maschinenraum auswählen. Zweite Sprechstelle während laufendem Ruf testen; Rufpriorität und Umschaltung festlegen.')],19)
p.note(970,'Ein Softphone wie MicroSIP eignet sich für den ersten Sprachtest. Die P100-Automatik benötigt zusätzlich eine Protokollanwendung. Ein selbst entwickelter Simulator ersetzt später nicht den Vergleich mit einer unabhängigen echten Notrufleitstelle.')

# 12 – LCD screens
p=add('11 · LCD-Status und USB-Debugging','Geplante Anzeigen mit maximal 16 Zeichen je Zeile | Priorität: Fehler, Ruf, Bereitschaft, Debugseite')
screens=[('Start / Selbsttest','ZENTRALE START','RTC SD IO TEST'),('Bereit','WLAN OK  F:1 M:1','RTC OK SD OK'),('Rufaufbau','RUF FAHRKORB','P100 SENDEN'),('Gegensprechen','P100 OK SPRACHE','FAHRKORB AKTIV'),('Netzwerkfehler','WLAN GETRENNT','RUF NICHT BEREIT'),('Speicherfehler','SD FEHLER','NOTRUF WEITER')]
for k,(title,a,b) in enumerate(screens):
    xx=70+(k%3)*510;yy=155+(k//3)*290
    p.text(xx,yy,title,23,NAVY,True);lcd(p,xx,yy+25,440,a,b)
p.table(45,765,[350,1140],['Bedienung / Diagnose','Planung für die Firmware'],[
('Automatische Seiten','Im Bereitschaftszustand alle 3–5 s zwischen Knotenstatus, IP und Loggerstatus wechseln. Fehler bleibt sichtbar; Rufstatus überschreibt Debugseiten. „Bereit“ erst nach vollständiger Prüfung des Rufpfads.'),
('USB-Konfiguration','Je Knoten Gerätekennung, WLAN-SSID/PSK und Zentralen-IP setzen; Zentrale zusätzlich SIP-PC-IP/Ports, P100-ID, Audiopegel, LCD-Adresse und Logparameter. Einstellungen prüfen und atomar speichern.'),
('USB-Ausgabe','Mit Zeitstempel: Bootgrund, IP, I²C-Funde, SD/RTC, Eingangs-/Ausgangszustände, Paketverlust und P100-Zustand. Passwörter und private Schlüssel niemals ausgeben.')],19)

# 13 – startup
p=add('12 · Inbetriebnahme in kleinen Schritten','Jeden Schritt erst abschließen, wenn das zugehörige Ergebnis erreicht ist')
p.table(45,145,[100,700,690],['Nr.','Aufgabe','Erfolgskriterium'],[
('1','Alle drei ESP32-Boards einzeln per USB flashen; Peripherie zunächst getrennt.','USB-Debugport verfügbar, richtige Board-/Flash-/PSRAM-Konfiguration, keine Reset-Schleife.'),
('2','Spannungen an Breakout und Modulversorgung prüfen.','5 V / 3,3 V korrekt; kein Kurzschluss. PC-USB und externe 5 V nicht gleichzeitig speisend.'),
('3','RTC, MCP und LCD/Wandler nacheinander anschließen.','I²C0: 0x68 + 0x20. I²C1: LCD voraussichtlich 0x27. Lesbarer 16×2-Testtext.'),
('4','SD-Karte und 8/8-Simulation testen.','Datei schreiben/lesen, Uhr läuft weiter; T1–T8 einzeln erkannt; LED1–8 als Lauflicht.'),
('5','Sprechstelle F aufbauen, danach Aufbau identisch als M wiederholen.','Mikrofonaufnahme und leise Wiedergabe; SD-Freigabepegel gemessen; kein Brownout.'),
('6','Drei Knoten am Firmen-WLAN anmelden, PC-IP und Ports setzen.','Alle Knoten erreichbar, bidirektionaler Datenaustausch, Status F:1 / M:1.'),
('7','SIP/RTP-Sprachtest und anschließend P100-Automatik starten.','Anruf an PC, vollständige Quittung, Wechsel in Sprache und sauberes Auflegen.'),
('8','Störungen gezielt im Labor auslösen und Messprotokoll speichern.','WLAN-Trennung, PC-Ausfall, fehlende SD und zweite Rufanforderung erzeugen nachvollziehbare Zustände.')],19)
p.note(975,'Zu protokollieren: Board-/Modulvariante, Verdrahtungsstand, Firmwareversion, PC-Simulatorversion, Testdatum und Ergebnis. Die Anleitung enthält keine vorinstallierte Firmware und keine getestete P100-Software.')

# 14 – sources / fault diagnosis
p=add('13 · Fehler finden und Dokumente zuordnen','Die aktuelle Aufbauplanung ersetzt die historischen OLED-/Ethernet-Pinpläne für diesen WLAN-Versuch')
p.table(45,145,[400,1090],['Symptom','Zuerst prüfen'],[
('LCD leuchtet, kein Text','Kontrastpoti, I²C1-Adressscan, SDA/SCL nicht vertauscht, Adapter-Pinbelegung des LCD-Treibers. Bei getrenntem Backpack 16-polige Lötleiste prüfen.'),
('I²C bleibt hängen','LV/HV richtig versorgt, gemeinsame Masse, keine 5-V-Pull-ups auf der MCU-Seite. Module einzeln zuschalten; Kabellänge reduzieren.'),
('WLAN verbunden, PC stumm','PC-IP, SIP-Port, SDP/RTP-Portbereiche, Firewall-/VLAN-Freigabe und Client-Isolation. Allein eine erfolgreiche WLAN-Anmeldung beweist noch keinen Medienpfad.'),
('Ton stottert / Echo','5-V-Stützung und Resetlog, RSSI/Paketverlust, kurze I²S-Leitungen, I²S-Slotformat, Verstärkerfreigabe. Mikrofon/Lautsprecher trennen und zunächst Halbduplex prüfen.'),
('P100 wird nicht quittiert','Digitalen RTP-/DTMF-Mitschnitt auswerten. Codec PCMA, Zeichen A–D/*/#, Prüfsumme und Timing vergleichen; nicht nur hörbare Töne als Nachweis verwenden.')],19)
p.para(60,790,1460,'<b>Lieferumfang dieses Dokumentpakets:</b> bebilderte Anleitung, vollständige Drahtliste als CSV, Konfigurationsvorlage ohne Geheimnisse und eigenständiges Serienkonzept. Schaltung, Firmware, Simulator und reale Leitstellenkompatibilität sind noch praktisch zu verifizieren.',19)
lab_sources=[('Vorhandenes ARCELI-LCD (5 V, 0x27)','https://www.amazon.de/dp/B0CK1JBMGS'),('ESP32-S3 / WLAN-Sicherheit','https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/wifi-security.html'),('NXP PCF8574 / Logikpegel','https://www.nxp.com/docs/en/data-sheet/PCF8574_PCF8574A.pdf'),('Microchip MCP23017 Rev. D','https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP23017-Data-Sheet-DS20001952.pdf'),('Espressif SIP-Beispiel','https://components.espressif.com/components/espressif/adf_examples/examples/sip_cli'),('2N P100-Beschreibung','https://www.2n.com/pl-PL/faqs/Functionality-of-the-P100-Protocol-in-2N-Lift-Products-kA05x000000XjzICAS')]
p.para(60,925,1470,'<b>Technische Quellen / Stand 12.12.2026:</b><br/>'+' · '.join(link(u,t) for t,u in lab_sources),17)

# 01 – series overview
p=add('Kundenkonzept · modularer Aufzugnotruf','V0.3 | Weiterentwicklung des ESP32-S3-Konzepts V0.2 | Zielbild für die Serienentwicklung',True)
p.box(45,155,370,310,'VERSORGUNG + USV','Überwacht Netz und Akku. Versorgt die Zentrale und beide Sprechstellen auch bei Netzausfall.',ORANGE,'battery')
p.box(515,155,570,310,'ZENTRALE','Steuert den Hilferuf, übermittelt P100 an die Leitstelle, verbindet die Sprache und protokolliert Ereignisse.',BLUE,'cpu')
p.box(1185,155,370,310,'NOTRUFLEITSTELLE','Erhält Anlagenkennung und Meldung. Spricht mit der Person im Fahrkorb oder im Maschinenraum.',PURPLE,'cell')
p.pair([(415,300),(515,300)],ORANGE)
p.line([(1085,300),(1185,300)],PURPLE,4,True);label(p,1135,260,'4G / VoLTE',PURPLE,17)
p.box(45,685,460,255,'SPRECHSTELLE FAHRKORB','Ruftaster, Mikrofon, Lautsprecher und verständliche Statusanzeigen. Option: visuelle Unterstützung.',GREEN,'lift')
p.box(570,685,460,255,'SPRECHSTELLE MASCHINENRAUM','Gegensprechen und Servicekommunikation. Gleiche Elektronik mit passender Bedienfront.',GREEN,'speaker')
p.box(1095,685,460,255,'12/24-V-I/O-ERWEITERUNG','Aufsteckbare Karte: acht geschützte Eingänge und acht überwachte Schaltausgänge.',BLUE,'io')
p.pair([(650,465),(650,565),(275,565),(275,685)],BLUE)
p.pair([(875,465),(875,685)],BLUE)
label(p,295,605,'2 Adern: Daten + Energie',BLUE,19);label(p,855,605,'2 Adern: Daten + Energie',BLUE,19)
p.line([(1040,465),(1040,550),(1325,550),(1325,685)],BLUE,5);label(p,1325,605,'interner Platinenverbinder',BLUE,18)
p.note(985,'<b>Für den Kunden:</b> Pro Sprechstelle genügt ein geeignetes Aderpaar. Notstrom ist fest integriert. Der aktuelle WLAN-Tischaufbau dient der Funktionsentwicklung; das Seriengerät erhält seine eigene Zweidraht- und Mobilfunktechnik.')

# 02 – conductors
p=add('Verkabelung · zwei Adern je Sprechstelle','Zwei getrennte Punkt-zu-Punkt-Verbindungen | Sprache, Steuerdaten und Energie auf demselben Paar',True)
p.parent(45,150,380,480,'ZENTRALE','Zwei geschützte Anschlüsse')
for yy,t in [(260,'PORT 1 / FAHRKORB'),(520,'PORT 2 / MASCHINENRAUM')]:p.block(75,yy-40,280,95,t,['SPoE + 10BASE-T1L'],BLUE)
p.parent(1145,150,410,210,'FAHRKORB-SPRECHSTELLE')
p.parent(1145,410,410,210,'MASCHINENRAUM-SPRECHSTELLE')
for yy,name in [(260,'Kabel F'),(520,'Kabel M')]:
    for dy in [-14,14]:p.line([(355,yy+dy),(1175,yy+dy)],BLUE,3);p.circle(1175,yy+dy,5,'white',BLUE,2)
    label(p,780,yy-55,name+' · genau 2 Betriebsadern',BLUE,22)
    p.para(1200,yy-25,310,'Zweidraht-Empfänger<br/>+ lokale Versorgung',21,BLUE,True)
p.table(45,695,[330,1160],['Verbindung','Adern / Ausführung'],[
('Zentrale ↔ Sprechstelle','Je 2 Betriebsadern in einem für 10BASE-T1L und die mechanische Beanspruchung geeigneten Kabel. Kein zusätzlicher Betriebs-GND. Ein optionaler Schirm wird nach EMV-Konzept an PE angebunden.'),
('Versorgung / Service','Vorhandenes Gebäude-Netzteil → Zentrale: +24 V / 0 V, 2 Adern; PE/Schirm nach Gehäusekonzept. USB-Service: ein USB-Kabel am Gerät, keine zusätzliche Ader im Hängekabel.'),
('I/O vor Ort','8 Eingangsadern + gemeinsamer Feld-0V-Bezug; potentialfreie Kontakte benötigen zusätzlich Feld-Plus. 8 Ausgangsadern + Last-Rückleiter. Kartenversorgung +12/24 V und 0 V separat; Querschnitt nach Summenstrom.'),
('Abgrenzung','Die beiden Sprechstellen niemals parallel auf dasselbe Paar klemmen. Ein einfacher Audio-Zweidrahtbus oder beliebiger Medienwandler erfüllt dieses Daten-/Energiekonzept nicht.')],19)
p.para(60,1015,1470,'Leitungslänge wird erst nach Prüfung des echten Hängekabels, der Steckstellen, Schleifenimpedanz, Störfestigkeit und Leistungsreserve freigegeben. Die konkrete Kabelspezifikation gehört zur Produktfreigabe.',18,BLUE)

# 03 – central detail
p=add('Zentrale · detailliertes Blockdiagramm','Hauptplatine, Notrufverarbeitung und austauschbares Mobilfunkmodul | Eine eigene Produktplatine ersetzt die Labor-Breakouts',True)
p.parent(45,145,1510,760,'ZENTRALE / INDUSTRIEGEHÄUSE','Interne Module sind steckbar bzw. klar elektrisch abgegrenzt; kritische Rufverarbeitung hat Vorrang vor Logging')
p.box(75,225,370,190,'SERVICE + STATUS','USB-Konfiguration und Logexport. Anzeige für Netz, Akku, Leitstelle und beide Sprechstellen.',BLUE,'usb')
p.box(615,225,390,360,'ESP32-S3-STEUERUNG','Notrufzustandsautomat<br/>P100 / SIP und Audio-Routing<br/>Prioritäten / Wiederholungen<br/>Konfiguration / Diagnose<br/>Watchdog-Heartbeat',BLUE,'cpu')
p.box(1175,225,350,190,'LTE / VoLTE','SIM/eSIM, Antenne, Reset und Versorgungsüberwachung. Betreiberfreigabe erforderlich.',PURPLE,'cell')
wire(p,445,320,615,320,'USB / Status',BLUE);wire(p,1005,320,1175,320,'Steuerung',PURPLE)
p.box(1175,470,350,175,'AUDIO-ANBINDUNG','Digitales PCM oder abgestimmter Codec. P100-Töne und Sprache getrennt behandeln.',GREEN,'speaker')
p.line([(1005,530),(1175,530)],GREEN,3);p.line([(1350,470),(1350,415)],GREEN,3)
p.box(75,470,370,175,'LOGGER + UHR','RTC, SD-Ringpuffer, Konfigurationsspeicher und Ereignisspeicher bei SD-Fehler.',ORANGE,'sd')
wire(p,445,530,615,530,'Daten / Zeit',BLUE)
p.box(75,705,370,165,'ZWEIDRAHT-SWITCH','2× 10BASE-T1L. SPI-Hostanbindung und Portdiagnose.',BLUE,'io')
p.box(615,705,390,165,'PORTVERSORGUNG / USV','Zwei getrennt überwachte SPoE-Kanäle. Ausfall eines Ports isoliert behandeln.',ORANGE,'battery')
p.box(1175,705,350,165,'I/O-STECKPLATZ','12/24-V-Feldkarte mit Diagnose und unabhängiger Ausgangsfreigabe.',BLUE,'io')
p.line([(810,585),(810,670),(260,670),(260,705)],BLUE,3)
p.line([(810,670),(1350,670),(1350,705)],BLUE,3)
p.para(65,950,1470,'<b>Bauteilrichtung:</b> ESP32-S3-WROOM-1/-1U in geeigneter Temperatur-/Speichervariante; ADIN2111 als Zweidraht-Switch, LTC4296-1 als PSE. Externer Hardware-Watchdog und getrennte Reset-/Lastschalter für MCU, Modem und Ports. GPIO- und Speicherbedarf vor Schaltplanfreigabe nachweisen.',20)

# 04 – station detail
p=add('Sprechstelle · detailliertes Blockdiagramm','Identische Basis im Fahrkorb und Maschinenraum | Alle Bedien- und Audiokomponenten werden lokal angeschlossen',True)
p.parent(45,145,1510,760,'SPRECHSTELLE / EIGENE PLATINE','Ein Aderpaar versorgt und verbindet die komplette Einheit; mechanischer Aufbau bestimmt die Sprachqualität')
p.box(75,245,325,200,'2-DRAHT-EINGANG','ESD/Überspannung, Kopplung, 10BASE-T1L PHY/MAC und Linkdiagnose.',BLUE,'io')
p.box(75,625,325,210,'SPOE-EMPFÄNGER','SPoE-PD mit Einschaltbegrenzung. Isolierter DC/DC erzeugt lokale 5 V / 3,3 V.',ORANGE,'battery')
p.pair([(235,445),(235,625)],ORANGE);label(p,235,545,'Daten + Energie',ORANGE,19)
p.box(605,245,390,425,'ESP32-S3','Paketpuffer und Audio-I²S<br/>Echo-/Geräuschverarbeitung<br/>Ruf- und Statussteuerung<br/>Watchdog / Selbsttest<br/>Signiertes Update',BLUE,'cpu')
wire(p,400,345,605,345,'SPI / IRQ',BLUE)
p.box(1200,225,325,165,'MIKROFON','Digitales MEMS, akustisch vom Lautsprecher entkoppelt.',GREEN,'mic')
p.box(1200,455,325,165,'LAUTSPRECHER','I²S-Verstärker mit Mute und Pegelbegrenzung.',GREEN,'speaker')
wire(p,1200,310,995,310,'I²S',GREEN);wire(p,995,540,1200,540,'I²S',GREEN)
p.box(605,735,390,145,'TASTER + ANZEIGEN','Ruf, Verbindung und Störung. Robuste Front mit klaren Symbolen.',BLUE,'button')
p.line([(800,670),(800,735)],BLUE,3)
p.box(1200,715,325,165,'KAMERA / TEXT','Separates Modul; Sprache und P100 behalten Vorrang. Optionale Erweiterung.',PURPLE,'camera')
p.line([(995,635),(1090,635),(1090,795),(1200,795)],PURPLE,2.5,True)
p.para(65,950,1470,'<b>Bauteilrichtung:</b> ADIN1110 (SPI-MAC/PHY), LTC9111 (PD) und isolierter 5-V-Wandler nach CN0575, z. B. LT8304. Serien-Mikrofon und Verstärker nach Temperatur, Lebensdauer und Akustik auswählen. Kamera/visuelle Kommunikation benötigt ein eigenes Bandbreiten-, Energie- und Bedienkonzept.',20)

# 05 – IO detail
p=add('I/O-Erweiterung · 8 Eingänge / 8 Ausgänge','12/24-V-Feldanschlüsse | geschützte, steckbare Produktplatine mit Diagnose | Prinzipdarstellung, kein Fertigungsschaltplan',True)
p.parent(45,145,1510,760,'AUFSTECKBARE I/O-BAUGRUPPE','Feldseite elektrisch von der Zentrale getrennt; externe Lastversorgung belastet den Notrufakku nicht')
p.box(75,230,330,210,'HOST / STECKER','Kommunikation, Logikversorgung, Reset, Diagnose und Watchdog-Freigabe.',BLUE,'io')
p.box(575,230,410,210,'LOKALE I/O-STEUERUNG','Register / Entprellung / Status. Sichere Aus-Zustände beim Start und bei Kommunikationsausfall.',BLUE,'cpu')
wire(p,405,335,575,335,'Hostbus',BLUE)
p.box(1155,230,370,210,'8× DIGITALEINGANG','12-/24-V-Schwellwerte, Eingangsfilter, Überspannungsschutz und Kanalstatus.',BLUE,'shield')
wire(p,1155,335,985,335,'DI 1–8',BLUE)
p.box(575,635,410,205,'FELDVERSORGUNG','+12/24 V / FIELD_0V, Verpolschutz, TVS und Absicherung. Feldspannung messen.',ORANGE,'battery')
p.box(1155,635,370,205,'8× AUSGANG','Schaltet Feld-Plus. Strombegrenzung, Übertemperatur und Fehlerdiagnose.',ORANGE,'io')
wire(p,985,735,1155,735,'Feld-Plus',ORANGE)
p.line([(780,440),(780,525),(1340,525),(1340,635)],BLUE,3)
label(p,1000,555,'isolierte Steuerung / Rückmeldung',BLUE,18)
p.box(75,635,330,205,'TRENNGRENZE','FIELD_0V wird nicht mit Zentralen-GND gebrückt. Isolierte Logik-/Diagnosesignale.',PURPLE,'shield')
p.para(65,945,1470,'<b>Schaltungsprinzip:</b> DI → Schutz/R/C → 4× ISO1212 (je 2 Eingänge). DO: 2× TPS4H160-Q1 (je 4 Kanäle), getrennte Hardware-Freigabe. Planungsziel 0,5 A/Kanal, höchstens 2 A gesamt; thermisch und mit induktiven Lasten zu verifizieren. Ausgänge sind Plus schaltend, keine potentialfreien Kontakte.',20)

# 06 – power detail
p=add('Versorgung · USV als fester Systembestandteil','Überwachte Energie für Zentrale, Mobilfunk und beide Sprechstellen | Feldlasten bleiben separat',True)
p.parent(45,145,1510,760,'VERSORGUNGSBAUGRUPPE','Ziel: unterbrechungsfreie Umschaltung, Batterieüberwachung, definierte Abschaltung und automatische Wiederkehr')
p.box(75,225,350,190,'24-V-SELV-EINGANG','Verpolschutz, Sicherung, TVS, Spannungs-/Strommessung und Netzstatus.',ORANGE,'battery')
p.box(625,225,350,190,'POWER-PATH','Entkoppelt Netz und Akku. Hardware-Umschaltung mit Pufferung; unabhängig vom MCU.',ORANGE,'io')
p.box(1175,225,350,190,'VERTEILUNG','Regler für 5 V / 3,3 V und Mobilfunk. Separater SPoE-Wandler.',ORANGE,'cpu')
wire(p,425,320,625,320,'24 V',ORANGE);wire(p,975,320,1175,320,'USV-Bus',ORANGE)
p.box(75,650,350,210,'LADEELEKTRONIK','LiFePO4-Ladeprofil, Temperaturüberwachung, Diagnose. Kandidat: BQ25756.',ORANGE,'battery')
p.box(625,650,350,210,'AKKUPACK','Beispiel: 4S LiFePO4, 12,8 V / 3 Ah. Mit BMS, NTC, Sicherung und Tiefentladeschutz.',ORANGE,'battery')
wire(p,425,755,625,755,'Laden',ORANGE)
p.line([(800,650),(800,415)],ORANGE,4,arrow=True);label(p,800,545,'Akku übernimmt',ORANGE,21)
p.line([(250,415),(250,650)],ORANGE,3,arrow=True);label(p,250,545,'Ladeeingang',ORANGE,19)
p.box(1175,650,350,210,'2× SPOE-PORT','Je Port Überwachung und Abschaltung. Ziel: nominal 55 V / Klasse 13.',ORANGE,'io')
p.line([(1350,415),(1350,650)],ORANGE,4,arrow=True);label(p,1350,545,'Boost + Schutz',ORANGE,19)
p.para(65,950,1470,'<b>Auslegung:</b> Ladecontroller und Power-Path sind getrennte Funktionen. Der Akku muss Mobilfunk-Stromspitzen und beide Sprechstellen tragen. Die I/O-Logik kann gepuffert bleiben, externe I/O-Lasten werden standardmäßig aus der eigenen 12/24-V-Feldversorgung gespeist. Ein 12-V-Haupteingang wäre eine zusätzliche Wandlerausführung.',20)

# 07 – sizing
p=add('Zweidraht und Notstrom · nachvollziehbar auslegen','Die Werte sind Entwicklungsannahmen und Rechenbeispiele; Reichweite und Laufzeit werden am Gesamtgerät gemessen',True)
p.box(45,150,725,255,'WARUM 55-V-SPOE?','Für größere Leitungslängen wird SPoE-Klasse 13 als Basis geplant. Die Sprechstelle wandelt die ankommende Energie auf isolierte lokale 5 V. Die Zweidrahtklemmen sind keine gewöhnlichen 24-V-I/O-Anschlüsse.',BLUE,'io')
p.box(830,150,725,255,'NOTSTROM MIT RESERVE','Planungsziel: mindestens eine Stunde Gesamtbetrieb einschließlich einer Sprachphase von 15 Minuten. Der Nachweis erfolgt mit gealtertem Akku, kalter Umgebung und realen Stromspitzen.',ORANGE,'battery')
p.table(45,455,[390,1100],['Rechenbeispiel','Ergebnis / Konsequenz'],[
('Leitung 200 m / 0,5 mm²','Kupfer bei 20 °C: R-Schleife = 2 × 0,0175 × 200 / 0,5 ≈ 14 Ω, ohne Kontakte/Temperaturzuschlag. Dies ist nur eine Leistungsbetrachtung; die Signalqualität ist zusätzlich zu prüfen.'),
('SPoE-Auswahl','Referenz CN0575: Klasse 12 nominal 24 V, max. 9,5 Ω Schleife; Klasse 13 nominal 55 V, max. 65 Ω Schleife und 7,7 W am PD. Das Beispiel spricht für Klasse 13, garantiert aber keine konkrete Kabellänge.'),
('Verbrauchsannahme','Gesamtsystem: 5 W Bereitschaft, 15 W im Gespräch. 45 min × 5 W + 15 min × 15 W = 7,5 Wh Nutzenergie. Kamera und externe I/O-Lasten sind hierbei nicht enthalten.'),
('Akku-Rechnung','Bei Wirkungsgrad 85 % und nutzbarem Alterungs-/Temperaturfaktor 70 %: 7,5 / (0,85 × 0,70) ≈ 12,6 Wh erforderliche Nennenergie. Beispielpack 12,8 V × 3 Ah = 38,4 Wh.'),
('Prüfung statt Zusage','38,4 Wh × 0,85 × 0,70 / 15 W ≈ 1,52 h bei rechnerisch dauerhaft 15 W. Laufzeit, Kaltstart, Ladezeit, Tiefentladeschwelle und Portanlauf sind am finalen Aufbau nachzuweisen.')],19)
p.note(990,'Die 55-V-Ausführung benötigt ein durchgängiges Schutz-, Isolations- und Berührungskonzept für Versorgung, Steckverbinder und Service. Dimensionierung und Leitungsauswahl werden vor dem Einsatz in einer Aufzugsanlage freigegeben.')

# 08 – features / operating states
p=add('Betrieb · ein klarer Rufablauf und sichtbare Diagnose','P100, Sprache und Überwachung werden als zusammenhängende Funktion entwickelt',True)
for k,(t,b,ic) in enumerate([('1 · Ruf erkannt','Taster wird entprellt. Die Sprechstelle zeigt den Rufstatus.','button'),('2 · Verbindung','Zentrale ruft die freigegebene Leitstelle an und überträgt P100.','cell'),('3 · Hilfe spricht','Nach erfolgreicher Quittung wird die richtige Sprechstelle verbunden.','speaker'),('4 · Überwachung','Ereignisse und Störungen werden gespeichert und gezielt gemeldet.','shield')]):p.box(45+k*385,155,355,260,t,b,BLUE if k<2 else GREEN,ic)
p.table(45,475,[370,1120],['Situation','Geplante Reaktion'],[
('Netzausfall / Akku schwach','USV übernimmt ohne Rufabbruch. Netz- und Akkuzustand erfassen; definierte Wartungsmeldung und kontrollierte Abschaltgrenze.'),
('Sprechstelle fehlt','Link/Heartbeat und Energie pro Port überwachen. Fehler sichtbar melden; funktionierende Sprechstelle weiter betreiben. Neustartversuche begrenzen und protokollieren.'),
('Leitstelle nicht erreichbar','Zeitgesteuerte Wiederholungs-/Ersatzrufstrategie mit konfigurierter Priorität. Fehlende P100-Quittung getrennt von erfolgreichem Sprachverbindungsaufbau behandeln.'),
('SD oder RTC defekt','Notrufpfad bleibt vorrangig. Lokaler Ereignispuffer, Warnung und Export. Ohne gültige Echtzeit Boot-ID/Laufzeit verwenden; Zeitqualität kennzeichnen.'),
('Service / Datenschutz','USB-Konfiguration mit Rollen, Plausibilitätsprüfung und Änderungslog. Signierte Updates, Wiederherstellung und Schutz von Schlüsseln. Audio-/Videomitschnitt nur als ausdrücklich konfigurierbare Zusatzfunktion.')],19)
p.note(1000,'Erweiterbarkeit: zusätzliche Sprechstellen über passende Portbaugruppen, Kamera/Text und weitere I/O-Typen. Speicher, Bandbreite, Stromreserve und Bedienabläufe müssen für jede Ausbaustufe erneut freigegeben werden.')

# 09 – readiness / original provenance
p=add('Weg zur Serie · Entwicklungs- und Freigabeplan','V0.2 bleibt unverändert erhalten | V0.3 beschreibt das Produktziel und die dafür erforderlichen Nachweise',True)
p.table(45,145,[320,1170],['Etappe','Konkretes Ergebnis für die Freigabe'],[
('A · Laborfunktionen','WLAN-Prototyp mit drei ESP32-S3: Audio, USB-Konfiguration, 16×2-Status, Logger, 8/8-Simulation und reproduzierbare P100-Tests.'),
('B · eigene Elektronik','Serien-Schaltplan und Layout für Zentrale, Sprechstelle, I/O und USV. Steckverbinderbelegung, Schutzbeschaltung, Isolation, thermische Auslegung und prüfbare Fertigungsunterlagen.'),
('C · Gesamtsystemtest','P100 gegen unabhängige Leitstelle mit vollständigen Meldungstypen, Timings und Fehlerfällen. LTE/VoLTE mit konkreter SIM und Betreiber; tatsächliches Hängekabel, Akustik und Netzausfall testen.'),
('D · Produktprüfung','Anwendbare Anforderungen und aktuelle Ausgaben u. a. EN 81-28/EN 81-70 sowie EMV EN 12015/12016 fachlich bestimmen. ESD/EFT/Surge, Umwelt, Lebensdauer und Batterie nachweisen; Funk-/Produktkonformität planen.'),
('E · Fertigung / Betrieb','Endprüfung pro Gerät, Seriennummer und Kalibrier-/Prüfprotokoll. Wartungsintervall, Akkutausch, Ersatzteile, sichere Firmwarepflege und Langzeitbeschaffung vertraglich festlegen.')],19)
p.box(45,770,725,240,'BAUTEILE FÜR DIE PRODUKTSTÜCKLISTE','ESP32-S3-WROOM, ADIN2111/ADIN1110, LTC4296-1/LTC9111, LT8304, ISO1212, TPS4H160-Q1, BQ25756. Noch keine freigegebene Serien-Stückliste.',BLUE,'cpu')
p.box(830,770,725,240,'TEMPERATUR UND LIEFERZEIT','Industrievarianten gezielt auswählen: N16R8-Laborboards sind nicht automatisch für +85 °C qualifiziert. Herstellerstatus, Second Source und konkrete Bestellcodes vor Freigabe prüfen.',ORANGE,'clock')
p.para(60,1030,1480,'Referenz: Kundenkonzept_ESP32S3_V02.pdf, 6 Seiten. Aufbau und Funktionen wurden übernommen und um feste USV, geschützte Feld-I/O und einen konkreten Serienpfad weiterentwickelt.',17)

# 10 – sources
p=add('Technische Grundlagen · Auswahl und Herkunft','Herstellerquellen und dokumentierte Annahmen | Abrufstand 12.12.2026',True)
product_sources=[
('Zweidraht / zentrale Datenports','ADI ADIN2111','https://www.analog.com/en/products/adin2111.html'),
('Sprechstelle / Daten und Energie','ADI CN0575: ADIN1110 + LTC9111 + LT8304','https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/cn0575.html'),
('Zentrale / SPoE-Energie','ADI LTC4296-1','https://www.analog.com/en/products/ltc4296-1.html'),
('12/24-V-Eingänge','TI ISO1212; 12-V-Schwellwerte eigens dimensionieren','https://www.ti.com/product/ISO1212'),
('Geschützte Schaltausgänge','TI TPS4H160-Q1','https://www.ti.com/product/TPS4H160-Q1'),
('Laderegler-Kandidat','TI BQ25756','https://www.ti.com/product/BQ25756'),
('MCU / Temperaturvarianten','Espressif ESP32-S3-WROOM-1/-1U Datenblatt','https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf'),
('P100 / Referenzprotokoll','2N P100-Beschreibung','https://www.2n.com/pl-PL/faqs/Functionality-of-the-P100-Protocol-in-2N-Lift-Products-kA05x000000XjzICAS'),
('Vergleichssysteme / Funktionsrahmen','2N Lift8','https://www.2n.com/de-DE/produkte/aufzugssysteme/2n-lift8/'),
('Vergleichssysteme / Aufzugnotruf','Telegärtner Elektronik','https://www.telegaertner-elektronik.de/de/aufzugnotruf')]
p.table(45,145,[460,1030],['Bereich','Direkter Herstellerbezug'],[(a,link(u,b)) for a,b,u in product_sources],19)
p.note(890,'Die Systemgrafiken und Dimensionierungsbeispiele sind eigene Planungszeichnungen. Die genannten ICs sind Kandidaten für eigene Platinen; ihr Vorhandensein in einer Herstellerreferenz ersetzt keine Erprobung des Gesamtprodukts. 5G ist eine spätere Option; die Basis sieht einen nachgewiesenen 4G-/VoLTE-Rufweg vor.')

# Complete wire list (CSV): lab connections only.
wires=[]
def net(node,src,dst,color='Blau',hint=''):wires.append([f'{node}-{sum(1 for r in wires if r[0].startswith(node+"-"))+1:03}',node,src,dst,color,hint])
net('Z','5V-Stern','ESP 5V/VIN','Rot','Externe 5 V vor speisendem PC-USB trennen')
net('Z','5V-Stern','220–470uF plus 100nF → GND','Rot')
for target in ['RTC VCC','MCP VCC','Wandler LV'] :net('Z','ESP 3V3',target,'Orange','3,3 V')
for target in ['LCD VCC','Wandler HV','SD VCC']:net('Z','5V-Stern',target,'Rot','5 V; SD nur bestätigte Modulvariante')
for target in ['ESP GND','RTC GND','MCP GND','Wandler GND','LCD GND','SD GND']:net('Z','GND-Stern',target,'Schwarz')
for target in ['RTC SDA','MCP SDA']:net('Z','GPIO7',target)
for target in ['RTC SCL','MCP SCL']:net('Z','GPIO8',target)
for a,b in [('GPIO9','Wandler LV1'),('GPIO10','Wandler LV2'),('Wandler HV1','LCD SDA'),('Wandler HV2','LCD SCL'),('GPIO14','SD SCK'),('GPIO15','SD MOSI'),('GPIO16','SD MISO'),('GPIO17','SD CS')]:net('Z',a,b)
net('Z','3V3','10k R → SD CS','Orange')
for a in ['A0','A1','A2']:net('Z','MCP '+a,'GND','Schwarz')
net('Z','3V3','10k R → MCP RESET','Orange');net('Z','MCP VCC','100nF → MCP GND','Orange')
for k,(ip,op) in enumerate(zip(inp,out),1):
    net('Z','MCP '+ip,f'T{k} Kontakt 1');net('Z',f'T{k} Kontakt 2','GND','Schwarz');net('Z','3V3','10k R → MCP '+ip,'Orange')
    net('Z','MCP '+op,f'1k R → LED{k} A','Grün');net('Z',f'LED{k} K','GND','Schwarz')
for node in ['F','M']:
    for a,b,col in [('5V-Stern','ESP 5V/VIN','Rot'),('5V-Stern','MAX VIN','Rot'),('ESP 3V3','INMP VDD','Orange'),('GND-Stern','ESP GND','Schwarz'),('GND-Stern','MAX GND','Schwarz'),('GND-Stern','INMP GND','Schwarz'),('GND-Stern','INMP L/R','Schwarz'),('GPIO4','INMP SCK','Blau'),('GPIO4','MAX BCLK','Blau'),('GPIO5','INMP WS','Blau'),('GPIO5','MAX LRC','Blau'),('GPIO6','MAX DIN','Grün'),('GPIO18','INMP SD','Grün'),('GPIO15','1k R → MAX SD','Blau'),('MAX SD','1k R → GND','Schwarz'),('MAX OUT+','Lautsprecher +','Grün'),('MAX OUT−','Lautsprecher −','Grün'),('GPIO16','Ruftaster Kontakt 1','Blau'),('Ruftaster Kontakt 2','GND','Schwarz'),('3V3','10k R → GPIO16','Orange'),('GPIO17','1k R → LED gelb A','Gelb'),('GPIO21','1k R → LED grün A','Grün'),('LED gelb K','GND','Schwarz'),('LED grün K','GND','Schwarz'),('5V-Stern','220–470uF plus 100nF → GND','Rot'),('INMP VDD','100nF → INMP GND','Orange')]:net(node,a,b,col)

# Data files, preservation and exports.
with (LAB/'Verdrahtung_V07.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,delimiter=';');writer.writerow(['Draht-ID','Knoten','Von','Nach','Farbvorschlag','Hinweis']);writer.writerows(wires)
config={'version':'0.7','date':'2026-12-12','status':'Planung; Firmware und Simulator nicht geliefert','wifi':{'mode':'WPA2-Personal','band':'2.4GHz','ssid':'<LOKAL_EINTRAGEN>','psk':'<LOKAL_EINTRAGEN_NICHT_LOGGEN>'},'nodes':{'ZENTRALE':{'ip':'<DHCP>','sip_port':5070,'rtp_ports':[40000,40031],'station_udp':42000},'FAHRKORB':{'ip':'<DHCP>','station_udp':42000},'MASCHINENRAUM':{'ip':'<DHCP>','station_udp':42000}},'pc':{'ip':'<PC_IP>','sip_port':5080,'rtp_ports':[41000,41031]},'display':{'model':'ARCELI LCD1602 B0CK1JBMGS','volts':5,'i2c_bus':1,'sda':9,'scl':10,'expected_address':'0x27','level_shifter':'bidirectional 3.3/5V required'},'i2c0':{'sda':7,'scl':8,'addresses':{'RTC':'0x68','MCP':'0x20'}},'sd':{'sck':14,'mosi':15,'miso':16,'cs':17},'io':{'input_pins':inp,'output_pins':out},'wire_count':len(wires),'sources':lab_sources}
(LAB/'Konfigurationsvorlage_V07.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
(SER/'Entwicklungsstand_V03.json').write_text(json.dumps({'version':'0.3','date':'2026-12-12','status':'Serienziel / Architektur, keine Produktfreigabe','original':str(ORIGINAL),'original_sha256':ORIGINAL_HASH,'changes':['Feste USV','Zweidraht mit Daten und Energie','Geschützte 12/24V 8DI/8DO-Feldkarte','Eigene Industrieplatinen','Serienprüfung und Freigabeplan'],'sources':product_sources},ensure_ascii=False,indent=2),encoding='utf-8')
photo_src=Path('C:/Users/HARZMA~1.EH-/AppData/Local/Temp/browser-use/assets/2d162bab-cb39-476d-8092-521ab9943974/a9e39cb0447e03f2.jpg')
if photo_src.exists():
    (LAB/'bilder').mkdir(exist_ok=True);shutil.copy2(photo_src,LAB/'bilder/LCD1602_ARCELI.jpg')
    lab[1].photos.append((LAB/'bilder/LCD1602_ARCELI.jpg',185,563,220,117))
mic_photo=ROOT/'output/amazon_ethernet_v04/bilder/B0CH2TYXCZ.png'
if mic_photo.exists():
    shutil.copy2(mic_photo,LAB/'bilder/INMP441_ARCELI.png')
    lab[1].photos.append((LAB/'bilder/INMP441_ARCELI.png',735,285,150,110))

def export(folder,name,pages,paper):
    pdf=folder/name;c=canvas.Canvas(str(pdf),pagesize=paper)
    c.setTitle('Bebilderte Aufbauanleitung Firmen-WLAN V0.7' if folder==LAB else 'Kundenkonzept ESP32-S3 Serienentwicklung V0.3')
    c.setAuthor('EH-Systemhaus | Entwicklungsplanung');c.setSubject('12.12.2026 – Zeichnungen und Hardwarekonzept')
    for n,p in enumerate(pages,1):
        c.bookmarkPage('page'+str(n));c.addOutlineEntry(p.title,'page'+str(n),level=0)
        c.saveState();c.scale(paper[0]/W,paper[1]/H);p.draw(c,n,len(pages));c.restoreState();c.showPage()
    c.save();assert len(PdfReader(pdf).pages)==len(pages)
    dest=folder/'seiten';dest.mkdir(exist_ok=True)
    subprocess.run(['pdftoppm','-scale-to','1800','-png',str(pdf),str(dest/'seite')],check=True,capture_output=True)
    imgs=sorted(dest.glob('seite-*.png'));assert len(imgs)==len(pages)
    title='Aufbau im Firmen-WLAN' if folder==LAB else 'Kundenkonzept für die Serienentwicklung'
    css='body{margin:0;background:#edf3f6;color:#15364a;font:17px/1.5 Arial}header{background:#15364a;color:white;padding:28px 5%}main{max-width:1450px;margin:25px auto;padding:0 20px}a{color:#147f9b}.page{background:white;padding:15px;margin:25px 0;border-radius:12px;box-shadow:0 4px 20px #15364a18}.page img{width:100%;height:auto}nav{background:white;padding:20px;border-radius:12px}nav a{margin-right:20px}h2{font-size:21px}@media print{header,nav,h2{display:none}.page{page-break-after:always;padding:0;margin:0;box-shadow:none}}'
    html=f'<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}</style><header><h1>{title}</h1><p>12.12.2026 · Bebilderte Planung mit Vektorzeichnungen</p></header><main><nav><a href="{name}">PDF öffnen / herunterladen</a><a href="../START_V07.html">Dokumentübersicht</a>'
    if folder==LAB:html+='<a href="Verdrahtung_V07.csv">Vollständige Drahtliste</a><a href="Konfigurationsvorlage_V07.json">Konfigurationsvorlage</a>'
    html+='</nav><p>Planungsunterlage. Die Hardware ist noch nicht praktisch abgenommen; Firmware und P100-Simulator sind nicht Bestandteil dieses Pakets.</p>'
    for n,(p,f) in enumerate(zip(pages,imgs),1):html+=f'<section class="page"><h2>{n:02} · {escape(p.title)}</h2><a href="seiten/{f.name}"><img loading="lazy" src="seiten/{f.name}" alt="{escape(p.title)}"></a></section>'
    if folder==LAB and photo_src.exists():html+='<section class="page"><h2>Vorhandenes Display erkennen</h2><img style="max-width:360px" src="bilder/LCD1602_ARCELI.jpg" alt="ARCELI LCD1602 mit I2C-Adapter"><p>Produktabbildung aus dem vom Kunden verlinkten Amazon-Angebot B0CK1JBMGS, nur zur Bauteilzuordnung. Aufbauzeichnungen sind eigene schematische Darstellungen.</p></section>'
    (folder/'Uebersicht.html').write_text(html+'</main></html>',encoding='utf-8')
    for start in range(0,len(imgs),4):
        sheet=Image.new('RGB',(1800,1360),'#D4E1E8');dr=ImageDraw.Draw(sheet)
        for k,f in enumerate(imgs[start:start+4]):
            im=Image.open(f);im.thumbnail((884,625));xx=8+(k%2)*900;yy=30+(k//2)*680;sheet.paste(im,(xx,yy));dr.text((xx,yy-20),f'{folder.name} – {start+k+1}',fill='black')
        sheet.save(REVIEW/f'{folder.name}_{start//4+1:02}.png')
    return pdf

labpdf=export(LAB,'Aufbauanleitung_ESP32S3_FirmenWLAN_V07.pdf',lab,(841.89,595.276))
serpdf=export(SER,'Kundenkonzept_ESP32S3_Serie_V03.pdf',ser,(1190.551,841.89))
assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest()==ORIGINAL_HASH,'Original was modified'
summary=f'''Aktueller Stand 12.12.2026

1. Labor / bebilderte Aufbauanleitung V0.7 ({len(lab)} Seiten A4 quer)
   output/aufbau_firmenwlan_v07/Aufbauanleitung_ESP32S3_FirmenWLAN_V07.pdf
   output/aufbau_firmenwlan_v07/Uebersicht.html
   output/aufbau_firmenwlan_v07/Verdrahtung_V07.csv
   output/aufbau_firmenwlan_v07/Konfigurationsvorlage_V07.json
   Firmen-WLAN WPA2-Personal (SSID + gemeinsamer Schlüssel), vorhandener AP,
   Entwicklungsrechner als P100-Testgegenstelle, drei ESP32-S3, vorhandenes
   ARCELI 5V-LCD1602 über I2C-Pegelwandler, SD/RTC aus Tiny DLTNG,
   acht Taster und acht LEDs über MCP23017 (3,3V-Simulation).

2. Kundenkonzept / Serienentwicklung V0.3 ({len(ser)} Seiten A3 quer)
   output/kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf
   output/kundenkonzept_serie_v03/Uebersicht.html
   Zweidraht inklusive Versorgung, feste USV, 12/24V-8/8-Feldkarte, 4G/VoLTE.
   Eigenständiges Produktziel; noch keine Serienfreigabe oder Konformitätszusage.

Original V0.2 unverändert:
   output/kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf
   SHA256: {ORIGINAL_HASH}

Firmware und lauffähiger SIP/RTP-P100-Simulator werden nicht mitgeliefert.
Die Pläne wurden grafisch und auf Konsistenz geprüft, nicht am Gerät erprobt.
Historische Verdrahtungspläne gelten nicht zusätzlich zur aktuellen V0.7.
'''
(ROOT/'START_HIER.txt').write_text(summary,encoding='utf-8')
index='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Notrufsystem – aktueller Dokumentstand</title><style>body{font:18px/1.6 Arial;color:#15364a;max-width:1000px;margin:50px auto;padding:20px;background:#edf4f7}article{background:white;border-left:7px solid #147f9b;padding:25px;margin:25px 0;border-radius:12px}a{color:#147f9b}img{width:100%;border:1px solid #c9d8df}small{color:#58727e}</style><h1>ESP32-S3 · Aufbau und Produktkonzept</h1><p>Stand 12.12.2026. Zwei getrennte Unterlagen für Laboraufbau und Serienentwicklung.</p><article><h2>Bebilderte Aufbauanleitung V0.7</h2><p>Firmen-WLAN mit WPA2-Schlüssel, drei ESP32-S3, P100-PC-Gegenstelle und vorhandenes LCD1602.</p><p><a href="aufbau_firmenwlan_v07/Aufbauanleitung_ESP32S3_FirmenWLAN_V07.pdf">PDF · 14 Seiten A4 quer</a> · <a href="aufbau_firmenwlan_v07/Uebersicht.html">Bildseiten öffnen</a> · <a href="aufbau_firmenwlan_v07/Verdrahtung_V07.csv">Drahtliste</a></p><img src="aufbau_firmenwlan_v07/seiten/seite-01.png" alt="WLAN-Systemübersicht"></article><article><h2>Kundenkonzept für die Serie V0.3</h2><p>Zweidraht mit Energie, feste USV und geschützte 12/24-V-8/8-Erweiterung.</p><p><a href="kundenkonzept_serie_v03/Kundenkonzept_ESP32S3_Serie_V03.pdf">PDF · 10 Seiten A3 quer</a> · <a href="kundenkonzept_serie_v03/Uebersicht.html">Bildseiten öffnen</a></p><img src="kundenkonzept_serie_v03/seiten/seite-01.png" alt="Produkt-Systemübersicht"></article><p><a href="kundenkonzept_esp32s3_v02/Kundenkonzept_ESP32S3_V02.pdf">Unverändertes Original V0.2</a></p><small>Entwicklungsplanung, keine betriebsfertige Notrufanlage. Firmware und SIP/RTP-P100-Simulator nicht enthalten. Keine Netzwerkeinstellungen oder Bestellungen vorgenommen.</small></html>'''
(ROOT/'output/START_V07.html').write_text(index,encoding='utf-8')
with zipfile.ZipFile(ROOT/'output/Aufbau_und_Kundenkonzept_V07.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('START_HIER.txt',summary)
    z.write(ROOT/'output/START_V07.html','output/START_V07.html')
    for folder in [LAB,SER]:
        for f in folder.rglob('*'):
            if f.is_file():z.write(f,str(f.relative_to(ROOT)))
    z.write(ORIGINAL,str(ORIGINAL.relative_to(ROOT)))
    z.write(Path(__file__),'tools/build_illustrated_v07.py')
print(json.dumps({'lab_pages':len(lab),'product_pages':len(ser),'wires':len(wires),'original_sha256':ORIGINAL_HASH,'lab_pdf':str(labpdf),'product_pdf':str(serpdf)},ensure_ascii=False))
