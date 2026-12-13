"""Customer-facing ESP32-S3 concept, six A3 vector pages."""
from pathlib import Path
import ast, math, json
from html import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor

ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output'/'kundenkonzept_freenove_v03';OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,1131
NAVY='#203E52'; BLUE='#19789B'; GREEN='#228565'; ORANGE='#C78029'; PURPLE='#78629C'
INK='#253C49'; MUTED='#586E7A'; BORDER='#B8CBD5'; PALE='#EDF4F7'; LIGHT='#F6F9FB'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))

def header(s,title,sub,page):
    s.text(35,47,title,30,NAVY,True);s.text(35,79,sub,18,MUTED)
    s.line([(35,101),(1565,101)],BORDER,1)
    s.text(35,1110,'Kundenkonzept V0.3 | 11.12.2026 | Versuchsaufbau: Funktion und Zuverlässigkeit werden noch erprobt.',13,MUTED)
    s.text(1565,1110,f'Blatt {page}/6',13,MUTED,False,'end')

def note(s,lines,y=1000):
    s.rect(35,y,1530,86,PALE,PALE,0,9)
    s.lines(55,y+28,lines,17,28)

def overview():
    s=Scene();header(s,'Modulares Aufzugnotrufsystem mit ESP32-S3','Drei Freenove ESP32-S3 auf FNK0091 verbinden Sprechstellen, Mobilfunk und Ereignisaufzeichnung.',1)
    s.parent(35,145,250,375,'VERSORGUNG')
    s.block(55,225,210,90,'Externes Netzteil',['230 V -> 24 V'],ORANGE)
    s.block(55,365,210,100,'Spannungswandler',['24 V -> 5 V','5 V -> 3,3 V'],ORANGE)
    s.pair([(160,315),(160,365)],ORANGE)
    s.parent(330,145,860,375,'ZENTRALE IM MASCHINENRAUM','ESP32-S3 Nr.1 steuert Verbindung, Status und Aufzeichnung.')
    s.block(350,225,235,105,'Bedienung + Datenspeicher',['OLED / SD-Karte / Echtzeituhr','Vorhanden aus Tiny DLTNG'])
    s.block(630,225,220,105,'Steuerung',['S3 auf FNK0091','USB-Konfiguration'])
    s.block(900,225,270,105,'4G-Sprachverbindung',['SIM7600E-H / VoLTE','Audioanpassung'],PURPLE)
    s.block(350,390,500,90,'Zwei Zweidrahtanschlüsse',['Switch + 2 Speisemodule: Daten und Energie'])
    s.block(900,390,270,90,'8/8-I/O-Aufsteckkarte',['8 Eingänge / 8 Ausgänge','16 LEDs zum Testen'])
    s.line([(585,275),(630,275)],BLUE,3)
    s.line([(850,275),(900,275)],PURPLE,3)
    s.line([(740,330),(740,390)],BLUE,3)
    s.line([(850,435),(900,435)],BLUE,3)
    s.pair([(265,270),(305,270),(305,360),(330,360)],ORANGE)
    s.parent(1235,145,330,225,'NOTRUFZENTRALE')
    s.lines(1255,222,['Spricht mit den Personen.','Anlagenkennung und Meldungen','über das P100-Protokoll.','Leitstellentest ist ein Prüfschritt.'],17,30)
    s.line([(1170,275),(1235,275)],PURPLE,3,True)
    s.parent(1235,410,330,110,'SERVICE-PC')
    s.lines(1255,473,['Einstellungen und Logexport via USB'],16,23)
    s.line([(1190,460),(1235,460)],BLUE,3)
    for x,label,n in [(35,'SPRECHSTELLE FAHRKORB',2),(855,'SPRECHSTELLE MASCHINENRAUM',3)]:
        s.parent(x,710,710,270,label,f'ESP32-S3 Nr.{n}; die beiden Sprechstellen sind gleich aufgebaut.')
        s.block(x+20,790,190,115,'Zweidraht-Empfänger',['Daten + Strom','isolierte 5-V-Versorgung'])
        s.block(x+250,790,180,115,'Steuerung',['S3 auf FNK0091','Echoauslöschung'])
        s.block(x+470,790,220,115,'Sprechen + Bedienen',['Mikrofon / Lautsprecher','Taster / 2 Status-LEDs'],GREEN)
        s.line([(x+210,845),(x+250,845)],BLUE,3)
        s.line([(x+430,845),(x+470,845)],GREEN,3)
    s.pair([(465,480),(465,610),(20,610),(20,845),(55,845)])
    s.pair([(760,480),(760,645),(840,645),(840,845),(875,845)])
    s.text(35,575,'FAHRKORB: genau 2 Betriebsadern',21,BLUE,True)
    s.text(870,620,'MASCHINENRAUM: genau 2 Betriebsadern',21,BLUE,True)
    note(s,['Je Sprechstelle laufen Sprache, Steuerdaten und Energie über dasselbe Aderpaar.',
            'USB, Speicher und I/O befinden sich an der Zentrale. Notstrom mit Akku ist als spätere Erweiterung vorgesehen.'])
    return s

def wires():
    s=Scene();header(s,'Welche Leitungen werden angeschlossen?','Zwei getrennte Kabel zu den Sprechstellen; alle Mikrofon- und Lautsprecherleitungen bleiben innerhalb der Sprechstelle.',2)
    s.parent(35,145,445,490,'ZENTRALE')
    s.block(55,225,310,110,'Anschluss Fahrkorb',['PSE1: Zweidraht-Speisung'])
    s.block(55,425,310,110,'Anschluss Maschinenraum',['PSE2: Zweidraht-Speisung'])
    for y in [265,300,465,500]:s.circle(455,y,5,'white',BLUE,2)
    s.parent(1080,145,485,210,'FAHRKORB')
    s.block(1140,225,405,100,'CN0575 + komplette Sprechstelle',['Ader A -> P1.1; Ader B -> P1.2'])
    s.parent(1080,395,485,210,'MASCHINENRAUM')
    s.block(1140,455,405,100,'CN0575 + komplette Sprechstelle',['Ader A -> P1.1; Ader B -> P1.2'])
    for y in [265,300,465,500]:
        s.line([(460,y),(1140,y)],BLUE,2.7)
        s.circle(1110,y,5,'white',BLUE,2)
    s.text(775,226,'K1: 2 Adern',23,BLUE,True,'middle')
    s.text(775,424,'K2: 2 Adern',23,BLUE,True,'middle')
    s.text(775,340,'Daten und Strom gemeinsam',18,BLUE,False,'middle')
    s.text(775,544,'Keine zusätzliche Masseader',18,BLUE,False,'middle')
    s.parent(35,680,715,260,'IM ZENTRALENGEHÄUSE')
    s.block(55,760,270,125,'ESP32-S3 / Trägerplatine',['USB zum Service-PC','5 V / 3,3 V / I2C'])
    s.block(415,760,315,125,'I/O-Lochrasterkarte',['10 Steckkontakte (2x5)','8 Schalter + 16 Test-LEDs'])
    s.line([(325,815),(415,815)],BLUE,8)
    s.text(370,908,'Aufgesteckt, keine Leitung durch den Aufzugsschacht',17,BLUE,False,'middle')
    s.parent(805,680,760,260,'VERSORGUNG UND SERVICE')
    s.lines(825,755,['Netzteil -> Zentrale: 2 Adern (+24 V, 0 V).','Zentrale -> Service-PC: 1 USB-C-Datenkabel.','I/O-Versuch: alle Testschalter und LEDs direkt auf der Karte.','Spätere externe Melder / Lasten: zusätzliche lokale Feldleitungen.','USB und externe 5-V-Einspeisung über J_RUN umschalten.'],18,35)
    note(s,['Für den ersten Tischversuch: je 5 m Kupferkabel, ein verdrilltes Aderpaar verwenden.',
            'Längere Strecken und bewegtes Hängekabel werden separat ausgelegt und geprüft; kein Parallelanschluss beider Sprechstellen.'])
    return s

def central():
    s=Scene();header(s,'Zentrale: die untergeordneten Baugruppen','Ein ESP32-S3 übernimmt die Anlagenlogik. Audio-, Netzwerk- und Speicherfunktionen sind als einzelne Module aufgebaut.',3)
    s.parent(35,145,1530,825,'ZENTRALE IM MASCHINENRAUM')
    s.block(600,415,340,185,'Freenove S3 + FNK0091',['Notrufablauf und P100','Kommunikation mit beiden Stationen','USB-Konfiguration / Ereignisprotokoll'])
    s.block(55,225,400,120,'Anzeige und Bedienung',['Tiny SH1107 OLED + 2 Tasten','SPI-Daten; Steuerleitungen über MCP23017'])
    s.block(55,445,400,120,'Datenspeicher',['Tiny SD-Modul + microSD-Karte','Eigener SPI-Bus für das Logging'])
    s.block(55,695,400,120,'Zeit und Steuersignale',['Tiny DS3231-RTC + Pufferbatterie','MCP23017: OLED-Steuerung / I/O-Bus'])
    s.block(1090,215,455,125,'Mobilfunk / Notrufzentrale',['SIM7600E-H, 4G / VoLTE + Sprach-SIM','Antenne; Rufaufbau und Verbindungsstatus'],PURPLE)
    s.block(1090,445,455,125,'Sprachschnittstelle',['SGTL5000-Codec + 2 Audioübertrager','Wandelt digitale Sprache in Modem-Audio'],GREEN)
    s.block(1090,695,455,125,'Anschluss beider Sprechstellen',['W5500 -> Ethernet-Switch','2x ADIN1100D2Z: Zweidraht + Speisung'])
    s.block(600,225,340,100,'Service-PC über USB',['Konfiguration / RTC stellen / Logexport'])
    s.block(600,735,340,100,'I/O-Aufsteckkarte',['I2C + 3,3 V + 24-V-Feldabgang'])
    s.line([(455,285),(530,285),(530,445),(600,445)],BLUE,2.5)
    s.line([(455,505),(600,505)],BLUE,2.5)
    s.line([(455,755),(550,755),(550,565),(600,565)],BLUE,2.5)
    s.line([(770,325),(770,415)],BLUE,2.5)
    s.line([(940,455),(1000,455),(1000,280),(1090,280)],PURPLE,2.5)
    s.line([(940,505),(1090,505)],GREEN,3)
    s.line([(1310,445),(1310,340)],GREEN,3)
    s.line([(940,555),(1000,555),(1000,755),(1090,755)],BLUE,2.5)
    s.line([(770,600),(770,735)],BLUE,2.5)
    s.text(965,490,'I2S',15,GREEN)
    s.text(960,250,'UART',15,PURPLE)
    s.lines(55,905,['Versorgung intern: 5 V für ESP32-S3 und SD; eigener 3,3-V-Regler für Codec, OLED, RTC, Ethernet und Expander.',
                         'Blau: Steuerdaten / Netzwerk. Grün: Sprache. Violett: Mobilfunk. Die exakten GPIOs stehen im technischen Verdrahtungsplan.'],17,30)
    note(s,['P100 wird in der Software der Zentrale umgesetzt. Modem und Codec liefern die Telefonie- und Audioschnittstellen.',
            'Vorhandene Tiny-Bauteile werden neu verdrahtet; die bisherige Pico-Firmware muss für den ESP32-S3 portiert werden.'])
    return s

def station():
    s=Scene();header(s,'Sprechstelle: Daten, Strom und Sprache vor Ort','Dieses Blockdiagramm gilt gleichermaßen für Fahrkorb und Maschinenraum. Jede Station hat ihren eigenen ESP32-S3.',4)
    s.parent(35,145,1530,825,'AKTIVE SPRECHSTELLE')
    s.parent(75,225,420,595,'CN0575-ZWEIDRAHTMODUL','Fertiges ADI-Evaluierungsboard')
    s.block(95,330,380,125,'Datenempfänger',['10BASE-T1L -> SPI-Ethernet','ADIN1110'])
    s.block(95,625,380,125,'Energieempfänger',['SPoE -> isolierte 5 V','Keine lokale Steckdose nötig'],ORANGE)
    s.block(640,350,380,180,'Freenove S3 + FNK0091',['SPI-Netzwerk und Rufsteuerung','I2S-Audio mit Echoauslöschung','Taster und Statusausgabe'])
    s.block(640,695,380,100,'Bedienung / Status',['Ruftaster + gelbe und grüne LED'])
    s.block(1145,225,380,110,'Mikrofon',['INMP441, digital über I2S','3,3 V vom ESP32-S3'],GREEN)
    s.block(1145,450,380,130,'Verstärker',['MAX98357A, digital über I2S','5 V aus dem Zweidrahtmodul'],GREEN)
    s.block(1145,695,380,100,'Lautsprecher',['8 Ohm, lokal an OUT+ / OUT-'],GREEN)
    s.line([(475,395),(640,395)],BLUE,3)
    s.text(555,378,'SPI + IRQ + Reset',16,BLUE,False,'middle')
    s.line([(830,530),(830,695)],BLUE,3)
    s.line([(1145,280),(1070,280),(1070,385),(1020,385)],GREEN,3,arrow=True)
    s.line([(1020,485),(1145,485)],GREEN,3,arrow=True)
    s.line([(1335,580),(1335,695)],GREEN,3,arrow=True)
    s.pair([(475,685),(580,685),(580,490),(640,490)],ORANGE)
    s.pair([(580,685),(1080,685),(1080,550),(1145,550)],ORANGE)
    s.text(625,663,'5 V + lokale Masse',17,ORANGE)
    s.text(75,865,'2-Ader-Anschluss:',18,BLUE,True)
    s.pair([(75,920),(275,920),(275,820)])
    s.text(305,925,'Genau 2 Adern: Daten und Strom über dasselbe Paar',20,BLUE,True)
    s.lines(640,845,['Der ESP32-S3 erzeugt lokal 3,3 V für Mikrofon und CN0575-Logik.',
                          'Mikrofon und Lautsprecher sitzen mechanisch getrennt im Gehäuse.',
                          'Die Echoauslöschung erhält das Wiedergabesignal als Referenz.'],17,31)
    note(s,['Alle Mikrofon-, Lautsprecher- und Tasterleitungen bleiben innerhalb dieser Baugruppe.',
            'Die Stationsversorgung ist gegenüber der Zentrale galvanisch getrennt. Es wird keine zusätzliche Masseader verlegt.'])
    return s

def led(s,x,y,col,label):
    s.circle(x,y,10,col,col,1);s.text(x,y+30,label,14,INK,False,'middle')

def io():
    s=Scene();header(s,'I/O-Erweiterung: acht Eingänge, acht Ausgänge','Aufsteckbare Lochrasterbaugruppe mit lokalen Schaltern und 16 Anzeige-LEDs für einen vollständig sichtbaren Funktionstest.',5)
    s.parent(35,145,1530,360,'LOCHRASTERKARTE: FUNKTIONSBLÖCKE')
    s.block(55,225,300,120,'8 Eingangsschalter',['Je Schalter: 24 V an / aus','Je Eingang eine gelbe LED'])
    s.block(410,225,300,120,'Eingangsanpassung',['Vorwiderstand + Z-Diode','2x Vierfach-Optokoppler'])
    s.block(765,225,300,120,'MCP23017, 0x21',['16 digitale Kanäle','I2C zum Zentral-ESP32'])
    s.block(1120,225,425,120,'Ausgangstreiber ULN2803A',['8 Transistoren schalten gegen 0 V','Je Ausgang eine rote Test-LED'])
    for a,b in [(355,410),(710,765),(1065,1120)]:s.line([(a,280),(b,280)],BLUE,3,arrow=True)
    for i in range(8):
        led(s,100+i*76,425,'#E7B63B',f'E{i+1}')
        led(s,960+i*76,425,'#D95750',f'A{i+1}')
    s.text(55,475,'Gelb zeigt den tatsächlich bestromten Eingangspfad.',17,MUTED)
    s.text(905,475,'Rot zeigt den tatsächlich geschalteten Testausgang.',17,MUTED)
    s.parent(35,545,1530,410,'EINFACHE KANALSCHALTUNGEN - JEWEILS ACHTMAL VORHANDEN')
    s.text(55,605,'Eingang E1:',20,BLUE,True)
    s.block(55,640,180,80,'24 V + Schalter',None,ORANGE)
    s.block(285,640,255,80,'1,2 kOhm / 1 W',['danach Z-Diode 6,8 V'])
    s.block(590,640,200,80,'LED gelb',['sichtbar am Eingang'])
    s.block(840,640,235,80,'Optokoppler-LED',['Rückleitung nach 0 V'])
    s.block(1170,640,375,80,'Optokoppler-Transistor',['3,3-V-Pull-up -> MCP-Eingang'])
    for a,b in [(235,285),(540,590),(790,840)]:s.line([(a,680),(b,680)],BLUE,3)
    s.line([(1075,680),(1170,680)],BLUE,3,True)
    s.text(55,785,'Ausgang A1:',20,BLUE,True)
    s.block(55,815,250,80,'+24 V -> 4,7 kOhm',None,ORANGE)
    s.block(360,815,250,80,'LED rot',['Testlast direkt auf der Karte'])
    s.block(665,815,410,80,'ULN-Ausgang DO1 -> 0 V',['MCP schaltet den Transistor ein / aus'])
    s.block(1170,815,375,80,'Zentrale über J_IO',['10 Steckkontakte: I2C + Versorgung'])
    s.line([(305,855),(360,855)],ORANGE,3)
    s.line([(610,855),(665,855)],ORANGE,3)
    s.line([(1545,855),(1555,855),(1555,375),(915,375),(915,345)],BLUE,2)
    note(s,['Die roten LEDs sind bereits die acht Testlasten. Externe Relais oder Verbraucher sind für den ersten Test nicht nötig.',
            'Spätere Lasten: maximal 50 mA je Kanal einschließlich LED im Versuch. Keine potentialfreien Kontakte; Platine nur spannungslos stecken.'])
    return s

def power():
    s=Scene();header(s,'Versorgung: vom Netzteil bis zu den Sprechstellen','Der erste Aufbau nutzt ein geschlossenes externes 24-V-Netzteil. Die Zweidrahtmodule versorgen beide Sprechstellen.',6)
    s.parent(35,145,380,790,'NETZ UND 24-V-VERTEILUNG')
    s.block(55,225,340,100,'Externes Tischnetzteil',['Mean Well GST120A24-P1M','230 V -> 24 V / 5 A'],ORANGE)
    s.block(55,395,340,100,'Hauptschalter + Sicherung',['24-V-Verteilung mit Einzelabgängen'],ORANGE)
    s.pair([(225,325),(225,395)],ORANGE)
    s.lines(55,555,['24 V / PSE1: Sicherung 1 A','24 V / PSE2: Sicherung 1 A','24 V / Switch: 0,5 A','24 V / 5-V-Wandler: 2 A','24 V / I/O-Feld: 1 A'],18,42)
    s.rect(55,810,340,90,'#FFFAF1',ORANGE,1.3,8,True)
    s.lines(225,845,['Spätere Erweiterung:','USV + Akku mit Überwachung'],17,25,ORANGE,True,'middle')
    s.parent(470,145,1095,790,'VERBRAUCHER UND LOKALE SPANNUNGEN')
    s.block(490,215,340,105,'DDR-30G-5',['24 V -> 5 V / 6 A','Zentrale und Modem'],ORANGE)
    s.block(935,215,300,105,'5V_LOGIC über J_RUN',['ESP32-S3 / SD-Modul','Traco-Regler -> 3,3-V-Peripherie'],ORANGE)
    s.block(1290,215,255,105,'4G-Modem',['Eigener 5-V-Abgang','Sicherung 3 A'],ORANGE)
    s.pair([(830,265),(935,265)],ORANGE)
    s.pair([(830,295),(865,295),(865,355),(1415,355),(1415,320)],ORANGE)
    s.block(490,445,340,100,'2x PSE-Speisemodul',['24 V -> Zweidrahtspeisung'],ORANGE)
    s.block(1025,425,520,105,'Fahrkorb: SPoE-Empfänger',['Isolierte 5 V -> ESP32-S3 + Verstärker','S3-3V3 -> Mikrofon + Datenempfänger'],ORANGE)
    s.block(1025,615,520,105,'Maschinenraum: SPoE-Empfänger',['Isolierte 5 V -> ESP32-S3 + Verstärker','S3-3V3 -> Mikrofon + Datenempfänger'],ORANGE)
    s.pair([(830,475),(1025,475)],BLUE)
    s.pair([(830,515),(900,515),(900,665),(1025,665)],BLUE)
    s.text(850,451,'2 Adern',16,BLUE,True)
    s.text(915,641,'2 Adern',16,BLUE,True)
    s.block(490,615,340,105,'Ethernet-Switch + I/O',['24 V direkt aus Einzelabgang','I/O-LEDs aus 24-V-Feldzweig'],ORANGE)
    s.pair([(395,445),(450,445),(450,265),(490,265)],ORANGE)
    s.pair([(450,445),(450,495),(490,495)],ORANGE)
    s.pair([(450,495),(450,665),(490,665)],ORANGE)
    s.lines(490,797,['USB-Service: J_RUN öffnen, bevor ein PC-USB-Kabel angeschlossen wird.',
                          'USB versorgt dann ESP32-S3 und Logik. Modem und Netzwerkteile bleiben am externen Netzteil.',
                          'Der Prototyp enthält noch keinen Akku. Notstromfunktion wird separat ergänzt und getestet.'],17,34)
    note(s,['Orange: interne Energieverteilung. Blaues Aderpaar: Daten und Energie gemeinsam; je Sprechstelle eigener Anschluss.',
            'Keine zusätzlichen 5-V- oder Masseadern zu den Stationen. Eine endgültige Leistungs- und Notstrombilanz folgt aus den Messungen.'])
    return s

scenes=[overview(),wires(),central(),station(),io(),power()]
names=['01_Systemuebersicht','02_Leitungsverbindungen','03_Detail_Zentrale','04_Detail_Sprechstelle','05_Detail_IO_LED','06_Detail_Versorgung']
c=canvas.Canvas(str(OUT/'Kundenkonzept_Freenove_V03.pdf'),pagesize=(1190.55,841.89))
c.setTitle('ESP32-S3 Zweidrahtnotruf: Kundenkonzept und Detaildiagramme')
for s,n in zip(scenes,names):
    s.svg(OUT/(n+'.svg'));c.saveState();c.scale(1190.55/W,1190.55/W);s.pdf(c);c.restoreState();c.showPage()
c.save()
(OUT/'Kurzbeschreibung.txt').write_text('''Kundenkonzept V0.3, 11.12.2026

Die Zentrale im Maschinenraum verbindet zwei aktive Sprechstellen mit einer Notrufzentrale über 4G-Mobilfunk. Drei Freenove ESP32-S3 auf je einem FNK0091 übernehmen die Steuerung: einer in der Zentrale, je einer im Fahrkorb und im Maschinenraum. Jede Sprechstelle benötigt ein eigenes verdrilltes Aderpaar. Sprache, Daten und Stromversorgung laufen gemeinsam über diese zwei Adern.

Die Zentrale besitzt eine USB-Schnittstelle für Einstellungen und Logexport. OLED, SD-Modul und Echtzeituhr aus Tiny DLTNG werden weiterverwendet. Aufgezeichnet werden technische Ereignisse und Schaltzustände. Eine I/O-Karte mit 10 Steckkontakten (2x5) wird direkt auf die Trägerbaugruppe gesteckt.

Im Versuch wird die I/O-Karte auf Lochraster aufgebaut. Acht Schalter erzeugen Eingangszustände; acht gelbe LEDs zeigen diese an. Acht rote LEDs bilden die Ausgangstestlasten. Die Ausgänge schalten gegen 0 V und sind im Versuch auf 50 mA einschließlich LED begrenzt. Externe Relais sind für den ersten Test nicht nötig.

Ein geschlossenes externes Netzteil liefert 24 V. Lokale Wandler erzeugen 5 V und 3,3 V. Die Zweidrahtempfänger liefern isolierte 5 V in den Sprechstellen. Ein Akku mit Notstromüberwachung ist eine spätere Erweiterung. P100, VoLTE-Netzverträglichkeit, Sprachqualität und Fehlerverhalten müssen am Versuchsaufbau noch nachgewiesen werden.

Seiten: Systemübersicht; Leitungsverbindungen; Detail Zentrale; Detail Sprechstelle; Detail I/O mit LEDs; Detail Versorgung.
''',encoding='utf-8')
print(json.dumps(dict(output=str(OUT),pages=6,svg=names),ensure_ascii=False))
