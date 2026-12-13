"""V0.8 touch build guide, illustrated user manual and customer concept."""
from pathlib import Path
import json,csv,hashlib
from PIL import Image
from doc_graphics import *
ROOT=Path(__file__).absolute().parents[1]
UI=ROOT/'output/software_handbuch_v08/ui'
GUIDE=ROOT/'output/aufbau_touch_v08';MANUAL=ROOT/'output/software_handbuch_v08';CONCEPT=ROOT/'output/kundenkonzept_touch_v08'
def add(pages,title,subtitle):
    p=Page(title,subtitle);pages.append(p);return p
def photo(p,name,x,y,w,h):
    path=UI/name;assert path.exists(),path;p.photos.append((path,x,y,w,h))
def caption(p,x,y,w,title,body):
    p.para(x,y,w,title,23,BLUE,True);p.para(x,y+43,w,body,19)
def crop(name,box,dest):
    im=Image.open(UI/name);im.crop(box).save(UI/dest)
crop('pc_usb.png',(18,155,900,760),'pc_usb_ausschnitt.png')
crop('pc_usb.png',(27,585,850,624),'pc_rtc_leiste.png')
crop('pc_simulator.png',(18,153,1263,739),'pc_simulator_ausschnitt.png')
crop('pc_hilfe.png',(25,160,1256,800),'pc_hilfe_ausschnitt.png')

# --------------------------- BUILD GUIDE ---------------------------
pages=[]
p=add(pages,'Aufbauanleitung V0.8 · Touch-Versuchsträger','4,3B-Zentrale + zwei 1,32-Zoll-AMOLED-Sprechstellen | Firmwarestand 0.8.2 | Firmen-WLAN')
p.box(45,155,460,220,'WINDOWS-PC','P100-Testgegenstelle, Headset und USB-Konfiguration. Der vorhandene Accesspoint verbindet alle Teilnehmer.',BLUE,'pc')
p.box(620,155,460,220,'ZENTRALE 4.3B','Touchdisplay, RTC und SD an Bord. Zwei Taster + zwei LEDs direkt an DI/DO.',BLUE,'cpu')
p.box(1190,155,365,220,'ACCESSPOINT','2,4 GHz, WPA2-Personal. Geräte müssen sich gegenseitig erreichen können.',BLUE,'wifi')
wire(p,505,260,620,260,'WLAN',BLUE);wire(p,1080,260,1190,260,'WLAN',BLUE)
for x,name,title in [(80,'fahrkorb_ready.png','FAHRKORB'),(890,'maschinenraum_ready.png','MASCHINENRAUM')]:
    p.box(x,460,630,435,title,'Je ein ESP32-S3-Touch-AMOLED-1.32, ein externer Lautsprecher und lokale USB-C-Versorgung.',GREEN,'speaker');photo(p,name,x+325,580,270,270)
p.note(960,'Zwischen den drei Boards verlaufen im Versuch keine Datenleitungen. Datum/Uhrzeit kommen über WLAN von der Zentrale. Die spätere Serie behält Zweidraht, USV und eine geschützte 12/24-V-8/8-Erweiterung als Entwicklungsziel.')

p=add(pages,'01 · Teile prüfen, bevor Sie aufbauen','Vorhandene Teile weiterverwenden | Keine separate RTC und kein zusätzliches Display für die Sprechstellen nötig')
p.table(45,155,[170,590,730],['Menge','Teil','Bestand / Ergänzung'],[
('1','Waveshare ESP32-S3-Touch-LCD-4.3B','Zentrale, 16 MB Flash. Amazon ASIN B0D925SBYF.'),('2','Waveshare ESP32-S3-Touch-AMOLED-1.32','Sprechstellen, 8 MB Flash. Amazon ASIN B0G141GV48. Nicht mit 1,85-Zoll-Modell verwechseln.'),('2','Vorhandene Lautsprecher','Impedanz/Leistung prüfen; bevorzugt 8 Ohm, mindestens 1 W, gerne 2 W. Leise beginnen.'),('2','MX1.25-2-Pin-Lautsprecherkabel','Nur falls nicht im Lieferumfang bzw. Bestand. Der 12-Pin-SH1.0-Kabelsatz ist hierfür ungeeignet.'),('2 + 2','Vorhandene Taster + LEDs','Dazu je LED 4,7 kOhm / 0,25 W aus vorhandenem Widerstandsbestand.'),('1','Vorhandene microSD, FAT32','Für Zentralenlogger; vorhandene Karte aus Tiny-DLTNG verwenden, falls passend.'),('1 + 2','12 V / 3 A + zwei USB-C-Netzteile','Zentrale an 12 V; jede Sprechstelle lokal mit 5 V über USB-C versorgen.'),('nach Bedarf','USB-Datenkabel, Draht, DC-Anschluss','USB-C muss Daten übertragen. Vorhandene 5,5/2,5-mm-DC-Buchse auf Schraubklemme verdrahten.')],18)
p.note(970,'Für den ersten Aufbau keine Akkus oder RTC-Knopfzelle erforderlich: Zeit nach dem Kaltstart vom PC setzen. Vor optionaler RTC-Pufferzelle Ladepfad und konkrete Platinenrevision prüfen. Mikrofone, Audioverstärker, Touchcontroller und RTC der Zentrale sind bereits auf den Boards.')

p=add(pages,'02 · Zwei Taster und zwei LEDs an der Zentrale','Prinzipverdrahtung an den beschrifteten Schraubklemmen | Keine Verbindung an nackte ESP32-GPIOs')
p.parent(575,165,440,700,'ZENTRALE 4.3B','Auszug aus der Klemmenbelegung')
pins=[('VIN',250),('GND',315),('DI0',435),('DI1',515),('GND',600),('DI COM',670),('DO0',745),('DO1',815)]
for name,y in pins:p.circle(600,y,6,'white',BLUE);p.text(625,y+7,name,25,NAVY,True)
p.text(60,200,'Versorgung: 12 V DC',25,NAVY,True)
wire(p,95,250,600,250,'+12 V',RED);wire(p,95,315,600,315,'Minus / GND',BLUE)
p.button(300,435);p.button(300,515)
p.line([(600,435),(322,435)],BLUE,3);p.line([(600,515),(322,515)],BLUE,3)
p.line([(278,435),(220,435),(220,600),(600,600)],BLUE,3);p.line([(278,515),(220,515)],BLUE,3)
p.text(60,445,'T1',23,NAVY,True);p.text(60,525,'T2',23,NAVY,True)
p.text(790,676,'OFFEN lassen',22,ORANGE,True)
for y,labelText in [(745,'LED 1'),(815,'LED 2')]:
    p.line([(600,y),(470,y)],GREEN,3);p.circle(455,y,15,'#D6EEE4',GREEN,2);p.text(430,y-28,labelText,18,GREEN,True)
    p.text(460,y+7,'K',14,GREEN,True);p.text(430,y+7,'A',14,GREEN,True)
    p.line([(440,y),(380,y)],GREEN,3);p.rect(290,y-12,90,24,'white',ORANGE,2,0);p.line([(290,y),(150,y)],RED,3)
    p.text(275,y-28,'4,7 kOhm',18,ORANGE,True);p.text(70,y+8,'+12 V',20,RED,True)
p.box(1060,195,475,360,'DIE AUSGÄNGE SENKEN STROM','+12 V → Widerstand → LED-Anode → LED-Kathode → DO0/DO1.<br/><br/>Je Ausgang etwa 2 mA. Minus der LED-Versorgung an GND der Zentrale. DI COM bleibt für potentialfreie Taster offen.',GREEN,'io')
p.box(1060,620,475,245,'SO WIRD GETESTET','Spiegelmodus EIN: T1 schaltet LED 1, T2 LED 2. Manuelles Antippen von DO0/DO1 schaltet auf Handbetrieb.',BLUE)
p.note(965,'Klemmennummern laut Hersteller: VIN 1, GND 2/4/14, DO0 11, DO1 12, DI COM 13, DI0 15, DI1 16. Maßgeblich ist die Beschriftung der gelieferten Platine. VOUT nicht mit dem 12-V-Eingang gleichsetzen. Im reinen USB-Betrieb ohne 12 V bleiben diese extern versorgten LEDs aus.')

p=add(pages,'03 · Beide Sprechstellen anschließen','Waveshare ESP32-S3-Touch-AMOLED-1.32 | Identischer Aufbau, unterschiedliche Firmware-Rollen')
for x,title,name in [(45,'FAHRKORB','fahrkorb_ready.png'),(830,'MASCHINENRAUM','maschinenraum_ready.png')]:
    p.parent(x,155,725,650,title,'Prinzipskizze, keine maßstäbliche Steckerposition')
    photo(p,name,x+40,255,360,360)
    p.box(x+430,220,260,180,'USB-C','5 V vom vorhandenen USB-Netzteil.',BLUE,'usb')
    p.box(x+430,480,260,200,'LAUTSPRECHER','Am 2-Pin-Anschluss SPK / Lautsprechersymbol, MX1.25.',GREEN,'speaker')
    wire(p,x+400,350,x+430,350,'',BLUE);p.pair([(x+400,560),(x+430,560)],GREEN)
    p.para(x+25,720,670,'Mikrofon und Verstärker sind bereits integriert. Touchfläche: Fahrkorb-Notruf bzw. Maschinenraum-Servicegespräch.',20)
p.note(875,'Lautsprecher an SPK anschließen, nicht an den ebenfalls zweipoligen Batterieanschluss. Beide Lautsprecherleitungen bleiben von Masse getrennt. Keine Verbindung zu 12 V. Zunächst ohne Li-Ion-Akku aufbauen. Lautsprecherpegel in der Konfiguration 0,15 oder kleiner, dann vorsichtig erhöhen.')

p=add(pages,'04 · Versorgung und USB-Konfiguration','USB-C vom PC dient zum Flashen und Konfigurieren | Für den Test erhält jedes Board seine lokale Versorgung')
p.box(45,155,700,245,'KONFIGURATION / FLASHEN','Externe Versorgung des gerade angeschlossenen Boards trennen. Board über ein datenfähiges USB-C-Kabel mit dem PC verbinden. Es wird über USB versorgt.',BLUE,'usb')
p.box(830,155,725,245,'PRÄSENTATION / SPRACHTEST','Zentrale an vorhandene 12 V / 3 A, jede Sprechstelle an ein vorhandenes 5-V-USB-C-Netzteil. PC bleibt im Firmennetz. Daten laufen über WLAN.',GREEN,'battery')
p.table(45,470,[360,1130],['Prüfung','Vorgehen'],[('DC-Anschluss Zentrale','Vorhandene Hohlstecker-Buchse 5,5/2,5 mm an VIN/GND. Vor Anschluss 12 V und Polarität mit Multimeter prüfen. Keine offene Ader kurzschließen lassen.'),('RTC ohne Pufferbatterie','Nach vollständigem Versorgungsausfall kann die Zentralenzeit ungültig sein. Beim ersten Start RTC vom PC setzen. Dafür ist keine zusätzliche Komponente nötig.'),('Status bei reiner USB-Versorgung','Zentrale und Display arbeiten über USB. Die hier mit 12 V gespeisten Demo-LEDs bleiben bei abgezogener 12-V-Versorgung dunkel.'),('Isolierte Montage','Boards auf Abstandshalter oder nichtleitende Unterlage setzen. Lautsprecher mechanisch fixieren, Steckkontakte gegen Zug sichern.')],20)
p.note(960,'Gleichzeitige Versorgung über USB und externe Eingänge erst nach Prüfung der konkreten Boardrevision verwenden. Für den einfachen Versuch wechseln wir zwischen USB-Konfiguration und lokaler Versorgung. Das Gerät stellt im Versuch noch keine überwachte Notruf-USV bereit.')

p=add(pages,'05 · Firmware flashen und WLAN einrichten','Drei passende Rollen verwenden | Keine automatische Auswahl irgendeines COM-Ports')
p.table(45,155,[360,520,610],['Rolle','Board / Profil','Flashgröße'],[('zentrale','4.3B / zentrale_43b','16 MB; eigener Rollen-Bootloader'),('fahrkorb','AMOLED 1.32 / fahrkorb_132','8 MB; eigener Rollen-Bootloader'),('maschinenraum','AMOLED 1.32 / maschinenraum_132','8 MB; eigener Rollen-Bootloader')],22)
p.table(45,430,[90,1400],['Nr.','Arbeitsschritt'],[('1','NotrufLabor.exe aus dem vollständig entpackten V0.8-Paket starten. USB-Konfiguration öffnen, konkreten COM-Port und passende Firmware-Rolle wählen, flashen.'),('2','Falls erforderlich BOOT halten, RESET kurz drücken, BOOT loslassen. Nach Flashen normal neu starten und „Verbinden / Lesen“ wählen.'),('3','SSID und gemeinsamen WPA2-Schlüssel eintragen. Einen Verbundschlüssel erzeugen und denselben 64-Hex-Wert an allen drei Boards speichern.'),('4','Zentrale: PC-IP / P100-ID; Sprechstellen: Zentralen-IP. Speichern + Neustart. IP der Zentrale aus dem Status notieren; möglichst DHCP-Reservierung verwenden.'),('5','USB-Touch-Korrektur: Zentrale 0, Stationen 6. Nur bei verdrehter/gespiegelter Touchzuordnung ändern. Gleiche SSID alleine genügt bei Client-Isolation nicht.')],20)
p.note(970,'Die Abbildungen verwenden reservierte Beispiel-IP-Adressen 192.0.2.x; diese nicht als Firmennetz-Einstellung übernehmen. Alte V0.7-Einzelmodulimages passen nicht zu den Touchboards. Gespeicherte Geheimnisse werden nicht zurückgelesen; leere Felder behalten bestehende Werte.')

p=add(pages,'06 · Datum und Uhrzeit einmal an der Zentrale setzen','Die beiden Sprechstellen benötigen keine eigene RTC und keinen Internet-Zeitserver')
photo(p,'pc_rtc_leiste.png',65,155,1470,70)
for x,title,body,icon in [(45,'1 · PC → Zentrale','Windows-Uhr prüfen. Zentrale per USB verbinden und „RTC setzen“ anklicken. Die aktuelle PC-Zeit wird als UTC in die RTC geschrieben.','pc'),(575,'2 · Zentrale → WLAN','Nach WLAN-Verbindung verteilt die Zentrale die Zeit automatisch mindestens einmal pro Sekunde an beide Stationen.','clock'),(1105,'3 · Anzeigen prüfen','Beide Stationen zeigen Datum, deutsche Ortszeit und „Zeit: synchron“. Keine Zeitsetzung an den Stationen nötig.','lcd')]:p.box(x,285,450,300,title,body,BLUE,icon)
wire(p,495,435,575,435,'',BLUE);wire(p,1025,435,1105,435,'',BLUE)
p.table(45,665,[430,1060],['Situation','Erwartete Anzeige / Verhalten'],[('Normalbetrieb','Zeit: synchron. CET im Winter, CEST im Sommer. Intern bleiben RTC, Übertragung und SD-CSV in UTC.'),('WLAN oder Zentrale fällt aus','Bekannte Zeit läuft lokal weiter; „Zeit: lokal / nicht synchron“. Lokaler Takt kann abweichen.'),('Station startet ohne gültige Zeit neu','„Uhrzeit unbekannt“. Nach Verbindung mit gültiger Zentrale wird die Zeit automatisch übernommen.'),('RTC der Zentrale ungültig','Über USB erneut RTC setzen. Nach einigen Sekunden Status an beiden Stationen prüfen. Uhrzeitfehler alleine sperrt keinen Notruf.')],20)
p.note(1005,'Die Darstellung dient dem Versuch, nicht einer präzisen Zeitmessung: Auflösung eine Sekunde plus Übertragungslatenz. Bei Zeitkorrekturen darf die angezeigte Wandzeit springen; Ruf- und Haltezeiten laufen unabhängig mit dem monotonen Gerätetakt.')

p=add(pages,'07 · Erster Test und Zeitprüfung','Erst P100 ohne Headset, dann Sprache, I/O und Wiederanlauf prüfen')
p.table(45,155,[85,800,605],['Nr.','Durchführung','Erwartetes Ergebnis'],[('1','Zentrale und Stationen lokal versorgen, WLAN-Verbindungen prüfen.','Zentrale zeigt beide Stationen ONLINE.'),('2','Zentralenzeit setzen und nach kurzer Wartezeit beide Anzeigen ansehen.','Datum/Ortszeit stimmen; „Zeit: synchron“.'),('3','PC-Simulator: echte lokale IP, erlaubte Zentralen-IP, SIP 5080, RTP 41000, Normal quittieren. Starten.','P100-Selbsttest Typ 3 wird empfangen und quittiert.'),('4','Fahrkorb: NOTRUF 2 s halten. Maschinenraum: FAHRKORB ANRUFEN 2 s halten.','Fahrkorb ruft PC/P100; Maschinenraum verbindet lokal zum Fahrkorb ohne PC.'),('5','PC-Notruf: Headset / PC spricht. Service: im Maschinenraum SPRECHEN halten / loslassen.','Beide Verbindungsarten in beiden Richtungen prüfen; Notruf muss Service verdrängen.'),('6','T1/T2 und DO0/DO1 prüfen.','Spiegelmodus und Handbetrieb stimmen mit den beiden LEDs überein.'),('7','Nur Zentrale ausschalten, Stationen weiter versorgen.','Spätestens nach 5 s Zentrale fehlt; Zeit läuft lokal und ist nicht synchron.'),('8','Währenddessen eine Station neu starten. Zentrale wieder einschalten.','Neugestartete Station zunächst Zeit unbekannt; nach gültiger Zeitquelle beide wieder synchron.'),('9','SD-CSV exportieren und UTC-Zeitstempel vergleichen.','UTC/Ortszeit-Unterschied korrekt. Bei ungültiger RTC epoch_utc=0; Boot-ID/Laufzeit bleiben nutzbar.')],18)
p.note(985,'40 automatisierte Hosttests bestanden; drei Rollen werden gebaut. Physische Touch-, Lautsprecher-, RTC-, SD- und WLAN-Prüfung am gelieferten Board steht noch aus. Herstellerunterlagen: docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B sowie /ESP32-S3-Touch-AMOLED-1.32.')
p=add(pages,'08 · Servicegespräch Maschinenraum ↔ Fahrkorb','Der Techniker baut eine lokale Verbindung auf | PC und P100 werden dafür nicht benötigt')
for x,name,title,body in [(60,'maschinenraum_ready.png','1 · VERBINDEN','Im Maschinenraum FAHRKORB ANRUFEN zwei Sekunden halten. Beide Stationen müssen verbunden und audiofähig sein.'),(600,'maschinenraum_service_talk.png','2 · SPRECHEN / HÖREN','SPRECHEN HALTEN: Techniker spricht. Loslassen: Personen im Fahrkorb sprechen. Beenden schließt die Verbindung.'),(1140,'fahrkorb_service_talk.png','3 · NOTRUF HAT VORRANG','Im Fahrkorb bleibt NOTRUF verfügbar. Ein Notruf beendet den Servicekanal und startet den P100-Ruf zur Gegenstelle.')]:
    photo(p,name,x,180,400,400);caption(p,x,640,400,title,body)
p.note(935,'Im Versuch Halbduplex ohne AEC. Keine Dreierkonferenz im aktuellen Stand. Bei Teilnehmer-/Steuerungsausfall wird der Servicekanal beendet; nach Rückkehr neu starten. Max. Gesprächsdauer aus der USB-Konfiguration gilt auch für Service (Standard 180 s). Alle drei Boards auf 0.8.2 aktualisieren.')
guide=export(GUIDE,'Aufbauanleitung_Touch_NotrufLabor_V08.pdf',pages,'Aufbauanleitung V0.8 | Firmware 0.8.2')

# --------------------------- USER MANUAL ---------------------------
pages=[]
p=add(pages,'Benutzerhandbuch V0.8 · Notruf-Labor','Bedienung, P100-Simulation, Konfiguration und gemeinsame Zeit | Firmware / Windows-Tool 0.8.2')
photo(p,'zentrale_central_overview.png',45,170,960,576);photo(p,'fahrkorb_ready.png',1090,180,400,400)
p.box(1060,645,495,275,'WELCHE BILDER SIND DAS?','Windows-Bilder: echte Screenshots der Anwendung mit Beispielwerten.<br/><br/>Board-Bilder: Vorschauen aus den Firmware-Zeichenfunktionen, keine Hardwareaufnahmen.',BLUE,'lcd')
p.para(60,790,925,'Drei Touchboards im vorhandenen WLAN. Die Zentrale verbindet den Fahrkorb mit dem P100-Simulator und den Maschinenraum lokal mit dem Fahrkorb. Sie verteilt ihre RTC-Zeit. Zwei Taster und zwei LEDs zeigen reale Ein-/Ausgänge.',23)
p.note(990,'Die Serienplanung bleibt eigenständig: eigene Zweidraht-Hardware, USV und geschützte 12/24-V-8/8-I/O. Dieser Versuch demonstriert Funktionen; er ist keine freigegebene Notrufanlage.')

p=add(pages,'01 · P100-Simulator am Windows-PC','Echter Screenshot, Dokumentationsansicht | Beispieladressen durch die tatsächlichen Firmen-IP-Adressen ersetzen')
photo(p,'pc_simulator_ausschnitt.png',45,155,1510,711)
p.table(45,900,[340,1150],['Bedienbereich','Anwendung'],[('Netzwerk / Starten','Lokale PC-IP, erlaubte Zentralen-IP, SIP 5080 / RTP 41000. Erst Starten öffnet den Server.'),('Audio / PC spricht','Headset für Sprachtest aktivieren; PC-Taste halten zum Sprechen, loslassen zum Hören. Der Notruf verbindet den Fahrkorb; Maschinenraum ist der lokale Servicekanal.')],19)

p=add(pages,'02 · USB-Konfiguration und RTC setzen','Echter Screenshot als Ausschnitt | Kein Gerät verbunden; Werte dienen ausschließlich als Beispiel')
photo(p,'pc_usb_ausschnitt.png',45,155,1080,741)
caption(p,1170,165,365,'1 · Richtige Rolle','Passenden COM-Port wählen. Gerätetyp kommt beim Lesen aus der angeschlossenen Firmware.')
caption(p,1170,355,365,'2 · Verbund einrichten','SSID/PSK und denselben Verbundschlüssel an allen drei Boards. IP-Ziele passend setzen.')
caption(p,1170,575,365,'3 · RTC setzen','Nur Zentrale verbinden. PC-Uhr prüfen, RTC setzen, danach Status lesen. Stationen übernehmen die Zeit automatisch.')
caption(p,1170,795,365,'4 · Geheimnisse','Leere Felder behalten gespeicherte Werte. Schlüssel werden nicht ausgelesen.')
p.note(995,'Speichern + Neustart übernimmt Konfiguration. Die RTC-Aktion wirkt direkt und benötigt keinen Konfigurations-Neustart. Die Aktualisierung an den Sprechstellen folgt nach gültiger Verbindung innerhalb weniger Sekunden.')

p=add(pages,'03 · Flashen und Geräte provisionieren','Ganzes Paket inklusive _internal verwenden | Firmware-Rolle und Flashgröße müssen zum Board passen')
p.table(45,155,[310,640,540],['Rolle','Evaluierungsboard','Profil / Flash'],[('zentrale','Waveshare ESP32-S3-Touch-LCD-4.3B','zentrale_43b / 16 MB'),('fahrkorb','Waveshare ESP32-S3-Touch-AMOLED-1.32','fahrkorb_132 / 8 MB'),('maschinenraum','Waveshare ESP32-S3-Touch-AMOLED-1.32','maschinenraum_132 / 8 MB')],22)
p.table(45,420,[330,1160],['Einstellung','Wert / Vorgehen'],[('USB / Versorgung','Externe Versorgung des betreffenden Boards trennen, datenfähiges USB-C-Kabel nutzen. Nur gewählten COM-Port flashen.'),('WLAN','2,4 GHz, SSID und gemeinsamer WPA2-Schlüssel. Kein Enterprise-/Zertifikatsprofil in diesem Aufbau.'),('Verbundschlüssel','Einmal erzeugen, denselben 64-Hex-Wert auf alle Boards übertragen. Zusätzlich zum WLAN-Schlüssel.'),('Zentrale','PC-IP, achtstellige P100-ID; SIP 5070, PC-SIP 5080, RTP 40000, Stations-UDP 42000.'),('Sprechstellen','Zentralen-IP und gleicher Stationsport. Lautsprecher zunächst 0,15, Mikrofon 2,0. Touch-Korrektur 6; Zentrale 0.'),('Abschluss','Speichern + Neustart, neu verbinden, Status lesen. Erste Zeitsetzung nur an der Zentrale.')],20)
p.note(980,'Die alten V0.7-Einzelmodulimages sowie deren 16x2-LCD-, MCP23017- und I²S-Verdrahtung passen nicht zu diesen Touchboards. Der neue Konfigurationsbereich ist getrennt; bei Umstieg WLAN/IP/Schlüssel neu provisionieren.')

p=add(pages,'04 · Zentrale: Übersicht und Rufsteuerung','Firmware-Vorschau, 800 x 480 Pixel | Beispielzustand mit zwei verbundenen Stationen')
photo(p,'zentrale_central_overview.png',45,160,1110,666)
caption(p,1195,175,350,'Oben: Verbindung','WLAN, Zentralen-IP sowie Fahrkorb/Maschinenraum ONLINE oder OFFLINE.')
caption(p,1195,380,350,'Mitte: Rufstatus','Rufzustand und Meldung. Notruf Fahrkorb startet P100. Service Fahrkorb verbindet den Maschinenraum lokal mit dem Fahrkorb.')
caption(p,1195,615,350,'Unten: Uhrzeit','Zeit aus der Zentralen-RTC als deutsche Ortszeit. Bei fehlender RTC-Zeit Hinweis auf USB-Zeitsetzung.')
p.note(940,'P100-Selbsttest sendet Typ 3 ohne Sprachphase. Die reale Gegensprechfunktion sitzt in den Stationen; die Zentrale benötigt kein Mikrofon und keinen Lautsprecher. Die dargestellten IP-Adressen und Zustände sind eingespeiste Beispieldaten.')

p=add(pages,'05 · Zentrale: I/O-Demo und Diagnose','Firmware-Vorschauen | Die Zentrale bedient zwei reale Taster und zwei LEDs')
photo(p,'zentrale_central_io.png',45,170,725,435);photo(p,'zentrale_central_diagnose.png',830,170,725,435)
caption(p,65,645,690,'I/O-Demo','DI0/DI1 zeigen OFFEN oder GEDRUECKT. DO0/DO1 lassen sich antippen. Manuelles Schalten deaktiviert Spiegeln; Spiegeln EIN verbindet die Taster logisch mit den LEDs.')
caption(p,850,645,690,'Diagnose','PC-Erreichbarkeit, RTC, SD und I/O, RSSI und Fehlerzähler. Stoerung 200 sendet Typ 2. Gespraech beenden beendet den laufenden Ruf.')
p.table(45,880,[390,1100],['Testwert','Bedeutung'],[('Eingangsbyte FF / FE / FD / FC','Keine Taste / nur T1 / nur T2 / beide. Nicht benutzte Bits bleiben 1.'),('Ausgangsmaske 0 / 1 / 2 / 3','Keine LED / nur LED 1 / nur LED 2 / beide. Externe LED-Versorgung muss anliegen.')],20)

p=add(pages,'06 · Sprechstelle: Notruf auslösen','Firmware-Vorschauen | Datum/Uhrzeit wird von der Zentrale übernommen')
for x,name,title,body in [(60,'fahrkorb_ready.png','BEREIT','NOTRUF zwei Sekunden halten. Zeitqualität beeinflusst die Rufbereitschaft nicht.'),(600,'fahrkorb_hold.png','HALTEZEIT','Der weiße Balken zeigt den Fortschritt. Frühes Loslassen oder Verlassen bricht ab.'),(1140,'fahrkorb_waiting.png','RUF WIRD AUFGEBAUT','Nach vollständiger Haltezeit warten. Die Rufanforderung wird an die Zentrale übertragen.')]:
    photo(p,name,x,180,400,400);caption(p,x,640,400,title,body)
p.note(930,'Erst nach Loslassen ist eine neue Auslösung möglich. Konfiguration, WLAN, Zentralenverbindung und Audio müssen bereit sein. Eine unbekannte Uhrzeit ist keine zusätzliche Sperrbedingung. Im Maschinenraum wird stattdessen der lokale Servicekanal zum Fahrkorb bedient (separate Service-Seite).')

p=add(pages,'07 · Sprechstelle: Gespräch und Fehler','Firmware-Vorschauen | Gesteuerter Halbduplex, noch keine akustische Echo-Unterdrückung')
for x,name,title,body in [(60,'fahrkorb_voice.png','SPRECHSTELLE SPRICHT','PC-Taste loslassen. Mikrofon der ausgewählten Station wird zum PC übertragen.'),(600,'fahrkorb_pc_talk.png','LEITSTELLE SPRICHT','PC spricht gedrückt halten. Lautsprecher der ausgewählten Station gibt das PC-Audio aus.'),(1140,'fahrkorb_error.png','RUF FEHLGESCHLAGEN','Fehleranzeige prüfen. Nach Loslassen und erreichbarer Verbindung ist eine neue Anforderung möglich.')]:
    photo(p,name,x,180,400,400);caption(p,x,640,400,title,body)
p.note(935,'Grün kennzeichnet die aktive Sprachphase nach P100-Quittierung. Gelb kennzeichnet den Rufaufbau. Mit leisen Pegeln beginnen. Anzeige und mic_rms allein beweisen weder akustische Verständlichkeit noch einen erfolgreichen Lautsprechertest.')

p=add(pages,'08 · Die gemeinsame Uhrzeit verstehen','Firmware-Vorschauen | Keine separate batteriegepufferte RTC an den Sprechstellen erforderlich')
for x,name,title,body in [(60,'fahrkorb_ready.png','SYNCHRON','Zentrale liefert gültige UTC. Verbindung aktiv; letzte gültige Synchronisation jünger als 10 s.'),(600,'fahrkorb_holdover.png','LOKAL / NICHT SYNCHRON','Verbindung oder Zeitquelle fehlt. Bekannte Zeit läuft mit dem lokalen Takt weiter und kann driften.'),(1140,'fahrkorb_unknown.png','UNBEKANNT','Seit dem Stationsneustart wurde noch keine gültige Zeit empfangen. Datum/Uhrzeit wird nicht erfunden.')]:
    photo(p,name,x,180,400,400);caption(p,x,635,400,title,body)
p.note(935,'WLAN-Verlust wird unmittelbar, fehlende Steuerpakete spätestens nach 5 s erkannt. Nach Wiederverbindung mit gültiger Zentralen-RTC wird erneut synchronisiert. Die Station speichert keine gepufferte Uhrzeit über vollständigen Spannungsverlust hinweg.')

p=add(pages,'09 · RTC setzen, Sommerzeit und Zeitstempel','Eine Zeitquelle für beide Stationen | Die Windows-Uhr muss vor der Übernahme stimmen')
photo(p,'pc_rtc_leiste.png',65,160,1470,70)
p.table(45,300,[380,1110],['Schritt / Regel','Bedeutung'],[('1 · Zentrale verbinden','USB-Konfiguration, richtiger COM-Port, Verbinden / Lesen. RTC setzen übernimmt die aktuelle PC-Zeit direkt in die PCF85063.'),('2 · Übernahme kontrollieren','Zentrale zeigt Datum/Ortszeit. Beide Stationen müssen nach einigen Sekunden Zeit: synchron anzeigen. PCF85063 wird über I²C an 0x51 angesprochen.'),('3 · Ohne Pufferzelle','Nach vollständigem Versorgungsausfall kann RTC-Zeit fehlen. Dann vom PC neu setzen. An den Stationen keine RTC-/Knopfzelle nachrüsten.'),('UTC und Ortszeit','RTC, WLAN-Paket und SD-CSV verwenden UTC. Das Display rechnet nach CET/CEST um. PC-JSONL verwendet die PC-Zeitbasis.'),('Sommer-/Winterwechsel','Hinterlegte deutsche Regel: letzter Sonntag März/Oktober, 01:00 UTC. Eine spätere Änderung gesetzlicher Regeln erfordert Firmwarepflege.'),('Genauigkeit / Korrektur','Eine Sekunde Auflösung plus Netzwerk-/Tasklatenz. Korrekturen dürfen die angezeigte Zeit versetzen. Haltezeit, Gesprächsdauer und Protokolltimeouts bleiben davon unabhängig.'),('Ungültige Zeitquelle','Eine bekannte Stationszeit bleibt als lokal weiterlaufende Zeit erhalten. Unbekannte Zentralenzeit schreibt epoch_utc=0 in das SD-Ereignis, zusammen mit Boot-ID und Laufzeit.')],20)

p=add(pages,'10 · P100-Funktionen und Fehlerfälle testen','Eigenes SIP/RTP-Laborprofil mit Inband-DTMF | Kein Registrar und keine Internet-Telefonie erforderlich')
p.table(45,155,[390,1100],['Funktion','Bedienung / erwartetes Ergebnis'],[('Normal quittieren','PC sendet D, empfängt Telegramm und quittiert gültige Daten mit A. Typ 1 geht in Sprache über, Typ 2/3 endet danach.'),('P100-Typen','1 = Notruf, 2 = Störung (ID + dreistelliger Fehlercode), 3 = Prüfanruf. Typ 1/3 enthalten die achtstellige Anlagen-ID.'),('Einmal Wiederholung anfordern','Erstes korrektes Telegramm wird mit C beantwortet, nächstes mit A. Telegramme und Zähler im Protokoll vergleichen.'),('Keine / verzögerte Quittung','Ohne A darf keine bestätigte Sprachphase beginnen. Verzögerung wählbar, Standard 4,5 s; Quittungswartezeit im Gerät 3,5 s.'),('Immer Wiederholung / Besetzt','C auf jedes Telegramm bzw. SIP 486. Begrenzte Wiederholungen und Fehlerstatus prüfen.'),('Nach Telegramm trennen','Verbindung vor erfolgreicher Quittung beenden. Kein falscher P100-Erfolg.'),('Nächste Prüfsumme falsch','USB-Aktion vor einem Ruf. Fehler erkennen, Wiederholung anfordern und korrigiertes Telegramm akzeptieren.'),('Ablauf / Grenzen','8 s Startwartezeit, bis zu 3 Telegrammversuche je Ruf, bis zu 2 Rufversuche mit 5 s Abstand. Sprachphase standardmäßig maximal 180 s.')],20)
p.note(985,'Simulator stoppen, bevor Testmodus oder Audiokonfiguration geändert wird. Die unterstützten P100-Datenfelder und das Timing sind als Laborprofil dokumentiert; Kompatibilität mit einer unabhängigen echten Leitstelle muss separat geprüft werden.')

p=add(pages,'11 · Testbetrieb: Zeit, Wiederanlauf und Logger','Durchführung am Versuchsaufbau protokollieren | Hosttests ersetzen diese Prüfung nicht')
p.table(45,155,[100,770,620],['Nr.','Prüfung','Erfolgskriterium'],[('1','PC-Zeit prüfen, Zentralen-RTC setzen.','Zentrale und beide Stationen zeigen richtige Ortszeit / CET bzw. CEST.'),('2','Beide Stationen in Bereitschaft beobachten.','Zeit: synchron, Rollenbezeichnung/IP stimmen.'),('3','Nur Zentrale ausschalten; Stationen eingeschaltet lassen.','Zeit zählt lokal weiter, spätestens nach 5 s nicht synchron; Zentrale fehlt.'),('4','Eine Station ohne erreichbare Zentrale neu starten.','Uhrzeit unbekannt; keine alte gespeicherte Wandzeit wird als gültig ausgegeben.'),('5','Zentrale wieder einschalten; falls RTC ungültig, neu setzen.','Beide Stationen übernehmen die gültige Zeit automatisch.'),('6','Wenn RTC nach Kaltstart noch ungültig ist, vor RTC setzen einen normalen Ruf testen.','Bei sonst bereitem System funktioniert der Ruf trotz unbekannter Zeit. Wenn RTC bereits gültig ist, diesen Fall als nicht durchgeführt markieren.'),('7','Taster und LEDs testen, SD-Ereignis erzeugen und exportieren.','Eingänge/LEDs korrekt. CSV epoch_utc stimmt mit UTC, nicht mit angezeigter deutscher Ortszeit überein.'),('8','Fahrkorb-Notruf, lokaler Servicekanal und einzelne P100-Fehlerfälle.','Richtige Rufquelle, verständliche Halbduplex-Sprache, kein falscher Erfolg.')],18)
p.note(985,'PC-Protokolle: Documents/NotrufLabor/Logs, JSONL. Reiter Testprotokoll → Ansicht speichern exportiert sichtbare Diagnose als Text. SD-Log exportieren liest aktuelle events.csv; bei etwa 8 MiB wird auf events.1.csv rotiert. Ohne USV ist Dateivollständigkeit nach Stromausfall nicht garantiert.')

p=add(pages,'12 · Diagnose bei abweichender Anzeige','Status lesen funktioniert über USB | Notruf und lokaler Service getrennt prüfen | Keine Änderungen an Firewall/AP')
p.table(45,155,[430,1060],['Symptom / USB-Feld','Bedeutung / Prüfung'],[('Uhrzeit unbekannt','Seit Stationsneustart keine gültige Zeit. Zentralen-RTC setzen, WLAN/IP/Verbundschlüssel und richtige V0.8-Firmware aller drei Boards prüfen.'),('Zeit: lokal / nicht synchron','Letzte gültige Zeit wird weitergezählt. WLAN/Zentrale fehlt, RTC ungültig oder letzte gültige Synchronisation zu alt. Verbindung und hardware.rtc an Zentrale prüfen.'),('time_state / time_synced','Stationsstatus: synchronized, holdover oder unknown; time_synced ist nur bei aktivem Link und frischer gültiger Zeit true.'),('epoch_utc / time_sync_age_ms','Aktuelle UTC-Sekunden bzw. Alter der letzten gültigen Zeitübernahme. Bei unbekannter Zeit 0 / null. Alter ist nicht gleich Ausfallzeit.'),('WLAN OK, Station offline','Gleiche SSID genügt nicht: Zentralen-IP, Schlüssel, Port 42000, Client-Isolation und VLAN-Erreichbarkeit prüfen.'),('Touch trifft falsch','Touch-Korrektur 0..7, Standard Zentrale 0 / Station 6. Verbindung zum Touchcontroller und I²C-Status prüfen; keine beliebigen GPIOs umstecken.'),('Keine Sprache / LED dunkel','Audiofreigabe und aktive Station am PC prüfen. Speaker an SPK, mit kleinem Pegel testen. Externe Demo-LEDs benötigen die 12-V-Versorgung.')],20)
p.note(995,'Beispiel: {"id":1,"cmd":"status"}. Jede Antwort enthält dieselbe ID und ok. Gespeicherte WLAN-/Verbundschlüssel werden nicht zurückgegeben. Zeitwert null/0 und Verbindungsfehler immer getrennt von einem bestätigten P100-Ruf bewerten.')

p=add(pages,'13 · Integrierte Hilfe und Prüfstand','Echter Screenshot der integrierten Kurzstart-Hilfe | Beigefügte Bilder sind nachvollziehbar dokumentiert')
photo(p,'pc_hilfe_ausschnitt.png',45,155,1510,699)
report=json.loads((ROOT/'tmp/software_v08_tests/report.json').read_text(encoding='utf-8'))
p.note(925,f'<b>Softwareprüfung:</b> {report["tests"]} Tests bestanden (C++-Kern, Uhr/Kalender, CONTROL, SIP/RTP-Loopback, Konfiguration). Drei Firmwareprofile und Windows-Anwendung werden separat gebaut/geprüft. <b>Noch ausstehend:</b> reale Flash-, Touch-, RTC-, SD-, Sprach- und Netztests. Bildnachweis mit Quellhash: ui/Bildnachweis.json. Details: Technische_Dokumentation.md im Softwarepaket.')
p=add(pages,'14 · Techniker-Service zum Fahrkorb','Maschinenraum ist die lokale Service-Sprechstelle | Kein P100-Notruf aus dem Maschinenraum')
for x,name,title,body in [(60,'maschinenraum_ready.png','SERVICE AUFBAUEN','FAHRKORB ANRUFEN zwei Sekunden halten. Die Zentrale verbindet beide Stationen direkt; der PC darf ausgeschaltet sein.'),(600,'maschinenraum_service_listen.png','SERVICE BEDIENEN','SPRECHEN HALTEN sendet Techniker-Mikrofon zum Fahrkorb. Loslassen gibt den Rückweg frei. Beenden schließt den Kanal.'),(1140,'fahrkorb_service_talk.png','FAHRKORB-NOTRUF','Der rote Notrufbereich bleibt im Fahrkorb bedienbar. Zwei Sekunden halten beendet Service und fordert den P100-Notruf an.')]:
    photo(p,name,x,180,400,400);caption(p,x,640,400,title,body)
p.note(940,'Zentrale: Service Fahrkorb startet bzw. Service beenden stoppt die lokale Verbindung. USB an Zentrale: Service zum Fahrkorb startet, Beenden stoppt. Bei Notruf/P100-Test belegt ist kein Servicestart möglich. Bei Abbruch keine automatische Wiederaufnahme; explizit neu starten. Standard-Maximaldauer 180 s, über Max. Gespräch einstellbar.')
p=add(pages,'15 · Vollduplex und virtuelle Prüfung','Vollduplex ist eine geplante Ausbaustufe | Der aktuelle Stand 0.8.2 bleibt gesteuerter Halbduplex')
p.table(45,155,[420,1070],['Thema','Einordnung'],[('Dreierkonferenz','Grundsätzlich möglich mit zentralem Mix-minus: jeder hört nur die beiden anderen. Der Techniker muss ausdrücklich beitreten.'),('Akustik / AEC','Jede freisprechende Station braucht Echo-Unterdrückung mit eigener Wiedergabereferenz. Ein Mischer allein verhindert keine Rückkopplung.'),('SDK','Aktuelles ESP-SR verlangt IDF >=5.0. Unser Laborprofil nutzt IDF 4.4.7; Migration, Ressourcen- und Akustiktest sind separate Arbeiten.'),('Docker-SIL','Tatsächliche portable C++-Kerne und Python-P100-Simulator unter Linux. SIP/RTP/P100 können über echte UDP-Pakete zwischen zwei Containern geprüft werden.'),('Keine vollständige Boardemulation','QEMU: kein Wi-Fi/I²C/I²S/USB laut Funktionsübersicht. Wokwi: kein ESP32-S3-I²S. Deshalb keine drei vollständig emulierten Waveshare-Audioboards.'),('Prüfberichte','output/virtual_tests_v082 enthält Ergebnisse und Protokolle. Docker-Dateien im Quellcode unter docker/. Dieser Test erfasst nicht alle main.cpp-, Treiber- oder FreeRTOS-Abläufe.'),('Weiterhin echte Hardware nötig','Touch, Codec/I²S, RTC/SD, USB, WLAN-Verhalten und vor allem AEC-/Lautsprecherakustik benötigen die realen Geräte.')],20)
p.note(985,'Recherche und Wiederholungsbefehle: docs/VOLLDUPLEX_UND_VIRTUELLE_TESTS.md. Primärquellen: Espressif ESP-SR, Espressif QEMU und Wokwi-Funktionsübersichten. Der Docker-Test ist ausdrücklich Software-in-the-Loop und kein Nachweis funktionierender Freisprech-AEC.')
p=add(pages,'16 · Was wurde geprüft, was bleibt offen?','40 verschiedene Testfälle auf Windows und Linux | Zusätzlich drei P100-Rufe zwischen Docker-Containern')
p.table(45,155,[360,565,565],['Bereich','Tatsächlich getestet','Noch ausstehend'],[('P100 / SIP / RTP','Tatsächlicher C++-Kern gegen Python-Simulator, Fehlerfälle, Typ 1/2/3 über Container-Netz.','ESP32-Treiberpfad, reale WLAN-Störungen, unabhängige echte P100-Gegenstelle.'),('Service / Zeit','C++-Richtungssteuerung und PCM-Weiterleitung; Uhrzustände, Ausfall/Wiederkehr, Kalender/DST.','Gesamte main.cpp-/FreeRTOS-Abläufe, Stations-HMAC/Handshake/Replay end-to-end, reale Audio- und RTC-Pfade.'),('PC / USB / Flash','PC-Logik mit simulierten seriellen Antworten, Exportblöcken und Flash-Aufrufen; EXE startet.','Echter COM-Port, Flash/NVS, USB am Board, realer SD-Export.'),('Touch / I/O','Haltezeit- und Zustandsentscheidungen, Kanalbits/Ausgangsmaske; UI-Vorschauen aus Zeichencode.','Display/Touch, Optokoppler/LEDs/Taster und gemeinsamer Hardwarebetrieb.'),('Nur reale Geräte liefern','Softwaretests können Fehler früh eingrenzen und reproduzieren.','Verständlichkeit, Lautstärke, Latenz, Rückkopplung, WLAN-Reichweite, RTC/SD, Versorgung und Dauerlauf.'),('Nicht implementiert','Aktueller Stand bleibt Halbduplex.','Vollduplex-Konferenz/AEC; Zweidraht, USV, 4G/5G und 12/24-V-8/8-Serienhardware.')],18)
p.note(985,'Keine drei virtuellen ESP32 gestartet: Docker führt native portable Firmwarekerne und den PC-Simulator aus. Vollständige Firmware wurde für drei Rollen gebaut, aber nicht mit Boardtreibern im CPU-Emulator ausgeführt. Ausführliche Testgrenzen und Fundstellen: docs/TESTUMFANG_V082.md. Erfolgreicher Containerlauf: virtual_tests_v082/run_02.')
manual=export(MANUAL,'Benutzerhandbuch_NotrufLabor_Touch_V08.pdf',pages,'Benutzerhandbuch V0.8 | Firmware 0.8.2')

# --------------------------- CUSTOMER CONCEPT ---------------------------
pages=[]
p=add(pages,'Kundenkonzept V0.8 · Der Touch-Versuchsträger','Bedienbarer Funktionsnachweis | Die Produktentwicklung mit Zweidraht und USV bleibt erhalten')
p.box(45,165,445,220,'ZENTRALE','4,3-Zoll-Touchscreen, Protokollsteuerung, RTC und Datenlogger. Zwei Demo-Eingänge / zwei Ausgänge.',BLUE,'cpu')
p.box(580,165,445,220,'FIRMENNETZ','Vorhandener WLAN-Accesspoint. Kein Internetdienst für die Zeitverteilung nötig.',BLUE,'wifi')
p.box(1115,165,440,220,'WINDOWS-PC','Simulierte Notrufzentrale mit P100-Protokoll, Sprache und USB-Konfiguration.',BLUE,'pc')
wire(p,490,270,580,270,'',BLUE);wire(p,1025,270,1115,270,'',BLUE)
photo(p,'zentrale_central_overview.png',45,490,800,480)
photo(p,'fahrkorb_ready.png',930,490,300,300);photo(p,'maschinenraum_ready.png',1250,490,300,300)
p.para(935,835,605,'Fahrkorb: Notruf zur Leitstelle. Maschinenraum: Servicegespräch des Technikers mit dem Fahrkorb. Die Zentrale liefert beiden dieselbe Zeit.',22)
p.note(1005,'UI-Vorschauen aus der Firmware, keine Fotos erprobter Hardware. Vorhandene Netzteile, Lautsprecher und Kleinteile werden weiterverwendet.')
p=add(pages,'01 · Zentrale: Bausteine und Aufgaben','Eine Seite für die Zentrale | Waveshare ESP32-S3-Touch-LCD-4.3B als Evaluierungsplattform')
p.parent(45,155,1510,795,'ZENTRALE','USB zur Konfiguration; WLAN zu PC und Sprechstellen; lokale 12-V-Versorgung')
p.box(600,415,400,230,'ESP32-S3','Rufsteuerung, P100, Sprachweiterleitung, Status und Diagnose.',BLUE,'cpu')
for x,y,t,b,ic in [(90,250,'4,3-ZOLL-TOUCH','Status, Tests und I/O-Bedienung.','lcd'),(1100,250,'RTC','Gemeinsame UTC-Zeitquelle für beide Sprechstellen.','clock'),(90,670,'2/2-I/O-DEMO','Zwei Taster und zwei LEDs an den Bordklemmen.','io'),(1100,670,'SD-DATENLOGGER','Ereignisse mit UTC, Boot-ID und Laufzeit.','sd')]:p.box(x,y,410,200,t,b,BLUE,ic)
for pts in [[(500,350),(800,350),(800,415)],[(1100,350),(800,350)],[(500,770),(800,770),(800,645)],[(1100,770),(800,770)]]:p.line(pts,BLUE,3)
p.note(990,'Mikrofon und Lautsprecher sind für die Zentrale nicht erforderlich. Die Firmware stellt Rufzustände und Daten unabhängig von der grafischen Bedienung bereit. USB-Konfiguration und Zeitsetzung erfolgen über dasselbe Datenkabel.')
p=add(pages,'02 · Sprechstelle: Bausteine und Aufgaben','Eine Seite je gleicher Bauart | Zwei Geräte: Fahrkorb und Maschinenraum')
p.parent(45,155,1510,795,'SPRECHSTELLE · 1,32-ZOLL-AMOLED','Gleiche Hardware, verschiedene Aufgaben: Fahrkorb-Notruf und Techniker-Service')
p.box(600,410,400,235,'ESP32-S3','Touch-Rufanforderung, digitale Sprache und lokale Zeitfortschreibung.',GREEN,'cpu')
for x,y,t,b,ic in [(90,245,'TOUCH-AMOLED','Fahrkorb: Notruf. Maschinenraum: Fahrkorb anrufen, Sprechen halten, Beenden.','lcd'),(1100,245,'AUDIOELEKTRONIK','ES8311, Mikrofon und Verstärker an Bord.','mic'),(90,670,'LOKALE VERSORGUNG','5 V über USB-C. Keine RTC-Batterie erforderlich.','battery'),(1100,670,'LAUTSPRECHER','Vorhandener Lautsprecher extern am SPK-Anschluss.','speaker')]:p.box(x,y,410,200,t,b,GREEN,ic)
for pts in [[(500,345),(800,345),(800,410)],[(1100,345),(800,345)],[(500,770),(800,770),(800,645)],[(1100,770),(800,770)]]:p.line(pts,GREEN,3)
p.note(990,'WLAN transportiert Steuerung, Sprache und die Zeit der Zentrale. Bei Unterbrechung läuft bekannte Zeit lokal weiter und wird als nicht synchron markiert; nach Neustart ohne gültige Quelle bleibt sie unbekannt.')
p=add(pages,'03 · Versorgung und I/O im Versuch','Bestehende Bauteile nutzen | Die Industrie-Erweiterung wird im Seriengerät entwickelt')
p.box(45,165,700,245,'VERSORGUNG','Zentrale lokal aus 12 V / 3 A, Sprechstellen aus je 5-V-USB-C-Netzteil. PC-USB versorgt beim Flashen und Konfigurieren das jeweils angeschlossene Board.',BLUE,'battery')
p.box(830,165,725,245,'DIREKTE DEMO-I/O','Potentialfreie Taster an DI0/DI1. LEDs über 4,7-kOhm-Vorwiderstand an den stromsenkenden DO0/DO1. Kein separates I/O-Board nötig.',GREEN,'io')
p.table(45,485,[440,1050],['Bereich','Funktion / Abgrenzung'],[('Versuchsträger','Zwei reale Eingänge und zwei Ausgänge, Touchruf, P100-Test, digitale Halbduplex-Sprache, USB-Konfiguration, gemeinsame Zeit und SD-Ereignisse.'),('Zusatzteile','Gegebenenfalls zwei MX1.25-2-Pin-Lautsprecherleitungen sowie passende USB-Daten-/Versorgungskabel. Lautsprecher, Netzteile, Widerstände, Taster und LEDs vorhanden.'),('Zeit ohne Batterie','Einmalige Zeitübernahme vom PC nach Kaltstart. Keine Abhängigkeit von einem Internet-Zeitdienst.'),('Prüfung','Automatisierte Softwaretests und Builds; physische Inbetriebnahme, Akustik und unabhängige P100-Gegenstelle folgen.')],21)
p=add(pages,'04 · Vom Versuch zum Serienprodukt','Das ursprüngliche Kundenkonzept V0.2 bleibt unverändert | Funktionsnachweis und Serienhardware sind zwei Entwicklungsstufen')
p.table(45,165,[430,520,540],['Funktion','Versuch V0.8','Serienziel'],[('Verbindung zu Sprechstellen','WLAN im Firmennetz','Eigene Zweidraht-Technik: Kommunikation und Versorgung, Topologie/Reichweite technisch auslegen.'),('Gegenstelle','Windows-P100-Simulator','Notrufzentrale über geeigneten 4G/5G-/VoIP-Übertragungsweg mit unabhängiger Interoperabilitätsprüfung.'),('Versorgung','Vorhandene Netzteile, ohne überwachte USV','Überwachte USV, Energiebudget und Ausfallmeldungen.'),('Ein-/Ausgänge','Zwei Taster / zwei LEDs','Geschützte 12/24-V-8/8-I/O-Erweiterung mit definierter galvanischer Trennung und Diagnose.'),('Bedienung / Sprache','Evaluierungs-Touchboards, Halbduplex','Eigene Platine, Bedien- und Akustikkonzept, Feldtauglichkeit und ggf. AEC.'),('Zeit / Logger','Zentrale RTC, WLAN-Synchronisation, SD','Gepufferte zentrale Zeit, Synchronisation über Zweidraht, belastbare Datenhaltung.'),('Freigabe','Softwaretests und Laborerprobung','Normen-, EMV-, Umwelt-, Verfügbarkeits- und Notruffunktionsprüfung vor Einsatz.')],20)
p.note(985,'Herstellergrundlagen: docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B und docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.32. Pinbelegung und Grenzen der Evaluierungsboards sind in der Aufbauanleitung konkretisiert.')
concept=export(CONCEPT,'Kundenkonzept_Touch_NotrufLabor_V08.pdf',pages,'Kundenkonzept V0.8 | Versuch und Serienziel',paper=(1190.551,841.89))

GUIDE.mkdir(parents=True,exist_ok=True)
with (GUIDE/'Verdrahtung_V08.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Verbindung','Von','Nach','Hinweis'])
    for row in [('P1','12-V-Netzteil +','Zentrale VIN','Polarität messen'),('P2','12-V-Netzteil -','Zentrale GND','Gemeinsame Masse'),('T1','DI0','Taster 1 -> GND','DI COM offen'),('T2','DI1','Taster 2 -> GND','DI COM offen'),('L1','+12 V','4,7 kOhm -> LED 1 A -> K -> DO0','0,25 W Widerstand'),('L2','+12 V','4,7 kOhm -> LED 2 A -> K -> DO1','0,25 W Widerstand'),('S1','Station Fahrkorb SPK +/-','Lautsprecher 1','MX1.25; keine Ader an GND'),('S2','Station Maschinenraum SPK +/-','Lautsprecher 2','MX1.25; keine Ader an GND'),('U1','5-V-USB-C-Netzteil','Fahrkorb USB-C','Lokale Versorgung'),('U2','5-V-USB-C-Netzteil','Maschinenraum USB-C','Lokale Versorgung'),('USB','PC Daten-USB','jeweils ein Board','Externe Versorgung vorher trennen'),('NET','alle drei Boards','Accesspoint / PC','WLAN; Zeit von Zentrale')]:w.writerow(row)
print(json.dumps({'guide':str(guide),'manual':str(manual),'concept':str(concept)},ensure_ascii=False))
