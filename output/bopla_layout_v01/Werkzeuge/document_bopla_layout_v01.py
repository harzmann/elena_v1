"""A3 engineering/assembly documents from the shared mechanical proposal."""
from pathlib import Path
import json,math,html,hashlib,shutil,zipfile,csv
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader,PdfWriter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-bopla-v01')
OUT=ROOT/'output/bopla_layout_v01';MM=72/25.4
D=json.loads((STAGE/'layout_model.json').read_text(encoding='utf-8'));ORIG=json.loads((STAGE/'model.json').read_text(encoding='utf-8'))
PDF=STAGE/'PDF';PDF.mkdir(exist_ok=True)
pdfmetrics.registerFont(TTFont('AR',r'C:\Windows\Fonts\arial.ttf'));pdfmetrics.registerFont(TTFont('AB',r'C:\Windows\Fonts\arialbd.ttf'))
INK=colors.HexColor('#163a50');MUTED=colors.HexColor('#526977');ORANGE=colors.HexColor('#9a4f18')
PALETTE={'IC':'#526273','RF':'#bec9d0','DCDC':'#656c71','ETH':'#a0b7bc','TERM':'#267565','HEADER':'#3e4a55','CAP':'#decca4','R':'#b2bcc2','DIODE':'#75828c','OPTO':'#708b95','LED':'#e9bf49','SWITCH':'#889da6','BAT':'#acb8c2','SD':'#acb8c2','SIM':'#a5b8c0','COAX':'#b99b52','IND':'#718792','MAG':'#728f98','FUSE':'#d6b7a3','XTAL':'#a7b3bd','TEST':'#859ea8','USB':'#9daeb6'}

def txt(c,text,x,y,size=9,bold=False,color=INK):
    c.setFillColor(color);c.setFont('AB' if bold else 'AR',size);c.drawString(x*MM,y*MM,str(text))
def para(c,text,x,top,w,size=8.5,leading=None,color=INK):
    p=Paragraph(text,ParagraphStyle('p',fontName='AR',fontSize=size,leading=leading or size*1.38,textColor=color));ww,hh=p.wrap(w*MM,500*MM);assert top*MM-hh>=12*MM,(text[:50],top,hh/MM);p.drawOn(c,x*MM,top*MM-hh);return top-hh/MM
def frame(c,title,subtitle,page,total):
    c.setStrokeColor(colors.HexColor('#aebec8'));c.setLineWidth(.5);c.rect(5*MM,5*MM,410*MM,287*MM)
    txt(c,title,12,278,18,True);txt(c,subtitle,12,269,9,color=MUTED);c.setStrokeColor(INK);c.line(12*MM,264*MM,408*MM,264*MM)
    txt(c,'V01-MECH | 13.12.2026 | A3 | '+str(page)+'/'+str(total),315,278,8)
    txt(c,'BESTÜCKUNGS- UND GEHÄUSEENTWURF · NICHT GEROUTET · KEINE FERTIGUNGSDATEN',12,9,7,color=ORANGE)
    txt(c,'© 2026 Jörg Harzmann',350,9,7)
def newdoc(name):
    c=canvas.Canvas(str(PDF/name),pagesize=(420*MM,297*MM));c.setTitle(name.replace('_',' '));c.setAuthor('Jörg Harzmann');return c
def table(c,rows,x,top,widths,size=8):
    vals=[[Paragraph(html.escape(str(v)),ParagraphStyle('cell',fontName='AB' if i==0 else 'AR',fontSize=size,leading=size*1.25,textColor=INK)) for v in row] for i,row in enumerate(rows)]
    t=Table(vals,colWidths=[w*MM for w in widths]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e6edf2')),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#b8c7d0')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));_,h=t.wrap(400*MM,500*MM);assert top*MM-h>13*MM,(rows[0],h/MM);t.drawOn(c,x*MM,top*MM-h);return top-h/MM
def dim(c,x1,y1,x2,y2,label,off=0):
    c.setStrokeColor(MUTED);c.setLineWidth(.4)
    if abs(y2-y1)<.01:
        y=y1+off;c.line(x1*MM,y1*MM,x1*MM,(y+2)*MM);c.line(x2*MM,y2*MM,x2*MM,(y+2)*MM);c.line(x1*MM,y*MM,x2*MM,y*MM)
        for x,s in [(x1,1),(x2,-1)]:c.line(x*MM,y*MM,(x+s*2)*MM,(y+.7)*MM);c.line(x*MM,y*MM,(x+s*2)*MM,(y-.7)*MM)
        c.setFont('AR',7.5);c.setFillColor(MUTED);c.drawCentredString((x1+x2)/2*MM,(y+1.6)*MM,label)
    else:
        x=x1+off;c.line(x1*MM,y1*MM,(x-2)*MM,y1*MM);c.line(x2*MM,y2*MM,(x-2)*MM,y2*MM);c.line(x*MM,y1*MM,x*MM,y2*MM)
        for y,s in [(y1,1),(y2,-1)]:c.line(x*MM,y*MM,(x+.7)*MM,(y+s*2)*MM);c.line(x*MM,y*MM,(x-.7)*MM,(y+s*2)*MM)
        c.saveState();c.translate((x-1.6)*MM,(y1+y2)/2*MM);c.rotate(90);c.setFillColor(MUTED);c.setFont('AR',7.5);c.drawCentredString(0,0,label);c.restoreState()
def image(c,name,x,y,w,h):
    p=STAGE/'Bilder'/(name+'.png');im=Image.open(p);iw,ih=im.size;k=min(w/iw,h/ih);ww,hh=iw*k,ih*k;c.drawImage(ImageReader(im),x*MM,y*MM,width=ww*MM,height=hh*MM);return (x,y,ww,hh)
def bodyplot(c,b,x,y,scale,labels=True,zones=False):
    s=D['modules'][b];w,h=s['width'],s['depth'];c.setFillColor(colors.HexColor('#edf5f1'));c.setStrokeColor(INK);c.setLineWidth(.7);c.rect(x*MM,y*MM,w*scale*MM,h*scale*MM,fill=1)
    c.setStrokeColor(colors.HexColor('#93ada1'));c.setDash(2,2);c.rect((x+2*scale)*MM,(y+2*scale)*MM,(w-4)*scale*MM,(h-4)*scale*MM);c.setDash()
    if s.get('rf_keepout'):
        a,z,r,t=s['rf_keepout'];c.setFillColor(colors.HexColor('#fce9d2'));c.rect((x+a*scale)*MM,(y+z*scale)*MM,(r-a)*scale*MM,(t-z)*scale*MM,fill=1,stroke=0)
    if zones:
        rr={'Z':[(0,0,85,86.1,'Logik / Service'),(85,26,125,86.1,'SPE / PHY'),(125,0,w,86.1,'PSE / Versorgung')], 'I':[(0,0,w,35,'DO / Leistungsseite'),(0,35,147,53,'Feldlogik'),(0,53,w,h,'DI / Optokoppler'),(147,30,172,51,'Host-isoliert')], 'M':[(0,0,41,h,'Versorgung / Pegel'),(41,0,w,h,'Modem / HF')]}[b]
        for i,(a,z,r,t,label) in enumerate(rr):
            c.setFillColor([colors.HexColor('#dce7ef'),colors.HexColor('#e3eddd'),colors.HexColor('#f4e3d8'),colors.HexColor('#e0dff0')][i]);c.setStrokeColor(MUTED);c.rect((x+a*scale)*MM,(y+z*scale)*MM,(r-a)*scale*MM,(t-z)*scale*MM,fill=1);txt(c,label,x+(a+2)*scale,y+(z+3)*scale,7,True)
    else:
        for p in s['parts']:
            a,z,r,t=p['body_box'];c.setFillColor(colors.HexColor(PALETTE.get(p['style'],'#b3c0c6')));c.setStrokeColor(colors.HexColor('#52616a'));c.setLineWidth(.2);c.rect((x+a*scale)*MM,(y+z*scale)*MM,(r-a)*scale*MM,(t-z)*scale*MM,fill=1)
            if labels:
                fs=min(5.3,max(3.2,p['w']*scale*MM/(len(p['ref'])*.61)));c.setFont('AR',fs);c.setFillColor(colors.white if p['style'] in ['IC','DCDC','HEADER','TERM','OPTO'] else INK);c.drawCentredString((x+p['x']*scale)*MM,(y+p['y']*scale)*MM-fs*.3,p['ref'])
    txt(c,'(0,0)',x-1,y-5,6.5);c.setStrokeColor(INK);c.line(x*MM,y*MM,(x+7)*MM,y*MM);c.line(x*MM,y*MM,x*MM,(y+7)*MM)

def boards():
    for b,s in D['modules'].items():
        name={'Z':'Zentrale','I':'IO_Board','M':'4G_VoLTE_Board'}[b]+'_Layout_A3_V01.pdf';c=newdoc(name)
        frame(c,s['name']+' | Bestückungsplan',s['case']+' · Position 1 · '+str(len(s['parts']))+' mechanische Bauteilkörper · Draufsicht auf Bestückungsseite',1,3)
        scale=1.7 if b=='Z' else 2.;x,y=20,78;bodyplot(c,b,x,y,scale);dim(c,x,y+s['depth']*scale,x+s['width']*scale,y+s['depth']*scale,f'{s["width"]:.1f} mm',8);dim(c,x,y,x,y+s['depth']*scale,'86,1 mm',-10)
        txt(c,'Geometrischer Maßstab '+str(scale)+':1 bei 100-%-A3-Druck',36,73,8)
        cols=[(12,126,'Einbau und Kontur',f'PCB: {s["width"]} × 86,1 × 1,6 mm. Nennkontur aus der BOPLA-Zeichnung {s["drawing"]}. Führung in Position 1; keine Gehäuse-Befestigungsbohrungen festgelegt. Randreserve 2 mm als Planungswert.'),
              (146,126,'Bauteile und Daten',f'{len(s["parts"])} Referenzen aus V03 enthalten. Bauteilkörper ohne Überschneidung, mit 0,45 mm Hüllabstand geplant. Kleine Gehäuse und alle Pads sind noch zu qualifizieren. Vollständige X/Y-Koordinaten und Gehäuseannahmen: Bauteilpositionen_V01.csv.'),
              (280,126,'Entwurfsstand', 'Keine Kupferpads, Leiterbahnen oder Via-Verbindungen. Die KiCad-Datei ist ein mechanischer Platzierungsentwurf. Die Hüllprüfung ersetzt weder Landpattern- und DRC-Prüfung noch den Musteraufbau. Kein Gerber-/Fertigungsstand.')]
        for xx,ww,t,body in cols:txt(c,t,xx,61,9,True);para(c,html.escape(body),xx,56,ww,8)
        c.showPage()
        frame(c,s['name']+' | Gehäuse und Anschlüsse','Bemaßungsentwurf · Maße in mm · Sonderausschnitte nur als Vorschlag, nicht bohrfertig',2,3)
        L={'Z':206.8,'I':170.7,'M':99.5}[b];sp=1.3;x0,y0=20,180;c.setFillColor(colors.HexColor('#e8edf0'));c.setStrokeColor(INK);c.rect(x0*MM,y0*MM,L*sp*MM,58.4*sp*MM,fill=1);txt(c,'Frontplatte / Draufsicht',20,260,9,True);dim(c,x0,y0+58.4*sp,x0+L*sp,y0+58.4*sp,str(L)+' mm',3)
        def cut(cx,cy,w,d,label,round_hole=False):
            xx=x0+(L/2+cx-w/2)*sp;yy=y0+(29.2+cy-d/2)*sp;c.setFillColor(colors.white)
            if round_hole:c.circle((xx+w*sp/2)*MM,(yy+d*sp/2)*MM,w*sp*MM/2,fill=1)
            else:c.rect(xx*MM,yy*MM,w*sp*MM,d*sp*MM,fill=1)
            txt(c,label,xx,yy-4,6.5)
        if b=='Z':cut(-60,-7,17,16,'LAN / 17 × 16*');cut(-20,-7,11,6,'USB / 11 × 6*')
        elif b=='M':cut(-20,-7,7,7,'SMA Ø7*',True);cut(20,-7,7,7,'SMA Ø7*',True);cut(0,13,11,6,'USB / 11 × 6*')
        else:txt(c,'Transparent: Sicht auf DI/DO-LEDs und interne SW1…SW8',x0+7,y0+38,8);txt(c,'Spannungswahl erst nach Abnehmen der Abdeckung.',x0+7,y0+31,8)
        xx,yy,ss=36,54,1.55;dep=s['outer_depth'];pts=[(-dep/2,5),(dep/2,5),(dep/2,25),(31,25),(31,46),(22.6,46),(22.6,65.2),(-22.6,65.2),(-22.6,46),(-31,46),(-31,25),(-dep/2,25)]
        path=c.beginPath();path.moveTo((xx+(pts[0][0]+dep/2)*ss)*MM,(yy+pts[0][1]*ss)*MM)
        for a,z in pts[1:]:path.lineTo((xx+(a+dep/2)*ss)*MM,(yy+z*ss)*MM)
        path.close();c.setFillColor(colors.HexColor('#e2e8eb'));c.drawPath(path,stroke=1,fill=1)
        c.setFillColor(colors.HexColor('#3e7d61'));c.rect((xx+(dep-s['depth'])/2*ss)*MM,(yy+8.4*ss)*MM,s['depth']*ss*MM,1.6*ss*MM,fill=1)
        txt(c,'PCB E1: Z = 8,4 mm*',xx,yy-8,8,True);dim(c,xx,yy+5*ss,xx+dep*ss,yy+5*ss,str(dep)+' mm',-7);dim(c,xx,yy,xx,yy+65.2*ss,'65,2 mm',-9)
        txt(c,'Schematisches Stirnprofil / keine Original-STEP-Geometrie',20,165,8,True)
        top=254
        notes=[('Gehäuse',f'{s["case"]} / {s["order"]}<br/>Außenhülle: {s["outer"]} × {s["outer_depth"]} × 65,2 mm.<br/>Frontplatte: {html.escape(s["cover"])}.'),
          ('Montage', '* Z = 8,4 mm ab DIN-Unterseite ist ein Planungsdatum. Rillenhöhe, Einführspiel, Rastung, Toleranzen und Klemmenfenster mit dem Originalmuster abgleichen.'),
          ('Schnittstellen', {'Z':'RJ45 liegt auf WIZ850io innen. Frontanschluss über kurze Patchkupplung. USB-C über kurze, geschirmte USB-2.0-Panelleitung. I/O links / LTE rechts: seitliche Flachbanddurchführung als Sonderbearbeitung.', 'I':'8 × zweipolige DI und 8 × zweipolige DO, plus 5-polige Feldeinspeisung. Interne Schalter wählen 5 / 12 / 24 V je Kanal. Nur spannungsfrei bei abgenommener Front konfigurieren.', 'M':'U.FL MAIN / AUX über kurze 50-Ohm-Koaxleitungen zu SMA-Paneladaptern. Nano-SIM innen, Deckel für Service abnehmen. USB-Serviceanschluss über Header J23 und Paneladapter.'}[b]),
          ('Ausschnittmitten / Vorschlag',{'Z':'Frontplatten-Nullpunkt links unten: LAN X=43,4 / Y=22,2; USB X=83,4 / Y=22,2. Endwände: links 20 × 6, rechts 28 × 6; jeweils Y=0, Z=14 ab DIN-Unterseite.', 'I':'Keine neuen Frontplattenöffnungen vorgesehen. Rechte Endwand: Kabelöffnung 20 × 6, Mitte Y=0 / Z=14 ab DIN-Unterseite. Gehäusemittellinie ist Y=0.', 'M':'Frontplatten-Nullpunkt links unten: SMA X=29,75 und 69,75 / Y=22,2; USB X=49,75 / Y=42,2. Linke Endwand: 28 × 6, Mitte Y=0 / Z=14 ab DIN-Unterseite.'}[b]),
          ('Freigabe der Ausschnitte','* Schnittmaße sind Hüllvorschläge. Erst die konkret gewählten Paneladapter, Stecker, Klemmenabdeckungen und Zugentlastungen bestimmen die Fertigungsmaße. Die bearbeitete Gehäuse-Schutzart ist noch zu prüfen.')]
        for t,body in notes:txt(c,t,310,top,9,True);top=para(c,body,310,top-5,95,8)-9
        para(c,'Quelle: '+html.escape(s['source']),20,30,380,7,color=MUTED);c.showPage()
        frame(c,s['name']+' | Funktionszonen und Layoutregeln','Elektrische Verbindungen aus V03; neue Leiterbahnführung und echte Footprints sind noch zu entwickeln',3,3)
        bodyplot(c,b,20,145,1.2,False,True)
        rules={'Z':['Logik / Service links, SPE-PHY mittig, PSE und Versorgung rechts. Signalrückströme und Leistungsrückströme getrennt planen.','ESP32-Antennensperrfläche links ohne Kupfer und Metallaufbauten; endgültige Antennenlage nach Espressif-Datenblatt.','WIZ850io benötigt ca. 18 mm Bauhöhe. Hohe Bauteile in der mittleren Gehäusezone halten. Alle Höhen sind am Muster abzugleichen.','A2 / DDR-120B-48 bleibt extern. 55-V-Einspeisung über J2; PSE-Leistungspfad, Strommessung und Schutzabstände gesondert auslegen.'],
         'I':['DI oben, geschützte DO unten; gemeinsame Feldversorgung und Feldlogik mittig. Host-Insel rechts am isolierten SPI-Übergang.','Die acht DI sind optisch getrennt. Isolationsgrenzen und alle Leiterbahn-/Kriechabstände sind mit den echten DIP/SOIC-Landpatterns neu zu prüfen.','J1 Pin 11 bleibt gemäß V03 NC / Reserve; der lokale POR erzeugt den Feldreset. Keine zusätzliche Resetfunktion angenommen.','0,5 A je DO bleibt vorläufig. Schalter, Sicherungen, Rückspeisesperren, Kupferquerschnitte und Sammelversorgung für den realen Lastfall qualifizieren.'],
         'M':['Modem rechts; Versorgung und Pegelwandler links. Schaltregler von HF-Leitungen und SIM-Signalen fernhalten.','VBAT-Lastsprungpfad kurz und niederimpedant auslegen; Abblockung direkt an den Modempins. Stromversorgung unter LTE-Sendebursts prüfen.','Modem liefert PCM_CLK und PCM_SYNC; Pegelwandler-DIR-Beschaltung aus V03 erhalten. Massebezüge des Flachbandkabels mitführen.','MAIN/AUX als 50-Ohm-HF-Pfade. SIM-/USB-Schutz und finale Antennenabstände nach SIMCom-Hardwaredesign. Keine HF-Leiterbahnen in diesem Entwurf.']}[b]
        top=254
        for i,r in enumerate(rules,1):txt(c,str(i).zfill(2),300,top,9,True);top=para(c,html.escape(r),311,top+1,94,8)-10
        majors=[p for p in s['parts'] if p['kind']=='IC' and not p['ref'].startswith('Q')][:8]
        rows=[['Ref','Bauteil / Funktion','Status des Landpatterns']]+[[p['ref'],p['value'],p['dimension_status']] for p in majors]
        table(c,rows,20,127,[22,110,145],7.5)
        para(c,'<b>Vor einem elektrischen PCB-Layout:</b> Alle Footprints auswählen und Padnummern gegen die Datenblätter prüfen, Steckerorientierung festlegen, Layeraufbau und Impedanzen definieren, dann Kupfer routen und DRC, Stromtragfähigkeit, EMV und Gehäusemuster prüfen. Die bisherige ERC-Prüfung des Schaltplans ist kein PCB-DRC.',20,35,380,8,color=ORANGE)
        c.showPage();c.save();print('PDF',name,flush=True)

def system():
    c=newdoc('Systemintegration_A3_V01.pdf');frame(c,'NOTRUF | Gehäuse- und Modulkonzept','Separate CombiNorm-Control-Module · Anordnung I/O – Zentrale – LTE · Bestückungsentwurf V01',1,3)
    image(c,'System_Produktbild',12,84,268,168)
    rows=[['Modul','Gehäuse / Bestell-Nr.','PCB Position 1']]+[[s['name'],s['case']+' / '+s['order'],str(s['width'])+' × 86,1 × 1,6 mm'] for s in D['modules'].values()]
    table(c,rows,12,77,[50,116,102],8)
    txt(c,'Einbauraum und Grundannahmen',294,253,10,True)
    y=para(c,f'Elektronikbreite auf TS35: <b>{D["rail_width"]:.1f} mm</b> einschließlich 2 × 8 mm Modulabstand. Externes Netzteil, Kabelradien und zusätzliche Arbeitsräume sind nicht darin enthalten.',294,246,112,9)
    y=para(c,'<br/><b>518 mechanisch platzierte Referenzen</b> auf drei Leiterplatten; Z:A2 als externes DIN-Netzteil separat erfasst. Zentrale 191, I/O 277, LTE 50 Bauteile.',294,y-7,112,9)
    y=para(c,'<br/><b>Wesentliche Grenze:</b> In V03 sind für diese 519 Schaltplanreferenzen noch keine Footprints hinterlegt. Die vorliegenden Körper und Koordinaten sind eine mechanische Planung, kein fertig geroutetes Layout.',294,y-7,112,9,color=ORANGE)
    y=para(c,'<br/>Zentrale und LTE: opake Frontplatte mit vorgeschlagenen Service-/Antennenadaptern. I/O: transparente Frontplatte; LED-Sicht und interne Spannungswahl.',294,y-7,112,8.5)
    para(c,'Die Gehäusegeometrie ist aus öffentlich zugänglichen Maßzeichnungen vereinfacht nachgebildet. Kein Original-STEP und kein Nachweis der endgültigen Einführbarkeit oder Schutzart. Nominalmaße und Toleranzen sind am Muster zu bestätigen.',294,y-8,112,8)
    c.showPage();frame(c,'NOTRUF | Modulverbindungen','Kurze Flachband-Verbindungen; Pinbelegung aus dem V03-Modell übernommen',2,3)
    allparts={b:{p['ref']:p for sh in ORIG[b]['sheets'] for p in sh['parts']} for b in ['Z','I','M']}
    for x,ref,b,n,title in [(12,'J4','I',12,'Zentrale J4 → I/O J1'),(214,'J3','M',18,'Zentrale J3 → LTE J1')]:
        txt(c,title,x,253,11,True);a=allparts['Z'][ref];z=allparts[b]['J1'];pn={p['num']:p for p in z['pins']};rows=[['Pin','Zentrale','Erweiterung']]
        for p in a['pins']:
            got=pn[p['num']]['net'] or 'NC / Reserve';rows.append([p['num'],p['net'] or 'NC',got])
        table(c,rows,x,245,[12,90,90],7.2)
    para(c,'<b>Kabelplanung:</b> 1:1, verpolsicher, möglichst kurz; Zielwert zunächst ≤100 mm pro Modulverbindung. Jede im Schaltplan vorgesehene Masseleitung mitführen. Stecker-Typ, Zugentlastung und seitliche Gehäuseausschnitte sind mechanisch zu qualifizieren. Diese Verbindungen sind interne Baugruppenleitungen und kein feldtauglicher externer Bus.',12,65,390,8.5)
    para(c,'<b>I/O:</b> J1 Pin 11 ist ausdrücklich NC / Reserve. Die hostseitige Resetbezeichnung der Zentrale erzeugt im bestehenden I/O-Entwurf keinen externen Feldreset. <b>LTE:</b> PCM-Takt und Frame-Sync kommen vom Modem; die ESP-Seite ist entsprechend als Slave zu konfigurieren.',12,40,390,8.5)
    c.showPage();frame(c,'NOTRUF | Beschaffung, Quellen und offene Punkte','Nachvollziehbare Gehäuseauswahl; Originalzeichnungen bleiben Eigentum des Herstellers',3,3)
    rows=[['Baugruppe','Gehäuse','Frontplatte / Zubehör']]+[[s['name'],s['case']+' / '+s['order'],s['cover']] for s in D['modules'].values()]
    table(c,rows,12,253,[40,66,84],8)
    txt(c,'Zusätzlich vorzusehen',12,193,10,True)
    para(c,'Passende Klemmenabdeckungen und Anschlussklemmen für das 5,08-mm-System; konkrete Typen noch offen. Kurze IDC-/Flachbandleitungen für J3/J4. Zentrale: RJ45-Panelkupplung und USB-C-Panelleitung. LTE: zwei SMA-Paneladapter mit U.FL-Koax, USB-Serviceadapter. Optional Statusanzeige an Z:J5. Keine zusätzliche Anzeigeplatine im V03-Modell angenommen.',12,187,190,8.5)
    txt(c,'Vor Fertigung zu lösen',12,135,10,True)
    para(c,'1. Alle Footprints, Pin-1-Lagen und Packagevarianten festlegen; besonders Magnetics, Module, Klemmen und Schalter.<br/>2. Echte Gehäuse-/Panel-CAD-Daten und Musterfit einschließlich PCB-Rillen prüfen.<br/>3. Isolation, HF, USB/SPE-Impedanzen, Strompfade und thermische Reserve auslegen.<br/>4. Danach Leiterbahnen routen, DRC und praktische Systemprüfungen durchführen.<br/><br/>Die CombiNorm-Classic-Familie wurde als Alternative gesichtet. Der ausgearbeitete Entwurf folgt der vom Auftraggeber gewählten Control-Familie; eine Übertragung auf Classic benötigt neue Konturen und Einbauprüfung.',12,129,190,8.5)
    txt(c,'Technische Quellen',217,253,10,True);top=246
    for i,src in enumerate(D['sources'],1):
        top=para(c,str(i)+'. <b>'+html.escape(src['title'])+'</b><br/>'+html.escape(src['url']),217,top,188,7.6)-7
    para(c,'Maßzeichnungen: CNC 210.0 / 1K 5465.023.02, CNC 175.0 / 1K 5465.004.02, CNC 105.0 / 1K 5465.002.02. Die Zeichnungsmaße haben Vorrang vor gerundeten Web-Katalogmaßen. Angaben zu innerem Z-Bezug und Bauteilhüllen bleiben ausdrücklich Planungswerte.',217,54,188,8)
    c.showPage();c.save()

def views():
    c=newdoc('Produktbilder_Ansichten_A3_V01.pdf')
    frame(c,'NOTRUF | Produktvisualisierung','Geometriebasierte Entwurfsbilder, keine Produktfotografien; vereinfachte Gehäuse und Bauteile',1,5);image(c,'System_Produktbild',16,27,388,235);c.showPage()
    for n,(b,name) in enumerate([('Z','Zentrale'),('I','IO'),('M','LTE')],2):
        frame(c,D['modules'][b]['name']+' | Geschlossen und Einblick','Bestückungs- und Gehäuseentwurf V01 · Beide Ansichten aus demselben Datenmodell',n,5)
        image(c,name+'_Produktbild',12,126,194,122);image(c,name+'_Offen',214,126,194,122)
        rows=[['Merkmal','Planungswert'],['Gehäuse',D['modules'][b]['case']],['Leiterplatte',str(D['modules'][b]['width'])+' × 86,1 × 1,6 mm'],['Bestückung',str(len(D['modules'][b]['parts']))+' Hüllkörper ohne Kupferrouting'],['Darstellung','Eigene vereinfachte Hüllgeometrie aus BOPLA-Maßzeichnung']]
        table(c,rows,18,110,[65,230],8)
        para(c,'Die transparent dargestellte Hülle dient nur dem Einblick in den Entwurf. Bauteilformen, Steckverbinder und Durchbrüche sind noch nicht als fertige Originalteile qualifiziert.',18,47,380,8.5)
        c.showPage()
    frame(c,'NOTRUF | Weitere Ansichten','Orthografische Kameraansichten; für verbindliche Maße die Bemaßungsblätter verwenden',5,5)
    for name,x,y in [('System_Draufsicht',12,143),('System_Rueckansicht',214,143),('System_Front',12,24),('System_Links',214,24)]:image(c,name,x,y,194,116)
    c.showPage();c.save()

def explosion():
    c=newdoc('Explosionszeichnungen_A3_V01.pdf');frame(c,'NOTRUF | Explosionszeichnung Gesamtsystem','Montageprinzip · Abstände zur Übersicht vergrößert · nicht maßstäblich',1,4);image(c,'System_Explosion',20,27,380,233)
    txt(c,'1 DIN-Boden / Rastung    2 Gehäusekörper    3 bestückte Leiterplatte    4 Frontplatte und Paneladapter',18,18,8);c.showPage()
    for n,(b,name) in enumerate([('Z','Zentrale'),('I','IO'),('M','LTE')],2):
        frame(c,D['modules'][b]['name']+' | Explosionszeichnung','Druckbare Montageübersicht · vereinfachte Bauteile · keine zusätzlichen Innenplatinen angenommen',n,4)
        x,y,w,h=image(c,name+'_Explosion',12,44,280,210)
        anchors=json.loads((STAGE/'Bilder'/(name+'_Explosion_Anker.json')).read_text());yy={1:86,2:124,3:162,4:200}
        for a in anchors:
            no=int(a['number']);px=x+w*a['x'];py=y+h*(1-a['y']);ly=yy[no];c.setStrokeColor(INK);c.setLineWidth(.6);c.line((px+3)*MM,py*MM,300*MM,ly*MM);c.setFillColor(colors.white);c.circle(px*MM,py*MM,3*MM,stroke=1,fill=1);c.setFillColor(INK);c.setFont('AB',8);c.drawCentredString(px*MM,py*MM-2.5,str(no));txt(c,str(no)+'  '+a['label'],303,ly+2,9,True)
            desc={1:'TS35-Rastung und Bodengruppe; Führung und Clips am Originalmuster prüfen.',2:'BOPLA-Hülle vereinfacht; Klemmenfenster und Sonderbearbeitung noch zu qualifizieren.',3:str(len(D['modules'][b]['parts']))+' Hüllkörper; 1,6-mm-PCB in Position 1. Keine Leiterbahnen / Pads.',4:'Frontplatte mit vorgeschlagenen Adaptern. I/O-Spannungswahl erst bei abgenommener Platte.'}[no]
            para(c,desc,303,ly-3,99,8)
        para(c,'Montageprinzip: Leiterplatte in die vorgesehenen Führungen einführen, Gehäuse-/Bodenteile verrasten, interne Adapter und Leitungen montieren, anschließend Frontplatte schließen. Konkrete Reihenfolge und Verrastungen mit dem Originalgehäuse abgleichen.',18,35,380,8)
        c.showPage()
    c.save()

def package():
    files=list(PDF.glob('*.pdf'));writer=PdfWriter();checks=[]
    order=['Systemintegration_A3_V01.pdf','Zentrale_Layout_A3_V01.pdf','IO_Board_Layout_A3_V01.pdf','4G_VoLTE_Board_Layout_A3_V01.pdf','Produktbilder_Ansichten_A3_V01.pdf','Explosionszeichnungen_A3_V01.pdf']
    for name in order:
        p=PDF/name;r=PdfReader(p)
        for page in r.pages:
            assert abs(float(page.mediabox.width)/MM-420)<.02 and abs(float(page.mediabox.height)/MM-297)<.02
            assert 'Jörg Harzmann' in page.extract_text()
        checks.append(dict(file=name,pages=len(r.pages),a3=True,sha256=hashlib.sha256(p.read_bytes()).hexdigest()));writer.append(p)
    writer.add_metadata({'/Title':'Notruf / CombiNorm Control / Layout- und Gehaeuseentwurf V01','/Author':'Jörg Harzmann','/Keywords':'© 2026 Jörg Harzmann; Mechanikentwurf; nicht geroutet'});writer.write(PDF/'Notruf_Bopla_Layout_Gesamt_A3_V01.pdf')
    report={'revision':'V01-MECH','copyright':D['copyright'],'pcb_components':518,'external_components':1,'electrical_source_refs':519,'unassigned_source_footprints':519,'copper_pads':0,'routed_tracks':0,'case_family':D['family'],'case_geometry':'simplified, not manufacturer STEP','placement_validation':'all body boxes inside nominal PCB outline; pairwise gap >= 0.45 mm; simplified height envelope checked','pcb_z_datum':'8.4 mm planning value, original guide datum not qualified','documents':checks,'sources':D['sources'],'release':'NOT RELEASED FOR FABRICATION'}
    (STAGE/'Pruefbericht_Layout_V01.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('A3 documents:',sum(r['pages'] for r in checks),'pages',flush=True)

if __name__=='__main__':boards();system();views();explosion();package()
