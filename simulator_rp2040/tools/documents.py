"""Create the German manual, functional wiring artwork and actual firmware UI previews."""
from pathlib import Path
from pypdf import PdfReader
from html import escape
import subprocess,json,shutil,textwrap
from PIL import Image,ImageDraw,ImageFont,ImageOps
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image as RLImage,Preformatted
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_v01';OUT.mkdir(exist_ok=True,parents=True)
TMP=ROOT.parent/'tmp/aufzugssimulator';TMP.mkdir(exist_ok=True,parents=True)
NAVY='#17374B';TEAL='#087F89';PALE='#EEF5F7';GRAY='#546975';GOLD='#C67C29';RED='#BD4553'
pdfmetrics.registerFont(TTFont('Sim','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('SimBold','C:/Windows/Fonts/arialbd.ttf'))
pdfmetrics.registerFontFamily('Sim',normal='Sim',bold='SimBold',italic='Sim',boldItalic='SimBold')
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);BOLD=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',27)
STATES=['START','BEREIT','TUER ZU','VERRIEGELN','ANFAHREN','FAHRT','BREMSEN','BUENDIG','TUER AUF','OFFEN','LICHTSCHRANKE','UEBERLAST','NOTHALT','NETZAUSFALL','BEFREIUNG','BRANDFAHRT','INSPEKTION','WARTUNG','TUERFEHLER','SICHERHEIT']

# Native 64x128 captures are produced by tests/core_tests.cpp, never redrawn here.
screens=OUT/'display';screens.mkdir(exist_ok=True)
for p in OUT.glob('screen_*.pbm'):
 im=ImageOps.invert(Image.open(p).convert('RGB'));im.save(screens/(p.stem+'.png'));im.resize((384,768),Image.Resampling.NEAREST).save(screens/(p.stem+'_6x.png'))
gallery=Image.new('RGB',(1740,2670),'#EDF4F7');g=ImageDraw.Draw(gallery)
g.text((40,26),'OLED: Ausgabe des echten Firmware-Bildpuffers',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',35),fill=NAVY)
g.text((40,77),'64 x 128 Pixel, Hochformat | Software-Vorschau, keine Hardwareaufnahme',font=FONT,fill=GRAY)
for i in range(20):
 x=40+(i%4)*425;y=135+(i//4)*505
 g.rounded_rectangle((x,y,x+400,y+485),radius=15,fill='white')
 g.text((x+15,y+15),f'{i:02d}  {STATES[i]}',font=BOLD,fill=NAVY)
 gallery.paste(Image.open(screens/f'screen_{i}.png').resize((192,384),Image.Resampling.NEAREST),(x+104,y+65))
gallery.save(OUT/'Displayuebersicht.png')
preview=Image.new('RGB',(1500,665),'#EDF4F7');pd=ImageDraw.Draw(preview)
pd.text((25,15),'Hochformat: Türen und Last im virtuellen Fahrkorb',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',32),fill=NAVY)
captions=['Tür zu / leer','Tür halb / 25%','Tür auf / 50%','Volllast / 100%','Überlast / 115%']
for i,label in enumerate(captions):
 x=20+i*298;pd.text((x,72),label,font=FONT,fill=NAVY)
 pic=ImageOps.invert(Image.open(OUT/f'preview_{i}.pbm').convert('RGB'))
 preview.paste(pic.resize((256,512),Image.Resampling.NEAREST),(x,110))
pd.text((25,637),'Vergleichsansichten aus dem Firmware-Renderer, keine Hardwareaufnahme.',font=FONT,fill=GRAY)
preview.save(OUT/'Hochformat_Tuer_Last.png')
menu_preview=Image.new('RGB',(760,510),'#EDF4F7');mp=ImageDraw.Draw(menu_preview)
mp.text((20,15),'Tastermenü: Starten, Beenden, Pause',font=BOLD,fill=NAVY)
for i,(name,label) in enumerate([('screen_menue_start','Startbereit'),('screen_menue_ende','Simulation läuft'),('screen_menue_pause','Pause / Weiter')]):
 x=25+i*245;mp.text((x,65),label,font=FONT,fill=NAVY)
 menu_preview.paste(Image.open(screens/(name+'.png')).resize((192,384),Image.Resampling.NEAREST),(x,105))
menu_preview.save(OUT/'Menue_Start_Stop.png')
frames=[]
for path in sorted((OUT/'display_frames').glob('anim_*.pbm'),key=lambda p:int(p.stem.split('_')[1])):
 frames.append(ImageOps.invert(Image.open(path).convert('RGB')).resize((256,512),Image.Resampling.NEAREST))
if frames:frames[0].save(OUT/'Displayablauf_Hochformat.gif',save_all=True,append_images=frames[1:],duration=200,loop=0,disposal=2)

class Drawing:
 def __init__(self,w=1800,h=1250):self.w=w;self.h=h;self.ops=[]
 def rect(self,x,y,w,h,fill='white',stroke=NAVY,r=12):self.ops.append(('r',x,y,w,h,fill,stroke,r))
 def text(self,x,y,t,size=23,col=NAVY,bold=False):self.ops.append(('t',x,y,t,size,col,bold))
 def line(self,pts,col=TEAL,width=4):self.ops.append(('l',pts,col,width))
 def box(self,x,y,w,h,title,sub,fill=PALE):
  self.rect(x,y,w,h,fill);self.text(x+20,y+35,title,27,bold=True)
  for i,t in enumerate(sub):self.text(x+20,y+70+i*30,t,21,GRAY)
 def export(self,stem):
  svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">','<rect width="100%" height="100%" fill="white"/>']
  c=canvas.Canvas(str(OUT/(stem+'.pdf')),pagesize=(self.w*.5,self.h*.5));c.scale(.5,.5)
  for op in self.ops:
   if op[0]=='r':
    _,x,y,w,h,f,s,r=op;svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="2"/>');c.setFillColor(HexColor(f));c.setStrokeColor(HexColor(s));c.setLineWidth(2);c.roundRect(x,self.h-y-h,w,h,r,fill=1,stroke=1)
   elif op[0]=='t':
    _,x,y,t,s,col,b=op;svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{s}" font-weight="{700 if b else 400}" fill="{col}">{escape(t)}</text>');c.setFillColor(HexColor(col));c.setFont('SimBold' if b else 'Sim',s);c.drawString(x,self.h-y,t)
   else:
    _,pts,col,w=op;svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>');c.setStrokeColor(HexColor(col));c.setLineWidth(w);p=c.beginPath();p.moveTo(pts[0][0],self.h-pts[0][1]);[p.lineTo(x,self.h-y) for x,y in pts[1:]];c.drawPath(p)
  svg.append('</svg>');(OUT/(stem+'.svg')).write_text('\n'.join(svg),encoding='utf-8');c.showPage();c.save()
  subprocess.run(['pdftoppm','-singlefile','-scale-to','1800','-png',str(OUT/(stem+'.pdf')),str(OUT/stem)],check=True,capture_output=True)

d=Drawing();d.text(45,55,'Fünf Haltestellen. Ein vorhandener Tiny-Aufbau.',39,bold=True)
d.text(45,98,'Pico H / RP2040 + Pico-To-HAT + SH1107 + DS3231 + microSD | Funktionszeichnung V1.2',24,GRAY)
d.line([(45,120),(1755,120)],'#C3D4DB',2)
d.box(640,145,440,92,'USB: PC oder Powerbank',['Nur Pico-Micro-USB verwenden.'])
d.line([(860,237),(860,275)],'#8E97A0',10)
d.rect(550,275,675,640,'#253642','#C2A065',24);d.text(577,315,'Pico-To-HAT / vorhandener Breakout',27,'#F1DDA6',True)
d.rect(760,345,165,490,'#1A8062','#87C8A7',9);d.rect(799,340,86,40,'#CDD4D8','#758894',4)
d.text(783,415,'Pico H',25,'white',True);d.text(780,450,'RP2040',23,'white');d.rect(799,500,88,88,'#18232C','#A5B6C0',2)
d.text(774,649,'D1 bleibt',21,'white');d.text(774,679,'bestückt',21,'white');d.text(778,800,'2 MB Flash',19,'white')
d.rect(962,345,230,490,'#198F9A','#B3DBDF',10);d.text(980,385,'Pico-OLED-1.3',25,'white',True)
d.rect(983,413,187,269,'#080F17','#AABAC4',5);d.text(1000,475,'SH1107',27,'#D6F6FB',True);d.text(995,520,'64 x 128',23,'#D6F6FB');d.text(998,559,'SPI1',23,'#D6F6FB');d.text(995,623,'Hochformat',22,'#D6F6FB')
for x,label in [(994,'KEY0'),(1091,'KEY1')]:
 d.rect(x,713,65,56,'#DCE2DF','#8DA3A7',8);d.text(x+3,790,label,19,'white')
d.text(575,869,'Links: HAT-Leiste | Mitte: Pico | Rechts: OLED',21,'#D8E9EF')
# Functional interface contacts explicitly carry physical HAT numbers.
ports=[('SD SPI0', '#62BCC3', 380),('RTC I2C1','#ECC276',565),('I2C0 0x42','#BC9DE8',745)]
for label,col,y in ports:
 d.rect(568,y,173,100,'#354F60',col,6);d.text(581,y+27,label,22,col,True)
 if label=='SD SPI0':d.text(580,y+58,'HAT 33 / 36',18,'white');d.text(580,y+84,'12 / 35',18,'white')
 elif label=='RTC I2C1':d.text(580,y+58,'HAT 31 / 26',18,'white');d.text(580,y+84,'SDA / SCL',18,'white')
 else:d.text(580,y+58,'HAT 8 / 10',18,'white');d.text(580,y+84,'GP4 / GP5',18,'white')
d.box(45,285,365,286,'microSD-Modul',['Vorhandene 5-V-Variante','VCC: HAT2 / Pico40','GND: HAT6 / Pico38','CS13 / MISO16','SCK18 / MOSI19'])
d.rect(65,506,75,47,'#D7DFE3','#8AA1AF',3);d.text(166,539,'FAT32 / SDHC',23,TEAL,True)
d.line([(410,425),(480,425),(480,430),(568,430)],TEAL,7)
d.text(425,399,'SPI0',21,TEAL,True)
d.box(45,665,365,235,'RTC DS3231',['0x68 / 100 kHz / UTC','VCC: HAT1 / Pico36','GND: HAT6 / Pico38','SDA6 / SCL7','Batterie und Pull-ups prüfen'])
d.line([(410,731),(505,731),(505,615),(568,615)],GOLD,7)
d.text(424,705,'I2C1',21,GOLD,True)
d.box(1320,345,430,344,'Später: Notruf-Datenlogger',['Master auf eigenem I2C-Bus','SDA: GP4 / Pico6 / HAT8','SCL: GP5 / Pico7 / HAT10','GND: gemeinsame Masse','Je 4,7 kOhm nach 3,3 V','100 kHz, kurze Leitungen','Keine 5-V-Pull-ups verwenden'])
d.line([(741,795),(750,795),(750,942),(1270,942),(1270,527),(1320,527)],'#8360B0',6)
d.text(1320,748,'Noch keine Verbindung zur',24,GRAY);d.text(1320,782,'produktiven Notrufanlage.',24,GRAY)
d.text(1320,836,'32 Byte Status + CRC-8',24,'#8360B0',True);d.text(1320,875,'10 Abfragen/s vorgesehen',23,GRAY)
d.box(45,997,1710,204,'Vor dem Einschalten',['1  Nur eine USB-Stromquelle. Zusatz-USB am Pico-To-HAT frei lassen. Keine Versorgung der zwei Geräte parallel schalten.',
'2  SD nur bei bestätigtem 5-V-Modul an VBUS. RTC/OLED/I2C bleiben 3,3 V. 100 nF + 10-47 µF am SD-Modul.',
'3  Netze und Pinarten unterscheiden: GP = GPIO, Pico = physischer Pico-Pin, HAT = physischer linker Adapter-Pin.',
'4  Leitungsendpunkte sind funktional gruppiert. Modul-Pinreihenfolge und Durchgang am echten Aufbau prüfen.'])
d.text(45,1230,'Symbolische Ansicht, kein Foto und kein maßstäblicher Bestückungsplan. MAX3232, Leser und Zusatzmodule sind für diesen Simulator nicht nötig.',18,GRAY)
d.export('Testaufbau')

styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodySim',fontName='Sim',fontSize=9.4,leading=13.7,textColor=HexColor(NAVY),spaceAfter=8))
styles.add(ParagraphStyle(name='TitleSim',fontName='SimBold',fontSize=27,leading=31,textColor=HexColor(NAVY),spaceAfter=15))
styles.add(ParagraphStyle(name='HeadSim',fontName='SimBold',fontSize=16,leading=20,textColor=HexColor(TEAL),spaceAfter=10))
styles.add(ParagraphStyle(name='SmallSim',fontName='Sim',fontSize=8,leading=11,textColor=HexColor(NAVY)))
story=[];md=[];html=[]
def section(title,sub=None):
 if story:story.append(PageBreak());md.append('\n---\n')
 story.append(Paragraph(escape(title),styles['TitleSim']));md.append('# '+title);html.append('<section><h1>'+escape(title)+'</h1>')
 if sub:p(sub)
def p(t):story.append(Paragraph(escape(t),styles['BodySim']));md.append(t+'\n');html.append('<p>'+escape(t)+'</p>')
def h(t):story.append(Spacer(1,7));story.append(Paragraph(escape(t),styles['HeadSim']));md.append('## '+t);html.append('<h2>'+escape(t)+'</h2>')
def code(t):story.append(Preformatted(t,ParagraphStyle(name='mono',fontName='Courier',fontSize=8,leading=11,backColor=HexColor(PALE),borderPadding=6,spaceAfter=12)));md.append('```text\n'+t+'\n```');html.append('<pre>'+escape(t)+'</pre>')
def image(name,w=495):
 im=Image.open(OUT/name);story.append(RLImage(str(OUT/name),width=w,height=w*im.height/im.width));story.append(Spacer(1,10));md.append(f'![{name}]({name})');html.append(f'<img src="{name}" alt="{name}">')
def table(headers,rows,widths,padding=6):
 data=[[Paragraph(escape(str(s)),styles['SmallSim']) for s in r] for r in [headers]+rows]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#DDEEF1')),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#F4F8FA'),HexColor('#FFFFFF')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),padding),('BOTTOMPADDING',(0,0),(-1,-1),padding),('LINEBELOW',(0,0),(-1,0),.7,HexColor(TEAL))]));story.append(t);story.append(Spacer(1,10))
 md.append('| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows))
 html.append('<table><thead><tr>'+''.join('<th>'+escape(str(s))+'</th>' for s in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(s))+'</td>' for s in r)+'</tr>' for r in rows)+'</tbody></table>')

section('Aufzugssimulator RP2040','Benutzerhandbuch V1.2 | 12. Dezember 2026 | Tiny-DLTNG-Testhardware')
p('Ein autonomer Laboraufzug mit EG und vier Obergeschossen. Nach STARTEN im Tastermenü erzeugt die Firmware fortlaufend Rufe, fährt die Haltestellen an, betätigt Türen und speichert Zustände auf der SD. Der PC ist für den Dauerbetrieb nicht erforderlich.')
image('Testaufbau.png',495)
table(['Lieferung','Datei / Verwendung'],[
['Firmware','aufzug_sim_rp2040.uf2 - per BOOTSEL auf Pico H kopieren'],
['Aufbau','Testaufbau.pdf / .svg / .png - bildhafter Funktionsplan'],
['Anzeige','Displayuebersicht.png + display/ - Firmware-Bildpuffer'],
['Dokumentation','Benutzerhandbuch.pdf / .html / .md; I2C-Protokoll im Handbuch'],
['Nachweise','Testbericht.json, Buildnachweis.json und Beispiellog.csv'],
['Quellen','Quellcode/ - Firmware, Hosttests, Empfängerbeispiel und Werkzeuge']], [95,400])
p('Entwicklungsstand: Firmware gebaut und auf dem PC geprüft. Der reale Aufbau mit RP2040, OLED, RTC, SD und I2C-Gegenstelle ist noch abzunehmen. Ein Laborzustand wie NETZAUSFALL ist ein simuliertes Signal; die USB-Versorgung bleibt dabei eingeschaltet.')

section('Hardware vorbereiten')
table(['Menge','Bauteil','Hinweis'],[
['1','Raspberry Pi Pico H, RP2040, 2 MB','Vorhandenes Tiny-Board, D1 bleibt bestückt. Kein Pico 2.'],
['1','Waveshare Pico-To-HAT','Vorhandener Adapter / Breakout.'],
['1','Waveshare Pico-OLED-1.3','SH1107, SPI-Werkseinstellung, zwei Taster.'],
['1','DS3231-Modul mit Batterie','0x68, 3,3 V, vorhandene Tiny-RTC.'],
['1','microSD-SPI-Modul','Nur die bestätigte 5-V-Modulvariante mit Regler/Puffer an VBUS.'],
['1','microSDHC, 8-32 GB','FAT32, keine automatische Formatierung.'],
['1','USB-Datenkabel / Powerbank','Micro-USB direkt am Pico.'],
['nach Bedarf','Jumper, 100 nF + 10-47 µF','Kurze Leitungen, am SD-Modul entkoppeln.'],
['später','2 x 4,7 kOhm','I2C0-Pull-ups nach 3,3 V; bereits vorhandene berücksichtigen.']], [38,198,259])
h('Versorgung')
p('Pico-Micro-USB versorgt die Baugruppe. Am Pico-To-HAT keinen zusätzlichen USB-Stromeingang anschließen. Zwischen PC und Powerbank umstecken. An GPIO und 3V3 niemals 5 V anlegen. OLED und RTC aus 3V3 versorgen; nur das bekannte 5-V-SD-Modul erhält VBUS.')
p('Vor dem Einsetzen der SD den Modul-Reglerausgang prüfen: etwa 3,3 V. MISO und alle I2C-Leitungen dürfen am Pico höchstens 3,3-V-Logik führen. Bei einem anderen SD-Modul dessen Versorgung gesondert klären.')
p('Bei RTC-Modulen mit Ladeschaltung darf eine CR2032 nicht geladen werden. Die bereits im Tiny-Aufbau geprüfte Batterie-/Ladebeschaltung übernehmen. Ohne gültige RTC läuft die Simulation weiter; UTC wird als unbekannt markiert.')
h('Abgrenzung zum Tiny-Downloader')
p('Die neue UF2 ist eigenständig und ersetzt das derzeitige Tiny-Programm auf dem verwendeten Pico. Tiny-SD-Daten vorher sichern; am besten eine eigene Simulator-SD benutzen. Die Firmware bietet USB-CDC, keinen USB-Datenträger. MAX3232 und Smartcard-/RFID-Module werden nicht benötigt und für diesen Test abgesteckt.')

section('Verdrahtung: drei Pinarten')
p('GP ist die GPIO-Nummer. Pico-Pin meint den physischen Pin am Pico. HAT-Pin meint den physischen Kontakt der linken 40-poligen Leiste des Pico-To-HAT. Diese Zahlen sind nicht austauschbar. Spannungsfrei verbinden und Durchgang prüfen.')
wiring=[['SD VCC','VBUS','40','2 (oder 4)','Nur bestätigtes 5-V-Modul'],['SD GND','GND','38','6','Gemeinsame Masse'],['SD CS','GP13','17','33','Nicht GP17: dort liegt KEY1'],['SD MISO / DO','GP16','21','36','SPI0 RX'],['SD SCK / CLK','GP18','24','12','SPI0, Betrieb 1 MHz'],['SD MOSI / DI','GP19','25','35','SPI0 TX'],['RTC VCC','3V3 OUT','36','1 (oder 17)','3,3 V'],['RTC GND','GND','38','6','Gemeinsame Masse'],['RTC SDA','GP6','9','31','I2C1, 100 kHz'],['RTC SCL','GP7','10','26','I2C1, 0x68'],['OLED DC / CS','GP8 / GP9','11 / 12','24 / 32','Gestecktes Modul'],['OLED SCK / MOSI','GP10 / GP11','14 / 15','23 / 19','SPI1, 2 MHz'],['OLED RESET','GP12','16','21','Gestecktes Modul'],['KEY0 / KEY1','GP15 / GP17','20 / 22','29 / 11','Aktiv LOW, interne Pull-ups'],['Später I2C SDA','GP4','6','8','Simulator ist Slave 0x42'],['Später I2C SCL','GP5','7','10','Gegenstelle ist Master'],['Später I2C GND','GND','38','6','Nur Masse gemeinsam']]
table(['Verbindung','Pico-Netz','Pico','HAT','Bedeutung'],wiring,[103,88,43,60,201])
p('OLED-Versorgung über die gesteckte Leiste: Pico36 = 3V3, Pico38 = GND. Die OLED-Kontakte müssen nicht zusätzlich verdrahtet werden. Die Tabelle nennt HAT-Abgriffe auch für interne OLED-Netze nur zur Zuordnung.')
p('I2C0 später möglichst unter 30 cm, gemeinsame Masse und Pull-ups ausschließlich nach 3,3 V. Nicht zwei Reglerausgänge verbinden. Ein bereits belegter RTC-Bus des Notrufsystems ist für diese Verbindung nicht automatisch geeignet; Master-Pins und Adresskonflikte im Zielprojekt prüfen.')

section('In zehn Minuten in Betrieb')
for t in [
'1. Aktuelle Tiny-UF2 und benötigte SD-Daten sichern. Den Simulator auf einem separaten Test-Pico oder mit rückspielbarer Tiny-Firmware betreiben.',
'2. Module spannungsfrei nach dem Plan verbinden. 5V/3V3, SD-CS und die verschiedenen Pinarten gegenprüfen. Die SD am PC als FAT32 vorbereiten; die Firmware formatiert keine Karte.',
'3. BOOTSEL am Pico gedrückt halten, Pico-Micro-USB mit dem PC verbinden und BOOTSEL loslassen. Auf RPI-RP2 ausschließlich aufzug_sim_rp2040.uf2 kopieren.',
'4. Nach dem Neustart erscheint das Menü mit STOPP und STARTEN. KEY1 kurz drücken und loslassen: Die Simulation startet. Die Initialphase dauert zwei Sekunden. Der erste Zufallsruf folgt frühestens nach acht aktiven Sekunden; weitere Rufintervalle liegen zwischen 8 und 25 Sekunden.',
'5. KEY0 öffnet das Menü. ANZEIGE mit KEY0 anwählen und KEY1 bestätigen: Die Statusseiten wechseln zyklisch Fahrt -> Rufe -> Diagnose. Bis zur Diagnose wiederholen; dort RTC OK und SD AKTIV prüfen. Die Anzeige verwendet jetzt das Hochformat 64 x 128; UTC muss oben links stehen.',
'6. Bei unbekannter UTC die Uhr über USB stellen. Im Python-Werkzeug zuerst den COM-Port auflisten, dann die PC-UTC übernehmen. Andere Programme schließen, die denselben COM-Port öffnen.',
'7. Über Menü ANZEIGE zur Fahransicht zurückschalten. Mindestens eine Auf- und eine Abfahrt beobachten. Auf der SD erscheinen L0000001.CSV, L0000002.CSV usw.; jede Sitzung erhält eine neue Datei.',
'8. Für autonomen Betrieb die PC-Verbindung gegen eine Powerbank mit dauerhaftem Ausgang tauschen. Der PC stellt ausschließlich über USB die Zeit; im Dauerbetrieb liefert die DS3231 die Uhr.',
'9. Zum Auslesen KEY1 mindestens 1,5 Sekunden halten, loslassen und auf SD FREI warten. Erst dann Versorgung trennen und Karte im PC lesen.',
'10. Die physische Abnahme am Ende des Handbuchs durchführen, bevor der Simulator mit einer I2C-Gegenstelle verbunden wird.']:p(t)
code('python -m pip install pyserial\npython Quellcode/tools/console.py --list\npython Quellcode/tools/console.py --port COM8 --set-time\npython Quellcode/tools/console.py --port COM8 --command STATUS')
p('COM8 ist ein Beispiel. USB-CDC arbeitet mit Zeilenbefehlen; ein Terminal mit 115200 Baud, 8N1 und CR/LF ist ebenfalls nutzbar. Es gibt keine automatische Zeitübernahme durch bloßes Einstecken.')

section('Starten und beenden')
image('Menue_Start_Stop.png',450)
p('Nach dem Einschalten bleibt die Simulation gestoppt. KEY0 bewegt den Auswahlpfeil, KEY1 bestätigt beim Loslassen. STARTEN beginnt einen neuen Lauf in der gewählten Betriebsart. Das Menü schließt und die Fahransicht erscheint.')
p('Während des Laufs öffnet KEY0 das Menü wieder. Der erste Eintrag lautet jetzt BEENDEN. KEY1 beendet den Lauf, setzt den virtuellen Fahrkorb ins EG zurück und zeigt wieder STARTEN. Simulationszeit, Rufliste, Last, Fehler und Fahrtenzähler werden dabei zurückgesetzt; die Ereignissequenz bleibt fortlaufend.')
p('PAUSE hält dagegen den aktuellen Ablauf zum Fortsetzen fest. Ein geöffnetes Menü pausiert den laufenden Aufzug nicht automatisch. MODUS wechselt NORMAL / DEMO / MANUELL. ANZEIGE schaltet zur nächsten der drei Statusseiten; ZURUECK kehrt zur aktuellen Seite zurück.')
p('BEENDEN lässt RTC, USB, I2C und SD-Diagnose aktiv. Das Log enthält den Stopp und weitere Statusmeldungen. Vor Entnahme der Karte zusätzlich SD FREI im Menü wählen und die sichtbare Freigabe abwarten. USB bietet dieselben Laufaktionen mit START und STOP.')
section('Bedienung und Display')
table(['Bedienung','Aktion beim Loslassen'],[['KEY0 kurz','Statusseite: Menü öffnen; im Menü: nächste Auswahl'],['KEY1 kurz','Im Menü bestätigen; auf Statusseiten Pause / Weiter bei aktivem Lauf'],['KEY0 mindestens 1,5 s','Menü öffnen bzw. ohne Aktion zur Statusseite zurück'],['KEY1 mindestens 1,5 s','SD-Logging beenden und Karte sicher freigeben']], [173,322])
p('Taster werden 30 ms entprellt. Ein beim Einschalten gehaltener Taster löst beim ersten Loslassen keine Aktion aus. Eine lange Aktion ersetzt die kurze Aktion. Nach SD-Freigabe ist ein Neustart erforderlich, um erneut zu loggen.')
table(['Betriebsart','Verhalten'],[['NORMAL','Fortlaufende Zufallsrufe, keine automatischen Störungen. Standard nach jedem Neustart.'],['DEMO','Zusätzlich neun Störungen in fester Reihenfolge. Frühestens alle 90 Simulationssekunden; Tür-/Wartungsfälle warten eine Haltestelle ab. Automatisches Rücksetzen nach mindestens 15 s, sobald der Fahrkorb steht.'],['MANUELL','Keine neu erzeugten Zufallsrufe. Ziele über CALL 0..4 vorgeben. Ein laufender Auftrag wird durch den Moduswechsel nicht abgebrochen.']], [83,412])
h('Die drei Seiten')
p('Fahrt im Hochformat 64 x 128: Links stehen UTC (Stunden:Minuten, darunter SS für Sekunden), Zustand, aktuelle Etage, Richtungspfeil und Ziel. Lange Zustandsnamen werden auf zwei Zeilen verteilt oder abgekürzt. -- bedeutet zwischen Haltestellen. V MM/S zeigt die Geschwindigkeit mit Vorzeichen; T die Türöffnung und L die Last in Prozent. EG = 0; Obergeschosse = 1 bis 4. P neben UTC bedeutet Pause.')
p('Rufe/Betrieb: Modus, offene Rufe als fünfstellige Maske, abgeschlossene Fahrten, Fehlernummer und Signalflags. Diagnose: RTC, SD, verlorene Logdatensätze und Timingwarnung. Die Pico-LED blinkt als Lebenszeichen mit 1 Hz; Diagnose erfolgt am Display.')
p('PAUSE hält Position, Tür und Simulationszeiten an. RTC, USB, I2C und das sekundliche Log laufen weiter. Pause wird im I2C-Status mitgeliefert.')

section('Schacht, Türen und Last')
image('Hochformat_Tuer_Last.png',495)
p('Alle Seiten lassen umlaufend genau einen Pixel schwarz. Die nutzbare Fläche ist 62 x 126 Pixel. Die Anzeige ist gegenüber V1.0 um 90 Grad gedreht und nutzt das natürliche Hochformat des OLEDs. Die Firmware rotiert den Bildpuffer für die vorhandene SH1107-SPI-Ansteuerung. Verdrahtung und SPI-Werkseinstellung bleiben wie im Tiny-Aufbau. Baugruppe so halten, dass UTC oben links lesbar ist.')
table(['Element','Bedeutung'],[['Schacht rechts','Durchgehend innerhalb des umlaufenden schwarzen 1-Pixel-Rands; fünf Etagenmarkierungen 0 bis 4.'],['Fahrkorb','Bewegt sich entsprechend der simulierten Position. EG unten, 4. OG oben.'],['Oberer Balken im Korb','Zwei Türflügel: geschlossen = ausgefüllter Balken, beim Öffnen wächst ein schwarzer Spalt in der Mitte; offen = freier Innenraum.'],['Unterer Balken im Korb','Füllstand der Last: leer bei 0 %, vollständig gefüllt bei 100 %. Die Türdarstellung beeinflusst den Lastbalken nicht.'],['Ausrufezeichen am Korb','Last über 100 %; der Balken bleibt voll. L zeigt weiterhin den tatsächlichen Wert, z. B. 115 %.'],['T / L links unten','Exakte Prozentwerte ergänzen die auf wenige Pixel gerundete grafische Darstellung.']], [125,370])
p('Die Grafik wird wie die übrige Fahransicht mit 5 Hz aus den Simulationswerten aktualisiert. Displayablauf_Hochformat.gif zeigt eine echte Modellfahrt samt Türablauf in derselben Geschwindigkeit. Die fünf Vergleichsbilder oben sind gezielte Darstellungsfälle des Renderers.')

section('Fahrprofil und Zustände')
p('Haltestellen bei 0 / 3 / 6 / 9 / 12 m. Normalfahrt: maximal 1,0 m/s und 0,65 m/s². Nach der Bremsrampe folgen 50 mm Einfahrt mit 0,08 m/s. Türbewegung: jeweils zwei Sekunden; Offenhaltezeit: 4,5 s; Verriegelungsprüfung: 0,6 s. Eine EG-4-Fahrt dauert ab Start ohne offene Tür etwa 16 Sekunden bis zur Ankunft; mit Türbewegungen entsprechend länger.')
descs=['Zwei Sekunden Initialphase; Position EG angenommen.','Warten auf Rufe; nächstes Ziel nach kürzester Entfernung.','Tür schließt; bis vollständig geschlossen keine Fahrt.','Geschlossene Tür wird vor der Fahrt verriegelt.','Beschleunigung bis zur Reisegeschwindigkeit.','Konstante Reisegeschwindigkeit.','Verzögerung auf die Einfahrposition.','Langsame Einfahrt und exaktes Erreichen der Etage.','Tür entriegelt und öffnet am Halt.','Fahrgastwechsel; Last wird auf 15-85 % gesetzt.','Lichtschranke: Tür wieder öffnen und offen halten.','115 % Last; Tür offen halten und Fahrt sperren.','Simulierte Bremsung und aktiviertes Notrufsignal.','Netzsignal aus; Bremsung, danach Stillstand.','Langsame Rückführung zur nächsten Etage mit 0,15 m/s.','Brandrückruf EG; dort Türen dauerhaft offen.','Prüfbetrieb; CALL fährt langsam mit 0,3 m/s.','Außer Betrieb; kein automatischer Fahrtauftrag.','Türverriegelungsfehler; Fahrt gesperrt.','Sicherheitskette geöffnet; Bremsung, dann Halt.']
table(['ID','Zustand','Verhalten'],[[str(i),STATES[i],descs[i]] for i in range(20)],[25,111,359])
p('Modellgrenzen: Ein einzelner Fahrkorb, keine Gruppensteuerung; Rufe sind Zielhaltestellen ohne getrennte Auf/Ab-Richtung. Es gibt keine gemessenen Sensoren, keine Lastberechnung aus Personen und kein ruckbegrenztes Antriebsmodell. Sicherheitsbremsung verwendet 1,6 m/s²; die Befreiungsfahrt ist ein vereinfachtes Laborverfahren.')

section('Störungen gezielt prüfen')
faultrows=[['0','Rücksetzen','Nur im Stillstand; zwischen Etagen folgt eine Befreiungsfahrt.'],['1','Lichtschranke','Nur an Haltestelle ohne Bewegung; Tür öffnet und bleibt offen.'],['2','Überlast','Nur am Halt; Last 115 %, keine Fahrtfreigabe.'],['3','Nothalt','Bremsung + Notrufsignal.'],['4','Netzausfall','Netzsignal aus, bremsen und halten. USB bleibt versorgt.'],['5','Brand','Aktuelle Fahrt bis zur Zielhaltestelle, dann EG; dort offen halten.'],['6','Inspektion','Nur am Halt aktivieren; CALL 0..4 fährt mit 0,3 m/s.'],['7','Wartung','Nur am Halt aktivieren; Rufe werden nicht abgearbeitet.'],['8','Türfehler','Nur am Halt; Verriegelung gestört, Fahrt gesperrt.'],['9','Sicherheitskette','Sicherheitssignal aus, bremsen und halten.']]
table(['FAULT','Szenario','Verhalten'],faultrows,[40,103,352])
p('USB-ausgelöste Störungen bleiben bis FAULT 0 aktiv. Türstörungen werden während der Fahrt ausdrücklich abgewiesen. Das Demoprofil setzt seine Störungen nach dem Warteintervall selbst zurück. Ein aktiver Fehler muss zunächst mit FAULT 0 zurückgesetzt werden, bevor ein anderer Fehler angenommen wird. Mehrere gleichzeitige Fehlerprofile werden nicht modelliert.')
h('Reproduzierbare Versuche')
code('START\nMODE MANUAL\nCALL 4\n# Während FAHRT:\nFAULT 4\n# Auf Stillstand warten, dann:\nFAULT 0\n# Befreiungsfahrt zur nächsten Etage beobachten.')
code('START\nMODE MANUAL\n# An einer Haltestelle und im Stillstand:\nFAULT 6\nCALL 1\n# Langsamfahrt abwarten, dann FAULT 0.\nALARM 1\nALARM 0')
p('Kommentarzeilen beginnend mit # sind Erläuterungen und werden nicht an das Gerät gesendet. ALARM 1/0 setzt das eigenständige Notrufsignal ohne Bewegungsänderung. FAULT 3 verbindet Nothalt und Alarm. FAULT 0 löscht auch das Notrufsignal.')

section('USB-Befehle und Uhrzeit')
table(['Befehl','Wirkung'],[['START / STOP','Neuen Lauf starten / beenden und ins EG zurücksetzen.'],['HELP','Befehlsliste ausgeben.'],['STATUS','Zustand, Position, Etage, Ziel, Fehler, RTC, SD und Verluste. sd=2 aktiv, sd=32 freigegeben, sd=0 nicht bereit.'],['CALL 0 ... CALL 4','Haltestelle anfordern; mehrere Ziele bleiben in einer Rufmaske.'],['MODE NORMAL / DEMO / MANUAL','Betriebsart wechseln. MANUAL löscht die Rufmaske; das aktuelle Fahrziel bleibt.'],['FAULT 0 ... FAULT 9','Fehlerprofil wie auf der vorherigen Seite.'],['ALARM 0 / ALARM 1','Notrufsignal unabhängig vom Fahrprofil setzen.'],['PAUSE / RUN','Aktiven Lauf pausieren / fortsetzen; RUN startet auch aus STOPP.'],['TIME <epoch>','DS3231 mit UTC-Unixsekunden setzen; 2000-2099.'],['SDSTOP','Logpuffer leeren, Datei synchronisieren und schließen. Danach OLED prüfen.']], [161,334])
h('UTC ohne Sommerzeitfehler')
p('RTC und Logs verwenden UTC. Das OLED zeigt ausdrücklich UTC; im Winter liegt Berlin eine Stunde, im Sommer zwei Stunden voraus. Eine Zeitzoneneinstellung ist in dieser Version nicht enthalten. TIME schreibt die Uhr, prüft die Rücklesung und löscht erst dann das Oscillator-Stop-Flag.')
p('Eine gültige DS3231 wird beim Start und alle zehn Sekunden gelesen. Zwischen den Abfragen wird die Zeit monoton fortgeschrieben. Fehlt die Uhr oder ist ihr Kalender / OSF ungültig, sind utc_epoch und I2C-Zeit 0; die Displayanzeige lautet UTC FEHLT in der Fahransicht bzw. UNBEKANNT in den Statusseiten. Die Fahrabläufe hängen ausschließlich an der monotonen Simulationszeit.')
p('Eine nachträgliche Zeitkorrektur kann UTC springen lassen. Deshalb enthält jeder Logeintrag zusätzlich uptime_ms und sim_ms. Ohne gültige RTC verwendet nur der FAT-Dateizeitstempel ersatzweise 01.01.2000; dieser ist dann keine verlässliche Ereigniszeit.')
h('Schnittstellengrenzen')
p('USB-Befehle gelten im RAM, nicht als dauerhafte Konfiguration. Nach Neustart wartet das Menü im Modus NORMAL im EG auf STARTEN. Geschwindigkeit, Geschosshöhe und Wartezeiten sind Firmwarekonstanten in src/sim.h. Die DS3231 behält die gestellte Zeit bei funktionierender Pufferbatterie.')

section('SD-Log und Diagnose')
p('Core 0 berechnet alle 20 ms den Fahrkorb und aktualisiert das OLED mit 5 Hz. Core 1 schreibt ausschließlich auf die SD. Ein Puffer nimmt 256 Logdatensätze auf. Zustands-/Ruf-/Modusänderungen sowie Diagnoseänderungen werden zusätzlich zum sekundlichen Status protokolliert. Der USB-PC erhält keinen gleichzeitigen Dateizugriff.')
p('Die Dateien heißen L0000001.CSV aufwärts; vorhandene Dateien werden nicht überschrieben. Bei 16 MiB wird eine neue Datei begonnen. Die Firmware synchronisiert ungefähr jede Sekunde und bei SDSTOP. Es werden keine alten Logs gelöscht. Bei voller/fehlender/defekter SD läuft die Simulation weiter und SD FEHLER erscheint. Wiederaufnahme nach Fehler oder SDSTOP erfordert Neustart.')
table(['Felder','Inhalt'],[['uptime_ms / sim_ms','Zeit seit Start bzw. aktive Simulationszeit, jeweils 64 Bit.'],['utc_epoch / seq','UTC-Unixsekunden (0=unbekannt); Ereignissequenz 32 Bit.'],['state / floor / target','Zustandsname, aktuelle Etage (-1=zwischen), Ziel 0..4.'],['position_mm / speed_mm_s','Schachtposition 0..12000; Geschwindigkeit mit Vorzeichen.'],['door_pct / load_pct','Öffnung 0..100 %; Last der Nennlast, bei Überlast 115.'],['calls / flags / fault / mode','Rufbitmaske, Signalflags als Dezimalzahl, Fehler 0..9, Modus 0..2.'],['trips / health','Abgeschlossene Fahrten und Diagnosebitmaske.'],['log_dropped / timing_overruns','Verworfene Datensätze / verworfene Echtzeit-Nachholphasen.']], [160,335])
p('Beispiellog.csv ist ein 40-Minuten-Hostlauf desselben C++-Kerns mit simulierten UTC-Zeitstempeln. Es belegt das Datenformat, nicht reale SD-Schreibzugriffe. Der Logverlustzähler erfasst nicht speicherbare Datensätze und Pufferüberläufe. Bei einem f_sync-Fehler kann die genaue Anzahl verlorener, schon gepufferter SD-Datensätze nicht bestimmt werden.')
h('Fehlerbehebung')
p('OLED dunkel: Versorgung, SPI-Werkseinstellung und GP8-12 prüfen; die SPI-Schnittstelle bestätigt keinen angeschlossenen Bildschirm. SD nicht bereit: FAT32, 5-V-Modulrevision, GP13-CS, MISO-Pegel und kurze Leitungen prüfen. RTC unbekannt: GP6/7, 0x68, Pull-ups, Batterie/OSF und TIME prüfen. ZEITFEHLER: mindestens einmal blieb die Hauptschleife mehr als fünf 20-ms-Schritte zurück; die Simulation meldet dies, holt aber die verlorene Zeit nicht unbegrenzt nach.')
p('Ein Stromausfall kann trotz f_sync den letzten Eintrag oder FAT-Strukturen beschädigen. Zum Entnehmen immer SDSTOP nutzen und die sichtbare Freigabe abwarten. Die Simulation nach SDSTOP läuft weiter, erzeugt jedoch bewusst keine weiteren SD-Datensätze.')

section('I2C-Protokoll V1: 32 Byte')
p('Simulator: Slave 0x42 (7-Bit), I2C0 auf GP4/GP5. Der spätere Notruf-Datenlogger ist Master. Zuerst ein Registerbyte 0 schreiben, dann 32 Byte lesen; Repeated START ist unterstützt. Ein Snapshot wird zu Beginn der Lesephase eingefroren. Registerzeiger läuft modulo 32 weiter. Zusätzliche Schreibbytes werden ignoriert. Keine Steuerbefehle über I2C.')
protocol=[['0','u8','0xA5 - Kennung'],['1 / 2','u8 / u8','Version 1 / Länge 32'],['3','u8','Zustand 0..19, Reihenfolge wie Zustandstabelle'],['4..5','u16','Ereignissequenz, untere 16 Bit'],['6..9','u32','Reale Betriebssekunden; laufen auch in PAUSE weiter'],['10..13','u32','UTC-Unixsekunden; 0 wenn ungültig'],['14','i8','Etage 0..4; -1 (0xFF) zwischen Haltestellen'],['15 / 16','u8 / i8','Ziel 0..4 / Richtung -1, 0, +1'],['17 / 18','u8 / u8','Türöffnung % / Last % der Nennlast'],['19','u8','Fehler 0..9, wie FAULT-Tabelle'],['20..21','u16','Position in mm, 0..12000'],['22..23','i16','Geschwindigkeit in mm/s, vorzeichenbehaftet'],['24..25','u16','Signalflags, siehe Folgeseite'],['26','u8','Rufe: Bit0=EG ... Bit4=4. OG'],['27','u8','Modus: 0=NORMAL, 1=DEMO, 2=MANUELL'],['28..29','u16','Fahrten, untere 16 Bit'],['30','u8','Diagnosebits, siehe Folgeseite'],['31','u8','CRC-8 über Bytes 0..30']]
table(['Offset','Typ','Bedeutung'],protocol,[57,65,373])
p('Mehrbytewerte: Little Endian. Vorzeichenwerte: Zweierkomplement. CRC-8/SMBUS: Polynom 0x07, Initialwert 0, kein Reflektieren, XOR-Ausgang 0. Prüfvektor ASCII 123456789 ergibt 0xF4. I2C-Sequenz und Fahrten laufen nach 65535 auf 0 über; sie sind keine unbegrenzten Zähler.')
p('I2C liefert aktuelle Zustände, keine bestätigte Ereigniswarteschlange. Kurze Zustände oder Alarmimpulse können zwischen Abfragen verloren gehen. Für spätere garantiert vollständige Ereignisübernahme ist zusätzlich ein quittiertes Ereignisprotokoll erforderlich. Das lokale SD-Log bleibt die ausführlichere Spur.')

section('I2C-Signale und Einbindung')
table(['Signalbit','Bedeutung bei 1'],[['0','Tür vollständig offen (mindestens 99 %)'],['1','Tür verriegelt'],['2','Fahrkorb in Bewegung'],['3 / 4','Aufwärts / abwärts'],['5 / 6','Sicherheitskette geschlossen / Netz vorhanden'],['7 / 8','Notrufsignal aktiv / Überlast'],['9 / 10 / 11','Inspektion / Brand / Wartung'],['12 / 13','Einfahrt / Türzone (innerhalb 15 mm einer Etage)'],['14 / 15','Reserviert, 0']], [99,396],padding=4)
table(['Diagnosebit (Byte 30)','Bedeutung bei 1'],[['0','RTC gültig'],['1','SD-Logging aktiv'],['2','Simulation pausiert'],['3','Mindestens ein Logdatensatz nicht speicherbar'],['4','Mindestens eine Timingüberschreitung'],['5','SD geschlossen und zur Entnahme freigegeben'],['6','Simulation beendet / wartet auf STARTEN'],['7','Reserviert, 0']], [150,345],padding=4)
p('Bei beendeter Simulation ist Byte 30 Bit 6 gesetzt. Zustand 0 (START) bezeichnet dann die wartende Grundstellung; beim nächsten STARTEN läuft die Initialphase. Start/Stopp erzeugt einen Sequenzwechsel, setzt jedoch nicht die reale Betriebszeit zurück. Empfänger sollen diese Flanken als Laufgrenzen protokollieren.')
h('Empfängerablauf')
p('10 Hz abfragen. Erst Kennung, Version, Länge und CRC prüfen, dann Felder übernehmen. Bei Lesefehler/CRC-Fehler den alten Datensatz als veraltet markieren. Nach drei Sekunden ohne fortschreitende Betriebssekunden oder gültige Antwort Kommunikationsausfall loggen. Nach Wiederverbindung einen neuen Datensatz protokollieren; rückläufige Betriebszeit bedeutet wahrscheinlich Simulatorneustart.')
p('Das Beispiel docs/i2c_receiver_example.cpp zeigt timeoutbegrenztes Lesen im Pico SDK. Es ist eine Vorlage für die spätere Gegenstelle und wird nicht auf dem Simulator ausgeführt. Die vorhandene Notruf-Firmware wurde für diese Lieferung nicht verändert. Laborbus und Ereigniszuordnung müssen dort noch integriert werden.')
code('Master -> 0x42: WRITE [0x00]\nRepeated START\nMaster <- 0x42: READ 32 Byte\nSTOP\n\nvelocity = int16_le(bytes[22:24])\nfloor = -1, wenn bytes[14] == 0xFF\nnotruf = (uint16_le(bytes[24:26]) & 0x0080) != 0')

section('Prüfnachweise und Abnahme')
report=json.loads((OUT/'Testbericht.json').read_text(encoding='utf-8'));build=json.loads((OUT/'Buildnachweis.json').read_text(encoding='utf-8'))
table(['Prüfung','Ergebnis'],[['Firmwarebuild','RP2040 / Pico SDK 2.2.0; '+str(build['binary_bytes'])+' Byte BIN, '+str(build['uf2_blocks'])+' UF2-Blöcke.'],['Dauerlauf','24 Stunden simulierte Normalzeit; mehr als 2000 Fahrten.'],['Szenarien','40 Minuten Demo: alle 20 Zustände und neun Fehlerprofile erreicht.'],['Invarianten','Position im Schacht; Geschwindigkeit begrenzt; Bewegung nur bei geschlossener, verriegelter Tür.'],['Zusatzprüfungen','Pause, Inspektion, Notrufsignal, Rettungsfahrt, Brandrückruf und Ablehnen unzulässiger Türfehler.'],['RTC-Treiber','Mock-I2C: Kalender 2000-2099, Schaltjahre, 12/24 h, BCD, OSF, fehlende Uhr und Rücklesung.'],['Datenformat','Unabhängige Python-Prüfung von CRC/Endian/Vorzeichen und CSV.'],['Bildnachweis','Der tatsächliche C++-Renderer erzeugt die 64x128-Pixeldateien.'],['Physische Prüfung','Noch offen: kein angeschlossener Pico und keine echten Peripheriezugriffe.']], [113,382])
p('Die langen Simulationsläufe werden auf dem PC beschleunigt ausgeführt. Sie prüfen die Zustandsmaschine, nicht einen 24-stündigen Echtzeitbetrieb auf dem Mikrocontroller. Gemessene SD-Latenzen, Interruptzeiten und elektrische I2C-Pegel liegen noch nicht vor.')
h('Am realen Prüfplatz abhaken')
for t in ['[ ] Versorgung, GPIO-/HAT-Zuordnung und Kurzschlussfreiheit messen.','[ ] Alle drei OLED-Seiten und beide Taster einschließlich Langdruck prüfen.','[ ] RTC stellen, Versorgung trennen, wieder starten und Backupzeit kontrollieren.','[ ] Mindestens 24 h mit echter SD loggen; keine Timing-/Verlustwarnungen.','[ ] Alle neun FAULT-Profile und Befreiungsfahrt nachvollziehen.','[ ] SDSTOP abwarten; CSV am PC lesen und Zeilen auf Vollständigkeit prüfen.','[ ] Fehlende / volle SD und ungültige RTC gezielt testen.','[ ] I2C mit Testmaster bei 100 kHz lesen: 32 Byte, CRC, Pause, Ausfall und Neustart.']:p(t)

section('Quellen und Firmware nachbauen')
p('Hardwarebasis: Z:/Entwicklung/dtco_download/dtco_download_pico/docs/TESTAUFBAU_PICO_H.md sowie TESTAUFBAU_DEBUG_RTC_USB.md und RTC_USB_SMARTCARD.md. Pinprofil: firmware/bench/bench_profile.py. Die Originaldateien und das Tiny-Projekt wurden nicht verändert.')
sources=[('Waveshare Pico-OLED-1.3: SH1107, SPI und Taster','https://www.waveshare.com/wiki/Pico-OLED-1.3'),('Pico-To-HAT: Hersteller-Pinabbildung','https://www.waveshare.com/img/devkit/accBoard/Pico-To-HAT/Pico-To-HAT-details-intro.jpg'),('Raspberry Pi Pico SDK: Hardware und Slave-I2C','https://www.raspberrypi.com/documentation/pico-sdk/hardware.html'),('DS3231-Datenblatt','https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231.pdf'),('FatFs-SPI-Treiber','https://github.com/carlk3/no-OS-FatFS-SD-SPI-RPi-Pico')]
for title,url in sources:p(title+': '+url)
h('Werkzeuge und reproduzierbare Quellen')
p('Getestet unter Windows mit Python 3.11, CMake, Ninja und Arm GNU Toolchain 14.2. Die Lieferung enthält den FatFs-Treiber samt Lizenz. Pico SDK 2.2.0 und TinyUSB werden anhand der Lockdatei geholt. Buildpfade liegen in Ihrem Benutzerprofil, nicht im installierten Tiny-Projekt.')
code('python tools/setup.py\npython tools/build.py\npython -m pip install ziglang==0.13.0\npython tools/test.py')
p('Die Befehle im Ordner Quellcode ausführen. Für Dokumentneuerzeugung zusätzlich reportlab, pillow, pypdf und Poppler (pdftoppm) installieren, dann python tools/documents.py. Dieses Skript benötigt zuvor die Host-Bildpuffer und die Build-/Testberichte.')
p('Buildnachweis.json enthält Quell- und Firmware-SHA256. dependencies.lock.json fixiert Pico SDK, TinyUSB und FatFs. Lizenztexte stehen in licenses/. Die SH1107-Transferfolge folgt der öffentlichen Herstellerreferenz; Simulationskern, Schriftglyphen, Bedienung und I2C-Datenformat sind eigene Projektimplementierungen.')
p('Kein Einsatz als reale Aufzugssteuerung: Der Simulator erzeugt Testdaten und steuert weder Motor, Türantrieb noch eine reale Sicherheitskette. Elektrische Messung und physische Abnahme des Testaufbaus bleiben Voraussetzung für dessen Anschluss.')

def footer(c,doc):
 c.saveState();c.setFillColor(HexColor(GRAY));c.setFont('Sim',8);c.drawString(42,27,'Aufzugssimulator RP2040 | V1.2 | 12.12.2026');c.drawRightString(553,27,str(doc.page));c.setStrokeColor(HexColor('#C3D4DB'));c.line(42,41,553,41);c.restoreState()
SimpleDocTemplate(str(OUT/'Benutzerhandbuch.pdf'),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=40,bottomMargin=54,title='Aufzugssimulator RP2040 - Benutzerhandbuch V1.2',author='EH Systemhaus - Laborentwicklung').build(story,onFirstPage=footer,onLaterPages=footer)
(OUT/'Benutzerhandbuch.md').write_text('\n\n'.join(md),encoding='utf-8')
css='body{margin:0;background:#eef5f7;color:#17374b;font:17px/1.6 Arial,sans-serif}main{max-width:1000px;margin:auto;background:white;padding:45px}h1{font-size:32px;line-height:1.2;margin-top:55px}h2{color:#087f89}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%;font-size:15px;margin:20px 0}td,th{padding:10px;border-bottom:1px solid #d5e0e5;text-align:left;vertical-align:top}th{background:#ddeef1}pre{padding:20px;background:#eef5f7;overflow:auto}a{color:#087f89}'
head='<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aufzugssimulator RP2040</title><style>'+css+'</style><main>'
(OUT/'Benutzerhandbuch.html').write_text(head+'<p><a href="START_AUFZUGSSIMULATOR.html">Zur Startseite</a> | <a href="Benutzerhandbuch.pdf">PDF öffnen</a></p>'+'\n'.join(html)+'</main></html>',encoding='utf-8')
landing='''<h1>Aufzugssimulator RP2040</h1><p>Fünf Haltestellen · Tiny-DLTNG-Hardware · Firmware V1.2</p><p><strong>Start:</strong> Verdrahtung prüfen, UF2 per BOOTSEL auf den Pico H kopieren, RTC stellen. Im Menü STARTEN mit KEY1 bestätigen; danach läuft die Simulation autonom.</p><p><a href="Benutzerhandbuch.pdf">Benutzerhandbuch als PDF</a> · <a href="Benutzerhandbuch.html">Handbuch im Browser</a> · <a href="aufzug_sim_rp2040.uf2">Firmware UF2</a></p><img src="Testaufbau.png" alt="Bildhafter Testaufbau"><p><a href="Testaufbau.pdf">Aufbau PDF</a> · <a href="Testaufbau.svg">Aufbau SVG</a> · <a href="Verdrahtung.csv">Pinliste CSV</a></p><h2>Start-/Stopp-Menü</h2><img src="Menue_Start_Stop.png" alt="Tastermenü"><p>KEY0 wählt, KEY1 bestätigt. Nach dem Einschalten wartet der Simulator auf STARTEN. Im laufenden Betrieb beendet BEENDEN den Lauf.</p><h2>Hochformat, Tür und Last</h2><img src="Hochformat_Tuer_Last.png" alt="Tür und Last im Fahrkorb"><p><a href="Displayablauf_Hochformat.gif">Animierten Displayablauf öffnen</a></p><h2>Displayausgaben</h2><p>Diese 20 Ansichten stammen aus dem C++-Bildpuffer der Firmware. Sie sind Software-Vorschauen, keine Fotos vom angeschlossenen Display.</p><a href="Displayuebersicht.png"><img src="Displayuebersicht.png" alt="20 OLED-Zustände"></a><h2>Nachweise und Quellen</h2><p><a href="Testbericht.json">Testergebnisse</a> · <a href="Buildnachweis.json">Buildnachweis</a> · <a href="Beispiellog.csv">Beispiellog</a> · <a href="Quellcode/README.md">Quellcode</a></p><p>Firmware für RP2040 gebaut, Hosttests bestanden. Physische Hardwareabnahme offen. Die spätere I2C-Gegenstelle ist dokumentiert und als Empfängerbeispiel vorbereitet.</p>'''
(OUT/'START_AUFZUGSSIMULATOR.html').write_text(head+landing+'</main></html>',encoding='utf-8')
import csv
with (OUT/'Verdrahtung.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f,delimiter=';');w.writerow(['Verbindung','Pico-Netz','Pico-Pin','HAT-Pin','Bedeutung']);w.writerows(wiring)
review=TMP/'manual';subprocess.run(['pdftoppm','-r','80','-png',str(OUT/'Benutzerhandbuch.pdf'),str(review)],check=True,capture_output=True)
page_count=len(PdfReader(OUT/'Benutzerhandbuch.pdf').pages)
pages=[TMP/f'manual-{i:0{len(str(page_count))}d}.png' for i in range(1,page_count+1)];thumbs=[]
for path in pages:
 im=Image.open(path).convert('RGB');im.thumbnail((340,490));thumbs.append(im)
sheet=Image.new('RGB',(4*360,((len(thumbs)+3)//4)*530),'#C6D4DC');draw=ImageDraw.Draw(sheet)
for i,im in enumerate(thumbs):x=(i%4)*360+10;y=(i//4)*530+10;sheet.paste(im,(x,y));draw.text((x,y+490),f'Seite {i+1}',font=FONT,fill=NAVY)
sheet.save(TMP/'Seitenkontrolle.png')
print('Documents created;',len(pages),'manual pages')

