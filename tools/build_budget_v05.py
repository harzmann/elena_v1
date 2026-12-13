"""Budget revision: three S3 nodes, LAN SIP, 3.3-V button/LED simulation."""
from pathlib import Path
from html import escape
from decimal import Decimal
import ast,json,math,subprocess,shutil,re
from PIL import Image,ImageDraw
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/budget_voip_v05';OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,1131
NAVY='#203E52';BLUE='#19789B';GREEN='#228565';ORANGE='#C78029';PURPLE='#78629C';INK='#253C49';MUTED='#586E7A';BORDER='#B8CBD5';PALE='#EDF4F7';LIGHT='#F6F9FB'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))
source=(ROOT/'tools/build_amazon_ethernet_v04.py').read_text(encoding='utf-8-sig').replace('ESP32-S3 / Ethernet-Versuchsaufbau V0.4','ESP32-S3 / Budget- und VoIP-Versuchsaufbau V0.5')
tree=ast.parse(source)
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Page'],type_ignores=[]),'Page','exec'))
# Restore word and unit spacing in compact source text while preserving GPIO/ASINs and URLs.
def clean(t):
    t=str(t)
    bits=re.split(r'(<[^>]+>|https?://[^\s<]+|\b0x[0-9A-Fa-f]+\b)',t)
    for k,b in enumerate(bits):
        if b.startswith(('<','http','0x')):continue
        b=re.sub(r'([a-zäöüß])(?=[A-ZÄÖÜ][a-zäöüß])',r'\1 ',b)
        b=re.sub(r'([a-zäöüß])(?=(?:GPIO|GND|VCC|SIP|RTP|USB|LED|MCP|FRITZ|GT864|W5500|P100|Tiny|ESP|SD|ADC|DAC|LTE|LAN|WLAN|DTMF|RFC|IODIR|OLAT|I2C|I2S|BANK|CR2032|PSRAM|MHz|UF2|MACRAW|PC|N16R8)\b)',r'\1 ',b)
        b=re.sub(r'([a-zäöüß])(?=\d)',r'\1 ',b)
        b=re.sub(r'(?<![A-Za-z0-9])(\d+(?:[,.]\d+)?)(?=(?:V|A|kHz|MHz|k\b|µF|nF|mA|mV|Pins|Boards|Controller|Packungen|Taster|Zeichen|Knoten|Kanal|Bit|LED|Pin))',r'\1 ',b)
        for a,z in [('keinModem','kein Modem'),('keinLTE','kein LTE'),('keinAudiocodec','kein Audiocodec'),('keineAudio','keine Audio'),('keinevollständige','keine vollständige'),('nochkein','noch kein'),('keinphysischer','kein physischer'),('SIP-Telefone','SIP-Telefone'),('P100-Protokoll','P100-Protokoll'),('derFRITZ','der FRITZ'),('ohneCoupons','ohne Coupons'),('L/LR','L/LR')]:b=b.replace(a,z)
        bits[k]=b
    return ''.join(bits)
old_para,old_table,old_text=Page.para,Page.table,Page.text
def para(self,x,y,w,text,*args,**kw):return old_para(self,x,y,w,clean(text),*args,**kw)
def table(self,x,y,widths,heads,rows,*args,**kw):return old_table(self,x,y,widths,[clean(v) for v in heads],[[clean(v) for v in row] for row in rows],*args,**kw)
def text(self,x,y,t,*args,**kw):return old_text(self,x,y,clean(t),*args,**kw)
Page.para=para;Page.table=table;Page.text=text
ASSETS=ROOT/'output/amazon_ethernet_v04/bilder'
items=[
 dict(asin='B0HQ6Q983G',qty=2,price='19.99',name='Ulegqin ESP32-S3 N16R8 + 44-Pin-Schraubklemmen-Breakout, Zweierset',use='4 Controller und 4 passende Breakouts: 3 im Aufbau, je 1 Reserve',stock='Nur noch 3 Packungen; Lieferung 15.12.'),
 dict(asin='B07JLFN3T1',qty=3,price='6.49',name='ARCELI W5500 Ethernetmodul',use='Je 1 für Zentrale und beide Sprechstellen; entfällt beim reinen WLAN-Vortest',stock='Auf Lager; Lieferung 14.12.'),
 dict(asin='B0CH2TYXCZ',qty=1,price='7.59',name='ARCELI INMP441, Dreierpack',use='2 I2S-Mikrofone + 1 Reserve',stock='Auf Lager; Lieferung 14.12.'),
 dict(asin='B0H5BY33B8',qty=1,price='6.99',name='Ulegqin MAX98357A, Zweierpack',use='2 I2S-Verstärker für die vorhandenen Lautsprecher',stock='Auf Lager; Lieferung 14.12.'),
 dict(asin='B08YD61LFZ',qty=1,price='6.99',name='MCP23017 16-Kanal-I2C-Breakout',use='1 kleines Modul auf vorhandenem Experimentierboard: 8 Taster + 8 LEDs',stock='Auf Lager; Lieferung 14.12.'),
]
for i in items:i['url']='https://www.amazon.de/dp/'+i['asin']
total=sum(Decimal(i['price'])*i['qty'] for i in items);wifi=total-Decimal('19.47')
assert total==Decimal('81.02') and wifi==Decimal('61.55')
def eur(v):return f'{float(v):.2f}'.replace('.',',')+' €'
def link(url,label):return f'<link href="{escape(url)}" color="#19789B">{escape(label)}</link>'
pages=[]
def add(t,sub=''):
    p=Page(t,sub);pages.append(p);return p
def note(p,y,t,size=19):return p.para(55,y,1490,t,size)

p=add('Günstiger Versuchsaufbau: drei ESP32-S3 und VoIP','V0.5 | 12.12.2026 | ersetzt für diesen Test die Freenove-, 4G- und 24-V-I/O-Auswahl aus V0.4')
for x,title,sub in [(50,'ZENTRALE','OLED + RTC + SD + 8 Taster / 8 LEDs'),(565,'FAHRKORB','Mikrofon + Verstärker + Lautsprecher'),(1080,'MASCHINENRAUM','Mikrofon + Verstärker + Lautsprecher')]:
    p.parent(x,160,470,235,title,sub)
    p.block(x+20,238,205,80,'ESP32-S3 N16R8','auf einfachem 44-Pin-Breakout')
    p.block(x+245,238,200,80,'W5500 / RJ45','100-Mbit-Ethernet')
    p.line([(x+225,278),(x+245,278)],BLUE,2)
    p.text(x+235,365,'Vorhandene lokale 5-V-Versorgung',17,ORANGE,True,'middle')
p.block(575,520,450,90,'VORHANDENER SWITCH','Ports 1–3: ESP-Knoten; Port 4: PC; Port 5: FRITZ!Box')
for x,tx in [(395,650),(910,800),(1425,950)]:p.line([(x,318),(x,450),(tx,450),(tx,520)],BLUE,3)
p.block(55,700,460,100,'PC / MicroSIP + Headset','simulierte Gesprächsgegenstelle',GREEN)
p.block(1090,700,460,100,'VORHANDENE FRITZ!Box','SIP-Anmeldung und interne Telefonie',PURPLE)
p.line([(650,610),(650,750),(515,750)],GREEN,3);p.line([(950,610),(950,750),(1090,750)],PURPLE,3)
note(p,855,'<b>Neuer Warenbedarf: 81,02 €</b> für den Ethernet-Test, zu den bei Bestellung geltenden Versandkosten. Die FRITZ!Box benötigt ein Modell mit Telefoniefunktion. Falls ihr Switch vier freie geeignete LAN-Ports bietet, kann auch der externe Switch entfallen.')
note(p,970,'WLAN-Vortest ohne die drei W5500: <b>61,55 €</b>. Für die spätere Zweidrahtstrecke bleibt Ethernet eingeplant: je Sprechstelle ein passendes Paar Kupfer-Zweidraht-Ethernet-Extender; Stromübertragung wäre zusätzlich auszulegen.')

p=add('Nur noch fünf neue Artikelgruppen','Amazon-Warenkorb geprüft: 5 Positionen / 8 Bestelleinheiten / 81,02 €; keine Bestellung abgesendet')
p.table(50,145,[95,655,170,170,410],['Menge','Amazon-Artikel / Nutzmenge','Einheit','Summe','Beobachtete Verfügbarkeit'],[
 (i['qty'],f'<b>{escape(i["name"])}</b><br/>{link(i["url"],i["asin"])}<br/>{escape(i["use"])}',eur(i['price']),eur(Decimal(i['price'])*i['qty']),i['stock']) for i in items],18)
note(p,700,'<b>Summe Ethernet: 81,02 €.</b> Gegenüber der bisherigen vollständigen Auswahl für614,10 € sinkt der neue Warenbedarf um533,08 €. Das beruht auf dem reduzierten Funktionsumfang und deinem erweiterten Bestand. Coupons sind nicht eingerechnet; Lieferangaben sind keine Reservierung.',19)
note(p,820,'<b>Bereits vorhanden:</b> FRITZ!Box, Ethernet-Switch, Patchkabel, USB-C-Netzteile, 5V/2A- und12V/3A-Netzteile, Lautsprecher, Taster, LEDs, Experimentierboard, Widerstände, Kondensatoren und Jumperkabel. Aus Tiny: OLED, SD-Modul/SD-Karte, RTC; MAX3232 als Reserve für Telit.',19)
note(p,965,'Die preiswerten Module sind für den Laboraufbau ausgewählt. Temperaturbereich und Fertigungsqualität des Gesamtboards sind damit nicht als industrielle Serienqualität nachgewiesen. Beim Controller-Set zeigt das Angebot2 Controller und2 passende Breakouts; Lieferumfang und N16R8-Aufdruck bei Wareneingang prüfen.',18)

p=add('Zentrale: Sprache bleibt vollständig digital','Die Zentrale benötigt bei VoIP weder Mikrofon noch Lautsprecher, Audiocodec oder analoge Audioübertrager')
p.parent(575,320,450,330,'ESP32-S3 N16R8','USB-Konfiguration, Zustandsautomat, Logger und Audio-Routing')
p.block(620,430,360,90,'SIP / RTP IN SOFTWARE','keine zusätzliche Telefonie-Hardware',GREEN)
p.block(55,165,375,95,'W5500 → SWITCH','SPI2, gemeinsame Datenleitungen mit OLED')
p.block(55,420,375,95,'TINY-OLED / SH1107','SPI2, eigener CS / D-C / RESET')
p.block(55,735,375,95,'TINY-SD-MODUL','eigener SPI3-Bus; vorhandene 5-V-Variante')
p.block(1150,165,385,95,'TINY-RTC / DS3231','I2C, Adresse0x68')
p.block(1150,420,385,95,'MCP23017-BREAKOUT','I2C, Adresse0x20')
p.block(1150,735,385,95,'EXPERIMENTIERBOARD','8 Taster + 8 LEDs; nur3,3V',ORANGE)
for y,dy in [(212,380),(467,460),(782,570)]:p.line([(430,y),(490,y),(490,dy),(575,dy)],BLUE,2)
p.line([(1025,380),(1090,380),(1090,212),(1150,212)],BLUE,2)
p.line([(1025,460),(1150,460)],BLUE,2);p.line([(1340,515),(1340,735)],ORANGE,3)
note(p,905,'Fahrkorb und Maschinenraum übertragen PCM-Audio und Rufereignisse zur Zentrale. Die Zentrale wählt die aktive Sprechstelle und führt den SIP-Anruf zur Testgegenstelle. Die FRITZ!Box vermittelt Telefonie; sie ersetzt keine P100-Leitstelle.')
note(p,1000,'Bei der günstigen 44-Pin-Platine gelten die GPIO-Namen auf den folgenden Seiten. Die alten Freenove-Sockelpositionen L01/R01 und die FNK0091-Hilfsversorgung gelten hier nicht.',18)

central=[('W5500 / OLED SCK',12,'W5500 SCK; OLED Pico-Kontakt14 / CLK'),('W5500 / OLED MOSI',11,'W5500 MOSI; OLED Kontakt15 / DIN'),('W5500 MISO',13,'W5500 MISO; nur dieses Modul auf dieser Leitung'),('W5500 CS',10,'CS; 10k Pull-up nach3,3V'),('W5500 Reset',9,'RST; 10k Pull-up nach3,3V'),('OLED CS',4,'Pico-Kontakt12; 10k Pull-up nach3,3V'),('OLED D/C',5,'Pico-Kontakt11'),('OLED Reset',6,'Pico-Kontakt16'),('SD SCK',14,'SCK / CLK des vorhandenen5-V-SD-Moduls'),('SD MOSI',15,'MOSI / DI'),('SD MISO',16,'MISO / DO; eigener SPI3 wegen möglicher Modul-Pufferung'),('SD CS',17,'CS; 10k Pull-up nach3,3V'),('I2C SDA',7,'DS3231 + MCP23017'),('I2C SCL',8,'DS3231 + MCP23017'),('OLED KEY0, optional',18,'Pico-Kontakt20; Eingang mit Pull-up'),('OLED KEY1, optional',21,'Pico-Kontakt22; Eingang mit Pull-up')]
station=[('W5500 SCK',12,'SCK'),('W5500 MOSI',11,'MOSI / MO'),('W5500 MISO',13,'MISO / MI'),('W5500 CS',10,'CS, 10k Pull-up nach3,3V'),('W5500 Reset',9,'RST, 10k Pull-up nach3,3V'),('I2S BCLK',4,'INMP441 SCK und MAX98357A BCLK'),('I2S WS / LRCLK',5,'INMP441 WS und MAX98357A LRC'),('Audio TX',6,'MAX98357A DIN'),('Audio RX',18,'INMP441 SD'),('Verstärkerfreigabe',15,'1k in Reihe an SD, SD zusätzlich1k nachGND; Pegel prüfen'),('Ruftaster',16,'Taster nachGND; 10k Pull-up nach3,3V; optional100nF nachGND'),('LED gelb',17,'über1k zur Anode, Kathode nachGND'),('LED grün',21,'über1k zur Anode, Kathode nachGND')]
for rows in [central,station]:
    assert len({r[1] for r in rows})==len(rows)
    assert not({r[1] for r in rows}&{0,3,19,20,35,36,37,38,43,44,45,46,48})
p=add('Zentrale: konkrete Anschlussliste','GPIO-Nummern, keine physischen Stiftnummern. Nicht nach Bildern anderer ESP32-Boardfamilien anschließen')
p.table(50,145,[370,170,960],['Funktion','ESP32-S3','Ziel / Zusatz'],[(a,'GPIO'+str(b),c) for a,b,c in central],18)
note(p,905,'OLED VCC / Pico-Kontakt36 an3,3V, GND/Kontakt38 anGND. DS3231 VCC an3,3V, GND gemeinsam; Batterie-Ladefunktion fürCR2032 deaktivieren. MCP23017 VCC an3,3V; dessen Adresspins A0/A1/A2 anGND. W5500-IRQ bleibt frei; Treiber mit Polling betreiben.',18)
note(p,1000,'GPIO19/20 bleiben für native USB-CDC frei. GPIO35–37 sind beiN16R8 nicht verfügbar; Boot-Straps0/3/45/46, UART43/44 und die revisionsabhängigen RGB-Pins38/48 bleiben unbenutzt.',18)

p=add('Eine Sprechstelle: zweimal identisch aufbauen','Je Knoten ein ESP32-S3, ein Mikrofon, ein Verstärker, ein vorhandener Lautsprecher und ein Ruftaster')
p.parent(590,180,420,650,'ESP32-S3 + BREAKOUT','günstiges44-Pin-Set, Versorgung5V')
p.block(55,180,390,145,'INMP441',['3,3V; GND und L/R anGND','SCK:GPIO4, WS:GPIO5','SD:GPIO18'],GREEN)
p.line([(445,250),(590,250)],GREEN,3);p.microphone(250,385)
p.block(1140,180,400,165,'MAX98357A',['VIN:5V; GND gemeinsam','BCLK:GPIO4, LRC:GPIO5','DIN:GPIO6, SD:GPIO15 über1k'],GREEN)
p.line([(1010,250),(1140,250)],GREEN,3);p.speaker(1340,430)
p.text(1340,500,'Lautsprecher nur an OUT+ / OUT−',19,GREEN,True,'middle')
p.block(55,535,390,110,'W5500 / ETHERNET','SCK12 / MOSI11 / MISO13 / CS10 / RST9')
p.line([(445,590),(590,590)],BLUE,3)
p.block(1140,610,400,135,'TASTER UND STATUS',['Ruf:GPIO16 gegenGND','Gelb:GPIO17 über1k','Grün:GPIO21 über1k'])
p.line([(1010,675),(1140,675)],BLUE,3)
note(p,890,'Das Mikrofon sitzt im linken I2S-Slot (L/R=GND). Geplant sind16kHz mit32-Bit-Slots, für das Netz auf16-Bit-PCM umsetzen. Wiedergabe in beide Slots gleich schreiben. Erst mit wechselnder Sprechrichtung starten, anschließend Echo-Unterdrückung entwickeln.')
note(p,995,'Die OUT-Klemmen des Class-D-Verstärkers sind eine Brückenschaltung: keine Lautsprecherader aufGND legen. Für den ersten Versuch kleine Lautstärke wählen und die Verstärkerfreigabe beim Start messen.',18)

p=add('Sprechstellen: vollständige Verdrahtung','Gleiche Belegung im Fahrkorb und Maschinenraum; alle GPIO-Signale ausschließlich3,3V')
p.table(50,145,[390,170,940],['Funktion','ESP32-S3','Verbindung'],[(a,'GPIO'+str(b),c) for a,b,c in station],18)
note(p,845,'Mikrofon: VDD→3,3V, GND/LR→GND. Verstärker: VIN→5V, GND→GND, GAIN offen. SD erhält1k nachGND und1k in Reihe zuGPIO15. Onboard-SD-Pull-up vor Anschluss prüfen: beim Reset muss SD unter0,05V liegen, im Betrieb über1,5V; abweichende Pull-up-Bestückung entsprechend anpassen.',18)
note(p,950,'W5500: Das ausgewählte ARCELI-Modul wird als3,3/5-V-versorgbar angeboten. 5V nur an den dafür vorgesehenen VCC-Eingang eines gelieferten Moduls mit eigenem3,3-V-Regler geben; den Regler zuerst ohne MCU messen. Sämtliche SPI-/Reset-Signale bleiben3,3V. NC-/INT-/Link-Pins frei.',18)

p=add('Simulation: acht Taster und acht LEDs auf dem vorhandenen Board','Keine24-V-Stufe, keine Optokoppler, keine ULN-Treiber und keine eigene I/O-Lochrasterkarte')
p.block(60,160,350,95,'ESP32-S3 ZENTRALE','GPIO7 SDA / GPIO8 SCL')
p.block(600,160,450,95,'MCP23017-BREAKOUT','VCC3,3V / GND / Adresse0x20')
p.line([(410,208),(600,208)],BLUE,3);p.text(500,185,'I2C, zunächst100kHz',16,BLUE,False,'middle')
p.parent(60,360,680,320,'EINGANG: GPA0–6 UND GPB0','Taster1–7 anGPA0–6; Taster8 anGPB0')
p.text(100,480,'3,3V',21,ORANGE,True);p.block(245,445,180,65,'10k Pull-up')
p.line([(165,480),(245,480)],ORANGE,2);p.line([(425,480),(530,480),(530,565)],BLUE,2)
p.text(550,490,'Eingang',20,BLUE,True);p.button(530,600)
p.line([(530,565),(508,565),(508,600)],BLUE,2);p.line([(552,600),(660,600)],BLUE,2);p.text(660,630,'GND',18,INK,False,'middle')
p.parent(800,360,740,320,'AUSGANG: GPA7 UND GPB1–7','LED1 anGPA7; LED2–8 anGPB1–7; jede LED über1k')
p.text(835,490,'Ausgang',21,BLUE,True);p.block(1000,450,160,65,'1k')
p.line([(920,490),(1000,490)],BLUE,2);p.line([(1160,490),(1250,490)],BLUE,2)
p.circle(1270,490,15,'#E7B63B',ORANGE,2);p.text(1270,540,'LED Anode links',18,INK,False,'middle');p.line([(1285,490),(1470,490)],BLUE,2);p.text(1470,540,'GND',18,INK,False,'middle')
note(p,735,'<b>MCP-Modul:</b> A0/A1/A2 jeweilsGND, RESET über10k nach3,3V (falls nicht schon bestückt). 100nF am VCC/GND. SDA/SCL nur nach3,3V ziehen; ein wirksames Paar4,7k genügt, RTC-/Modul-Pull-ups berücksichtigen. Keine Versorgung mit5V bei angeschlossenen3,3-V-I2C-Leitungen.',18)
note(p,850,'<b>Register beiBANK=0:</b> zuerstOLATA(0x14)=0 undOLATB(0x15)=0; danachIODIRA(0x00)=0x7F undIODIRB(0x01)=0x01. Eingangsbyte=(GPIOA &amp;0x7F) | ((GPIOB &amp;1)&lt;&lt;7). Alle offen:0xFF, nurTaster1 gedrückt:0xFE. Ausgangsbyte D: OLATA=(D &amp;1)&lt;&lt;7; OLATB=D &amp;0xFE.',18)
note(p,975,'<b>AktuelleMCP23017-Einschränkung:</b> GPA7 undGPB7 ausschließlich alsAusgänge verwenden. Daher diegemischteZuordnung oben. DiealteV0.4-Portbelegung nichtübernehmen. AchtLEDs zusammen etwa10mA. Quelle: Microchip-Support / DatenblattRev.D.',18)

p=add('Versorgung: vorhandene Netzteile gezielt verwenden','Jeder Knoten wird lokal versorgt; Patchkabel führen im Test ausschließlich Daten')
p.block(60,170,390,90,'PRIMÄR: USB-C-NETZTEIL','je Knoten eine vorhandene5-V-Quelle',ORANGE)
p.block(590,170,405,90,'ESP32-S3 USB-C','5V und3,3V am Breakout prüfen',ORANGE)
p.line([(450,215),(590,215)],ORANGE,3)
p.block(1120,170,420,90,'KLEINE PERIPHERIE','3,3V: RTC / OLED / MCP / Mikrofon',ORANGE)
p.line([(995,215),(1120,215)],ORANGE,3)
p.block(590,405,405,100,'5V-VERTEILUNG AM KNOTEN','W5500-Reglereingang, AMP VIN bzw.SD',ORANGE)
p.line([(790,260),(790,405)],ORANGE,3)
p.block(1120,405,420,100,'STÜTZKONDENSATOREN','100nF + vorhandener220–470µF',ORANGE)
p.line([(995,455),(1120,455)],ORANGE,3)
note(p,605,'<b>5V/2A mit5,5/2,5-mm-Hohlstecker:</b> alternativ über eine passende, verpolsicher zugeordnete Buchse an die5V/GND-Verteilung anschließen. Pluspol zuerst messen. Bei externer5V-Einspeisung keinen zusätzlich speisendenPC-USB-Port parallel verbinden. Die2,5-mm-Innenbohrung passt nicht verlässlich zu2,1-mm-Adaptern.',19)
note(p,750,'<b>USB-Betrieb der Sprechstelle:</b> zuerst nur niedrige Lautstärke und geringe Zusatzlast. 5V am Breakout muss als Ausgang erreichbar und unter Last stabil sein; Clone-Boards unterscheiden sich. Für höheren Lautsprecherstrom den vorhandenen5V/2A-Ausgang sternförmig auf MCU und Verstärker verteilen. Keine12V auf den passiven Breakout geben.',19)
note(p,900,'<b>12V/3A bleibt frei.</b> Es wird für den aktuellen Aufbau nicht benötigt. Für den optionalen Telit-Terminaltest ist12V innerhalb des dokumentierten5–36-V-Eingangsbereichs; Anschluss erfolgt dort über den richtigen Versorgungskabelsatz, nicht über die Mini-USB-Audiobuchse. Niemals12V an ESP32, W5500 oder Verstärker.',19)

p=add('Alte ADSL-FRITZ!Box als vorhandene SIP-Telefonanlage','ADSL wird nicht benötigt. Zuerst prüfen, ob Telefonie → Telefoniegeräte → LAN/WLAN (IP-Telefon) vorhanden ist')
p.table(50,145,[100,430,970],['Nr.','Einrichtung','Konkrete Festlegung'],[
('1','Netz verbinden','Switch-Uplink an einen Heimnetz-LAN-Port derFRITZ!Box; ESP-Knoten undPC im gleichen Netz. Kein Gastnetz fürSIP-Telefone.'),
('2','Zentrale anlegen','Telefonie → Telefoniegeräte → Neues Gerät → Telefon → LAN/WLAN(IP-Telefon). Name z.B.Notruf-Labor; eigene SIP-Zugangsdaten vergeben.'),
('3','Gegenstelle anlegen','ZweitesLAN/WLAN-IP-Telefon fürMicroSIP auf dem vorhandenenPC; alternativ vorhandenesTelefon als Sprechgegenstelle.'),
('4','ESP-SIP konfigurieren','Registrar=IP-Adresse derFRITZ!Box, Benutzer/Kennwort genau aus derenGeräteprofil. InterneRufnummer ist davon zu unterscheiden; Zielnummer aus derFRITZ!Box ablesen.'),
('5','Sprachformat','Für den erstenTestG.711A/PCMA8kHz und20-ms-RTP-Pakete vorsehen. Intern16kHzPCM; Zentrale wandelt mitFilter16↔8kHz. Codec-Aushandlung am geliefertenSystem prüfen.'),
('6','Rufablauf','Ruftaster → digitalesRufereignis → Zentrale startetSIP-Anruf zur internenTestgegenstelle. Diese nimmt an; Zentrale routetAudio der ausgewähltenSprechstelle.'),
('7','Ohne Amtsanschluss','InterneGespräche benötigen keinenMobilfunktarif. Für externeFestnetz-/Mobilfunkziele wären eine eingerichteteRufnummer und der passendeTelefoniedienst nötig.')],18)
note(p,830,'Die FRITZ!Box ist weder P100-Decoder nochNotrufleitstelle. Ein normalesTelefon oderMicroSIP genügt zumSprachtest. FürP100 braucht derPC zusätzlich einen passendenProtokollsimulator oder die tatsächlicheTestleitstelle.',19)
note(p,950,'Ohne nutzbareFRITZ!Box-Telefoniefunktion bleibt direkterSIP-IP-zu-IP-Betrieb mitMicroSIP möglich; dafür ist ebenfalls keine neueTelefonie-Hardware nötig. ESP-Firmware undAudio-Treiber sind noch zu entwickeln.',18)

p=add('Was VoIP und Telit jeweils prüfen können','Das EndzielP100 bleibt erhalten; der günstige ersteAufbau prüft noch keinen4G-/5G-Notrufpfad')
p.table(50,145,[360,570,570],['Punkt','VoIP über vorhandeneFRITZ!Box','VorhandenerTelitGT864Quad'],[
('Verbindung','Ethernet oderWLAN; SIP/RTP inSoftware','2G/GSM/GPRS; keinLTE/VoLTE/5G'),
('Zusatzhardware imTest','KeinModem, keinAudiocodec, keineAudioübertrager','FürMCU-Sprachkopplung wiederAudiocodec undanalogeAnpassung nötig; AT-Steuerung überRS232'),
('Was sofort sinnvoll ist','Sprechen/Hören, Rufzustände, Abbruch, Logger, IO-Simulation','SeparaterAT-/GSM-Test mitBestands-MAX3232 und geeigneterSIM'),
('P100','DTMF inbeidenRichtungen inkl.A–D; Zeitabläufe/Quittungen separatimplementieren undprüfen','DTMF-Funktion desModems beweist ebenfalls keinevollständigeP100-Kompatibilität'),
('Perspektive','Transport austauschbar; spätereLTE- oderZweidraht-Stufe bleibtmöglich','NurTestreserve; 2G-Abschaltungen sind angekündigt')],18)
note(p,690,'<b>P100-Testplan:</b> G.711 undInband-DTMF zuerstgezielt messen; Lautstärke, Ton-/Pausendauern und alle16Zeichen prüfen. RFC4733-Telefonereignisse nur verwenden, wennTestleitstelle undgesamterPfad siepassend unterstützen. Identifikation, Quittungen, Wiederholung, Timeout undSprachumschaltung müssen nachSpezifikation getestetwerden; dieFRITZ!Box bestätigtP100 nicht.',19)
note(p,840,'<b>BesonderheitGT864:</b> Seine Mini-USB-förmigeBuchse istbeimQuad eineanalogeAudio-Schnittstelle, keinPC-USB-Datenanschluss. NichtmitUSB5V speisen. DerDB9-Port benötigtRS232-Pegel; hierfür kann derTiny-MAX3232 dienen. FürdenaktuellenVoIP-Aufbau bleibt dasTerminal unverbunden.',19)
note(p,985,'Bundesnetzagentur: Telekom plant2G-Abschaltung zum30.06.2028, Vodafone bisEndeSeptember2028. DerGT864 ist deshalb keinErsatz für die geplanteLTE-Serienlösung. Quelle aufderfolgendenSeite.',18)

p=add('Aufbaufolge, Softwarearbeit und Quellen','Hardware-Konstruktionsplan V0.5; noch keinphysischerAufbau oder lauffähigesGesamt-Firmwarepaket')
p.table(50,145,[100,1400],['Stufe','PrüfbaresErgebnis'],[
('1','Controller einzelnperUSB flashen: Flash/PSRAM, 3,3V und GPIO-Zuordnung prüfen. Auf passendes44-Pin-Breakout achten, keinFNK0091-Pinmapping übernehmen.'),
('2','EthernetmitW5500 oderWLAN: drei eindeutigeMAC-Adressen undDHCP-Zuordnungen. ESP-IDFesp_eth/W5500 imMACRAW-Modus fürlwIP/BSD-Sockets vorsehen; keinezweiteHardware-Socket-Library parallel.'),
('3','Sprechstelle einzeln: Taster/LED, Mikrofonaufnahme, dannLautsprecher mitminimalemPegel. GetrennteEin-/Ausgangsdaten bei gleichemI2S-Takt.'),
('4','FRITZ!Box: SIP-Registrierung derZentrale undMicroSIP; Anrufen, Abheben, Auflegen undRückruf. Firmware braucht eigeneBoard-/Audioanpassung; Espressif-Beispiel ist keinfertigesClone-Image.'),
('5','Zentrale: SD/RTC/OLED, achtTaster und achtLEDs. Zeitgültigkeit, Zustandswechsel undNetzwerkfehler loggen; USB-CDC-Parameter versioniert undatomar speichern.'),
('6','P100-Testgegenstelle ergänzen, danachAEC/Voll-Duplex undFehlerfälle. Später zweiKupfer-Zweidraht-Extenderpaare unddanachLTE-/Notstromstufe qualifizieren.')],17)
sources=[
 ('EspressifSIP/Audio','https://docs.espressif.com/projects/esp-adf/en/latest/solution-center/voice-call.html'),
 ('SIP-Beispiel/Boardanpassung','https://components.espressif.com/components/espressif/adf_examples/examples/sip_cli'),
 ('W5500-Treiber','https://components.espressif.com/components/espressif/w5500'),
 ('FRITZ!Box IP-Telefon','https://fritz.com/apps/knowledge-base/fritz-box-7590-ax/42_ip-telefon-an-fritz-box-anmelden-und-einrichten'),
 ('MicroSIPFAQ','https://www.microsip.org/faq'),
 ('TelitGT864Handbuch','https://www.telic.de/Load/Telemetry/M2M_Terminals/GT864_QUAD/EN_UserManual_GT864-QUAD-PY.pdf'),
 ('2G-Abschaltung','https://www.bundesnetzagentur.de/DE/Fachthemen/Telekommunikation/Breitband/2GAbschaltung/artikel.html'),
 ('MCP23017-DatenblattRev.D','https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP23017-Data-Sheet-DS20001952.pdf')]
note(p,740,'<b>Quellen:</b> '+' · '.join(link(u,t) for t,u in sources),17)
note(p,875,'Tiny-Bestand nach docs/TESTAUFBAU_PICO_H.md und docs/TESTAUFBAU_DEBUG_RTC_USB.md imProjekt dtco_download_pico. AltePico-UF2-Dateien laufen nicht auf demESP32-S3. P100-Protokollspezifikation undLeitstellenparameter werden fürdieImplementierung benötigt.',18)
note(p,985,'DieserStand beschreibt denkostengünstigenLabortest. Fürdie spätereAufzuganwendung bleibenNotstrom, Leitungsüberwachung und definiertesFehlerverhalten eigenerEntwicklungs- undPrüfumfang.',18)

# Add spaces at unit/sentence boundaries in dense prose without changing identifiers.
pdf=OUT/'Testaufbau_ESP32S3_VoIP_V05.pdf'
c=canvas.Canvas(str(pdf),pagesize=(841.89,595.276));c.setTitle('Günstiger ESP32-S3-Versuchsaufbau V0.5')
for n,p in enumerate(pages,1):c.saveState();c.scale(841.89/W,595.276/H);p.draw(c,n);c.restoreState();c.showPage()
c.save()
css='body{font:16px/1.5 Arial;color:#203e52;max-width:1400px;margin:25px auto;padding:0 20px}a{color:#19789b}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #b8cbd5;text-align:left;vertical-align:top}th{background:#edf4f7}.note{padding:15px;background:#edf4f7}.page{width:100%;height:auto;margin:15px 0}small{display:block;color:#586e7a}'
h=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Einkauf Budget V0.5</title><style>{css}</style><h1>Amazon-Einkaufsliste: Budget-Versuchsaufbau</h1><p>V0.5 ·12.12.2026 · <b>{eur(total)} Ethernet / {eur(wifi)} WLAN-Vortest</b>, jeweils zuzüglich etwaiger Versandkosten. Preise ohneCoupons. Bestand wird nicht erneut gekauft. DerEthernet-Warenkorb ist mit5 Positionen /8 Bestelleinheiten abgeglichen; keineBestellung abgesendet.</p><p><a href="https://www.amazon.de/cart">Amazon-Warenkorb</a> · <a href="Testaufbau_ESP32S3_VoIP_V05.pdf">Plan undVerdrahtung alsPDF</a> · <a href="Aufbauanleitung.html">BebilderteAnsicht</a></p><table><tr><th>Menge</th><th>Artikel</th><th>Verwendung</th><th>Einheit</th><th>Summe</th><th>Lieferanzeige</th></tr>'
for i in items:h+=f'<tr><td>{i["qty"]}</td><td><a href="{i["url"]}">{escape(i["name"])}</a><small>{i["asin"]}</small></td><td>{escape(i["use"])}</td><td>{eur(i["price"])}</td><td>{eur(Decimal(i["price"])*i["qty"])}</td><td>{i["stock"]}</td></tr>'
h+='<p></p></table><p class="note">Vorhanden: Lautsprecher, Taster, LEDs, Experimentierboard, Widerstände, Kondensatoren, Jumperkabel, Netzteile, Netzwerkkabel, Switch undFRITZ!Box. OLED, RTC undSD ausTinyDLTNG. Nichtmehrbeschaffen: Freenove-Boards/FNK0091, SIM7600, SGTL5000, Audioisolatoren und24-V-I/O-Bauteile.</p><p>Controller-Angebot mit2Boards+2Breakouts proPackung;2Packungen ergeben4Knoten, einerbleibtReserve. BeiWareneingangLieferumfang,44Pin undN16R8 verifizieren. FürSerieneinsatz erfolgenHersteller- undQualitätsauswahl separat.</p>'
(OUT/'Einkaufsliste_Amazon_V05.html').write_text(clean(h),encoding='utf-8')
(OUT/'Planungsdaten.json').write_text(json.dumps(dict(version='0.5',date='2026-12-12',status='Hardwareplan; Warenkorb mit5 Positionen und8 Bestelleinheiten abgeglichen; keine Bestellung',ethernet_eur=str(total),wifi_eur=str(wifi),items=items,central_gpio=central,station_gpio=station,io=dict(chip='MCP23017',address='0x20',inputs='GPA0..6 + GPB0',outputs='GPA7 + GPB1..7',voltage=3.3,iodira='0x7F',iodirb='0x01'),fritz_model='alte ADSL-FRITZ!Box; genaue Modellnummer unbekannt',sources=sources),ensure_ascii=False,indent=2),encoding='utf-8')
dest=OUT/'seiten';dest.mkdir(exist_ok=True)
subprocess.run(['pdftoppm','-scale-to','1800','-png',str(pdf),str(dest/'aufbau')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
imgs=sorted(dest.glob('aufbau-*.png'));assert len(imgs)==len(pages)
h=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Aufbau Budget V0.5</title><style>{css}</style><h1>ESP32-S3: günstigerVoIP-Testaufbau</h1><p><a href="Testaufbau_ESP32S3_VoIP_V05.pdf">PDFöffnen</a> · <a href="Einkaufsliste_Amazon_V05.html">Amazon-Einkaufsliste81,02€</a></p><ol>'
for n,p in enumerate(pages,1):h+=f'<li><a href="#s{n}">{p.title}</a></li>'
h+='</ol>'
for n,(p,f) in enumerate(zip(pages,imgs),1):h+=f'<section id="s{n}"><h2>{n}. {p.title}</h2><a href="seiten/{f.name}"><img class="page" loading="lazy" src="seiten/{f.name}" alt="{p.title}"></a></section>'
(OUT/'Aufbauanleitung.html').write_text(h,encoding='utf-8')
rev=ROOT/'tmp/budget_v05_review';rev.mkdir(parents=True,exist_ok=True)
for start in range(0,len(imgs),4):
    sheet=Image.new('RGB',(1800,1360),'#dbe4e9');d=ImageDraw.Draw(sheet)
    for k,f in enumerate(imgs[start:start+4]):
        im=Image.open(f);im.thumbnail((884,625));x=8+(k%2)*900;y=30+(k//2)*680;sheet.paste(im,(x,y));d.text((x,y-20),str(start+k+1),fill='black')
    sheet.save(rev/f'review_{start//4+1:02}.png')
(ROOT/'START_HIER.txt').write_text('Aktueller Stand V0.5: guenstiger ESP32-S3-/VoIP-Testaufbau\n\noutput/budget_voip_v05/Aufbauanleitung.html\noutput/budget_voip_v05/Testaufbau_ESP32S3_VoIP_V05.pdf\noutput/budget_voip_v05/Einkaufsliste_Amazon_V05.html\n\n3 aktive ESP32-S3 N16R8 mit guenstigen44-Pin-Breakouts, Ethernet/W5500 oder WLAN-Vortest, FRITZ!Box-SIP und PC-Gegenstelle. 8 Taster +8 LEDs an einem MCP23017-Breakout auf vorhandenem Experimentierboard, ausschliesslich3,3V. Keine24-V-I/O-Karte und keinMobilfunkmodem imaktuellenAufbau.\n\n81,02EUR neueEthernet-Hardware,61,55EUR beimWLAN-Vortest, jeweilszzgl.Versand. Amazon-Warenkorb:5 Positionen,8 Bestelleinheiten,81,02EUR. KeineBestellung abgesendet. V0.1-V0.4 sind historischePlanungen; derenPin- undVersorgungszuordnungen nichtmitV0.5 mischen. Firmware,P100,AEC undUSB-Software bleibenEntwicklungsarbeit.\n',encoding='utf-8')
shutil.copyfile(ROOT/'START_HIER.txt',OUT/'START_HIER.txt')
shutil.make_archive(str(ROOT/'output/Budget_ESP32S3_VoIP_V05'),'zip',root_dir=OUT)
print(json.dumps(dict(pages=len(pages),total=str(total),wifi=str(wifi),output=str(OUT)),ensure_ascii=False))
