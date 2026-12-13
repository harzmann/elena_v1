"""Illustrated V09 documents; retained V02/V08 deliverables are not overwritten."""
from pathlib import Path
import json
from PIL import Image
from doc_graphics import *
ROOT=Path(__file__).absolute().parents[1];UI=ROOT/'output/software_handbuch_v09/ui'
def add(pages,title,subtitle):
    p=Page(title,subtitle);pages.append(p);return p
def photo(p,name,x,y,w,h):p.photos.append((UI/name,x,y,w,h))
def table(p,y,rows,widths=[380,1110],head=['Thema','Vorgehen / Bedeutung'],font=21):p.table(45,y,widths,head,rows,font)
def save(folder,name,pages,title):return export(ROOT/'output'/folder,name,pages,title)
for name,box in [('pc_usb',(20,155,1000,807)),('pc_simulator',(20,155,1340,754))]:
    Image.open(UI/(name+'.jpg')).crop(box).save(UI/(name+'_crop.png'))

# ---------------- Aufbau ----------------
g=[]
p=add(g,'Aufbau V0.9 · Drei Boards, zwei Betriebsarten','4.3B-Zentrale + zwei AMOLED-1.32-Sprechstellen | WLAN-Versuch | Stand 0.9.0')
for x,title,body,icon in [(45,'WINDOWS-PC','P100-Testgegenstelle, Headset, USB-Konfiguration. Entwicklungsrechner im vorhandenen Firmennetz.','pc'),(575,'ZENTRALE 4.3B','Vermittelt lokale Gespräche und Notruf. Touch, RTC, microSD, zwei Taster und zwei LEDs.','cpu'),(1105,'ACCESSPOINT','2,4 GHz / WPA2-Personal. Geräte müssen PC und einander erreichen können.','wifi')]:p.box(x,160,450,235,title,body,BLUE,icon)
wire(p,495,275,575,275,'LAN/WLAN',BLUE);wire(p,1025,275,1105,275,'WLAN',BLUE)
for x,title,name in [(65,'FAHRKORB','fahrkorb_ready.png'),(865,'MASCHINENRAUM','maschinenraum_ready.png')]:
    p.parent(x,470,670,400,title,'AMOLED 1.32 + vorhandener Lautsprecher')
    photo(p,name,x+25,545,280,280);p.para(x+340,570,290,'Mikrofon und Verstärker an Bord. Lokale 5-V-USB-C-Versorgung. Audio und Steuerung über WLAN.',22)
p.note(960,'Halbduplex ist der Startmodus. Vollduplex mit Stations-AEC ist integriert, muss akustisch am Aufbau eingemessen werden. Konferenz nur nach ausdrücklichem Beitritt. Keine Zweidraht-Datenleitung im WLAN-Versuch; diese bleibt Serienziel.')

p=add(g,'01 · Teile und Anschlüsse','Vorhandene Bauteile weiterverwenden | Keine Zusatz-RTC und kein externes Mikrofon')
table(p,155,[('1 × Zentrale','Waveshare ESP32-S3-Touch-LCD-4.3B, N16R8, ASIN B0D925SBYF.'),('2 × Sprechstelle','Waveshare ESP32-S3-Touch-AMOLED-1.32, N8R8, ASIN B0G141GV48.'),('2 × Lautsprecher vorhanden','Vorzugsweise 8 Ohm, mindestens 1 W, gerne 2 W. Jeweils nur am SPK-Ausgang anschließen.'),('2 × SPK-Kabel ggf. ergänzen','MX1.25, 2-polig, falls nicht im Lieferumfang. Kein SH1.0-12-Pin-Kabel und kein Batteriestecker.'),('2 Taster + 2 LEDs vorhanden','Zwei Widerstände 4,7 kOhm / 0,25 W, Schaltdraht / Jumper aus Bestand.'),('Versorgung vorhanden','Zentrale 12 V / 3 A; Stationen je 5 V USB-C. Für Konfiguration datenfähiges USB-C-Kabel.'),('Speicher / Mechanik','Vorhandene passende microSD FAT32 für Logger; isolierte Unterlage, Abstandshalter, Zugentlastung.'),('PC und Netz vorhanden','Windows-PC, Accesspoint, 2,4-GHz-WLAN und gemeinsamer WPA2-Schlüssel. Für Vollduplex am PC Headset erforderlich.')])
p.note(950,'Die Evaluierungsboards enthalten Audioelektronik und Displays. Für diesen Versuch sind weder externe I²S-Module noch LCD-Pegelwandler, Ethernetadapter oder 4G-Modem notwendig. Keine Akkus für die Erstinbetriebnahme. RTC-Zeit nach Kaltstart vom PC setzen.')

p=add(g,'02 · Zwei Taster und zwei Demo-LEDs','Zentralenklemmen verwenden | Die DO-Ausgänge schalten nach Masse')
p.parent(575,165,440,700,'ZENTRALE 4.3B','Prinzipschaltung, keine Steckeransicht')
for name,y in [('VIN',250),('GND',315),('DI0',435),('DI1',515),('GND',600),('DI COM',670),('DO0',745),('DO1',815)]:p.circle(600,y,6,'white',BLUE);p.text(625,y+7,name,25,NAVY,True)
wire(p,90,250,600,250,'+12 V',RED);wire(p,90,315,600,315,'Minus / GND',BLUE)
for y,labelText in [(435,'T1'),(515,'T2')]:
    p.button(300,y);p.line([(600,y),(322,y)],BLUE,3);p.line([(278,y),(220,y),(220,600),(600,600)],BLUE,3);p.text(60,y+8,labelText,23,NAVY,True)
p.text(770,676,'OFFEN',23,ORANGE,True)
for y,labelText in [(745,'LED 1'),(815,'LED 2')]:
    p.line([(600,y),(470,y)],GREEN,3);p.circle(455,y,15,'#D6EEE4',GREEN,2);p.text(430,y-28,labelText,18,GREEN,True);p.text(460,y+7,'K',14,GREEN,True);p.text(430,y+7,'A',14,GREEN,True)
    p.line([(440,y),(380,y)],GREEN,3);p.rect(290,y-12,90,24,'white',ORANGE,2,0);p.line([(290,y),(150,y)],RED,3);p.text(275,y-28,'4,7 kOhm',18,ORANGE,True);p.text(70,y+8,'+12 V',20,RED,True)
p.box(1060,195,475,310,'KLEMMEN','VIN 1; GND 2/4/14; DO0 11; DO1 12; DI COM 13; DI0 15; DI1 16. Beschriftung der gelieferten Revision prüfen.',BLUE,'io')
p.box(1060,570,475,300,'POLARITÄT','+12 V → Widerstand → LED-Anode → Kathode → DO. Etwa 2 mA je LED. Gemeinsames Minus an GND. An DI0/DI1 nur potentialfreie Taster nach GND.',GREEN)
p.note(960,'Vorhandene Hohlstecker-Buchse 5,5/2,5 mm an VIN/GND verdrahten; Polarität vorher messen. VOUT nicht als 12-V-Eingang behandeln. Bei reiner PC-USB-Versorgung ohne 12-V-LED-Zweig bleiben die Demo-LEDs dunkel.')

p=add(g,'03 · Sprechstellen und sichere Versorgung','Identischer Aufbau, getrennte Firmware-Rollen | Kein zusätzlicher Mikrofonanschluss')
for x,title,name in [(45,'FAHRKORB','fahrkorb_ready.png'),(830,'MASCHINENRAUM','maschinenraum_ready.png')]:
    p.parent(x,155,725,650,title,'Prinzipskizze, keine maßstäbliche Steckerposition');photo(p,name,x+30,260,350,350)
    p.box(x+420,240,270,180,'USB-C','Lokales 5-V-Netzteil. Vor PC-USB externe Versorgung trennen.',BLUE,'usb');p.box(x+420,490,270,190,'SPK','Vorhandener Lautsprecher am MX1.25-2-Pin-Ausgang.',GREEN,'speaker');wire(p,x+380,350,x+420,350,'',BLUE);p.pair([(x+380,570),(x+420,570)],GREEN)
    p.para(x+25,720,670,'Mikrofon und ES8311/Verstärker sind integriert. Niemals SPK mit Batterieanschluss verwechseln.',21)
p.note(865,'Keine der beiden SPK-Leitungen an GND oder 12 V legen. Zunächst ohne Li-Ion-Akku. Lautsprecherpegel 0,15 oder kleiner, dann vorsichtig erhöhen. Boards isoliert montieren und Lautsprecher mechanisch fixieren. Gleichzeitige USB-/Fremdversorgung erst nach Prüfung der konkreten Revision.')

p=add(g,'04 · Drei Rollen flashen und konfigurieren','V09 gemeinsam installieren | Alte V08-Images sind im Stationsverbund nicht kompatibel')
photo(p,'pc_usb_crop.png',45,160,875,585)
p.box(975,160,580,260,'SCHRITTE 1–3','1. Externe Versorgung des gewählten Boards trennen.<br/>2. USB-Datenkabel, konkreten COM-Port und Rolle wählen.<br/>3. Flashen, normal neu starten, Verbinden / Lesen.',BLUE,'usb')
p.box(975,465,580,280,'SCHRITTE 4–6','4. SSID, WPA2-Schlüssel und gleichen Verbundschlüssel speichern.<br/>5. Zentrale: PC-IP / P100-ID; Stationen: Zentralen-IP.<br/>6. Speichern + Neustart, anschließend RTC an der Zentrale setzen.',GREEN,'clock')
table(p,795,[('Rollen / Touch','Zentrale: 16 MB, Touchkorrektur 0. Fahrkorb/Maschinenraum: je 8 MB, Touchkorrektur 6.'),('Startwerte','Zentrale half; beide Stationen AEC ein, AEC-Vorlauf 20 ms, Lautsprecherpegel 0,15.')],font=20)
p.note(1005,'Screenshot mit reservierten Beispieladressen und ohne Gerät. Eigene Firmennetz-Adressen verwenden. Gespeicherte Geheimnisse bleiben bei leeren Feldern erhalten. Bei Bedarf BOOT halten, RESET kurz drücken, BOOT loslassen; nach Flashen normal starten.')

p=add(g,'05 · Inbetriebnahme und AEC-Prüfung','Zuerst Halbduplex demonstrieren, danach Vollduplex und Konferenz einmessen')
table(p,155,[('1 · Erreichbarkeit','Beide Stationen ONLINE, keine Client-Isolation. SIP PC 5080, Zentrale 5070; RTP PC 41000, Zentrale 40000; Stations-UDP 42000.'),('2 · Zeit / Logger','Windows-Uhr prüfen, RTC setzen. Beide Stationen zeigen Zeit synchron. FAT32-SD einlegen und Ereignisexport prüfen.'),('3 · Halbduplex','P100-Typ 3 testen. Dann Fahrkorb-Notruf 2 s halten, Telegramm/ACK prüfen. PC-PTT und Fahrkorb-Rückrichtung testen. Service Maschinenraum ↔ Fahrkorb separat testen.'),('4 · AEC-Bereitschaft','Beide Stationen per USB prüfen: audio_ready und aec_ready wahr, aec_fault=0, aec_frames steigt. Kein Qualitätsnachweis allein durch diese Werte.'),('5 · Vollduplex','Zentrale full speichern/neustarten. PC: Headset auswählen und Headset-Bestätigung aktivieren. Erst lokales Gespräch, dann Notruf gleichzeitig in beide Richtungen prüfen.'),('6 · Akustik','Echo, Rückkopplung, Doppelsprechen und Verständlichkeit bei geplantem Abstand prüfen. Pegel zuerst reduzieren; Referenzvorlauf nur in 20-ms-Schritten ändern und neu starten.'),('7 · Konferenz / Rückfall','Nach P100-ACK ausdrücklich +MR wählen. Alle drei Sprecher prüfen, dann MR entfernen: Notruf bleibt. AEC testweise deaktivieren: sichtbarer Halbduplex-Rückfall, keine ungeschützte Full-Mikrofonübertragung.'),('8 · Störungen','WLAN-/Teilnehmerausfall, Wiederanlauf, Zeitverlust, SD-Fehler, längeres Gespräch, CPU/Heap und Stromversorgung am realen Aufbau prüfen.')],font=20)
p.note(960,'Virtuell geprüft sind Protokoll- und Medienlogik, nicht die Raumakustik oder die komplette ESP32-Peripherie. QEMU kann den AEC-Bibliotheksbefehl recip0.s nicht ausführen. Vollduplex erst nach erfolgreichem realem Sprach-/Doppelsprechtest präsentieren. Halbduplex bleibt verfügbar.')
save('aufbau_touch_v09','Aufbauanleitung_NotrufLabor_V09.pdf',g,'Aufbau V0.9 · WLAN-Versuch')

# ---------------- Benutzerhandbuch ----------------
m=[]
p=add(m,'Benutzerhandbuch V0.9 · Notruf-Labor','Windows-Simulator, USB-Konfiguration, Halb-/Vollduplex und zuschaltbare Dreierkonferenz')
photo(p,'pc_simulator_crop.png',45,160,940,470)
p.box(1035,160,520,260,'1 · VORBEREITEN','Alle drei Boards V09, gleicher Verbundschlüssel, erreichbare IP-Adressen. Zentrale mit RTC-Zeit versorgen.',BLUE,'cpu')
p.box(1035,470,520,260,'2 · TESTEN','Simulator starten, P100-Selbsttest, danach Fahrkorb-Notruf. Lokaler Technikerservice funktioniert auch ohne PC.',GREEN,'speaker')
table(p,735,[('Betriebsart half','Abwechselnd sprechen: PC- oder Techniker-PTT. Fahrkorb ist ohne PTT der Standardsprecher.'),('Betriebsart full','Gleichzeitig sprechen/hören mit Stations-AEC. Am PC Headset; keine Lautsprecherfreisprechfunktion ohne PC-AEC.'),('Konferenz','Maschinenraum tritt einem bestätigten Fahrkorb-PC-Notruf ausdrücklich bei; Verlassen erhält den Notruf.')],font=20)
p.note(1000,'Echte Windows-Screenshots mit Dokumentationswerten. Board-Ansichten sind aus den Firmware-Zeichenfunktionen gerenderte Vorschauen, keine Fotos oder Messnachweise. Das System ist ein Versuchsträger ohne Serienfreigabe.')

p=add(m,'01 · USB-Konfiguration und Betriebsart','Konkreten COM-Port wählen | Gespeicherte Passwörter werden nicht zurückgelesen')
photo(p,'pc_usb_crop.png',45,155,890,595)
p.box(985,155,570,280,'ZENTRALE','Betriebsart half oder full wählen. SSID, WPA2-Schlüssel, PC-IP und P100-ID setzen. Verbundschlüssel an allen drei Geräten gleich. Speichern + Neustart.',BLUE,'usb')
p.box(985,485,570,265,'SPRECHSTELLEN','AEC aktiv lassen. Referenzvorlauf 20 ms als Anfangswert. Zentralen-IP und Rolle prüfen. Lautsprecherpegel zunächst 0,15 oder kleiner.',GREEN,'speaker')
table(p,795,[('Speichern','Konfiguration wird erst nach Neustart aktiv. Während Gesprächen sind Änderungen gesperrt.'),('Bestand / Migration','Gültige V08-Konfiguration wird übernommen. Neu: half, AEC ein, 20 ms. Nach gemeinsamer V09-Aktualisierung prüfen und speichern.')],font=20)
p.note(1000,'Zentrale und Stationen einzeln anschließen; externe Versorgung vorher trennen. Die GUI flasht nur den ausgewählten Port. „RTC setzen“ gehört zur Zentrale. Stations-AEC-Einstellungen beeinflussen keine PC-Audioverarbeitung.')

p=add(m,'02 · P100-Simulator starten und Fehler simulieren','Direkte SIP-/RTP-Verbindung im vorhandenen Netz | Kein SIP-Provider erforderlich')
photo(p,'pc_simulator_crop.png',45,155,1050,510)
p.box(1140,155,415,510,'BEDIENUNG','Eigene PC-IP und erlaubte Zentralen-IP eintragen. Normales Quittieren wählen, Starten.<br/><br/>Headset erst nach stummer Prüfung aktivieren. Für Full Headset-Bestätigung setzen.<br/><br/>Gespräch beenden schließt den Notruf; Konferenz aus entfernt nur den Techniker.',BLUE,'pc')
table(p,725,[('Normal / Wiederholung','Normal quittieren oder einmal / immer Wiederholung anfordern. Rohtelegramm und Prüfsumme im Protokoll prüfen.'),('Negativfälle','Keine Quittung, verzögerte Quittung, Trennen nach Telegramm, Besetzt (486). Zum Wechsel Simulator stoppen und neu starten.'),('Erwartung','Ohne positive P100-Quittung wird der Notruf-Sprachweg nicht freigegeben. Typ 2 Störung und Typ 3 Test enden ohne Sprachkonferenz.')],font=20)
p.note(1000,'Der Simulator bildet das dokumentierte Labor-P100-Profil mit Inband-DTMF ab. Interoperabilität mit einer echten Notrufleitstelle und deren P100-Profil ist separat zu prüfen. Ports gezielt mit IT freigeben, Firewall nicht abschalten.')

p=add(m,'03 · Halbduplex und lokaler Technikerservice','Techniker ↔ Fahrkorb ohne PC/P100 | Fahrkorb-Notruf hat Vorrang')
for x,name,title,body in [(60,'maschinenraum_ready.png','SERVICE STARTEN','FAHRKORB ANRUFEN 2 Sekunden halten. Beide Stationen müssen verbunden sein.'),(590,'maschinenraum_service_talk.png','TECHNIKER SPRICHT','Große Fläche halten: Techniker sendet. Loslassen: Fahrkorb spricht. Beenden schließt den lokalen Kanal.'),(1120,'fahrkorb_service_talk.png','NOTRUF AUSLÖSEN','NOTRUF 2 Sekunden halten bleibt auch im Service möglich. Notruf verdrängt den Service und startet P100.')]:
    photo(p,name,x+65,160,320,320);p.box(x,535,430,330,title,body,BLUE,'speaker')
p.note(950,'Im Notruf hält der PC „PC spricht“ und lässt zum Hören los. In Halbduplex-Konferenz: PC-PTT hat Vorrang vor Techniker-PTT; ohne beide spricht der Fahrkorb. Beim Sprecherwechsel entsteht eine kurze stumme Synchronisationspause. Veraltete Audioblöcke werden verworfen.')

p=add(m,'04 · Vollduplex und AEC bedienen','Gleichzeitig hören und sprechen | Erst nach realem Akustiktest freigeben')
photo(p,'fahrkorb_full.png',80,160,380,380);photo(p,'maschinenraum_full.png',590,160,380,380)
p.box(1080,160,475,380,'PC MIT HEADSET','Headset-Eingang und -Ausgang auswählen. Audio aktivieren und „Headset angeschlossen“ bestätigen. Im Full-Modus ist PC-PTT nicht erforderlich. Der PC besitzt keinen zusätzlichen Software-AEC.',BLUE,'pc')
table(p,600,[('Aktivieren','Zentrale full über USB speichern und neu starten. Stationen AEC aktiviert. Status muss Vollduplex / AEC und Audio freigegeben melden.'),('Automatischer Rückfall','AEC fehlt/fehlerhaft, PC nicht geeignet oder Aushandlung läuft ab: Halbduplex sichtbar. Dann PTT bedienen. Bei DMA-/Referenzfehler erst Ursache beheben, Station neu starten.'),('Einmessen','Lautsprecher/Mikrofon mechanisch trennen, kleineren Pegel wählen, Doppelsprechen testen. Vorlauf 0–80 ms in 20-ms-Schritten; Start 20 ms. Keine pauschale Echo-Freiheit zugesichert.')],font=20)
p.note(990,'AEC verwendet die tatsächliche DAC-Ausgabe als Referenz. „aec_ready“ bedeutet Algorithmus läuft, nicht Echoqualität gemessen. Virtuelle Tests können Verständlichkeit, Rückkopplungsgrenze und Referenzlage im gelieferten Gehäuse nicht nachweisen.')

p=add(m,'05 · Dreierkonferenz ausdrücklich zuschalten','Fahrkorb + Maschinenraum + PC | In beiden Betriebsarten verfügbar')
for x,name,title in [(65,'fahrkorb_conference.png','FAHRKORB'),(590,'maschinenraum_conference.png','MASCHINENRAUM'),(1115,'maschinenraum_join.png','BEITRITT ANFORDERN')]:photo(p,name,x+30,160,340,340);p.text(x+20,535,title,24,BLUE,True)
table(p,600,[('Voraussetzung','Fahrkorb-Notruf ist positiv per P100 quittiert; Maschinenraum online/audiofähig. Kein automatischer Beitritt.'),('Beitreten','„Konferenz +MR“ im Simulator oder an der Zentrale. Alternativ Maschinenraum: KONFERENZ BEITRETEN 2 Sekunden halten.'),('Verlassen / Ausfall','„Konferenz aus“ am PC/Zentrale oder Beenden im Maschinenraum. Fahrkorb-PC-Notruf läuft weiter. Bei Verlust des Maschinenraums wird dessen Beitritt entfernt.'),('Mix-minus','Jeder hört die anderen, niemals den eigenen digitalen Mikrofoneingang. In Full werden die zwei fremden Signale halbiert gemischt; in Half sendet nur der PTT-Eigentümer.')],font=20)
p.note(1000,'Full-Konferenz setzt AEC-Bereitschaft beider Sprechstellen voraus. Ein zentraler Mischer allein beseitigt kein akustisches Echo. Beenden am PC bzw. „Gespräch beenden“ an der Zentrale schließt den gesamten Notruf.')

p=add(m,'06 · Status, Zeit, Protokolle und Testgrenzen','Status lesen über USB | Ereignisse auf SD und PC | Keine automatische Sprachaufzeichnung')
table(p,155,[('Central duplex_requested / actual','Gewünschte und tatsächliche Betriebsart. media_ready = Audio nach Umschaltung freigegeben; media_epoch = aktuelle Audiogeneration.'),('fallback_reason','Bitmaske: 1 Fahrkorb-AEC, 2 Maschinenraum-AEC, 4 PC nicht Full-fähig, 8 Aushandlung. Mehrere Gründe können zusammen auftreten.'),('Station aec_ready / aec_fault','Bereitschaft nach ersten verarbeiteten Chunks. Fehler: 1 Init, 2 RX, 3 TX, 4 Referenz, 5 DMA. aec_frames muss weiter steigen.'),('Uhrzeit','RTC nur in der Zentrale. PC → RTC setzen; danach automatische Verteilung. Anzeige CET/CEST. Ohne Link bekannte Zeit lokal/nicht synchron, nach Kaltstart ohne Quelle unbekannt.'),('Logger','SD-CSV mit UTC, Boot-ID/Laufzeit und Ereignissen. media_mode, media_fallback, conference_join / leave ergänzen bestehende Ruf-/I/O-Ereignisse. SD-Log exportieren; PC-Protokoll JSONL.'),('Virtuell bestanden','Gemeinsamer C++-P100/SIP-/Medienkern, Mix-minus, PTT-Prioritäten, AEC-Referenzring, HMAC-Pakete, Replay-Sperre, PC-Audiowege und Zeitlogik. Windows- und Docker-Berichte im Paket.'),('AEC/QEMU-Grenze','S3-AEC-Binary gebaut und gestartet. QEMU bricht an nicht emuliertem recip0.s ab; kein bestandener AEC-Zahlentest und kein akustischer Messnachweis.'),('Am Versuchsaufbau offen','Echtes Flashen/USB/NVS, I²S-DMA/Codec, Touch/Displays, AEC/Echo/Doppelsprechen, WLAN-Ausfälle/Latenz, RTC/SD, DI/DO, Versorgung und Dauerlauf.')],font=20)
p.note(975,'Die Hosttests führen gemeinsame Produktionslogik aus, nicht die gesamte FreeRTOS-Firmware auf drei vollständig emulierten Boards. Build-Erfolg ist kein Hardware-Funktionsnachweis. Die genaue Testzahl und Befunde stehen in Testbericht.json und im Prüfbericht V09.')
save('software_handbuch_v09','Benutzerhandbuch_NotrufLabor_V09.pdf',m,'Benutzerhandbuch V0.9 · Software und Betrieb')

# ---------------- Kundenkonzept / detaillierte Baugruppen ----------------
c=[]
p=add(c,'Kundenkonzept V0.9 · Verständlicher Versuchsträger','WLAN-Demonstrator heute | Eigene Zweidraht-Hardware als Serienziel | Originalkonzept V0.2 bleibt erhalten')
p.box(45,155,1490,160,'DREI ORTE, EINE KOMMUNIKATION','Person im Fahrkorb löst den Notruf aus. Der Techniker spricht lokal mit dem Fahrkorb. Nach bestätigtem Notruf kann er einer Dreierkonferenz mit der Testleitstelle beitreten.',BLUE,'speaker')
for x,title,body,icon in [(45,'ZENTRALE','4,3-Zoll-Touch, Zeitquelle, Ereignislogger und Sprachvermittlung. Zwei Taster und zwei LEDs zeigen den I/O-Ablauf.','cpu'),(575,'SPRECHSTELLEN','Zwei 1,32-Zoll-Touchboards mit integriertem Mikrofon und Audioelektronik. Lautsprecher aus vorhandenem Bestand.','speaker'),(1105,'TESTLEITSTELLE','Windows-PC im Firmennetz: P100-Simulation, Headset, Status, Fehlerfälle und USB-Konfiguration.','pc')]:p.box(x,400,450,270,title,body,GREEN,icon)
table(p,740,[('Demonstration','Halbduplex, Vollduplex mit Stations-AEC und bewusster Konferenzbeitritt sind softwareseitig integriert. Reale Akustik-/Boardabnahme steht aus.'),('Weiterentwicklung zur Serie','Eigene Zentrale und Sprechstellen mit Zweidrahtversorgung/-daten, überwachter USV, geschützter 12/24-V-8/8-Erweiterung und Mobilfunk 4G/5G. Gesonderte Auslegung und Prüfung.')],font=21)
p.note(990,'Der WLAN-Versuch belegt einzelne Softwarefunktionen. Er ersetzt keine Typprüfung oder unabhängige P100-/Notruffreigabe. Serienkonzept V0.2 und bisherige Lieferstände bleiben als eigene Dokumente erhalten.')

p=add(c,'Baugruppe Zentrale · Detailliertes Blockdiagramm','Waveshare ESP32-S3-Touch-LCD-4.3B | Keine eigene Mikrofon-/Lautsprechereinheit erforderlich')
p.parent(190,155,1210,720,'ZENTRALE','16 MB Flash / 8 MB PSRAM | 12-V-Eingang und USB-C')
p.box(610,350,380,225,'ESP32-S3','Rufpriorität, P100/SIP, Audio-Mix-minus, Betriebsart, Teilnehmer und Audiofreigabe.',BLUE,'cpu')
for x,y,title,body,icon in [(230,250,'TOUCH + DISPLAY','800 × 480 RGB, GT911 / I²C','lcd'),(1030,250,'WLAN','Zwei Stationen und PC im vorhandenen Netz','wifi'),(230,590,'RTC + SD','PCF85063 / I²C; SD_MMC, Ereignislogger','clock'),(1030,590,'2 DI + 2 DO','CH422G / I²C und vorhandene Klemmen','io')]:p.box(x,y,330,190,title,body,GREEN,icon)
wire(p,560,345,610,400,'',BLUE);wire(p,990,400,1030,345,'',BLUE);wire(p,560,680,610,525,'',GREEN);wire(p,990,525,1030,680,'',GREEN)
p.box(610,650,380,160,'USB-C','Firmware, Konfiguration, Status und RTC-Zeit vom PC.',BLUE,'usb')
p.note(950,'Externe Verbindungen: im Betrieb 2 Adern VIN/GND zur 12-V-Versorgung; USB-Datenkabel nur zur Konfiguration; Taster je 2 Adern; LED-Zweig je 2 Adern. Keine Datenader zu den Sprechstellen im WLAN-Versuch. Zweidraht-Leitung folgt erst auf eigener Serienhardware.')

p=add(c,'Baugruppe Sprechstelle · Detailliertes Blockdiagramm','Identisch im Fahrkorb und Maschinenraum | Unterschiedliche Firmware-Rolle und Bedienoberfläche')
p.parent(100,155,1400,720,'SPRECHSTELLE AMOLED 1.32','8 MB Flash / 8 MB PSRAM | Mikrofon und ES8311 integriert')
p.box(585,350,430,230,'ESP32-S3 + AEC','Mikrofon → Echokompensation → WLAN.<br/>WLAN → Lautsprecherpegel → I²S-DAC.<br/>DAC-Abschluss → AEC-Referenz.',BLUE,'cpu')
for x,y,title,body,icon in [(140,240,'TOUCH + AMOLED','466 × 466, CO5300 / QSPI; CST820 / I²C','lcd'),(1055,240,'WLAN','Audio, Steuerung und Zeit von der Zentrale','wifi'),(140,590,'MIKROFON + CODEC','Analogmikrofon → ES8311 ADC → I²S RX','speaker'),(1055,590,'CODEC + VERSTÄRKER','I²S TX → ES8311 DAC → NS4150B → SPK','speaker')]:p.box(x,y,390,185,title,body,GREEN,icon)
wire(p,530,335,585,395,'',BLUE);wire(p,1015,395,1055,335,'',BLUE);wire(p,530,680,585,535,'',GREEN);wire(p,1015,535,1055,680,'',GREEN)
p.box(585,640,430,190,'USB-C / 5 V','Lokale Versorgung; alternativ PC-USB für Konfiguration. Keine Stations-RTC nötig.',BLUE,'usb')
p.note(950,'Externe Verbindungen: USB-C-Versorgung und 2 Adern zum Lautsprecher SPK. Daten über WLAN. SPK ist differenziell, kein Anschluss an Masse. Im Full-Modus arbeiten Aufnahme und Wiedergabe gleichzeitig; tatsächliche Echoqualität wird am Aufbau eingemessen.')

p=add(c,'Baugruppe I/O · Demo heute, Erweiterung später','Zwei Taster und zwei LEDs direkt an der Zentrale | Kein zusätzliches I/O-Board im Versuch')
p.box(65,180,400,260,'ZWEI TASTER','Potentialfreie Kontakte. T1 → DI0/GND, T2 → DI1/GND. DI COM offen.',BLUE,'io')
p.box(600,180,400,260,'ZENTRALEN-I/O','CH422G mit Board-Eingangs-/Ausgangsschaltung. Anzeige am Touch und Ereignisprotokoll.',GREEN,'cpu')
p.box(1135,180,400,260,'ZWEI LEDs','Je +12 V → 4,7 kOhm → LED → DO0/DO1. Gemeinsame Masse. DO senkt Strom.',BLUE,'io')
wire(p,465,300,600,300,'2 × 2 Adern',BLUE);wire(p,1000,300,1135,300,'2 × 2 Adern',GREEN)
p.box(65,560,1470,285,'SERIENZIEL: AUFSTECKBARE 8/8-ERWEITERUNG','Acht geschützte 12/24-V-Eingänge, acht passend zu Last und Sicherheitskonzept ausgelegte Ausgänge. Verpolung, Überspannung, ESD/EMV, Rückmeldung und definierter Zustand bei Ausfall. Platinenverbinder mit Versorgung und robuster Steuerverbindung; elektrische Auslegung und Trennung folgen in eigener Hardwareentwicklung.',PURPLE,'io')
p.note(950,'Der Demo-I/O-Aufbau simuliert Zustände und LEDs. Er ist keine elektrische Qualifikation der späteren 12/24-V-Erweiterung. Keine 24-V-Signale direkt an ESP32-GPIOs anschließen. Für die spätere Platine Lastarten und Isolationsanforderungen separat festlegen.')

p=add(c,'Baugruppe Versorgung · Versuch und Serienausbau','Vorhandene Netzteile verwenden | Im Versuch lokale Versorgung, später Zweidraht und USV')
for x,title,body in [(45,'12 V / 3 A','2 Adern zur Zentralenklemme VIN/GND. Vorhandener Hohlstecker über passende Buchse/Klemme.'),(575,'5 V USB-C','Je ein vorhandenes Netzteil für Fahrkorb und Maschinenraum. USB-Kabel übernimmt lokale Versorgung.'),(1105,'PC USB-C','Zum Flashen/Konfigurieren. Externe Versorgung des angeschlossenen Boards vorher trennen.')]:p.box(x,165,450,250,title,body,BLUE,'battery')
p.box(45,520,700,315,'SERIENZENTRALE','Überwachter 12/24-V-Eingang → Schutz/DC/DC → Systemversorgung.<br/>USV/Akku mit Lade- und Zustandsüberwachung.<br/>Zweidraht-Kopplung für Energie und Daten.<br/>Mobilfunk 4G/5G und Störungsmeldung.',PURPLE,'battery')
p.box(830,520,725,315,'SERIENSPRECHSTELLE','Zwei Leitungsadern → Überspannungsschutz und Kopplung → DC/DC + Datenempfänger → MCU/Audio/Anzeige.<br/>Leitungslänge, Energiebedarf, Unterbrechung und Teilnehmerausfall separat auslegen und prüfen.',GREEN,'speaker')
p.pair([(745,680),(830,680)],BLUE);p.text(750,635,'2 Adern',18,BLUE,True)
p.note(950,'Die Zweidraht-Funktion und USV sind Entwicklungsziele der eigenen Serienplatinen; die Evaluierungsboards stellen sie nicht bereit. Konkrete Laufzeit, Leitungslänge und Mobilfunk-/Notrufzulassung werden nach Anforderungs- und Hardwareprüfung festgelegt. Original V0.2 bleibt unverändert.')
save('kundenkonzept_touch_v09','Kundenkonzept_NotrufLabor_V09.pdf',c,'Kundenkonzept V0.9 · Versuch und Serienziel')
print(json.dumps({'guide':len(g),'manual':len(m),'concept':len(c)}))
