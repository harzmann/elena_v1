"""System pin migration and complete sourcing audit, including explicit gaps."""
from pathlib import Path
import json,ast
from html import escape
from urllib.parse import quote
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/io_lochraster_v03';OUT.mkdir(exist_ok=True)
INK='#253C49';NAVY='#203E52';BLUE='#19789B';MUTED='#586E7A';BORDER='#B8CBD5';PALE='#EDF4F7'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
ps=ParagraphStyle('normal',fontName='Customer',fontSize=9.4,leading=13,textColor=HexColor(INK),spaceAfter=7)
small=ParagraphStyle('small',parent=ps,fontSize=8,leading=10.4)
tree=ast.parse((ROOT/'tools/build_esp32_bench.py').read_text(encoding='utf-8-sig').replace('ESP32-S3-Versuchsaufbau V0.1','Freenove-System V0.3'))
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Report'],type_ignores=[]),'Report','exec'))
left=[None,None,4,5,6,7,15,16,17,18,8,3,46,9,10,11,12,13,14,None]
right=[43,44,1,2,42,41,40,39,38,37,36,35,0,45,48,47,21,20,19,None]
pos={v:f'{side}{i+1:02}' for side,ls in [('L',left),('R',right)] for i,v in enumerate(ls) if v is not None}
central=[('SPI2 SCK',12,'W5500 SCK + Tiny OLED CLK/Kontakt14'),('SPI2 MOSI',11,'W5500 MOSI + OLED DIN/Kontakt15'),('SPI2 MISO',13,'W5500 MISO'),('Ethernet CS',10,'W5500 CS'),('Ethernet IRQ',9,'W5500 INT'),('SD SCK',14,'Tiny SD SCK'),('SD MOSI',15,'Tiny SD MOSI'),('SD MISO',16,'Tiny SD MISO'),('SD CS',17,'Tiny SD CS'),('I2C SDA',7,'RTC / Codec / MCP0x20 / I/O0x21'),('I2C SCL',8,'RTC / Codec / MCP0x20 / I/O0x21'),('I2S BCLK',4,'SGTL5000 Pad21'),('I2S LRCLK',5,'SGTL5000 Pad20'),('I2S TX',6,'SGTL5000 DIN Pad7'),('I2S RX',18,'SGTL5000 DOUT Pad8'),('I2S MCLK',21,'SGTL5000 MCLK Pad23'),('Modem TX',1,'SIM7600 HAT Pin8 / Modem RXD'),('Modem RX',42,'SIM7600 HAT Pin10 / Modem TXD')]
station=[('SPE SPI SCK',12,'CN0575 physisch23'),('SPE SPI MOSI',11,'CN0575 physisch19'),('SPE SPI MISO',13,'CN0575 physisch21'),('SPE SPI CS',10,'CN0575 physisch24'),('SPE IRQ',9,'CN0575 physisch22'),('SPE RESET',14,'CN0575 physisch13 / JP9'),('Audio BCLK',4,'INMP441 SCK + MAX98357A BCLK'),('Audio LRCLK',5,'INMP441 WS + MAX98357A LRC'),('Audio TX',6,'MAX98357A DIN'),('Audio RX',18,'INMP441 SD'),('AMP MUTE',15,'MAX98357A SD, über1k; 100k nach GND'),('Ruftaster',16,'Taster nach GND;10k nach3V3 +100nF'),('LED gelb',17,'1k -> LED-Anode, Kathode GND'),('LED grün',21,'1k -> LED-Anode, Kathode GND')]
assert len({x[1] for x in central})==len(central)
assert len({x[1] for x in station})==len(station)
assert not (set(x[1] for x in central+station)&{0,2,3,19,20,35,36,37,43,44,45,46,48})

r=Report(OUT/'Freenove_Systemanschluss_V03.pdf')
r.new('Drei Freenove-S3 mit FNK0091','Verbindliche Variante ab V0.3 | 11.12.2026 | ersetzt den früheren Nano-GPIO-Plan')
r.p('<b>Festlegung:</b> Insgesamt drei Freenove FNK0091 und drei dazu passende Freenove ESP32-S3-WROOM-Board-Lite, Familie FNK0099, konkret FNK0099H / N16R8. Neu kaufen: zwei Breakouts (eines vorhanden) und drei Controller. Bevorzugte Ausführung: ESP32-S3-WROOM-1-N16R8, 16 MB Flash und8 MB PSRAM. Die N8R8-Ausführung hat laut Hersteller dieselben Schnittstellen, sollte bei abweichender Einkaufsvariante aber einheitlich für alle drei gewählt werden. Keine beliebigen DevKitC-Clones in den FNK0091-Sockel stecken.')
r.p('Der vorhandene AZDelivery ESP32-WROOM-32 bleibt als Testreserve. Das7-Zoll-Display wird nicht zusätzlich eingeplant. Ein ESP32-S3 arbeitet in der Zentrale, je einer in Fahrkorb und Maschinenraum. Die bestehenden Zweidraht-/SPoE-Module, Tiny-OLED, RTC, SD-Karte, Audioanpassung und I/O-Karte bleiben funktional erhalten. Die GPIOs werden wie auf den Folgeseiten umgelegt.')
r.p('<b>Orientierung:</b> S3-Board von oben betrachten, Antenne oben, USB-Buchsen unten. In diesem Plan heißen die linken20 Kontakte L01..L20, die rechten R01..R20, jeweils von oben nach unten. Diese L/R-Zahlen sind eigene Positionsbezeichnungen. Maßgeblich sind die zusätzlich angegebenen GPIO-Beschriftungen. Auf dem FNK0091 die zugehörigen S-Anschlüsse per Durchgangsmessung zum S3-Pin zuordnen; mit Stern markierte Beschriftungen sind je Boardfamilie verschieden.')
r.table(['Position','Signal','Position','Signal'],[(f'L{i+1:02}',str(v) if v is not None else ('3V3' if i==0 else 'EN' if i==1 else '5V'),f'R{i+1:02}',str(right[i]) if right[i] is not None else 'GND') for i,v in enumerate(left)],[60,195,60,200])
r.p('Native USB nutzt die vorhandene OTG-Buchse des Freenove-S3. GPIO19/20 bleiben dafür frei. GPIO43/44 hängen an der USB-UART-Schaltung; GPIO2 hat eine LED, GPIO48 eine RGB-LED. GPIO35..37 sind durch PSRAM belegt; Boot-Konfigurationspins0/3/45/46 nicht verwenden. Diese Pins wurden im neuen Peripherieplan ausgespart.')

r.new('Zentrale: neue GPIO-Belegung','Ein Freenove S3-Lite auf FNK0091; alle GPIO-Zahlen sind native ESP32-S3-GPIOs.')
r.table(['Funktion','GPIO','Position','Ziel'],[(a,str(b),pos[b],c) for a,b,c in central],[90,42,52,331])
r.p('Der zentrale MCP23017 an0x20 bleibt wie bisher: GPA0 OLED-CS, GPA1 OLED-D/C, GPA2 OLED-Reset, GPA3 W5500-Reset; GPB0/1 OLED-Taster. Daten/Takt des OLED werden jetzt auf GPIO11/12 gelegt. Physische OLED-Pico-Kontakte bleiben11/12/14/15/16/20/22/36/38 wie im bisherigen OLED-Adapterplan.')
r.p('I/O-Lochraster: J_IO3 -> GPIO7/L06, J_IO5 -> GPIO8/L11; J_IO7 ->3V3_PER vom Traco, J_IO9 ->24-V-Feldabgang, GND gemeinsam. J_IO1 bleibt Reserve. Netzwerk-SPI, SD-SPI und I2S werden nicht mit den früheren Nano-Konstanten betrieben. Die neue Firmwarekonfiguration benötigt die hier festgelegten GPIO-Werte.')
r.p('Weiterhin gelten: W5500 und OLED teilen SPI2 mit gegenseitiger Verriegelung; SD bekommt SPI3; RTC0x68, Codec0x0A und Expander0x20/0x21 teilen I2C. Modem-UART3,3 V verwenden, HAT-UART-Auswahl B, A/C entfernen. Audioübertrager und SGTL5000-Padbelegung bleiben unverändert. P100 und AEC müssen noch in Firmware integriert und erprobt werden.')

r.new('Beide Sprechstellen: neue GPIOs','Zweimal gleich bestücken und verdrahten; unterschiedliche Netzwerkadresse / Stationskennung konfigurieren.')
r.table(['Funktion','GPIO','Position','Ziel'],[(a,str(b),pos[b],c) for a,b,c in station],[90,42,52,331])
r.p('CN0575 physisch Pin2 liefert isolierte5 V. Diese versorgen MAX98357A direkt und das S3-Lite über J_RUN. S3-Lite3V3 an L01 versorgt INMP441 und CN0575 physisch Pin1; GND an R20 und CN0575 Pin6. Keine zusätzliche GND-Verbindung zur Zentrale herstellen. Das SPoE-Aderpaar bleibt an CN0575 P1.1/P1.2. CN0575- und PSE-Jumper sind im bisherigen Versuchsplan beschrieben und ändern sich durch das Freenove-Board nicht.')
r.p('INMP441 L/R bleibt GND. MAX98357A GAIN bleibt offen; beide I2S-Wiedergabeslots identisch senden. Lautsprecher ausschließlich an OUT+ / OUT-. Jeweils100 uF und100 nF nahe am Verstärker,100 nF am Mikrofon. Daten- und Audiobrücken möglichst unter10 cm. Die FNK-Status-LEDs sind zusätzliche Diagnoseanzeigen; sie ersetzen weder Ruftasterstatus noch die16 LEDs auf der I/O-Karte.')

r.new('Freenove: Versorgung richtig anschließen','FNK0091 trennt verschiedene 5-V- und3,3-V-Netze. Sie sind nicht allein anhand der Spannungsbeschriftung austauschbar.')
r.p('<b>Wichtiger Unterschied:</b> Laut FNK0091-Schaltplan besitzt das Breakout VCC-5V/5V0 aus seinem DC-Wandler, USB-5V am MCU-Sockel und einen eigenen +3V3-Regler. Ein mit5V0 beschrifteter Ausgang ist nicht automatisch der5-V-USB-Eingang des gesteckten Controllers. Die DC-Buchse und5V0-Ausgänge bleiben in diesem Aufbau unbenutzt. Niemals24 V in die DC-Buchse stecken; bereits die Eingangselkos sind nur16-V-Typen.')
r.p('<b>5-V-Einspeisung in jedem Gerät:</b> Lokale5 V -> abziehbarer Jumper J_RUN ->5V_LOGIC -> direktes5-V-Pad L20 des S3-Lite (bzw. elektrisch identischer Kontakt P1.20 des MCU-Sockels im FNK-Schaltplan). Vor dem Anschluss vom gewählten Einspeisepunkt zum5-V-Pad des Controllers Durchgang messen. Nicht ungeprüft die benachbarte S-Klemme oder5V0-Leiste verwenden. GND an R20/Breakout-GND. Der Breakout erhält damit USB-5V für Diagnosepuffer und seine Hilfsspannungen.')
r.p('<b>Zentrale:</b> DDR-30G-5 versorgt Modem über eigenen3-A-Abgang. Zweiter1-A-Abgang -> J_RUN ->5V_LOGIC -> S3-L20, Tiny-SD-VCC und Traco-Eingang. Traco-Ausgang3V3_PER versorgt W5500, Codec, OLED, RTC und beide MCP. S3-L01/Board3V3 sowie der FNK-+3V3-Ausgang werden nicht mit3V3_PER verbunden. Reglerausgänge niemals parallel schalten. Native USB-Serviceversorgung muss den Logikstrom tragen können; Strom messen, Funkfunktionen im MCU deaktiviert lassen.')
r.p('<b>Sprechstellen:</b> CN0575-Pin2/5 V -> AMP-VCC und J_RUN -> S3-L20. Die3,3-V-Signalseite von CN0575 und Mikrofon kommt vom S3-L01, nicht vom24-V-Feld und nicht aus einer zusätzlichen Leitung. Der separate FNK-+3V3-Hilfsausgang bleibt im vollständigen Stationsaufbau frei.')
r.p('<b>USB-Service:</b> Alles ausschalten, J_RUN öffnen, dann PC an native OTG-Buchse. Der PC versorgt über S3-L20 den5V_LOGIC-Zweig; externes5V_ROOT bleibt durch J_RUN abgetrennt. Für Modem/PSE/Switch können anschließend24 V wieder eingeschaltet werden. Keine zweite USB-Stromquelle oder FNK-DC-Versorgung parallel anschließen. Nach Service alles aus, USB abziehen, J_RUN wieder schließen. Flashen zunächst mit S3-Lite allein, ohne unversorgte Peripherie.')
r.p('<b>Quellen:</b> <link href="https://github.com/Freenove/Freenove_ESP32_S3_WROOM_Board_Lite" color="#19789B">Freenove S3-Lite: Pinout / Unterlagen</link>; <link href="https://github.com/Freenove/Freenove_Breakout_Board_for_ESP32/blob/master/Freenove_Breakout_Board_for_ESP32_Schematic.pdf" color="#19789B">FNK0091-Schaltplan V1.5</link>. Bei abweichender Platinenrevision vor dem Einschalten die Versorgungspunkte abgleichen. Dieser Plan ist konstruktiv geprüft, noch kein Nachweis eines funktionierenden Notrufsystems.')
r.save()

def rs(code):return 'https://www.reichelt.de/de/de/?ACTION=446&SEARCH='+quote(code)
def am(q):return 'https://www.amazon.de/s?k='+quote(q)
def row(qty,part,code,url,status,note='',price=None):return dict(qty=qty,part=part,code=code,url=url,status=status,note=note,price_eur=price)
io=[
 row(1,'FR4-Lochraster 160x100, mindestens61x37 Einzelpads','UP 832EP','https://www.reichelt.de/de/de/shop/produkt/lochrasterplatine_epoxyd_160x100mm-23950','Shop: ab Lager','Raster vor Bestückung zählen; keine Leiterstreifen',7.90),
 row(1,'MCP23017-E/SP DIP28','MCP 23017-E/SP','https://www.reichelt.de/de/de/shop/produkt/i_o-erweiterung_16bit_1_8_-_5v_seriell_i2c_dip-28-140074','Shop: ab Lager','U1, Adresse0x21',2.15),
 row(2,'Lite-On LTV-847 DIP16','LTV 847','https://www.reichelt.de/de/de/shop/produkt/4-fach_optokoppler_5kv_35v_50ma_50-600_dip-16-76176','Shop: ab Lager','U2/U3',.46),
 row(1,'ST ULN2803A DIP18','ULN 2803A STM','https://www.reichelt.de/de/de/shop/produkt/eight-darlington-trans-arrays_npn_50_v_0_5_a_dip-18-217365','Shop: ab Lager','U4',1.72),
 row(1,'8-fach-DIP-Schalter,2,54x7,62mm','NT 08','https://www.reichelt.de/de/de/shop/produkt/dip-schalter_liegend_8-polig-13534','Shop: ab Lager','SW1: acht einzelne Schalter in einem Gehäuse',.31),
 row(8,'1,2kOhm1W1%, axial, Körper<=12mm','VI MBE04140C1201',rs('VI MBE04140C1201'),'Sortiment bestätigt; deutscher Preis prüfen','R1..8, Raster17,78mm. Hersteller MBE04140C1201FC100'),
 row(8,'4,7kOhm>=0,5W, axial','METALL 4,70K',rs('METALL 4,70K'),'Standardposition; Einzelbestand offen','R9..16,0,6W geeignet, Körper muss zu RM12,70 passen'),
 row(8,'Zener6,8V0,5W DO35','ZF 6,8','https://www.reichelt.de/de/de/shop/produkt/zenerdiode_6_8_v_0_5_w_do-35-23142','Shop: ab Lager','Z1..8; BZX79C6V8 im Angebot, BZX55C6V8 elektrisch geeignete Alternative',.03),
 row(8,'1N4148 DO35','1N 4148 DIO','https://www.reichelt.de/de/de/shop/produkt/schalt-diode_100_v_150_ma_do-35-219454','Katalog: ab Lager','D1..8; antiparallel zur gelbenLED plus OptoLED'),
 row(8,'LED3mm gelb, ca.2V, ohne Vorwiderstand','SLK 3MM GE','https://www.reichelt.de/de/de/shop/produkt/led_3_mm_bedrahtet_gelb_20_mcd_50_-18148','Katalog: ab Lager','LY1..8; keine12/24V-LEDs mit integriertem Widerstand'),
 row(8,'LED3mm rot, ohne Vorwiderstand','LED 3MM RT',rs('LED 3MM RT'),'Standardposition; Einzelbestand offen','LR1..8'),
 row(1,'Widerstandsnetzwerk8x10k, Stern,9Pins','SIL 9-8 10K','https://www.reichelt.de/de/de/shop/produkt/widerstandsnetzwerk_10_kohm_sternschaltung_8wid_9pins-18019','Shop: ab Lager','RN1, gemeinsamer Pin1',.12),
 row(1,'Widerstandsnetzwerk8x100k, Stern,9Pins','SIL 9-8 100K','https://www.reichelt.de/de/de/shop/produkt/widerstandsnetzwerk_100_kohm_sternschaltung_8wid_9pins-18018','Shopanzeige: ab Lager; ältere Seitenfassung','RN2, gemeinsamer Pin1',.16),
 row(1,'10kOhm axial>=0,25W','METALL 10,0K',rs('METALL 10,0K'),'Standardposition; Einzelbestand offen','R17'),
 row(2,'4,7kOhm axial>=0,25W','METALL 4,70K',rs('METALL 4,70K'),'Standardposition; Einzelbestand offen','R18/19 für I2C-Pull-ups; Bestand mit R9..16 zusammenfassen'),
 row(1,'100nF50V Keramik RM2,5','Z5U-2,5 100N',rs('100 nF 50 V RM2,5'),'Standardposition; Einzelbestand offen','C1, ungepolt'),
 row(1,'10uF>=16V Elko RM2,5','RAD 10/35',rs('RAD 10/35'),'Standardposition; Einzelbestand offen','C2, Plus an C51R30'),
 row(1,'100nF50V Keramik RM5,08','X7R-5 100N',rs('X7R-5 100N'),'Standardposition; Einzelbestand offen','C3, ungepolt'),
 row(1,'Stiftleiste2x5 gerade, RM2,54','MPE 087-2-010',rs('MPE 087-2-010'),'Katalog: ab Lager','J_IO',.29),
 row(1,'Passende Buchse2x5 / Kabeladapter','BL 2X05G 2,54',rs('Buchsenleiste 2x5 2,54'),'Standardposition; Einzelbestand offen','Gegenstecker, Pin1 markieren; mechanisch codieren'),
 row(1,'DIP28-Sockel schmal7,62mm','GS 28-S',rs('GS 28-S'),'Standardposition; Einzelbestand offen','U1'),
 row(2,'DIP16-Sockel7,62mm','GS 16',rs('GS 16'),'Standardposition; Einzelbestand offen','U2/U3'),
 row(1,'DIP18-Sockel7,62mm','GS 18',rs('GS 18'),'Standardposition; Einzelbestand offen','U4'),
 row('1Satz','Isolierter Draht0,14/0,25mm² + Blankdraht0,6mm','Schaltdraht / Silberdraht',rs('Schaltdraht isoliert'),'Standardmaterial; Lagerprüfung offen','159 Verbindungen, davon3 Busschienen; etwa8m Signaldraht als Arbeitsvorrat'),
 row('1Satz','0,5-A-DC-Sicherung/Halter, Platinenhalter, Jumper','Aufbauzubehör',rs('Feinsicherung 0,5A Sicherungshalter'),'Standardmaterial; Lagerprüfung offen','24-V-LED-Testzweig; J_RUN separat in jedem Gerät')]

old=json.loads((ROOT/'output/esp32s3_versuchsaufbau_v01/Planungsdaten.json').read_text(encoding='utf-8'))
audit=[]
audit.append(dict(qty=2,part='FNK0091 Breakout zusätzlich (gesamt3)',amazon='ASIN durch Hersteller bestätigt; Live-Angebot nicht abrufbar',amazon_url='https://www.amazon.de/dp/B0CD2512JV',reichelt='Kein passendes FNK0091-Angebot nachgewiesen',fallback='Hersteller FNK0091; Freenove-Pinbelegung beibehalten'))
audit.append(dict(qty=3,part='Freenove S3-WROOM-Lite FNK0099H N16R8',amazon='ASIN B0FRRH9NCP durch Hersteller-Kauflink bestätigt; Live-Bestand offen',amazon_url='https://www.amazon.de/dp/B0FRRH9NCP',reichelt='Kein passendes Freenove-Lite-Angebot nachgewiesen',fallback='Hersteller: https://freenove.com/buy/FNK0099H . Wahlweise1xZweierpack FNK0099K (B0FRRJCDHF) +1xEinzelboard FNK0099H =3 Controller'))
for b in old['bom']:
    if b['ref'] in ['U1-U3','IC1/2','OP1/2','IC3']:continue
    part=b['name'];au='Kein technisch gleiches konkretes Angebot bestätigt';ru='Kein identisches konkretes Angebot bestätigt';url=am(part);fallback=b['shop']+': '+b['url']
    if b['ref']=='NET1':au='W5500-Module im Amazon-Katalog; konkrete Variante/Bestand offen';ru='W5500-Arduino-Shields vorhanden, kein direkter Ersatz des Mini-Moduls'
    if b['ref']=='MIC1/2':au='INMP441-Module im Amazon-Katalog; konkrete Revision/Bestand offen'
    if b['ref']=='AMP1/2':au='AZDelivery ASIN B09PL7DSK5 identifiziert; Packungsgröße und Bestand offen';url='https://www.amazon.de/dp/B09PL7DSK5'
    if b['ref'] in ['PSE1/2','PD1/2']:au='Kein belastbares Angebot gefunden';ru='Kein belastbares Angebot gefunden';fallback='Spezialposition: '+b['shop']+' / Farnell / Mouser; Standard-PoE oder RS485 ist kein Ersatz'
    if b['ref']=='SW1':au='Exaktes Waveshare-Modell nicht bestätigt';ru='Industrieswitch mit24-V-Eingang als Alternative möglich; Modell/10BASE-T-Kompatibilität prüfen'
    if b['ref']=='LS1/2':ru='Visaton FRS5-8: ab Lager laut bisheriger Produktprüfung';fallback='Reichelt Produkt38467'
    if b['ref']=='CODEC1':ru='TEENSYSHD AUDIO4: aktuell NICHT LIEFERBAR,17,30EUR';fallback='SparkFun DEV15845 wie bisher';url=am('Teensy Audio Shield Rev D SGTL5000')
    if b['ref']=='DC1':ru='DDR-30G-5: ab Lager,27,30EUR';fallback='Reichelt Produkt256734'
    if b['ref']=='DC2':ru='TSR1-2433: ab Lager,6,85EUR';fallback='Reichelt Produkt116849'
    if b['ref']=='PS1':ru='P1M-Variante nicht bestätigt; R7B nicht ohne passenden Adapter austauschen'
    if b['ref']=='MODEM1':au='SIM7600-HATs als Suchkandidat; exaktes E-H14952/analoge Audioanschlüsse prüfen';fallback='Welectron14952 wie bisher; VoLTE+Sprach-SIM erforderlich'
    audit.append(dict(qty=b['qty'],part=part,amazon=au,amazon_url=url,reichelt=ru,fallback=fallback))
audit.extend([dict(qty=1,part='MCP23017 für OLED-Steuerung in der Zentrale',amazon='Nicht nötig: Reichelt vorziehen',amazon_url=am('MCP23017 DIP28'),reichelt='MCP23017-E/SP ab Lager; zusätzlich zum U1 auf I/O-Karte',fallback='Reichelt Produkt140074'),dict(qty='nachBestand',part='Tiny OLED / SD-Modul / DS3231 / SD-Karte',amazon='Vorhanden, nicht neu kaufen',amazon_url='https://www.amazon.de/',reichelt='Vorhanden, nicht neu kaufen',fallback='Tiny-Bestandsunterlagen'),dict(qty='1Satz',part='Übriges Systemzubehör: Audio-Passive, TRS/TRRS, Antennen, USB, SPE-/RJ45-Kabel, DC-Verteiler, Sicherungen',amazon='Standardzubehör; keine vollständige Einzel-Lagerbestätigung',amazon_url=am('Elektronik Kabel TRRS 3.5mm Breakout'),reichelt='Standardzubehör; genaue Mengen im bisherigen Systemplan, I/O-Zubehör hier separat',fallback='SPE-Kits: Gegenstecker und2 RJ45-Patchkabel enthalten; Bedarf vor Zukauf abgleichen')])
css='body{font:15px/1.5 Arial;color:#203e52;max-width:1450px;margin:30px auto;padding:0 20px}a{color:#19789b}table{border-collapse:collapse;width:100%;margin-bottom:25px}th,td{padding:9px;border-bottom:1px solid #b8cbd5;text-align:left;vertical-align:top}th{background:#edf4f7}.note{background:#edf4f7;padding:18px}small{display:block;color:#586e7a}@media print{body{font-size:10px}tr{break-inside:avoid}}'
html=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Einkauf und Bezugsprüfung V0.3</title><style>{css}</style><h1>Einkauf und Bezugsprüfung: Freenove + I/O-Lochraster</h1><p>Stand11.12.2026. Keine Bestellung ausgeführt. Preise/Lageranzeigen sind keine Reservierung.</p>'
html+='<p class="note"><b>Festgelegt:</b>2 zusätzliche FNK0091,3 passende Freenove ESP32-S3-WROOM-Lite FNK0099H (N16R8). Insgesamt3 Breakouts. Das vorhandene AZDelivery-WROOM bleibt Testreserve. Das7-Zoll-Display ist nicht Teil dieses Aufbaus.<br><b>Ergebnis der Bezugsprüfung:</b>Ein vollständiger, aktuell bestätigter Einkauf ausschließlich über Amazon und Reichelt ist nicht nachgewiesen. Besonders die4 SPE/SPoE-Boards bleiben Spezialpositionen außerhalb dieser beiden Anbieter. Reichelt führt den Codec, meldet ihn aber nicht lieferbar. Amazon-Seiten waren öffentlich nicht abrufbar; dort identifizierte ASINs oder Suchlinks sind ausdrücklich keine Lagerbestätigung.</p>'
html+='<p><a href="Freenove_Systemanschluss_V03.pdf">Neue Freenove-GPIO-Zuordnung und Versorgung</a> · <a href="IO_Bestueckung_Verdrahtung_A3.pdf">Bestückungs- und Lötansichten</a> · <a href="Loetverbindungen.html">Lötverbindungen zum Abhaken</a></p>'
html+='<h2>I/O-Karte: vollständiger Bedarf</h2><p>Die Liste enthält alle62 bestückten Bauteile sowie Sockel, Gegenstecker und Aufbauzubehör. Suchlinks ohne Produktprüfung sind als offene Einzelposition gekennzeichnet. Bei zusammengefassten Widerständen R9..16 undR18/19 insgesamt10 Stück4,7k bestellen;0,6W passt für beide Zwecke.</p><table><tr><th>Menge</th><th>Bauteil</th><th>Reichelt Artikel/Link</th><th>Lieferprüfung</th><th>Preis/Stück</th><th>Hinweis</th></tr>'
for b in io:
    pr='offen' if b['price_eur'] is None else f"{b['price_eur']:.2f} EUR"
    html+=f"<tr><td>{b['qty']}</td><td>{escape(b['part'])}</td><td><a href='{escape(b['url'],quote=True)}'>{escape(b['code'])}</a></td><td>{escape(b['status'])}</td><td>{pr}</td><td>{escape(b['note'])}</td></tr>"
html+='</table><p>Budget I/O-Karte mit Kleinmaterial etwa30-50EUR ohne Versand, Testcontroller und externe24-V-Versorgung. Kein verbindlicher Komplettpreis, da mehrere Kleinpositionen noch ohne aktuelle Einzelpreisbestätigung sind.</p>'
html+='<h2>Gesamter Notruf-Versuchsaufbau: Amazon/Reichelt-Prüfung</h2><table><tr><th>Menge</th><th>Position</th><th>Amazon</th><th>Reichelt</th><th>Folgerung/Alternative</th></tr>'
for b in audit:html+=f"<tr><td>{b['qty']}</td><td>{escape(b['part'])}</td><td><a href='{escape(b['amazon_url'],quote=True)}'>{escape(b['amazon'])}</a></td><td>{escape(b['reichelt'])}</td><td>{escape(b['fallback'])}</td></tr>"
html+='</table><h2>Quellen zu den vorhandenen Teilen</h2><ul>'
sources=[('Freenove Hersteller-Kauflink: FNK0099H / N16R8 / B0FRRH9NCP','https://freenove.com/buy/FNK0099H'),('Freenove Hersteller-Kauflink: FNK0099K / Zweierpack / B0FRRJCDHF','https://freenove.com/buy/FNK0099K'),('FNK0091: Hersteller-Kompatibilität','https://store.freenove.com/products/fnk0091'),('FNK0091: Schaltplan und Ressourcen','https://github.com/Freenove/Freenove_Breakout_Board_for_ESP32'),('S3-Lite: Hersteller-Pinout und Tutorials','https://github.com/Freenove/Freenove_ESP32_S3_WROOM_Board_Lite'),('AZDelivery-WROOM-ASIN-Zuordnung: technisches Datenblatt','https://m.media-amazon.com/images/I/817fyF%2BHDDL.pdf'),('Waveshare7-Zoll: GPIO-Belegung','https://docs.waveshare.com/ESP32-S3-Touch-LCD-7'),('MAX98357A-ASIN-Zuordnung','https://m.media-amazon.com/images/I/81hdP7scgEL.pdf'),('Codec bei Reichelt: Nichtverfügbarkeit','https://www.reichelt.de/de/de/shop/produkt/teensy_shield_-_microsd_audio_f_teensy_4_0-275591')]
for a,b in sources:html+=f'<li><a href="{escape(b,quote=True)}">{escape(a)}</a></li>'
html+='</ul></html>';(OUT/'Einkauf_Amazon_Reichelt_V03.html').write_text(html,encoding='utf-8')
(OUT/'Beschaffungsdaten.json').write_text(json.dumps(dict(date='2026-12-11',io_bom=io,system_audit=audit,central_gpio=central,station_gpio=station,board_positions=pos,sources=sources),ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(system_pdf_pages=r.page,io_bom_rows=len(io),system_audit_rows=len(audit),new_breakouts=2,new_s3=3,total_breakouts=3,GPIO_check='PASS',amazon_live_stock='NOT_VERIFIED'),ensure_ascii=False))
