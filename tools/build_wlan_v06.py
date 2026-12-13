"""Current WLAN-only plan and PC P100 simulator specification; no simulator implementation."""
from pathlib import Path
from html import escape
import ast,json,math,subprocess,shutil,re
from decimal import Decimal
from PIL import Image,ImageDraw
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/wlan_p100_v06';OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,1131
NAVY='#203E52';BLUE='#19789B';GREEN='#228565';ORANGE='#C78029';PURPLE='#78629C';INK='#253C49';MUTED='#586E7A';BORDER='#B8CBD5';PALE='#EDF4F7';LIGHT='#F6F9FB'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))
s=(ROOT/'tools/build_amazon_ethernet_v04.py').read_text(encoding='utf-8-sig').replace('ESP32-S3 / Ethernet-Versuchsaufbau V0.4','ESP32-S3 / WLAN und P100-PC-Testgegenstelle V0.6')
tree=ast.parse(s)
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Page'],type_ignores=[]),'Page','exec'))
tree=ast.parse((ROOT/'tools/build_budget_v05.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='clean'],type_ignores=[]),'clean','exec'))
old_para,old_table,old_text=Page.para,Page.table,Page.text
def para(self,x,y,w,text,*args,**kw):return old_para(self,x,y,w,clean(text),*args,**kw)
def table(self,x,y,widths,heads,rows,*args,**kw):return old_table(self,x,y,widths,[clean(v) for v in heads],[[clean(v) for v in row] for row in rows],*args,**kw)
def text(self,x,y,t,*args,**kw):return old_text(self,x,y,clean(t),*args,**kw)
Page.para=para;Page.table=table;Page.text=text
old=json.loads((ROOT/'output/budget_voip_v05/Planungsdaten.json').read_text(encoding='utf-8'))
items=[i for i in old['items'] if i['asin']!='B07JLFN3T1']
total=sum(Decimal(i['price'])*i['qty'] for i in items)
assert total==Decimal('61.55') and sum(i['qty'] for i in items)==5
central=[]
for a,g,t in old['central_gpio']:
    if a.startswith('W5500 / OLED SCK'):central.append(('OLED SCK',g,'OLED Pico-Steckkontakt14 / CLK'))
    elif a.startswith('W5500 / OLED MOSI'):central.append(('OLED MOSI',g,'OLED Kontakt15 / DIN'))
    elif not a.startswith('W5500'):central.append((a,g,t))
station=[r for r in old['station_gpio'] if not r[0].startswith('W5500')]
for rows in [central,station]:assert len({r[1] for r in rows})==len(rows)
pages=[]
def add(t,sub=''):
    p=Page(t,sub);pages.append(p);return p
def note(p,y,t,sz=19):return p.para(55,y,1490,t,sz)
def link(u,t):return f'<link href="{escape(u)}" color="#19789B">{escape(t)}</link>'
def eur(v):return f'{float(v):.2f}'.replace('.',',')+' €'

p=add('Festgelegt: drei ESP32-S3 und PC im selben WLAN','V0.6 | 12.12.2026 | Der PC simuliert die Leitstelle; für diesen Versuch ist kein Internet erforderlich')
for x,title,sub in [(50,'FAHRKORB','Mikrofon, Verstärker, Lautsprecher, Taster'),(565,'ZENTRALE','OLED, RTC, SD, 8 Taster und 8 LEDs'),(1080,'MASCHINENRAUM','Mikrofon, Verstärker, Lautsprecher, Taster')]:
    p.parent(x,160,470,220,title,sub)
    p.block(x+50,245,370,75,'ESP32-S3 N16R8','integriertes2,4-GHz-WLAN')
p.block(550,530,500,95,'VORHANDENER WLAN-ROUTER','FRITZ!Box als Access Point; SIP-Telefonie optional',PURPLE)
for x,tx in [(285,640),(800,800),(1315,960)]:p.line([(x,320),(x,450),(tx,450),(tx,530)],BLUE,3,dash=True)
p.block(550,780,500,110,'PC IM SELBEN NETZ','SIP/RTP + P100-Simulator + Headset',GREEN)
p.line([(800,625),(800,780)],GREEN,3,dash=True)
p.text(850,715,'Direkter SIP-Anruf zur PC-IP',19,GREEN,True)
note(p,935,'Die FRITZ!Box muss für diesen Weg keine IP-Telefone registrieren können: Sie stellt das WLAN bereit. Der PC kann auch per LAN am selben Router hängen. WLAN-Client-Isolation darf die Teilnehmer nicht voneinander trennen. Alle Geräteknoten benötigen lokal5V.',19)
note(p,1020,'Die drei Ethernetmodule sind aus dem Warenkorb entfernt. Aktuell:4 Positionen /5 Bestelleinheiten /61,55€ Warenwert; keine Bestellung abgesendet.',18)

p=add('Aktuelle Amazon-Einkaufsliste: nur WLAN','Die ausgewählten Controllerbilder zeigen eine PCB-Antenne; die externe IPEX-Antenne wird ausdrücklich als optional bezeichnet')
p.table(50,145,[100,760,190,190,260],['Menge','Artikel / Link','Einheit','Summe','Verwendung'],[
 (i['qty'],f'<b>{escape(i["name"])}</b><br/>{link(i["url"],i["asin"])}',eur(i['price']),eur(Decimal(i['price'])*i['qty']),i['use']) for i in items],18)
note(p,650,'<b>Gesamt61,55€</b>, zuzüglich etwaiger Versandkosten. Zwei Controller-Zweiersets ergeben vierESP32-S3 und vier passendeBreakouts; drei werden verwendet, einer bleibt Reserve. Der Warenkorb wurde auf genau diese vier Artikelgruppen abgeglichen.',20)
note(p,790,'<b>Bestand:</b> Mikrofon-Verstärker benötigen die vorhandenen Lautsprecher. Taster, LEDs, Experimentierboard, Widerstände, Kondensatoren, Jumperkabel und5-V-/USB-C-Netzteile sind vorhanden. OLED, RTC undSD-Modul/SD-Karte stammen ausTiny DLTNG. Router undPC werden weiterverwendet.',19)
note(p,945,'Das ist eine Hardwareauswahl für den Versuchsaufbau. Passende ESP-Firmware und ein vollständiger P100-Simulator sind noch zu entwickeln. Die Anleitung beschreibt keinen bereits lauffähigen oder unabhängig geprüften P100-Protokollstapel.',19)

p=add('Zentrale: OLED, Logger und Eingangs-/Ausgangssimulation','WLAN benötigt keine zusätzlichen GPIO-Leitungen. GPIO9,10,13 bleiben nach Wegfall des W5500 frei')
p.table(50,145,[360,180,960],['Funktion','ESP32-S3','Ziel'],[(a,'GPIO'+str(g),t) for a,g,t in central],18)
note(p,760,'<b>MCP23017 bei0x20:</b> Taster1–7 anGPA0–6, Taster8 anGPB0; jeweils10k nach3,3V undTaster nachGND. LED1 anGPA7, LED2–8 anGPB1–7; jeweils Ausgang→1k→LED-Anode, Kathode→GND. RESET hoch, A0/A1/A2 anGND. GPA7/GPB7 ausschließlich alsAusgänge.',18)
note(p,875,'BeiBANK=0 zuerstOLATA=0 undOLATB=0, dannIODIRA=0x7F / IODIRB=0x01. Eingangsbyte=(GPIOA &amp;0x7F) | ((GPIOB &amp;1)&lt;&lt;7). Logger erfasst Zustandswechsel und gültige RTC-Zeit. GPIO19/20 bleiben fürUSB-CDC frei.',18)
note(p,975,'OLED Kontakt36 undRTC/MCP-VCC an3,3V, alleGND verbinden; I2C-Pull-ups nur nach3,3V. SD-VCC nur bei der dokumentierten5-V-Modulvariante an5V. FürCR2032 die RTC-Ladefunktion deaktivieren.',18)

p=add('Beide Sprechstellen: Audio und Rufbedienung','Derselbe Aufbau für Fahrkorb und Maschinenraum; W5500 sowie dessen fünf Signalleitungen entfallen vollständig')
p.table(50,145,[390,180,930],['Funktion','ESP32-S3','Verbindung'],[(a,'GPIO'+str(g),t) for a,g,t in station],18)
note(p,700,'<b>Audio:</b> INMP441 VDD an3,3V, GND undL/R anGND. MAX98357A VIN an5V, GND gemeinsam, GAIN offen. Lautsprecher nur zwischenOUT+ undOUT−. Beim Reset SD unter0,05V und bei Freigabe über1,5V prüfen; der1k-Pulldown muss zur tatsächlichenModulbestückung passen.',18)
note(p,825,'<b>Versorgung:</b> vorhandenesUSB-C-Netzteil oder geregeltes5V/2A-Netzteil mit passend gepolter5,5/2,5-mm-Buchse. Für höherenLautsprecherstrom5V sternförmig aufMCU undVerstärker verteilen. Keine12V auf den passivenBreakout geben. VorPC-USB externe5V trennen; keine zwei speisendenQuellen parallel.',18)
note(p,965,'Geplant: intern16kHz/16-Bit-PCM, I2S mit32-Bit-Slots. Mikrofon im linkenSlot; Wiedergabe in beidenSlots gleich. KurzeI2S-Leitungen, vorhandene100nF plus220–470µF zur5-V-Stützung. WLAN-Antenne außerhalb großerMetallflächen halten.',18)

p=add('PC als P100-Testgegenstelle: echter Audiopfad','SIP stellt den Anruf her. RTP transportiert Sprache und P100-Töne; ein zusätzliches Hardwaremodem ist nicht nötig')
p.block(50,160,350,95,'ESP32-ZENTRALE','SIP-Anruf zur PC-IP')
p.block(600,160,420,95,'PC: SIP / RTP','Annehmen, Auflegen, G.711A',GREEN)
p.block(1150,160,390,95,'PC: P100-ZUSTANDSAUTOMAT','DTMF empfangen und senden',GREEN)
p.line([(400,208),(600,208)],BLUE,3);p.line([(1020,208),(1150,208)],GREEN,3)
p.table(50,350,[400,1100],['PC-Funktion','Geplantes Verhalten'],[
('Verbindungssteuerung','Anruf vom ESP annehmen; SIP-Status, Verbindungsaufbau und Abbruch mit Zeitstempel protokollieren.'),
('DTMF im Audiokanal','Empfangene RTP-Audiodaten dekodieren, alle16 DTMF-Zeichen erkennen und Quittungstöne zurück alsAudio senden. Nicht überLautsprecher undPC-Mikrofon schleifen.'),
('P100-Nachrichten','Alarm-/Testmeldung, Gerätekennung undPrüfsumme auswerten. Parameter undAblauf nach der gewähltenP100-Variante implementieren; 2N-Erweiterungen getrennt behandeln.'),
('Testabläufe','GültigesTelegramm bestätigen; Prüfsummenfehler, Wiederholung, fehlende oder verspäteteQuittung undVerbindungsabbruch gezielt simulieren.'),
('Sprachphase','Nach erfolgreicherProtokollphase aufHeadset-Gespräch wechseln; AuswahlFahrkorb/Maschinenraum an derZentrale prüfen.'),
('Auswertung','Rohzeichen, dekodierteFelder, gesendeteAntworten, Zeitmessungen undoptionalAudioaufzeichnung exportieren.')],18)
note(p,925,'<b>MicroSIP ist die ersteSprachgegenstelle.</b> Für die automatisierteP100-Simulation braucht es einen eigenenSIP/RTP-Endpunkt mitProtokolllogik, z.B. aufPJSIP-Basis, oderAsterisk plusTestanwendung aufdemPC. EinSoftphone allein bildet dieseLeitstellenlogik nicht ab.',19)

p=add('Konkreter Start im WLAN und später über das Internet','Empfohlen: zuerst gleicherAccess Point, direkterSIP-Anruf, dannP100-Automatik; dieFRITZ!Box bleibt zunächst nurNetzwerkgerät')
p.table(50,145,[100,1400],['Schritt','Einrichtung / Erfolgskriterium'],[
('1','ESP32-S3 an2,4-GHz-WLAN anmelden. PC imgleichenHeimnetz; keineGastnetz-/Client-Isolation. DHCP-Zuordnungen fürZentrale undSprechstellen festhalten.'),
('2','Sprach-Vortest: MicroSIP aufWindows-PC mitHeadset. Local Account / direkteIP-Telefonie nutzen. Beispieladresse sip:PC-IP:5060 nur mittatsächlich konfiguriertemSIP-Port verwenden.'),
('3','ESP-Firmware: WLAN undSIP/RTP integrieren, Ziel-PC-IP setzen. G.711A8kHz/20ms vorsehen. Internes16kHzPCM gefiltert nach8kHz und zurückwandeln. Board-/I2S-Anpassung istneu zuentwickeln.'),
('4','ZunächstAnrufen, Annehmen, Sprechen, Hören undAuflegen prüfen. Windows-Firewallfreigabe fürgewählteTestsoftware imprivatenTestnetz; tatsächlicheSIP-/RTP-Ports derSoftware verwenden.'),
('5','P100-Testmodus: automatischerPC-Endpunkt übernimmtAudio undProtokoll. Inband-DTMF zuerst; keineVAD/Unterdrückung aufP100-Tönen. RFC4733 erst nachgezielterAbstimmung separatprüfen.'),
('6','Internet ist technischmöglich, benötigt zusätzlich einen erreichbarenSIP-/RTP-Pfad. ZweiGeräte hinterRoutern können nichtallein anhandprivaterIP-Adressen direktverbundenwerden. Später VPN zwischenTestnetzen oderSIP-Server mitMedienvermittlung nutzen; NAT-Verhalten beiderSeiten prüfen.')],17)
sources=[('EspressifSIP-Beispiel undP2P','https://components.espressif.com/components/espressif/adf_examples/examples/sip_cli'),('MicroSIP direktIP-zu-IP','https://www.microsip.org/faq'),('2N P100-Beschreibung','https://www.2n.com/pl-PL/faqs/Functionality-of-the-P100-Protocol-in-2N-Lift-Products-kA05x000000XjzICAS'),('Asterisk: SIP/RTP durchNAT','https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/Configuring-res_pjsip-to-work-through-NAT/')]
note(p,825,'<b>Prüfgrenze:</b> Ein selbstgebauterP100-Simulator ist einEntwicklungswerkzeug. Sender undSimulator können denselbenFehler enthalten. VollständigeKompatibilität wird später zusätzlich mit einerunabhängigenLeitstelle unddemgewähltenÜbertragungsweg geprüft.',18)
note(p,960,'<b>Quellen:</b> '+' · '.join(link(u,t) for t,u in sources),17)

pdf=OUT/'WLAN_P100_PC_Testkonzept_V06.pdf'
c=canvas.Canvas(str(pdf),pagesize=(841.89,595.276));c.setTitle('WLAN und P100-PC-Testgegenstelle V0.6')
for n,p in enumerate(pages,1):c.saveState();c.scale(841.89/W,595.276/H);p.draw(c,n);c.restoreState();c.showPage()
c.save()
data=dict(version='0.6',date='2026-12-12',status='WLAN-Warenkorb geprüft; Simulator undFirmware noch nicht implementiert',positions=4,order_units=5,goods_eur=str(total),items=items,central_gpio=central,station_gpio=station,io=old['io'],network='2.4GHz WLAN; PC im selben IP-Netz; SIP direkt',p100='DTMF imRTP-Audiopfad; PC-Simulator geplant',sources=sources)
(OUT/'Planungsdaten.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
dest=OUT/'seiten';dest.mkdir(exist_ok=True)
subprocess.run(['pdftoppm','-scale-to','1800','-png',str(pdf),str(dest/'wlan')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
imgs=sorted(dest.glob('wlan-*.png'));assert len(imgs)==len(pages)
css='body{font:16px/1.5 Arial;color:#203e52;max-width:1450px;margin:25px auto;padding:0 20px}a{color:#19789b}img{width:100%;height:auto}table{width:100%;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #b8cbd5;text-align:left;vertical-align:top}th{background:#edf4f7}'
h=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>WLAN/P100 V0.6</title><style>{css}</style><h1>WLAN-Aufbau mit P100-Testgegenstelle auf dem PC</h1><p>Aktuell61,55€ Warenwert. VierPositionen / fünfBestelleinheiten imAmazon-Warenkorb geprüft. KeineBestellung abgesendet. Hardware-Konstruktionsplan; Firmware undPC-P100-Simulator noch nichtimplementiert.</p><p><a href="WLAN_P100_PC_Testkonzept_V06.pdf">PDFöffnen</a> · <a href="Einkaufsliste_Amazon_V06.html">AktuelleEinkaufsliste</a></p>'
for n,(p,f) in enumerate(zip(pages,imgs),1):h+=f'<h2>{n}. {p.title}</h2><a href="seiten/{f.name}"><img loading="lazy" src="seiten/{f.name}" alt="{p.title}"></a>'
(OUT/'Aufbauanleitung.html').write_text(clean(h),encoding='utf-8')
h=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>WLAN-Einkaufsliste</title><style>{css}</style><h1>Amazon: WLAN-Testaufbau61,55€</h1><p>Stand12.12.2026. W5500 entfernt;4Positionen /5Bestelleinheiten imWarenkorb. EtwaigeVersandkosten zusätzlich. KeineBestellung abgesendet.</p><p><a href="https://www.amazon.de/cart">Warenkorböffnen</a> · <a href="Aufbauanleitung.html">WLAN-Aufbau undPC-Testkonzept</a></p><table><tr><th>Menge</th><th>Artikel</th><th>Einheit</th><th>Summe</th></tr>'
for i in items:h+=f'<tr><td>{i["qty"]}</td><td><a href="{i["url"]}">{escape(i["name"])}</a><br/>{escape(i["use"])}</td><td>{eur(i["price"])}</td><td>{eur(Decimal(i["price"])*i["qty"])}</td></tr>'
(OUT/'Einkaufsliste_Amazon_V06.html').write_text(clean(h+'</table>'),encoding='utf-8')
rev=ROOT/'tmp/wlan_v06_review';rev.mkdir(parents=True,exist_ok=True)
for start in range(0,len(imgs),4):
    sheet=Image.new('RGB',(1800,1360),'#dbe4e9');d=ImageDraw.Draw(sheet)
    for k,f in enumerate(imgs[start:start+4]):
        im=Image.open(f);im.thumbnail((884,625));x=8+(k%2)*900;y=30+(k//2)*680;sheet.paste(im,(x,y));d.text((x,y-20),str(start+k+1),fill='black')
    sheet.save(rev/f'review_{start//4+1:02}.png')
start='Aktuell V0.6: WLAN-only / PC als P100-Testgegenstelle\n\noutput/wlan_p100_v06/Aufbauanleitung.html\noutput/wlan_p100_v06/WLAN_P100_PC_Testkonzept_V06.pdf\noutput/wlan_p100_v06/Einkaufsliste_Amazon_V06.html\n\nWarenkorb geprüft:4Positionen /5Bestelleinheiten /61,55EUR, keineBestellung. W5500entfernt. DreiESP32-S3 plusPC imselben2,4GHz-WLAN; FRITZ!Box alsAccessPoint, Telefoniefunktion nichtvorausgesetzt. PC-SIP/RTP/P100-Simulator undESP-Firmware sind geplant, nochnichtimplementiert. IO:8Taster/8LEDs überMCP23017 wieV0.5; GPA7/GPB7 nurAusgänge. HistorischeVersionenV0.1–V0.5 nichtalsaktuellenNetzwerkplanverwenden.\n'
(ROOT/'START_HIER.txt').write_text(start,encoding='utf-8');(OUT/'START_HIER.txt').write_text(start,encoding='utf-8')
shutil.make_archive(str(ROOT/'output/WLAN_P100_PC_V06'),'zip',root_dir=OUT)
print(json.dumps(dict(output=str(OUT),pages=len(pages),goods=str(total)),ensure_ascii=False))
