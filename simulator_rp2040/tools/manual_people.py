"""Create the complete V1.6 handbook and actual framebuffer previews."""
from pathlib import Path
from html import escape
import json,subprocess,re
from PIL import Image,ImageDraw,ImageFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,PageBreak,Spacer,Image as Figure
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT.parent/'output/aufzugssimulator_pico2w_v16'
REVIEW=ROOT.parent/'tmp/people_manual_review';REVIEW.mkdir(parents=True,exist_ok=True)
screens=OUT/'display';screens.mkdir(exist_ok=True)
for path in (OUT/'raw_lcd').glob('*.ppm'):
 if path.stem.startswith('anim_'):continue
 im=Image.open(path).convert('RGB');assert im.size==(240,240)
 for n in range(240):assert im.getpixel((n,0))==im.getpixel((n,239))==im.getpixel((0,n))==im.getpixel((239,n))==(0,0,0)
 im.save(screens/(path.stem+'.png'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
for name,items in [('Personen_Vorschau',[('people_boarding','Einstieg und reale Last'),('people_ride','Fahrt nach Kabinenruf'),('people_calls','Rufe und Warteschlangen')]),('SD_USB_Vorschau',[('sd_space','SD: freier Platz'),('usb_pc','Exklusiver PC-Zugriff'),('usb_ejected','Nach Auswerfen')])]:
 preview=Image.new('RGB',(1490,560),'#edf3f5');d=ImageDraw.Draw(preview)
 for i,(stem,label) in enumerate(items):
  x=10+i*495;d.text((x,9),label,font=font,fill='#123347');preview.paste(Image.open(screens/(stem+'.png')).resize((470,470),Image.Resampling.NEAREST),(x,45))
 d.text((10,530),'Tatsächlicher Firmware-Renderer mit Beispielwerten; keine Hardwareaufnahme.',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18),fill='#526b77');preview.save(OUT/(name+'.png'))
pdfmetrics.registerFont(TTFont('Handbook','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('HandbookBold','C:/Windows/Fonts/arialbd.ttf'))
style=ParagraphStyle('Body',fontName='Handbook',fontSize=9.4,leading=13.1,spaceAfter=9,textColor=HexColor('#123347'))
heading=ParagraphStyle('Heading',parent=style,fontName='HandbookBold',fontSize=23,leading=28,spaceAfter=15)
small=ParagraphStyle('Small',parent=style,fontSize=8.5,leading=11.4,spaceAfter=0)
story=[];md=[];html=[]
def section(title):
 if story:story.append(PageBreak());html.append('</section>')
 story.append(Paragraph(escape(title),heading));md.append('# '+title);html.append('<section><h1>'+escape(title)+'</h1>')
def p(text):
 story.append(Paragraph(escape(text),style));md.append(text);html.append('<p>'+escape(text)+'</p>')
def link(label,url):
 story.append(Paragraph('<link color="#087b73" href="'+url+'">'+escape(label)+'</link>',style));md.append('['+label+']('+url+')');html.append('<p><a href="'+url+'">'+escape(label)+'</a></p>')
def picture(name,width=495):
 im=Image.open(OUT/name);story.append(Figure(str(OUT/name),width=width,height=width*im.height/im.width));story.append(Spacer(1,12));md.append('!['+name+']('+name+')');html.append('<img src="'+name+'" alt="'+name+'">')
def table(headers,rows,widths=(170,325)):
 values=[[Paragraph(escape(str(s)),small) for s in row] for row in [headers]+rows]
 t=Table(values,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#dceeed')),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#f0f5f7'),HexColor('#ffffff')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));story.extend([t,Spacer(1,11)])
 md.append('| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+'\n'.join('| '+' | '.join(map(str,row))+' |' for row in rows));html.append('<table><tr>'+''.join('<th>'+escape(s)+'</th>' for s in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+escape(str(s))+'</td>' for s in row)+'</tr>' for row in rows)+'</table>')

section('Aufzugssimulator 1.6')
p('Benutzerhandbuch | 15. Dezember 2026 | Pico 2 W / RP2350 | Waveshare Pico-LCD-1.3, ST7789, 240 × 240 Pixel.')
picture('Personen_Vorschau.png')
p('Der Simulator bildet einen einzelnen Aufzug mit fünf Haltestellen EG und 1 bis 4 in Echtzeit ab. Der neue Modus PERSONEN reagiert auf die Tasten virtueller Fahrgäste: außen aufwärts oder abwärts rufen, nach dem Einstieg eine Zieletage im Fahrkorb wählen. Die Steuerung kennt das private Ziel einer wartenden Person nicht.')
p('NORMAL erzeugt weiterhin einfache Etagenrufe. DEMO ergänzt die bisherigen neun Fehlerprofile. MANUELL erwartet Steueranforderungen im bisherigen Diagnosebetrieb. PERSONEN ergänzt Richtungssammelsteuerung, Warteschlangen, individuelle Gewichte und tatsächliche Ein-/Ausstiegszeiten. Die vorherigen Moduskennungen 0–2 bleiben erhalten; PERSONEN verwendet Kennung 3.')
p('Schacht, bewegter Fahrkorb, mittig öffnende Türen und Lastbalken bleiben sichtbar. Ein Pixel am gesamten Displayrand bleibt schwarz. SD-Protokollierung, USB-Datenträger, RTC-Synchronisierung und direkte HTTPS-Telemetrie zur ELENA-Webzentrale sind weiterhin vorhanden.')
p('Schnellstart: SD einlegen, neue UF2 mit BOOTSEL flashen, am PC Aufzug-Konfiguration.exe öffnen und Personenbetrieb mit Profil, Zeitbasis und Auslastung speichern. RTC stellen, Windows-Laufwerk auswerfen, USB trennen und Pico an Powerbank neu starten. Ohne Autostart im Display STARTEN wählen.')
p('Diese Ausgabe wurde gebaut und auf dem Host geprüft. Die Abnahme von LCD, Tastern, SD, USB, RTC und I2C am physischen Pico bleibt erforderlich. Die Abbildungen zeigen den tatsächlichen C++-Renderer, keine Fotos einer angeschlossenen Hardware.')

section('Aufbau und Inbetriebnahme')
table(['Anschluss','GPIO / Versorgung'],[['SD SPI0','MISO GP4, CS GP5, SCK GP6, MOSI GP7'],['DS3231 / I2C0','SDA GP0, SCL GP1; Adresse 0x68'],['Externe Gegenstelle / I2C1','SDA GP26, SCL GP27; Simulator als Slave 0x42'],['LCD intern / SPI1','DC GP8, CS GP9, SCK GP10, MOSI GP11, RST GP12, BL GP13'],['LCD-Taster','A GP15, B GP17, X GP19, Y GP21'],['Joystick','Oben GP2, unten GP18, links GP16, rechts GP20, Druck GP3'],['RTC-Versorgung','3V3 OUT und gemeinsame Masse'],['SD-Versorgung','Bekanntes Modul mit eigenem 3,3-V-Regler aus VBUS; reines 3,3-V-Breakout entsprechend dessen Datenblatt']])
p('GPIO-Nummern sind keine physischen Steckernummern. Die SD-Leitungen unterscheiden sich vom früheren OLED-Aufbau, weil das LCD die damaligen Pins belegt. GP0/GP1 am Pico-To-HAT sind bestückungsabhängig geroutet: vor Anschluss Durchgang messen oder direkt an den Pico anschließen. Vorhandenes MAX3232 bzw. Zusatzmodule von diesen Netzen trennen.')
p('I2C-Pull-ups ausschließlich nach 3,3 V; bereits bestückte Pull-ups berücksichtigen. Keine Reglerausgänge parallel verbinden. Für autonomen Betrieb eine dauerhaft aktive Powerbank verwenden, die bei geringer Stromaufnahme nicht abschaltet. WLAN benötigt 2,4 GHz und ein unterstütztes WPA2-Netz.')
p('Zum Flashen BOOTSEL gedrückt halten, Pico per USB-Datenkabel verbinden, BOOTSEL loslassen und aufzug_sim_pico2_w.uf2 auf das RP2350-BOOTSEL-Laufwerk kopieren. Der folgende normale USB-Start stellt die SD bereit. Die Datei ist für Pico 2 W; eine alte RP2040-UF2 ist dafür nicht geeignet.')
link('Waveshare: Pico-LCD-1.3 – Pinbelegung und Referenz','https://www.waveshare.com/wiki/Pico-LCD-1.3')

section('Taster, Menü und Einstellungen')
table(['Bedienung','Wirkung'],[['A kurz / Joystick unten','Menü öffnen bzw. nächsten Eintrag wählen.'],['Joystick oben','Vorherigen Eintrag wählen.'],['B kurz / Joystick drücken','Auswahl bestätigen; auf Statusseiten Pause / Weiter.'],['Joystick links / rechts','Zwischen Fahrt, Rufe, SD-Diagnose und WLAN/ELENA wechseln.'],['X kurz','Aktiven Lauf pausieren / fortsetzen.'],['Y / A lang','Menü öffnen bzw. zurückkehren.'],['B mindestens 1,5 s','Sichere SD-Freigabe anfordern und sichtbare Freigabe abwarten.']])
picture('display/people_setup.png',195)
p('Im Hauptmenü MODUS bis PERSONEN wählen. Unter PERSONEN SETUP lassen sich PROFIL, ZEITBASIS und AUSLASTUNG durch Bestätigen weiterschalten. ZURUECK führt ins Hauptmenü. Änderungen dieser Einstellungen und ein Wechsel in oder aus PERSONEN sind nur bei gestoppter Simulation möglich; sonst erscheint ERST BEENDEN.')
p('STARTEN erzeugt einen neuen Lauf. PAUSE friert Personen, Fahrablauf und monotone Wartezeiten ein. BEENDEN setzt Fahrkorb, Personen und Rufe entsprechend dem bisherigen Laufreset zurück. Änderungen über das Display gelten für den aktuellen Betrieb. Das Windows-Programm speichert die Einstellungen für den nächsten Neustart. Im USB-PC-Modus sind die Simulation und ihre Tasteraktionen gesperrt.')

section('SD, USB, RTC und ELENA')
picture('SD_USB_Vorschau.png')
p('Die SD-Diagnose zeigt freien und gesamten nutzbaren FAT-Datenbereich in MiB, Karten-/Logstatus und den Installationsstatus der PC-Werkzeuge. 1 MiB = 1.048.576 Byte. Die Kapazität wird beim Start und alle zehn Sekunden ermittelt. FREI -- MIB kennzeichnet einen ungültigen Wert. FAT32 empfohlen; es erfolgt keine automatische Formatierung.')
p('Bei USB-PC-Verbindung endet der Lauf automatisch. Vor Blockzugriff durch Windows werden alle noch gepufferten Personenereignisse und Zustandsdatensätze verarbeitet, Dateien synchronisiert und geschlossen sowie FatFs ausgehängt. PC und Firmware greifen nie gleichzeitig auf das Dateisystem zu. FREI CA ... zeigt jetzt den Stand vor der Übergabe; den aktuellen Wert liefert der Explorer.')
p('Aufzug-Konfiguration.exe und Aufzug-RTCSync.exe werden aus dem Firmware-Flash auf die SD kopiert. Für die Zeitkorrektur den Zeithelfer doppelklicken. Automatische Synchronisierung erfolgt beim Erkennen und alle 60 Sekunden, solange das Fenster geöffnet bleibt. Die DS3231 speichert UTC; das LCD zeigt UTC. Sommerzeit wird nur für die Verkehrsprofile lokal umgerechnet.')
p('Nach Auswerfen, Suspend oder USB-Reset bleibt die Karte bis zum Neustart im PC-Modus. Windows-Auswerfen verwenden, Kabel trennen und autonom neu starten. Bei fehlender/voller SD den Zeithelfer aus dem Lieferpaket starten. Eine nicht lesbare Karte wird als fehlendes Medium bzw. Fehler gemeldet.')
p('Für ELENA in der Windows-Konfiguration WLAN, Geräte-ID und separaten Zugang einrichten. Eine gültige UTC-Uhr wird für TLS benötigt. Die vierte LCD-Seite zeigt Netzstatus, HTTP-Antwort und bestätigte Meldungen. Der SD-Netzpuffer behält bis zu 10.000 Meldungen; nachgesendet wird mit höchstens fünf pro Sekunde. Das bestehende HTTPS-Schema erhält Fahrzustand, Position, Tür und tatsächliche Last; Personenfelder werden nicht an das unveränderte strenge Serverschema angehängt.')

section('Personen: vom Außenruf zum Ziel')
picture('Personen_Vorschau.png')
p('1. Eine Person erscheint mit Startetage, privatem Ziel und individuellem Gewicht. Im EG drückt sie aufwärts, auf Etage 4 abwärts, dazwischen entsprechend ihrem Ziel. Es gibt keine Rufe in eine am Endgeschoss unmögliche Richtung.')
p('2. Die Steuerung speichert die richtungsbezogene Ruftaste. Weitere Personen derselben Etage und Richtung teilen sich diesen Ruf, bleiben aber als einzelne Wartende erhalten. Der Dispatcher sieht nur Ruftasten und Kabinenkommandos, keine privaten Wunschziele.')
p('3. Nach der Anfahrt werden Stillstand und Bündigkeit erreicht, die Türen geöffnet und die Bedienrichtung festgelegt. Erst steigen Fahrgäste an ihrem gedrückten Kabinenziel aus; danach steigen passende Wartende in Ankunftsreihenfolge ein. Personen mit Gegenrichtung bleiben draußen.')
p('4. Nach abgeschlossenem Einstieg wartet jede Person 0,5–2 Sekunden und drückt dann ihre Zieletage. Erst jetzt entsteht der Kabinenruf. Gleiche Ziele ergeben einen gemeinsamen gespeicherten Tastenruf. Last und Personenzahl ändern sich nach dem jeweiligen Durchgang durch die Tür.')
p('5. Nach den erforderlichen Halten steigt die Person aus und ihr Eintrag wird freigegeben. Ohne weitere Tastenanforderung bleibt der Aufzug am letzten Halt. Es gibt im Personenmodus keine automatische Rückfahrt zum EG, keine zufällige Zielvorgabe und keine automatisch ausgelösten Demo-Störungen.')
p('Beispiel: Der leere Aufzug steht im EG. Eine Person auf Etage 3 drückt abwärts. Die Kabine fährt hinauf, kündigt dort abwärts an und nimmt sie auf. Erst nachdem sie im Fahrkorb EG gedrückt hat, wird die Fahrt dorthin angefordert. Anfahrtrichtung und angekündigte Bedienrichtung sind getrennte Größen.')

section('Richtungssammelsteuerung')
p('Das Modell verwendet eine richtungssensitive Vollsammelsteuerung für einen einzelnen Aufzug. Im Leerlauf bestimmt der älteste Außenruf die anfängliche Anfahrtrichtung. Passende Außenrufe und Kabinenziele werden dann in räumlicher Reihenfolge bedient. Gegenrichtungsrufe bleiben gespeichert; bei Bedarf fährt der Aufzug bis zum äußersten Gegenruf und wendet dort. Er kehrt nicht allein wegen eines neuen näheren Rufs die Richtung um.')
p('Die angekündigte Bedienrichtung bleibt über einen Türzyklus verbindlich. Beim Bedienen einer Etage werden der dortige Kabinenruf und nur der bediente Außenrichtungsruf quittiert. Der Gegenruf bleibt aktiv. Zurückbleibende Personen drücken erneut. Eine mit Fahrgästen beladene Kabine fährt nach dem Fahrgastwechsel zunächst zu ihren weiteren Anforderungen ab, statt dieselben wegen Kapazität Zurückgebliebenen sofort wieder einzuladen.')
p('Neue passende Zwischenrufe können während der Fahrt aufgenommen werden, wenn der Bremsweg reicht. Die Prüfdistanz berücksichtigt v²/(2a), 5 cm Bündigfahrbereich, den Weg eines 20-ms-Schritts und 2,5 cm Reserve. Eine bereits begonnene Bremsung wird nicht für einen noch näheren Halt umgeplant. Späte Rufe bleiben für die spätere Bedienung erhalten. Position und Geschwindigkeit bleiben bei der Neuplanung stetig.')
p('Bei acht Personen oder mindestens 630 kg werden reine Außenrufhalte umfahren; Kabinenziele bleiben wirksam. Die Steuerung kennt die Gewichte der Wartenden nicht. Ein zugelassener Einstieg kann deshalb Überlast verursachen: Tür bleibt offen, keine Abfahrt. Nach zwei Sekunden beginnt die zuletzt eingestiegene Person zurückzutreten. Nach Abschluss dieser Passage steht sie wieder in der Warteschlange. Bereits gedrückte Kabinenrufe bleiben erhalten.')
p('Bewusst ausgelöste Fehler und Sonderbetriebsarten haben Vorrang. Personenbestand und tatsächliche Last werden dabei nicht durch Zufallswerte ersetzt. Bei Not-/Sicherheitsstopp oder Netzausfall erfolgt das vorhandene Abbremsen. Nach Freigabe kann die Bündig-/Befreiungsfahrt und anschließend die Rufabarbeitung fortgesetzt werden. Der Personenmodus injiziert selbst keine zusätzlichen Demo-Fehler.')
p('Fachliche Grundlage: Der Hitachi-Leitfaden beschreibt in Operating systems, Service functions und Safety functions die Simplex-Sammelsteuerung, Türzeit-Anpassung, optionale Vollastumfahrung und Überlastsperre. Konkrete Zeiten, Gewichte, Poolgröße und Verkehrsverteilungen dieses Handbuchs sind unsere festgelegten Modellparameter.')
link('Hitachi High-Speed Elevators Planning Guide – Operating systems and functions','https://www.siamhitachi.com/media/file/pdf/HVF_planning.pdf')

section('Modellparameter')
table(['Parameter','Festlegung'],[['Haltestellen / Etagenabstand','5: EG, 1, 2, 3, 4 / jeweils 3 m'],['Personenpool','Maximal 128 aktive Personen; zusätzliche Ankünfte werden unterdrückt und gezählt.'],['Kabinenkapazität','8 Personen / 630 kg Nennlast'],['Individuelles Gewicht','55–95 kg, gleichverteilt; bleibt pro Person erhalten.'],['Türgeschwindigkeit','50 Prozentpunkte pro Sekunde; vollständig öffnen/schließen jeweils 2 s.'],['Türverriegelung','0,6 s vor dem Anfahren'],['Ein-/Ausstieg','0,8–1,6 s je Durchgang; kein gleichzeitiger Durchgang.'],['Zielwahl nach Einstieg','0,5–2 s, gleichverteilt'],['Mindestöffnungszeit','4,5 s ab vollständig geöffneter Tür'],['Ruhezeit vor dem Schließen','Mindestens 1,5 s nach letzter Passage bzw. Kabinentastenbetätigung'],['Zulaufbegrenzung','Ab 10 s Öffnungszeit keine neuen Einstiege beginnen; laufende Passage und Ausstiege abschließen.'],['Überlastreaktion','Bei Last >630 kg keine Abfahrt; Rücktritt des letzten Einsteigers beginnt nach 2 s.'],['Fahrt / Beschleunigung','Maximal 1 m/s / 0,65 m/s²'],['Bündig-/Befreiungsfahrt','0,08 m/s bzw. 0,15 m/s'],['Simulation / LCD','20-ms-Schritte / Anzeige bis 5 Hz'],['Zufallsstartwert','Vorhandener konfigurierbarer 32-Bit-Seed; gleiche Eingaben, Uhrzeit und gleicher Seed ergeben gleiche Abläufe.'],['Startwerte Personenprofil','Gemischt / Tagesverlauf / Normal. Die bisherige Standardbetriebsart bleibt NORMAL.']])
p('Gewichtsprozent = Summe der mitfahrenden Personengewichte × 100 / 630, auf ganze Prozent abgerundet. Beim Grenzfall knapp oberhalb der Nennlast kann daher weiterhin 100 % angezeigt werden; die Abfahrtsperre arbeitet mit dem genauen kg-Wert. Die Rufseite zeigt zusätzlich kg und Personenzahl.')

section('Verkehrsprofile und Tageszeit')
table(['Auslastung','Basisrate im Dauerbetrieb'],[['RUHIG','30 Personen/h; im Mittel eine Ankunft alle 120 s.'],['NORMAL','120 Personen/h; im Mittel eine Ankunft alle 30 s.'],['STARK','360 Personen/h; im Mittel eine Ankunft alle 10 s.']])
p('Die Ankunftsabstände sind exponentialverteilt: Ein Poisson-Modell erzeugt unregelmäßige Einzelankünfte, keine festen Takte. Im Dauerbetrieb sind alle drei Gebäudeprofile gleich verteilt: 40 % vom EG nach oben, 40 % von oben zum EG und 20 % zwischen den oberen Etagen. Ihre unterschiedlichen Tagesmuster greifen bei gewähltem Tagesverlauf.')
table(['Ortszeit Europe/Berlin','Ratenfaktor / Verteilung'],[['06–10 Uhr: Morgen','Basisrate × 2. Büro 80 % Eingang, 10 % Ausgang, 10 % Zwischenetagen; Wohnhaus 10 / 80 / 10 %.'],['10–16 Uhr: Tag','Basisrate × 1; alle Profile 40 / 40 / 20 %.'],['16–22 Uhr: Abend','Basisrate × 2. Büro 10 / 80 / 10 %; Wohnhaus 80 / 10 / 10 %.'],['22–06 Uhr: Nacht','Basisrate × 0,05; 40 / 40 / 20 %.'],['Gemischt','In allen Tagesphasen 40 / 40 / 20 %; die jeweilige Rate ändert sich wie oben.'],['Büro am Wochenende','Samstag und Sonntag zusätzlich Faktor 0,1.']])
p('Start und Ziel sind stets verschieden. Bei Eingangsverkehr wird die obere Zieletage gleichverteilt gewählt, bei Ausgangsverkehr die obere Startetage. Bei Zwischenetagenverkehr liegen Start und Ziel zwischen 1 und 4. Beispiel: Büro, NORMAL, Dienstag 08:00 Ortszeit ergibt im Mittel 240 Ankünfte/h; am Sonntag zur gleichen Zeit 24/h.')
p('Die RTC bleibt UTC. Die Umrechnung nach Europe/Berlin verwendet im unterstützten RTC-Zeitraum 2000–2099 die Sommerzeit ab letztem Sonntag im März 01:00 UTC bis letztem Sonntag im Oktober 01:00 UTC. Fehlt im Tagesverlauf eine gültige Uhr, erscheinen WARTE AUF UHRZEIT und keine neuen Personen. Dauerbetrieb benötigt keine RTC.')
p('Ankunftsplanung, Durchgänge und Wartezeiten verwenden monotone Simulationszeit. Bei einem Wechsel der zeitabhängigen Rate wird der nächste Abstand neu gezogen. Uhrkorrekturen erzeugen keine nachgeholte Personenwelle. Pause stoppt den Ablauf vollständig; nach Fortsetzen gilt das dann aktuelle Tagesprofil.')

section('Protokolle und Auswertung')
p('L0000001.CSV usw. behalten das bisherige Zustandsformat. Ergänzende P0000001.CSV usw. enthalten die Personenereignisse. L- und P-Dateien mit gleicher Nummer gehören zur selben Dateisitzung. Sobald eine Datei 16 MiB erreicht, wird das Paar geschlossen und mit neuer Nummer fortgesetzt. Vorhandene Dateien werden nicht überschrieben; Dateien werden etwa einmal pro Sekunde synchronisiert.')
table(['Personenlog-Feld','Bedeutung'],[['uptime_ms / utc_epoch','Monotone Gerätezeit / UTC-Unixsekunden; UTC 0 bedeutet ungültige Uhr.'],['run / sequence / sim_ms','64-Bit-Laufkennung / fortlaufende Ereignisnummer / monotone Laufzeit. Kennung am Gerät aus zufälliger Bootbasis und Laufzähler.'],['event / person','Ereignisname / laufende Personennummer innerhalb des Laufs.'],['origin / target / floor / direction','Start, bekanntes Kabinenziel, Ereignisetage und Richtung. target bleibt vor Kabinentastendruck -1.'],['weight_kg / onboard / load_kg','Personengewicht / Personen in der Kabine / tatsächliche Gesamtlast.'],['wait_ms / ride_ms','Ankunft bis abgeschlossener Einstieg / abgeschlossener Einstieg bis abgeschlossener Ausstieg.']])
p('Ereignisse: RUN_START, RUN_END, ARRIVAL, HALL_PRESS, BOARD_START, BOARDED, CAR_PRESS, EXIT_START, EXITED, LEFT_BEHIND, OVERLOAD, STEP_BACK und SUPPRESSED. RUN_END beendet den Lauf; noch nicht ausgestiegene Personen gelten dann als abgebrochen, nicht als befördert. Rotation teilt einen Lauf gegebenenfalls über mehrere Dateien.')
p('Auswertung im Quellcode: python tools/analyze_people.py P0000001.CSV P0000002.CSV --output auswertung.json. Ergebnis je Lauf: Ankünfte, abgeschlossene Fahrgäste, Unterdrückungen, Rücktritte, nicht abgeschlossene Personen sowie Mittelwert und 95. Perzentil der Warte- und Beförderungszeit. Nur vollständig ausgestiegene Personen gehen in diese Zeitstatistik ein. Für vollständige Zahlen alle zugehörigen Rotationen verwenden.')
p('I2C bleibt 32 Byte, Version 1, Little Endian und CRC-8/SMBUS über Byte 0–30. Modusbyte 27 = 3 kennzeichnet PERSONEN; Byte 26 ist die Vereinigung von Außenrufen aufwärts, abwärts und Kabinenzielen. Bit 0 steht für EG, Bit 4 für Etage 4. Ältere Empfänger müssen den neuen Moduswert tolerieren. Personen-Details bleiben zunächst in LCD und SD; das HTTPS-Schema bleibt unverändert.')
p('ELENA.CFG Version 2 ergänzt traffic_profile (0 Gemischt, 1 Wohnhaus, 2 Büro), traffic_clock (0 Tagesverlauf, 1 Dauerbetrieb) und traffic_intensity (0 Ruhig, 1 Normal, 2 Stark). Neue Firmware liest Version 1 mit den Personen-Startwerten weiter. Alte Firmware versteht Version 2 nicht; deshalb Firmware und Konfigurationsprogramm gemeinsam aktualisieren. Die Datei wird durch das Windows-Programm mit .NEW/.BAK-Sicherung ersetzt.')

section('Prüfung und Quellen')
p('Hosttests prüfen das tatsächliche C++-Modell: Einzelpersonen, verdeckte Ziele, getrennte Richtungsquittierung, frühe/späte Zwischenrufe, Kapazität, Überlast-Rücktritt, vollen Personenpool, Pause/Reset, ungültige RTC, Sommerzeit, Uhrkorrektur und drei 24-Stunden-Tagesläufe mit anschließendem vollständigem Abarbeiten. Die bisherigen NORMAL-/DEMO-, RTC-, Display-, SD-/MSC- und Netzwerktests werden weiterhin ausgeführt.')
p('Die SD-Tests verwenden echten FatFs-Code und echte MSC-Callbacks mit einer RAM-Karte, einschließlich Personenlog und exklusiver USB-Übergabe. Die Sender- und TLS-Tests prüfen Wiederverbindung, Rückstau, dauerhafte Quittierung und Zertifikatsprüfung. Native LCD-Bilder stammen aus realen Modellzuständen. Diese Prüfungen ersetzen keine Abnahme am aufgebauten Gerät.')
p('Am Gerät prüfen: BOOTSEL-Update, alle Displaytaster und Joystick, Personenprofil im Menü und Windows-Werkzeug, SD-Erkennung/Kapazität und CSV-Dateien, USB-Datenträger und Auswerfen, RTC-Backup, Sommerzeitdarstellung im Profil, I2C-Telegramm und WLAN/HTTPS. In dieser Arbeitsumgebung war kein passender Pico am USB für diese Hardwareprüfungen erkannt.')
p('Build im Arbeitsprojekt: python tools/build_firmware_v11.py --pico2w. Der aktuelle Einstieg baut die PC-Werkzeuge über tools/build_windows_v11.py --pico-tools, bindet sie ein und prüft fertige BIN, rekonstruierte UF2 und native PE-Ressourcen gegen den aktuellen Quellstand. Herkunftskennungen bleiben erhalten. Private Belege werden ausschließlich außerhalb des Releasepakets geführt. Archivierte Pico-Buildskripte sind keine eigenständigen Freigabeeinstiege.')
p('Die folgenden Quellen beschreiben reale Steuerungsprinzipien und Herstellerfunktionen. Der Simulator bildet daraus die dokumentierte Kombination nach; konkrete Zahlenwerte und Personenverteilungen sind Simulatorparameter, keine Behauptung über eine bestimmte reale Hitachi-Anlage.')
link('Hitachi High-Speed Elevators Planning Guide – Simplex control, Türzeiten, Vollastumfahrung und Überlastsperre','https://www.siamhitachi.com/media/file/pdf/HVF_planning.pdf')
link('Curtin University – Vertical Transport Guidelines, Simplex Selective Collective','https://properties.curtin.edu.au/wp-content/uploads/sites/5/2022/08/vertical-transport-guidelines.pdf')
link('ILE Midiflite Technical Manual – andere reale Varianten: Abwärtssammel- und nichtselektive Steuerung','https://www.ilegroup.co.uk/wp-content/uploads/midiflite-manual-iss-7.pdf')
link('Waveshare – Pico-LCD-1.3','https://www.waveshare.com/wiki/Pico-LCD-1.3')
p('Tiny DLTNG: Zeithelfer, Protokoll und exklusive SD-Übergabe wurden auf ausdrücklichen Wunsch adaptiert. Herkunft und Hashes stehen in Quellcode/licenses/Tiny-DLTNG-Reuse.json. Der Simulator steuert keinen echten Aufzug und keine reale Sicherheitskette.')

def footer(canvas,doc):
 canvas.setFont('Handbook',8);canvas.setFillColor(HexColor('#526b77'));canvas.drawString(42,27,'Aufzugssimulator 1.6 | Pico 2 W | Personenbetrieb');canvas.drawRightString(553,27,str(doc.page))
pdf=OUT/'Benutzerhandbuch_Pico2W_V1_6.pdf'
SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=40,bottomMargin=50,title='Aufzugssimulator Pico 2 W – Benutzerhandbuch 1.6',author='ELENA').build(story,onFirstPage=footer,onLaterPages=footer)
content='\n\n'.join(md)+'\n';(OUT/'Benutzerhandbuch.md').write_text(content,encoding='utf-8');(ROOT/'docs/PERSONENBETRIEB.md').write_text(re.sub(r'!\[[^\]]+\]\(([^)]+)\)',r'Abbildung \1 im Lieferordner.',content),encoding='utf-8')
css='body{font:17px/1.6 system-ui;color:#123347;background:#edf3f5;margin:0}main{max-width:1000px;background:white;margin:auto;padding:32px}img{max-width:100%;height:auto}td,th{padding:9px;text-align:left;vertical-align:top;border-bottom:1px solid #d6e5e9}th{background:#dceeed}table{width:100%;border-collapse:collapse;font-size:15px}h1{line-height:1.2;margin-top:45px}a{color:#087b73}'
start='<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aufzugssimulator 1.6 – Handbuch</title><style>'+css+'</style><main><p><a href="aufzug_sim_pico2_w.uf2">Pico 2 W UF2</a> · <a href="Benutzerhandbuch_Pico2W_V1_6.pdf">PDF-Handbuch</a> · <a href="Aufzug-Konfiguration.exe">Windows-Konfiguration</a> · <a href="Aufzug-RTCSync.exe">RTCSync</a></p>'
page=start+'\n'.join(html)+'</section></main></html';(OUT/'START_ELENA.html').write_text(page,encoding='utf-8');(ROOT/'docs/START_ELENA.html').write_text(page,encoding='utf-8')
subprocess.run(['pdftoppm','-r','90','-png',str(pdf),str(REVIEW/'page')],check=True,capture_output=True)
count=len(PdfReader(pdf).pages);sheet=Image.new('RGB',(1050,510*((count+2)//3)),'#c7d7de')
for i in range(1,count+1):
 path=REVIEW/('page-'+str(i).zfill(len(str(count)))+'.png');im=Image.open(path);im.thumbnail((330,490));sheet.paste(im,(((i-1)%3)*350+10,((i-1)//3)*510+10))
sheet.save(REVIEW/'Seitenkontrolle.png');print(json.dumps({'manual':pdf.name,'pages':count,'black_border':True,'hardware_tested':False}))
