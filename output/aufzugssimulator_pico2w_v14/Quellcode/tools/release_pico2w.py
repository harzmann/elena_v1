"""Render the Pico 2 W port guide and previews; verify and package its own release."""
from pathlib import Path
from html import escape
import json,shutil,hashlib,zipfile,subprocess,re
import struct
from PIL import Image,ImageDraw,ImageFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,PageBreak,Spacer,Image as PdfImage,Preformatted
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent if ROOT.name=='Quellcode' else ROOT.parent/'output/aufzugssimulator_pico2w_v14'
TMP=ROOT.parent/'tmp/pico2w_port/review';TMP.mkdir(exist_ok=True,parents=True)
report=json.loads((OUT/'Buildnachweis.json').read_text(encoding='utf-8'));tests=json.loads((OUT/'Testbericht.json').read_text(encoding='utf-8'))
assert report['board']=='pico2_w' and tests['success']
storage_tests=json.loads((OUT/'Storage_Testbericht.json').read_text(encoding='utf-8'))
helper=json.loads((OUT/'RTCSync_Nachweis.json').read_text(encoding='utf-8'))
assert storage_tests['success'] and helper['self_test']
assert hashlib.sha256((OUT/helper['name']).read_bytes()).hexdigest()==helper['sha256']
for rel,value in helper['sources'].items():assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==value,rel
assert hashlib.sha256((ROOT/'src/rtcsync_payload.h').read_bytes()).hexdigest()==helper['payload_sha256']
screens=OUT/'display';screens.mkdir(exist_ok=True)
for path in (OUT/'raw_lcd').glob('*.ppm'):
 if not path.stem.startswith('anim_'):Image.open(path).save(screens/(path.stem+'.png'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26)
preview=Image.new('RGB',(1520,590),'#eef5f7');d=ImageDraw.Draw(preview)
for i,(stem,title) in enumerate([('menu_start','Start-/Stopp-Menü'),('state_5','Fahransicht'),('overload','Tür, Last und Überlast')]):
 x=15+i*505;d.text((x,15),title,font=font,fill='#17374b');preview.paste(Image.open(screens/(stem+'.png')).resize((480,480),Image.Resampling.NEAREST),(x,60))
d.text((15,552),'240 x 240 RGB565 - Firmware-Renderer, keine Hardwareaufnahme',font=font,fill='#546975');preview.save(OUT/'LCD_Vorschau.png')
preview=Image.new('RGB',(1520,590),'#eef5f7');d=ImageDraw.Draw(preview)
for i,(stem,title) in enumerate([('sd_space','SD-Diagnose / freier Platz'),('usb_pc','SD beim PC / RTC-Sync'),('usb_ejected','Nach Windows-Auswerfen')]):
 x=15+i*505;d.text((x,15),title,font=font,fill='#17374b');preview.paste(Image.open(screens/(stem+'.png')).resize((480,480),Image.Resampling.NEAREST),(x,60))
d.text((15,552),'Beispielwerte aus dem Firmware-Renderer; CA = Stand vor USB-Freigabe',font=font,fill='#546975');preview.save(OUT/'SD_USB_Vorschau.png')
frames=[Image.open(p).copy() for p in sorted((OUT/'raw_lcd').glob('anim_*.ppm'),key=lambda p:int(p.stem.split('_')[1]))]
if frames:frames[0].save(OUT/'LCD_Fahrt.gif',save_all=True,append_images=frames[1:],duration=200,loop=0,disposal=2)
# Validate physical outer pixel perimeter in the exported, colored frames too.
for p in screens.glob('*.png'):
 im=Image.open(p).convert('RGB');assert im.size==(240,240)
 for x in range(240):assert im.getpixel((x,0))==(0,0,0) and im.getpixel((x,239))==(0,0,0),p
 for y in range(240):assert im.getpixel((0,y))==(0,0,0) and im.getpixel((239,y))==(0,0,0),p

pdfmetrics.registerFont(TTFont('Port','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('PortBold','C:/Windows/Fonts/arialbd.ttf'))
body=ParagraphStyle('PortBody',fontName='Port',fontSize=9.5,leading=13.7,spaceAfter=9,textColor=HexColor('#17374b'))
title=ParagraphStyle('PortTitle',fontName='PortBold',fontSize=25,leading=29,spaceAfter=15,textColor=HexColor('#17374b'))
small=ParagraphStyle('PortSmall',parent=body,fontSize=8,leading=11,spaceAfter=0)
story=[];md=[];html=[]
def section(t):
 if story:story.append(PageBreak());html.append('</section>')
 story.append(Paragraph(escape(t),title));md.append('# '+t);html.append('<section><h1>'+escape(t)+'</h1>')
def p(t):story.append(Paragraph(escape(t),body));md.append(t+'\n');html.append('<p>'+escape(t)+'</p>')
def image(name,w=495):
 im=Image.open(OUT/name);story.append(PdfImage(str(OUT/name),width=w,height=w*im.height/im.width));story.append(Spacer(1,10));md.append(f'![{name}]({name})');html.append(f'<img src="{name}" alt="{name}">')
def table(head,rows,widths):
 t=Table([[Paragraph(escape(str(s)),small) for s in row] for row in [head]+rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#dceef0')),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#f2f7f9'),HexColor('#ffffff')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]));story.append(t);story.append(Spacer(1,10))
 md.append('| '+' | '.join(head)+' |\n| '+' | '.join(['---']*len(head))+' |\n'+'\n'.join('| '+' | '.join(map(str,row))+' |' for row in rows));html.append('<table><tr>'+''.join('<th>'+escape(s)+'</th>' for s in head)+'</tr>'+''.join('<tr>'+''.join('<td>'+escape(str(s))+'</td>' for s in row)+'</tr>' for row in rows)+'</table>')
def code(t):story.append(Preformatted(t,ParagraphStyle('PortCode',fontName='Courier',fontSize=8,leading=11,spaceAfter=12)));md.append('```text\n'+t+'\n```');html.append('<pre>'+escape(t)+'</pre>')

section('Aufzugssimulator Pico 2 W')
p('Firmware V1.4.0 | 12. Dezember 2026 | RP2350 / 4 MB Flash | Waveshare Pico-LCD-1.3, ST7789, 240 x 240 Pixel.')
image('LCD_Vorschau.png')
p('Die neue Farbfirmware übernimmt fünf Haltestellen, realzeitbasierte Fahr- und Türabläufe, Last, Notrufsignal, neun Fehlerprofile, Start-/Stopp-Menü, RTC, SD-Log und I2C-Slave 0x42. Der umlaufende Rand bleibt auf allen LCD-Seiten exakt einen Pixel schwarz. Schacht und Fahrkorb nutzen die verfügbare Höhe; Türen öffnen mittig, die Last erscheint als grüner bzw. roter Balken.')
p('Wichtig beim Umrüsten: Die SD- und RTC-Leitungen werden neu verdrahtet. Das LCD belegt GP13 für die Hintergrundbeleuchtung sowie GP16/18/19 für Joystick und Taster. Diese Pins dürfen nicht nach dem bisherigen SD-Plan angeschlossen bleiben. Auch die spätere I2C-Verbindung wechselt auf neue Pins.')
p('Firmware: aufzug_sim_pico2_w.uf2. BOOTSEL halten, Pico-2-W-Micro-USB mit dem PC verbinden, BOOTSEL loslassen und diese UF2 auf das BOOTSEL-Laufwerk RP2350/RP2350A kopieren. Die Datei enthält eine RP2350-Arm-Secure-Kennung und wird mit dem offiziellen SDK/picotool erzeugt. Eine RP2040-UF2 gehört auf das bisherige Pico-H-Ziel.')
p('Zum Simulieren den Pico ohne PC-Datenverbindung an einer dauerhaft aktiven Powerbank starten. Das Menü wartet auf STARTEN: A wählt, B bestätigt. BEENDEN setzt den virtuellen Aufzug ins EG zurück; PAUSE erhält den Ablauf. MODUS wählt Normal, Demo oder Manuell. Zur Kartenentnahme SD FREI wählen und die sichtbare Freigabe abwarten.')
p('Neu: freier SD-Speicher auf der Diagnoseseite; SD als USB-Datenträger am PC; Windows-Zeithelfer Aufzug-RTCSync.exe aus der Firmware auf die SD kopiert. Die PC-Verbindung beendet die Simulation automatisch und gibt die Karte exklusiv für Windows frei.')
p('Die Portierung ist gebaut und auf dem Host geprüft. Ein angeschlossener Pico 2 W mit LCD, DS3231 und SD wurde nicht physisch getestet. Farben, Displayausrichtung, Joystick, RTC-Backup und reale Speicher-/I2C-Zugriffe müssen am aufgebauten Gerät abgenommen werden.')

section('Neue externe Verdrahtung')
p('Die folgende Tabelle nennt GPIO-Nummern (GP), physische Pico-Pins und die linke HAT-Leiste des vorhandenen Pico-To-HAT. Die drei Nummerierungen unterscheiden sich. GP0/GP1 sind am Adapter bestückungsabhängig geroutet: 27/28 oder 16/18. Vor Anschluss Durchgang von Pico-Pin 1/2 messen oder direkt die Pico-Netze benutzen.')
pins=[['SD MISO / DO','GP4','6','8'],['SD CS','GP5','7','10'],['SD SCK / CLK','GP6','9','31'],['SD MOSI / DI','GP7','10','26'],['SD VCC, bekanntes 5-V-Modul','VBUS','40','2 oder 4'],['SD GND','GND','38','6'],['RTC SDA / I2C0','GP0','1','27 oder 16, messen'],['RTC SCL / I2C0','GP1','2','28 oder 18, messen'],['RTC VCC','3V3 OUT','36','1 oder 17'],['RTC GND','GND','38','6'],['Später I2C1-Slave SDA','GP26','31','37'],['Später I2C1-Slave SCL','GP27','32','13'],['Später I2C-Masse','GND','38','6']]
table(['Anschluss','Netz','Pico-Pin','HAT-Pin'],pins,[225,65,65,140])
p('SD bleibt auf SPI0 mit 1 MHz. Die DS3231 liegt auf I2C0, Adresse 0x68, 100 kHz. Der Simulator ist auf I2C1 ein Slave mit Adresse 0x42; die spätere Notruf-Gegenstelle ist Master. SDA/SCL-Pull-ups ausschließlich nach 3,3 V; etwa 4,7 kOhm unter Berücksichtigung bereits bestückter Widerstände.')
p('Die bekannte 5-V-SD-Modulvariante mit eigenem 3,3-V-Regler/Puffer darf aus VBUS versorgt werden. Ein reines 3,3-V-Breakout entsprechend seinem Datenblatt versorgen. GPIO-Signale bleiben 3,3 V. RTC aus 3V3; Batterie/Ladeschaltung wie bisher prüfen. Vorhandenes MAX3232 und weitere Tiny-Zusatzmodule abstecken, besonders von GP0/GP1.')
p('Nur eine USB-Stromquelle verwenden. Zusatzversorgung am Pico-To-HAT frei lassen. Zum autonomen Betrieb die PC-Verbindung gegen eine dauerhaft aktive Powerbank tauschen; es werden keine Reglerausgänge parallel verbunden.')

section('LCD und Taster bedienen')
table(['LCD-Funktion','GPIO / physischer Pico-Pin'],[['ST7789 DC / CS','GP8 / Pin11; GP9 / Pin12'],['SPI1 SCK / MOSI','GP10 / Pin14; GP11 / Pin15'],['RESET / Backlight','GP12 / Pin16; GP13 / Pin17'],['A / B','GP15 / Pin20; GP17 / Pin22'],['X / Y','GP19 / Pin25; GP21 / Pin27'],['Joystick oben / unten','GP2 / Pin4; GP18 / Pin24'],['Joystick links / rechts','GP16 / Pin21; GP20 / Pin26'],['Joystick drücken','GP3 / Pin5']],[220,275])
table(['Bedienung','Wirkung'],[['A kurz','Menü öffnen bzw. nächsten Eintrag wählen.'],['B kurz','Menü bestätigen; auf Statusseiten Pause / Weiter.'],['Joystick oben / unten / Druck','Vorherige / nächste Auswahl; bestätigen.'],['Joystick links / rechts','Vorherige / nächste Statusseite; Menü wird geschlossen.'],['X','Aktiven Simulationslauf pausieren / fortsetzen.'],['Y bzw. A lang','Menü öffnen / ohne Aktion zurückkehren.'],['B mindestens 1,5 s','Sichere SD-Freigabe anfordern; Diagnose SD FREI abwarten.']],[180,315])
p('Alle neun Taster-/Joystick-Netze sind aktive LOW-Eingänge mit Pull-ups und 30 ms Entprellung. Aktionen werden beim Loslassen ausgelöst. Ein beim Einschalten gehaltener Taster löst beim ersten Loslassen keine Aktion aus. Das Menü pausiert die Simulation nicht von selbst.')
p('Die drei Statusseiten sind Fahrt, Rufe/Betrieb und Diagnose. UTC bleibt UTC. Die Farbansicht zeigt die volle Zustandsbezeichnung, aktuelle Etage und Richtung, Ziel, Position, Geschwindigkeit, Last und Türöffnung. Ein grüner Punkt bedeutet aktiver Lauf, gelb Pause, grau gestoppt. Überlast wird rot dargestellt.')
p('Das LCD wird über SPI1 mit 32 MHz und 16-Bit-RGB565 angesteuert. Ein statischer 115200-Byte-Bildpuffer wird per TX-DMA übertragen. Der Puffer wird erst nach Ende von DMA und SPI-Übertragung neu gezeichnet. SPI0 und Core 1 bleiben für die SD zuständig. Bildaktualisierung: 5 Hz.')

section('SD-Erkennung und freier Platz')
image('SD_USB_Vorschau.png')
p('Mit Joystick rechts/links zur Diagnose wechseln. Dort stehen freier und gesamter Speicher in MiB, Karten-/Logstatus und RTCSYNC TOOL OK bzw. FEHLT. 1 MiB entspricht 1.048.576 Byte. Die Gesamtkapazität bezeichnet den nutzbaren FAT-Datenbereich; sie ist kleiner als die Herstellerangabe der Karte.')
p('Der freie Platz wird beim Start und alle zehn Sekunden mit FatFs ermittelt. Ein erkannter Datenträger und erfolgreiches Logging werden getrennt behandelt: Eine volle Karte kann erkannt sein, obwohl das Log nicht mehr geschrieben werden kann. Bei ungültiger Kapazität zeigt das Display FREI -- MIB und einen Fehlerstatus.')
p('Im USB-Modus steht FREI CA ... für den Stand direkt vor der Übergabe. Danach greift die Firmware nicht mehr auf das Dateisystem zu; Änderungen am PC sind daher nur im Windows-Explorer aktuell sichtbar. Der Kapazitätswert im Bild ist ein Beispielwert, keine Messung einer angeschlossenen Karte.')
p('FAT32 empfohlen. Es erfolgt keine automatische Formatierung. Eine unformatierte, elektrisch lesbare Karte kann der PC formatieren; danach sicher auswerfen und den Pico neu starten. Bei fehlender Karte meldet USB kein Medium, CDC/RTCSync bleibt erreichbar. Bei voller Karte Dateien am PC sichern und Platz schaffen.')

section('SD als USB-Datenträger')
table(['Schritt','Bedienung'],[['1. Vorbereiten','SD einstecken; neue UF2 flashen. Das Tool wird beim Start aus dem Flash auf die SD installiert.'],['2. PC verbinden','Datenfähiges USB-Kabel verwenden. Windows erhält einen Wechseldatenträger und eine CDC-COM-Schnittstelle.'],['3. Übergabe abwarten','LCD zeigt erst SD FREIGABE ..., danach SD: PC-ZUGRIFF. Laufwerkbuchstaben vergibt Windows.'],['4. Dateien nutzen','CSV-Dateien kopieren; Aufzug-RTCSync.exe im Stammverzeichnis doppelklicken.'],['5. Beenden','Windows-Funktion Auswerfen verwenden. LCD zeigt SD AUSGEWORFEN. Anschließend USB trennen.'],['6. Simulieren','Pico an Powerbank neu starten; im Displaymenü STARTEN wählen.']],[115,380])
p('Bei der USB-Konfiguration beendet die Firmware den Simulationslauf, legt den letzten Stopp-Datensatz in die Warteschlange und leert sie vollständig. Danach synchronisiert und schließt Core 1 die Logdatei und hängt FatFs aus. Erst dann darf USB-MSC auf die SD-Sektoren zugreifen. Schlägt das sichere Schließen fehl, bleibt der Zugriff gesperrt.')
p('Im PC-Modus sind die Simulation und ihre Tasteraktionen gesperrt. Der PC besitzt die Karte exklusiv. Auswerfen, Suspend oder ein USB-Reset erlauben der Firmware keinen erneuten Dateisystemzugriff. Auch nach Auswerfen bleibt der Simulator deshalb bis zum Neustart im PC-Modus. Kein gleichzeitiges SD-Logging und PC-Dateizugriff.')
p('Ein reiner Ladeanschluss bzw. eine Powerbank ohne USB-Datenkonfiguration aktiviert diesen Modus nicht. Der verwendete SD-Adapter bleibt unverändert auf SPI0. USB-MSC gibt dieselbe physische Karte frei, keinen zweiten virtuellen Datenträger. Ein Kartenwechsel unter Spannung wird nicht unterstützt; zuvor sicher freigeben und neu starten.')
p('Die Logdateien L0000001.CSV usw. enthalten Zustandsänderungen und etwa einen Status pro Sekunde; Rotation bei 16 MiB, vorhandene Sitzungen werden nicht überschrieben. Im autonomen Betrieb genügt BEENDEN nicht zur Kartenentnahme: zusätzlich SD FREI wählen und die Freigabe abwarten. Neues Logging benötigt einen Neustart.')

section('Datum und Uhrzeit mit RTCSync')
image('RTCSync_Fenster.png',430)
p('Auf dem SD-Laufwerk Aufzug-RTCSync.exe doppelklicken. Das Windows-Tool benötigt keine Installation und verwendet die CDC-COM-Schnittstelle des Simulators. Die Verbindung wird anhand USB VID CAFE / PID 4003 und Gerätekennung gefunden. Bei mehreren Simulatoren das gewünschte Gerät auswählen.')
p('Jetzt synchronisieren setzt Datum und Uhrzeit aus der PC-Uhr. Bei aktivierter Automatik geschieht dies beim Erkennen des Gerätes und danach alle 60 Sekunden, solange das Fenster geöffnet ist. Es wird kein Windows-Dienst oder Autostart eingerichtet. PC-Uhr und Windows-Zeitzone müssen korrekt eingestellt sein.')
p('Das Tool überträgt UTC. Die DS3231 speichert UTC; das LCD zeigt Datum und UTC-Zeit ohne Sommerzeitumstellung. Im Dezember entspricht 12:00 Uhr deutscher Ortszeit 11:00 UTC, im Sommer 10:00 UTC. Eine Erfolgsmeldung erscheint erst, wenn die Firmware die RTC erfolgreich geschrieben und zurückgelesen hat. Ohne funktionsfähige DS3231 wird ein Fehler gemeldet.')
p('Die EXE ist in der Firmware eingebettet. Beim Booten wird sie auf die SD kopiert bzw. bei abweichendem Inhalt erneuert; identische Dateien werden nicht neu geschrieben. Temporäre .new- und .bak-Dateien ermöglichen Wiederherstellung nach einer unterbrochenen Installation. Wenn die SD fehlt, voll oder nicht beschreibbar ist, Aufzug-RTCSync.exe direkt aus dem entpackten Lieferpaket starten.')
p('Die Übernahme aus Tiny DLTNG umfasst Geräteerkennung, Protokoll und Selbsttests sowie das Prinzip der Tool-Installation und exklusiven Kartenübergabe. Herkunft und SHA256 der geprüften Quellen stehen unter Quellcode/licenses/Tiny-DLTNG-Reuse.json. Das Tiny-DLTNG-Original wurde nicht verändert.')

section('Diagnose und Schnittstellen')
p('Der RP2350 verwendet hier keine RP2040-Kalender-RTC. Die DS3231 und ein monotoner Softwareanker liefern UTC. Für FAT-Dateizeitstempel veröffentlicht Core 0 die Zeit atomar an Core 1. Ohne gültige Uhr enthält utc_epoch den Wert 0; nur der FAT-Zeitstempel verwendet ersatzweise 01.01.2000.')
code('python -m pip install pyserial\npython Quellcode/tools/console.py --list\npython Quellcode/tools/console.py --port COM8 --command SDINFO\npython Quellcode/tools/console.py --port COM8 --command STATUS\n# Alternative zum Windows-Tool:\npython Quellcode/tools/console.py --port COM8 --set-time')
p('Im PC-Modus erlaubt die Firmware HELP, STATUS, SDINFO, TIME und das LIFT-TIME-Protokoll. SDINFO liefert Besitzerzustand, freien/gesamten Platz in MiB, Gültigkeit, Cache- und Tool-Status. Besitzer: 0 Initialisierung, 1 Firmware, 2 Übergabe, 3 USB, 4 ausgeworfen, 5 SD frei, 6 Fehler. cached=1 kennzeichnet den eingefrorenen Kapazitätswert.')
p('Das Zeitprotokoll verwendet eine zufällige Nonce: LIFT-TIME? <Nonce>, READY mit Version V1 und dieselbe Nonce beim Setzen. Die Freigabe verfällt nach fünf Sekunden und nach jedem Setzversuch. Ungültiges Datum, falsche Nonce, Wiederholung oder RTC-Schreibfehler erhalten keine OK-Bestätigung. Ein Neustart der CDC-Sitzung verwirft die vorherige Freigabe.')
p('Logformat und I2C-Telegramm bleiben Version 1: 32 Byte, Kennung 0xA5, Länge 32, Little Endian, CRC-8/SMBUS über Bytes 0..30. Register 0 schreiben, dann 32 Byte lesen. Richtung/Geschwindigkeit sind vorzeichenbehaftet; floor 0xFF bedeutet zwischen Etagen. Diagnosebyte 30: Bit 7 PC-Modus, Bit 6 gestoppt, Bit 2 Pause. Externer Bus I2C1: GP26/GP27, Slaveadresse 0x42.')
p('START/STOP, PAUSE/RUN, MODE, CALL, FAULT und ALARM sind im PC-Modus gesperrt; ihre bisherige Implementierung bleibt für das alte Pico-H-Ziel erhalten. Am Pico 2 W die Displaytaster im autonomen Betrieb nutzen. Einstellungen außer der RTC-Zeit werden nicht dauerhaft gespeichert. WLAN/Bluetooth und die CYW43-LED werden nicht initialisiert.')

section('Bauen und Prüfung')
p('Quellcode befindet sich im Ordner Quellcode. Im Arbeitsprojekt heißt er aus historischen Gründen simulator_rp2040; beide Hardwareziele teilen Simulations- und Menüquellen. Für Windows: Python 3.11+, Git, CMake, Ninja und Arm GNU Toolchain (getestet 14.2) im PATH. Der Zeithelfer wird mit dem C#-Compiler des .NET Framework 4 gebaut und automatisch vor dem Firmwarebuild eingebettet.')
code('python tools/setup_pico2w.py\npython tools/build_pico2w.py\npython -m pip install ziglang==0.13.0\npython tools/test.py --pico2w\npython tools/test_storage.py\n# Optional: altes Pico-H-Ziel gegenbauen\npython tools/build_pico2w.py --board pico')
p('Pico SDK 2.2.0, TinyUSB und FatFs sind über dependencies.lock.json fixiert. Das Setup lädt offizielles picotool 2.2.0-a4 und prüft das ZIP gegen den veröffentlichten SHA256. CMake baut mit PICO_BOARD=pico2_w; die UF2 wird durch SDK/picotool einschließlich RP2350-Metadaten erzeugt. Das FatFs-Original bleibt unverändert; nur dessen RP2040-Kalenderadapter wird im neuen Build ersetzt.')
table(['Nachweis','Ergebnis'],[['Firmware',str(report['binary_bytes'])+' Byte BIN; '+str(report['uf2_blocks'])+' UF2-Blöcke; RP2350 Arm Secure.'],['Host','24 simulierte Stunden Normalbetrieb, 40 Minuten Demo, alle 20 Zustände und neun Fehlerprofile.'],['LCD / Menü','RGB565, schwarze Außenkante, Tür/Last, Start/Ende, SD-Kapazität und alle USB-Besitzerzustände geprüft.'],['SD / MSC','Tatsächlicher FatFs-Code und MSC-Callbacks mit RAM-Karte: exklusive Übergabe, Teilsektoren, Bereichsgrenzen, Auswerfen, volle/fehlende/unformatierte Karten, I/O-Fehler, Tool-Update und Wiederherstellung.'],['Zeit','DS3231-/FAT-Datumstests; C#-Protokollselbsttest; Nonce, Datum, Ablaufzeit und RTC-Schreibfehler.'],['Altziel','Pico-H-/RP2040-Gegenbuild mit eigener SDK-USB-Konfiguration bestanden.'],['Hardware','Keine physische USB-Enumeration, SD-/RTC-/I2C- oder LCD-Prüfung am Pico erfolgt.']],[110,385])
p('Nach Flashen am Gerät prüfen: drei Displayseiten, Rot/Grün/Blau und Textausrichtung, alle Taster, SD-Datei und Freigabe, RTC-Backup sowie I2C mit Testmaster. Hostbilder stammen aus dem tatsächlichen C++-Renderer; sie sind keine LCD-Fotos. LCD_Fahrt.gif ist eine 28-Sekunden-Modellfahrt in Echtzeitgeschwindigkeit.')
p('Quellen: Waveshare Pinbelegung und Referenz: https://www.waveshare.com/wiki/Pico-LCD-1.3 sowie https://github.com/waveshare/Pico_code/blob/main/Python/Pico-LCD-1.3/Pico-LCD-1.3.py. Board/SDK: https://www.raspberrypi.com/documentation/microcontrollers/c_sdk.html. FatFs-Treiber: https://github.com/carlk3/no-OS-FatFS-SD-SPI-RPi-Pico.')
p('Dies ist ein Labor-Testdatengenerator. Die Firmware steuert keinen echten Aufzug und keine reale Sicherheitskette.')
def footer(c,doc):c.setFont('Port',8);c.setFillColor(HexColor('#546975'));c.drawString(42,27,'Aufzugssimulator | Pico 2 W + Pico-LCD-1.3 | V1.4.0');c.drawRightString(553,27,str(doc.page))
SimpleDocTemplate(str(OUT/'Pico2W_Umruestung_und_Bedienung.pdf'),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=40,bottomMargin=50,title='Aufzugssimulator Pico 2 W und Pico-LCD-1.3 V1.4').build(story,onFirstPage=footer,onLaterPages=footer)
(OUT/'README.md').write_text('\n\n'.join(md),encoding='utf-8');(ROOT/'docs/PICO2W_LCD.md').write_text(re.sub(r'!\[[^\]]+\]\(([^)]+)\)',r'Abbildung: \1 im Lieferordner.','\n\n'.join(md)),encoding='utf-8')
css='body{background:#eef5f7;color:#17374b;font:17px/1.6 Arial;margin:0}main{max-width:1050px;margin:auto;background:white;padding:35px}img{max-width:100%;height:auto}td,th{padding:9px;text-align:left;border-bottom:1px solid #d5e0e5}table{border-collapse:collapse;width:100%;font-size:15px}th{background:#dceef0}pre{background:#eef5f7;padding:15px;overflow:auto}h1{line-height:1.2;margin-top:45px}a{color:#087f89}'
head='<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aufzugssimulator Pico 2 W V1.4</title><style>'+css+'</style><main>'
links='<p><a href="aufzug_sim_pico2_w.uf2">Pico 2 W UF2</a> | <a href="Aufzug-RTCSync.exe">RTCSync für Windows</a> | <a href="Pico2W_Umruestung_und_Bedienung.pdf">PDF-Anleitung</a> | <a href="LCD_Fahrt.gif">Displayanimation</a> | <a href="Pinbelegung.csv">Pinliste</a></p>'
(OUT/'START_PICO2W.html').write_text(head+links+'\n'.join(html)+'</section></main></html>',encoding='utf-8')
import csv
with (OUT/'Pinbelegung.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f,delimiter=';');w.writerow(['Anschluss','Netz','Pico-Pin','HAT-Pin']);w.writerows(pins)
# Independent pin ownership check includes all LCD buttons, even unused signals.
groups={'lcd':[8,9,10,11,12,13],'buttons':[15,17,19,21,2,18,16,20,3],'sd':[4,5,6,7],'rtc':[0,1],'link':[26,27]}
allpins=[n for nums in groups.values() for n in nums];assert len(allpins)==len(set(allpins))
for rel,value in report['sources'].items():assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==value,rel
for name,value in report['files'].items():assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==value,name
uf=(OUT/'aufzug_sim_pico2_w.uf2').read_bytes();chunks={}
for i in range(len(uf)//512):
 block=uf[i*512:(i+1)*512];head=struct.unpack('<8I',block[:32])
 if head[7]==0xe48bff59:assert head[4]==256;chunks[head[3]]=block[32:288]
binary=(OUT/'aufzug_sim_pico2_w.bin').read_bytes()
reconstructed=b''.join(chunks[0x10000000+i*256] for i in range((len(binary)+255)//256))
assert reconstructed[:len(binary)]==binary
# Validate the compiled USB descriptors and the exact embedded Windows EXE.
device=bytes([18,1,0,2,0xef,2,1,64,0xfe,0xca,3,0x40,0x40,1,1,2,3,1])
assert binary.count(device)==1
prefix=bytes([9,2,98,0,3,1,0,0x80,250]);pos=binary.find(prefix);assert pos>=0
config=binary[pos:pos+98];at=0;interfaces={};endpoints={}
while at<len(config):
 n,kind=config[at:at+2];assert n>=2 and at+n<=len(config);desc=config[at:at+n]
 if kind==4:interfaces[desc[2]]=desc[5]
 if kind==5:endpoints[desc[2]]=(desc[3]&3,int.from_bytes(desc[4:6],'little'))
 at+=n
assert interfaces=={0:2,1:10,2:8}
assert endpoints=={0x81:(3,8),2:(2,64),0x82:(2,64),3:(2,64),0x83:(2,64)}
assert (OUT/helper['name']).read_bytes() in binary
dest=OUT/'Quellcode';shutil.copytree(ROOT,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
checks={'release':'1.4.0','board':'pico2_w','pin_groups':groups,'no_pin_collisions':True,'black_lcd_border_checked':True,'official_uf2_verified':True,'host_tests_pass':True,'storage_msc_ram_tests_pass':storage_tests['success'],'compiled_usb_cdc_msc_descriptors_verified':True,'helper_exact_bytes_in_firmware_verified':True,'rtcsync_self_test_pass':helper['self_test'],'physical_hardware_tested':False,'manual_pages':len(PdfReader(OUT/'Pico2W_Umruestung_und_Bedienung.pdf').pages)}
(OUT/'Lieferpruefung.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
def deliver(p):return p.is_file() and p.suffix not in ['.pbm','.ppm'] and 'raw_lcd' not in p.relative_to(OUT).parts and 'display_frames' not in p.relative_to(OUT).parts
files=sorted(p for p in OUT.rglob('*') if deliver(p) and p.name!='SHA256SUMS.txt')
(OUT/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(OUT).as_posix()+'\n' for p in files),encoding='utf-8')
archive=OUT.parent/'Aufzugssimulator_Pico2W_LCD_V1_4_komplett.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for path in files+[OUT/'SHA256SUMS.txt']:z.write(path,OUT.name+'/'+path.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
subprocess.run(['pdftoppm','-r','75','-png',str(OUT/'Pico2W_Umruestung_und_Bedienung.pdf'),str(TMP/'page')],check=True,capture_output=True)
count=checks['manual_pages'];pagepaths=[TMP/f'page-{i:0{len(str(count))}d}.png' for i in range(1,count+1)]
sheet=Image.new('RGB',(3*350,((count+2)//3)*510),'#c6d4dc')
for i,path in enumerate(pagepaths):
 im=Image.open(path).convert('RGB');im.thumbnail((330,490));sheet.paste(im,((i%3)*350+10,(i//3)*510+10))
sheet.save(TMP/'Seitenkontrolle.png')
print('Pico 2 W release verified:',count,'PDF pages;',len(files)+1,'files;',archive.stat().st_size,'ZIP bytes')
