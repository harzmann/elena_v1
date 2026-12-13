from pathlib import Path
from html import escape
import math, json
from reportlab.pdfgen import canvas
from reportlab.lib.colors import toColor as HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'kundenkonzept_v01'
OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,1131
NAVY='#203E52'; BLUE='#19789B'; GREEN='#228565'; ORANGE='#C78029'; PURPLE='#78629C'
INK='#253C49'; MUTED='#586E7A'; BORDER='#B8CBD5'; PALE='#EDF4F7'; LIGHT='#F6F9FB'
fontroot=Path('C:/Windows/Fonts')
pdfmetrics.registerFont(TTFont('Customer',str(fontroot/'arial.ttf')))
pdfmetrics.registerFont(TTFont('CustomerBold',str(fontroot/'arialbd.ttf')))

class Scene:
    def __init__(self):self.ops=[]
    def rect(self,x,y,w,h,fill='white',stroke=BORDER,sw=1.5,r=12,dash=False):self.ops.append(('rect',x,y,w,h,fill,stroke,sw,r,dash))
    def line(self,pts,color=BLUE,sw=2.2,dash=False,arrow=False):
        self.ops.append(('line',pts,color,sw,dash))
        if arrow:
            a,b=pts[-2:];ang=math.atan2(b[1]-a[1],b[0]-a[0]);l=9
            self.line([(b[0]-l*math.cos(ang-.5),b[1]-l*math.sin(ang-.5)),b,(b[0]-l*math.cos(ang+.5),b[1]-l*math.sin(ang+.5))],color,sw)
    def circle(self,x,y,r,fill='white',stroke=BLUE,sw=1.5):self.ops.append(('circle',x,y,r,fill,stroke,sw))
    def text(self,x,y,text,size=18,color=INK,bold=False,anchor='start'):self.ops.append(('text',x,y,text,size,color,bold,anchor))
    def lines(self,x,y,lines,size=17,leading=23,color=INK,bold=False,anchor='start'):
        for i,t in enumerate(lines):self.text(x,y+i*leading,t,size,color,bold,anchor)
    def block(self,x,y,w,h,title,sub=None,color=BLUE,fill=LIGHT):
        self.rect(x,y,w,h,fill,color,1.3,8)
        if sub is None:
            ts=title if isinstance(title,list) else [title]
            self.lines(x+w/2,y+h/2+6-(len(ts)-1)*10.5,ts,17,21,color,True,'middle')
        else:
            ts=title if isinstance(title,list) else [title]
            self.lines(x+w/2,y+24,ts,17,21,color,True,'middle')
            ss=sub if isinstance(sub,list) else [sub]
            self.lines(x+w/2,y+24+21*len(ts)+2,ss,14,18,MUTED,False,'middle')
    def parent(self,x,y,w,h,title,sub=None):
        self.rect(x,y,w,h,'white',NAVY,2,14)
        self.text(x+20,y+28,title,21,NAVY,True)
        if sub:self.text(x+20,y+51,sub,14,MUTED)
    def pair(self,pts,color=BLUE,gap=5):
        # Two parallel strokes indicate exactly two operating conductors.
        normals=[]
        for a,b in zip(pts,pts[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
            normals.append((-dy/length,dx/length))
        for sign in [-1,1]:
            shifted=[]
            for i,(x,y) in enumerate(pts):
                if i==0:nx,ny=normals[0]
                elif i==len(pts)-1:nx,ny=normals[-1]
                else:
                    nx,ny=normals[i-1][0]+normals[i][0],normals[i-1][1]+normals[i][1]
                    div=1+normals[i-1][0]*normals[i][0]+normals[i-1][1]*normals[i][1]
                    nx,ny=nx/div,ny/div
                shifted.append((x+sign*gap/2*nx,y+sign*gap/2*ny))
            self.line(shifted,color,2.4)
    def microphone(self,cx,cy):
        self.rect(cx-8,cy-19,16,29,'white',GREEN,2,7)
        self.line([(cx-15,cy-2),(cx-15,cy+8),(cx,cy+15),(cx+15,cy+8),(cx+15,cy-2)],GREEN,2)
        self.line([(cx,cy+15),(cx,cy+25)],GREEN,2);self.line([(cx-10,cy+25),(cx+10,cy+25)],GREEN,2)
    def speaker(self,cx,cy):
        self.line([(cx-22,cy-10),(cx-10,cy-10),(cx+6,cy-24),(cx+6,cy+24),(cx-10,cy+10),(cx-22,cy+10),(cx-22,cy-10)],GREEN,2.4)
        self.line([(cx+15,cy-17),(cx+24,cy-8),(cx+24,cy+8),(cx+15,cy+17)],GREEN,2)
        self.line([(cx+25,cy-26),(cx+36,cy-13),(cx+36,cy+13),(cx+25,cy+26)],GREEN,2)
    def button(self,cx,cy):
        self.circle(cx-22,cy,3,'white',BLUE);self.circle(cx+22,cy,3,'white',BLUE)
        self.line([(cx-19,cy),(cx+14,cy-12)],BLUE,2)
        self.line([(cx,cy-18),(cx,cy-31)],BLUE,2);self.line([(cx-12,cy-31),(cx+12,cy-31)],BLUE,2)
    def svg(self,file):
        pieces=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="white"/>']
        for op in self.ops:
            if op[0]=='rect':
                _,x,y,w,h,f,s,sw,r,d=op;pieces.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"'+(' stroke-dasharray="7 5"' if d else '')+'/>')
            elif op[0]=='circle':
                _,x,y,r,f,s,sw=op;pieces.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"/>')
            elif op[0]=='line':
                _,pts,c,sw,d=op;pieces.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"'+(' stroke-dasharray="8 6"' if d else '')+'/>')
            elif op[0]=='text':
                _,x,y,t,sz,c,b,a=op;pieces.append(f'<text x="{x}" y="{y}" fill="{c}" font-family="Arial, Helvetica, sans-serif" font-size="{sz}" font-weight="'+('700' if b else '400')+f'" text-anchor="{a}">'+escape(t)+'</text>')
        pieces.append('</svg>');file.write_text('\n'.join(pieces),encoding='utf-8')
    def pdf(self,c):
        for op in self.ops:
            if op[0]=='rect':
                _,x,y,w,h,f,s,sw,r,d=op;c.setFillColor(HexColor(f));c.setStrokeColor(HexColor(s));c.setLineWidth(sw);c.setDash([7,5] if d else []);c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=1)
            elif op[0]=='circle':
                _,x,y,r,f,s,sw=op;c.setFillColor(HexColor(f));c.setStrokeColor(HexColor(s));c.setLineWidth(sw);c.setDash([]);c.circle(x,H-y,r,fill=1,stroke=1)
            elif op[0]=='line':
                _,pts,col,sw,d=op;c.setStrokeColor(HexColor(col));c.setLineWidth(sw);c.setDash([8,6] if d else []);p=c.beginPath();p.moveTo(pts[0][0],H-pts[0][1]);[p.lineTo(x,H-y) for x,y in pts[1:]];c.drawPath(p)
            elif op[0]=='text':
                _,x,y,t,sz,col,b,a=op;c.setFillColor(HexColor(col));c.setFont('CustomerBold' if b else 'Customer',sz)
                {'start':c.drawString,'middle':c.drawCentredString,'end':c.drawRightString}[a](x,H-y,t)
        c.setDash([])

def header(s,title,subtitle,page):
    s.text(35,47,title,31,NAVY,True)
    s.text(35,79,subtitle,18,MUTED)
    s.line([(35,99),(1565,99)],BORDER,1)
    s.text(1565,1113,f'Kundenkonzept V0.1 | 11.12.2026 | Blatt {page}/2',12,MUTED,False,'end')
    s.text(35,1113,'Vereinfachte Prinzipzeichnung. Bauteilauswahl und Erprobung erfolgen im Hardwareprojekt.',12,MUTED)

def node(s,x,label,cabin=False):
    y=700;s.parent(x,y,710,300,label,'Eigene Elektronik: Mikrofon, Lautsprecher, Taster und Anzeige sind vor Ort angeschlossen.')
    s.block(x+20,765,180,64,['Zweidraht-','Anschluss'],None)
    s.block(x+235,765,180,64,'Steuerung','RP2040')
    s.block(x+455,765,235,64,'Sprachaufbereitung',['Echo und Störgeräusche reduzieren'],GREEN)
    s.line([(x+200,797),(x+235,797)],BLUE,2)
    s.line([(x+415,797),(x+455,797)],GREEN,2)
    s.block(x+20,874,180,76,['Interne','Stromversorgung'],['versorgt die Sprechstelle'],ORANGE,'#FFFAF1')
    s.line([(x+110,829),(x+110,874)],ORANGE,2,arrow=True)
    s.block(x+235,863,180,45,'Notruftaster' if cabin else 'Ruftaster',None)
    s.rect(x+235,930,180,45,LIGHT,BLUE,1.3,8)
    s.text(x+292,958,'Statusanzeigen',14,BLUE,True)
    s.circle(x+255,952,5,'#E7B63B',ORANGE,1);s.circle(x+275,952,5,'#3A9A73',GREEN,1)
    s.line([(x+235,885),(x+220,885),(x+220,845),(x+243,829)],BLUE,1.8,arrow=True)
    s.line([(x+250,829),(x+227,850),(x+227,952),(x+235,952)],BLUE,1.8,arrow=True)
    s.rect(x+455,852,108,122,LIGHT,GREEN,1.3,8)
    s.microphone(x+509,891);s.lines(x+509,939,['Mikrofone','4 kleine Kapseln'],14,19,GREEN,False,'middle')
    s.rect(x+582,852,108,122,LIGHT,GREEN,1.3,8)
    s.speaker(x+628,891);s.lines(x+636,939,['Verstärker +','Lautsprecher'],14,19,GREEN,False,'middle')
    s.line([(x+509,852),(x+509,829)],GREEN,2,arrow=True)
    s.line([(x+636,829),(x+636,852)],GREEN,2,arrow=True)

def overview():
    s=Scene();header(s,'Modulares Aufzugnotrufsystem','Eine Zentrale verbindet zwei Sprechstellen mit der Notrufzentrale und protokolliert die Ereignisse.',1)
    s.parent(35,150,235,360,'VERSORGUNG')
    s.text(55,195,'Netz: 230 V / L, N, PE',15,MUTED)
    s.block(55,218,195,57,'Netzteil','230 V auf 24 V',ORANGE,'#FFFAF1')
    s.block(55,310,195,65,'Notstrommodul','USV',ORANGE,'#FFFAF1')
    s.block(55,414,195,65,'Akku','überbrückt Netzausfall',ORANGE,'#FFFAF1')
    s.pair([(152,275),(152,310)],ORANGE)
    s.pair([(152,414),(152,375)],ORANGE)
    s.text(165,400,'2 Adern',13,ORANGE)

    s.parent(310,150,710,380,'ZENTRALE','Im Maschinenraum. Steuert Notrufe, Verbindung und Aufzeichnung.')
    s.block(330,214,135,56,'Statusanzeige','OLED')
    s.block(330,290,135,56,'Uhr','mit Pufferbatterie')
    s.block(330,366,135,56,'Datenspeicher','SD-Karte')
    s.block(495,238,220,92,'Systemsteuerung',['RP2040','Konfiguration über USB'])
    s.block(495,354,220,62,'Interne Versorgung','elektrisch getrennt',ORANGE,'#FFFAF1')
    s.block(800,214,200,64,'Mobilfunkmodul','4G / VoLTE',PURPLE,'#F6F2FA')
    s.block(800,330,200,64,'Audio-Anpassung','verbindet Sprache und Modem',GREEN)
    s.block(330,452,320,58,'Anschluss Fahrkorb','Daten + Strom über ein Aderpaar')
    s.block(680,452,320,58,'Anschluss Maschinenraum','Daten + Strom über ein Aderpaar')
    s.line([(465,242),(480,242),(480,260),(495,260)],BLUE,1.8)
    s.line([(465,318),(480,318),(480,283),(495,283)],BLUE,1.8)
    s.line([(465,394),(485,394),(485,308),(495,308)],BLUE,1.8)
    s.line([(715,270),(775,270),(775,362),(800,362)],GREEN,2)
    s.line([(900,330),(900,278)],GREEN,2)
    s.line([(715,250),(755,250),(755,224),(800,224)],BLUE,1.8)
    s.line([(715,307),(740,307),(740,435),(490,435),(490,452)],BLUE,2)
    s.line([(740,435),(840,435),(840,452)],BLUE,2)
    s.pair([(250,342),(285,342),(285,360),(495,360)],ORANGE)
    s.text(290,325,'24 V',12,ORANGE,False,'middle')

    s.parent(1060,150,505,115,'NOTRUFZENTRALE')
    s.lines(1080,205,['Spricht mit den Personen.','Empfängt Anlagenkennung und Meldungen','über das P100-Protokoll.'],18,25)
    s.line([(1000,246),(1040,246),(1040,208),(1060,208)],PURPLE,2.6,True)
    s.text(1042,290,'Mobilfunk',14,PURPLE)
    s.parent(1060,315,505,240,'I/O-ERWEITERUNG','Direkt aufgesteckt: 20-poliger Platinenverbinder')
    s.block(1080,385,150,55,'Steuerbaustein',None)
    s.block(1255,385,140,55,'8 Eingänge','24-V-Schaltzustände')
    s.block(1415,385,130,55,'8 Ausgänge','schalten +24 V')
    s.block(1080,471,150,53,['Schutz +','Abschaltung'],None,ORANGE,'#FFFAF1')
    s.line([(1255,410),(1230,410)],BLUE,1.8,arrow=True)
    s.line([(1155,440),(1155,456),(1480,456),(1480,440)],BLUE,1.8,arrow=True)
    s.line([(1155,456),(1155,471)],ORANGE,1.8)
    s.lines(1255,492,['Eigene Versorgung für die Lasten.','8 Meldungen erfassen, 8 Lasten schalten.'],14,22,MUTED)
    s.line([(715,292),(760,292),(760,412),(1020,412)],BLUE,1.8)
    s.line([(1020,412),(1060,412)],BLUE,6)
    s.block(1360,590,205,61,'24-V-Lastversorgung','separat vom Notrufakku',ORANGE,'#FFFAF1')
    s.pair([(1462,590),(1462,555)],ORANGE)
    s.block(35,555,235,58,'Service-PC','Konfiguration + Logexport')
    s.line([(270,584),(293,584),(293,513),(310,513)],BLUE,2)
    s.text(300,548,'USB',13,BLUE)

    node(s,35,'SPRECHSTELLE IM FAHRKORB',True)
    node(s,855,'SPRECHSTELLE IM MASCHINENRAUM')
    # Exact two-conductor branches; no parallel connection of the two stations.
    s.pair([(490,510),(490,634),(20,634),(20,797),(55,797)])
    s.pair([(840,510),(840,797),(875,797)])
    s.rect(320,579,355,44,'#EAF6FB','#EAF6FB',0,7)
    s.text(497,599,'FAHRKORB: 2 ADERN',19,BLUE,True,'middle')
    s.text(497,617,'Sprache, Daten und Strom gemeinsam',14,BLUE,False,'middle')
    s.rect(855,579,382,44,'#EAF6FB','#EAF6FB',0,7)
    s.text(1046,599,'MASCHINENRAUM: 2 ADERN',19,BLUE,True,'middle')
    s.text(1046,617,'Sprache, Daten und Strom gemeinsam',14,BLUE,False,'middle')
    s.rect(35,1025,1530,67,PALE,PALE,0,10)
    s.text(55,1050,'1  Taster drücken',18,NAVY,True);s.text(55,1077,'Die Sprechstelle meldet den Hilferuf.',16)
    s.text(565,1050,'2  Zentrale verbindet',18,NAVY,True);s.text(565,1077,'Sie ruft die Leitstelle an und meldet die Anlage.',16)
    s.text(1110,1050,'3  Sprechen und helfen',18,NAVY,True);s.text(1110,1077,'Die Leitstelle kann mit den Personen sprechen.',16)
    return s

def wiring():
    s=Scene();header(s,'Anschlussplan: Welche Adern werden benötigt?','Jede Sprechstelle erhält ein eigenes Aderpaar. Mikrofone, Lautsprecher und Taster sind lokal angeschlossen.',2)
    s.parent(40,150,440,470,'ZENTRALE','Zwei getrennte Zweidrahtanschlüsse')
    s.block(65,218,270,99,'Zweidrahtanschluss 1',['Fahrkorb','Daten + Versorgung'])
    s.block(65,396,270,99,'Zweidrahtanschluss 2',['Maschinenraum','Daten + Versorgung'])
    for y in [260,290,438,468]:s.circle(450,y,6,'white',BLUE,2)
    for y,label in [(260,'1 / SPE+'),(290,'2 / SPE-'),(438,'1 / SPE+'),(468,'2 / SPE-')]:
        s.text(350,y+5,label,15,BLUE);s.line([(335,y),(344,y)],BLUE,2)
    for y in [260,290]:s.line([(456,y),(1110,y)],BLUE,2.7)
    for y in [438,468]:s.line([(456,y),(1110,y)],BLUE,2.7)
    for y in [260,290,438,468]:s.circle(1110,y,6,'white',BLUE,2)
    s.parent(1080,150,480,184,'FAHRKORB-SPRECHSTELLE')
    s.block(1140,218,395,95,['Zweidraht-Empfänger','und interne Stromversorgung'],['versorgt die komplette Sprechstelle'])
    s.parent(1080,365,480,145,'MASCHINENRAUM-SPRECHSTELLE')
    s.block(1140,417,395,72,['Zweidraht-Empfänger','und interne Stromversorgung'],None)
    # Re-draw wire ends after containers so they remain visible.
    for y in [260,290,438,468]:
        s.line([(456,y),(1110,y)],BLUE,2.7)
        s.circle(1110,y,6,'white',BLUE,2);s.line([(1116,y),(1140,y)],BLUE,2.7)
    s.text(760,204,'Kabel 1: genau 2 Betriebsadern',21,BLUE,True,'middle')
    s.text(760,318,'Beide Adern gehören zu derselben Daten- und Stromverbindung.',15,MUTED,False,'middle')
    s.text(760,382,'Kabel 2: genau 2 Betriebsadern',21,BLUE,True,'middle')
    s.text(760,497,'Keine zusätzlichen Mikrofon-, Lautsprecher- oder Tasteradern im Hängekabel.',14,MUTED,False,'middle')
    s.block(550,541,470,69,'Netzteil + USV + Akku','24 V versorgen Zentrale und beide Sprechstellen',ORANGE,'#FFFAF1')
    s.pair([(550,577),(480,577)],ORANGE)
    s.text(348,565,'+24 V / 0 V',15,ORANGE);s.text(349,600,'2 Adern',15,ORANGE,True)
    s.block(1080,541,480,69,'PC-Verbindung über USB','Ein USB-Kabel nur für Konfiguration und Logexport')
    s.text(65,555,'USB-Anschluss',16,BLUE)
    s.line([(198,550),(225,529),(480,529),(1045,529),(1045,575),(1080,575)],BLUE,1.8)
    s.line([(400,620),(400,659),(810,659),(810,694)],BLUE,5)
    s.rect(500,637,545,24,'white','white',0,0);s.text(772,655,'Direkt aufgesteckt: 20-poliger Platinenverbinder',17,BLUE,True,'middle')

    s.parent(650,694,320,320,'8/8-I/O-KARTE','20-poliger Stecker oben')
    s.rect(45,727,235,236,LIGHT,BORDER,1.2,8)
    s.lines(62,751,['24-V-Signale','der Aufzugssteuerung'],17,24,NAVY,True)
    s.rect(1230,727,330,236,LIGHT,BORDER,1.2,8)
    s.lines(1250,751,['Geschaltete Verbraucher','z. B. Anzeigen oder Relais'],18,24,NAVY,True)
    # Eight separate signal conductors on each side.
    for i in range(8):
        y=800+i*18
        s.line([(280,y),(650,y)],BLUE,1.6)
        s.circle(650,y,2.7,'white',BLUE,1.2)
        s.text(637,y-3,f'E{i+1}',12,BLUE,False,'end');s.text(288,y-3,str(i+1),11,MUTED)
        s.line([(970,y),(1230,y)],ORANGE,1.6)
        s.circle(970,y,2.7,'white',ORANGE,1.2)
        s.text(983,y-3,f'A{i+1}',12,ORANGE);s.text(1217,y-3,str(i+1),11,MUTED,False,'end')
    s.text(465,783,'8 einzelne Signaladern',17,BLUE,True,'middle')
    s.text(1100,783,'8 einzelne Ausgangsadern',17,ORANGE,True,'middle')
    s.line([(280,949),(650,949)],MUTED,2)
    s.line([(970,949),(1230,949)],MUTED,2)
    s.circle(650,949,2.7,'white',MUTED,1.2);s.circle(970,949,2.7,'white',MUTED,1.2)
    s.text(465,977,'+ 1 gemeinsamer Bezug',16,MUTED,False,'middle')
    s.text(1100,977,'+ 1 gemeinsamer 0-V-Rückleiter',16,MUTED,False,'middle')
    s.lines(810,806,['8 Eingänge','bis 24 V'],17,23,BLUE,True,'middle')
    s.lines(810,876,['8 Ausgänge','geschaltete +24 V'],17,23,ORANGE,True,'middle')
    s.text(810,995,'Eigene 24-V-Lastversorgung',15,ORANGE,True,'middle')
    s.block(1230,990,330,54,'24-V-Lastnetzteil','2 Adern: +24 V und 0 V',ORANGE,'#FFFAF1')
    s.pair([(1230,1017),(970,1017),(970,994)],ORANGE)
    s.rect(35,1054,1530,42,PALE,PALE,0,8)
    s.lines(50,1072,[
      'I/O-Beispiel mit gemeinsamem Bezug: je 9 Adern. Bei Einzelverdrahtung sind je 2 Adern pro Eingang bzw. Verbraucher nötig.',
      'Getrennte Eingangsgruppen benötigen zusätzliche Bezugsadern. Schirm/Schutzleiter kommen bei Bedarf separat hinzu. Kabeltyp und Länge werden geprüft.'
    ],14,18,MUTED)
    return s

scenes=[overview(),wiring()]
for scene,name in zip(scenes,['Systemuebersicht','Anschlussplan_Adern']):scene.svg(OUT/(name+'.svg'))
pdf=OUT/'Kundenkonzept_Zweidraht_Notruf_V01.pdf'
c=canvas.Canvas(str(pdf),pagesize=(W*.7441,H*.7441))
c.setTitle('Aufzugnotruf - Kundenkonzept und Anschlusszeichnung')
c.setAuthor('eh-systemhaus e.K.')
for scene in scenes:
    c.saveState();c.scale(.7441,.7441);scene.pdf(c);c.restoreState();c.showPage()
c.save()
(OUT/'Kurzbeschreibung.txt').write_text(
'''Kundenbeschreibung: Modulares Aufzugnotrufsystem

Die Zentrale im Maschinenraum verbindet die Sprechstellen im Fahrkorb und im Maschinenraum mit einer Notrufzentrale. Wird der Notruftaster betätigt, übermittelt das System die Anlagenkennung und stellt eine Sprachverbindung her. Die Verbindung zur Leitstelle läuft über 4G-Mobilfunk.

Jede Sprechstelle enthält Mikrofone, Lautsprecher, einen Taster, Statusanzeigen und die zugehörige Elektronik. Je Sprechstelle werden nur zwei Betriebsadern zur Zentrale benötigt. Über dasselbe Aderpaar laufen Sprache, Steuerdaten und Stromversorgung. Die beiden Sprechstellen haben jeweils einen eigenen Anschluss. Mikrofon- und Lautsprecherleitungen bleiben innerhalb der Sprechstelle.

Die Zentrale zeigt den aktuellen Zustand auf einem kleinen OLED-Display an und zeichnet technische Ereignisse mit Datum und Uhrzeit auf einer SD-Karte auf. Über USB kann eine Service-Software die Einstellungen ändern und Protokolle auslesen. Ein Notstrommodul mit Akku versorgt die Notruffunktionen bei einem Netzausfall.

Eine direkt aufgesteckte Erweiterungskarte erfasst acht 24-V-Schaltzustände und kann acht 24-V-Ausgänge schalten. Ihre externen Verbraucher erhalten eine eigene Stromversorgung. Die Karte wird intern über einen 20-poligen Platinenverbinder angeschlossen; dafür wird keine zusätzliche Leitung durch den Schacht benötigt.

Die Zeichnungen zeigen das vereinbarte Funktionskonzept. Die endgültige Ausführung, Kabeltauglichkeit, Sprachqualität und Leitstellenkompatibilität werden am Prototyp geprüft. Stand 11.12.2026, V0.1.
''',encoding='utf-8')
print(json.dumps({'pdf':str(pdf),'svg':[str(OUT/'Systemuebersicht.svg'),str(OUT/'Anschlussplan_Adern.svg')]},ensure_ascii=False))
