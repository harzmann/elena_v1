"""One 63-row breadboard, actual B08YD61LFZ pin labels; connectivity checked as a netlist."""
from doc_graphics import *
import csv,json,shutil
OUT=ROOT/'output/breadboard_io_v07';OUT.mkdir(parents=True,exist_ok=True)
PITCH=12.;Y0=210.;X={c:786+i*12 for i,c in enumerate('abcde')};X.update({c:870+i*12 for i,c in enumerate('fghij')})
HEADER=['VCC','GND','PB7','PB6','PB5','PB4','PB3','PB2','PB1','PB0','VCC','GND','PA0','PA1','PA2','PA3','PA4','PA5','PA6','PA7']
PORT_ROW={name:i+4 for i,name in enumerate(HEADER) if name.startswith(('PA','PB'))}
INPUTS=['PA0','PA1','PA2','PA3','PA4','PA5','PA6','PB0'];OUTPUTS=['PA7','PB1','PB2','PB3','PB4','PB5','PB6','PB7']
COLORS=['#187D9C','#6D63AB','#278A6C','#BB782F','#B55362','#4D75AB','#688F39','#A56532']
def point(h):
    if h.startswith('R'):
        side=h[1];i=int(h[2:])-1;row=3+i+i//5;return (972 if side=='+' else 990,Y0+(row-1)*PITCH)
    c=h[0];r=int(h[1:]);return X[c],Y0+(r-1)*PITCH
def hole(c,r):return c+str(r)
def rowY(r):return Y0+(r-1)*PITCH

parts=[];jumpers=[]
def part(ref,kind,a,b,note=''):parts.append(dict(ref=ref,kind=kind,a=a,b=b,note=note))
def jumper(a,b,net,color,note=''):jumpers.append(dict(id=f'J{len(jumpers)+1:02}',a=a,b=b,net=net,color=color,note=note))
used={'+':{1,2,25,26},'-':{1,2,25,26}}
def allocate(side,row):
    candidates=[i for i in range(1,51) if i not in used[side]];i=min(candidates,key=lambda i:abs((3+(i-1)+(i-1)//5)-row));used[side].add(i);return f'R{side}{i:02}'
jumper('ESP 3V3','R+01','3V3',ORANGE);jumper('ESP GND','R-01','GND',MUTED)
jumper('b4','R+02','3V3',ORANGE);jumper('b5','R-02','GND',MUTED)
jumper('R+25','R+26','3V3',ORANGE,'Brücke über eventuelle Schienenunterbrechung')
jumper('R-25','R-26','GND',MUTED,'Brücke über eventuelle Schienenunterbrechung')
jumper('ESP GPIO7','J1 SDA','SDA',BLUE);jumper('ESP GPIO8','J1 SCL','SCL',PURPLE)
jumper('J1 RST','b24','RESET',BLUE);part('RR','10 kΩ','c24','c28','Reset-Pull-up; vorhandener Modul-Pull-up darf parallel bleiben')
jumper('b28',allocate('+',28),'3V3',ORANGE);part('C1','100 nF','c14','c15','An zweitem VCC/GND-Paar; Beinabstand passend formen')
for k,(ip,op) in enumerate(zip(INPUTS,OUTPUTS)):
    tr=30+4*k;base=3+3*k
    part(f'T{k+1}','Taster',f'e{tr}',f'f{tr}',f'4 Beine e{tr}/e{tr+2}/f{tr}/f{tr+2}; linkes und rechtes Paar vorher durchmessen')
    part(f'RP{k+1}','10 kΩ',f'c{tr}',f'c{tr+1}','stehend montieren')
    part(f'RL{k+1}','1 kΩ',f'h{base}',f'h{base+1}','stehend montieren')
    part(f'LED{k+1}','LED',f'j{base+1}',f'j{base+2}','a=Anode, b=Kathode; kurzes Bein/Abflachung an Kathode')
    jumper(f'b{PORT_ROW[ip]}',f'a{tr}',f'I{k+1} / {ip}',COLORS[k])
    jumper(f'b{tr+1}',allocate('+',tr+1),'3V3',ORANGE)
    jumper(f'g{tr}',allocate('-',tr),'GND',MUTED)
    jumper(f'b{PORT_ROW[op]}',f'f{base}',f'O{k+1} / {op}',COLORS[k])
    jumper(f'f{base+2}',allocate('-',base+2),'GND',MUTED)

# Circuit verification models the breadboard's internal contact strips, split power
# rails and the actual module's duplicated supply pins. Resistors/LEDs are NOT wires.
class Union:
    def __init__(self):self.parent={}
    def find(self,x):
        if x not in self.parent:self.parent[x]=x
        if self.parent[x]!=x:self.parent[x]=self.find(self.parent[x])
        return self.parent[x]
    def join(self,a,b):self.parent[self.find(a)]=self.find(b)
u=Union()
for r in range(1,64):
    for cols in ['abcde','fghij']:
        for c in cols:u.join(cols[0]+str(r),c+str(r))
for side in ['+','-']:
    for lo,hi in [(1,25),(26,50)]:
        for i in range(lo,hi+1):u.join(f'R{side}{lo:02}',f'R{side}{i:02}')
for a,b in [('a4','a14'),('a5','a15'),('J1 VCC','a4'),('J1 GND','a5')]:u.join(a,b)
for j in jumpers:u.join(j['a'],j['b'])
for k in range(8):
    r=30+4*k;u.join(f'e{r}',f'e{r+2}');u.join(f'f{r}',f'f{r+2}')
assert u.find('ESP 3V3')!=u.find('ESP GND')
assert len({u.find('b'+str(PORT_ROW[p])) for p in INPUTS+OUTPUTS})==16
for k,(ip,op) in enumerate(zip(INPUTS,OUTPUTS)):
    r=30+4*k;b=3+3*k
    assert u.find('b'+str(PORT_ROW[ip]))==u.find(f'e{r}')==u.find(f'c{r}')
    assert u.find(f'c{r+1}')==u.find('ESP 3V3')
    assert u.find(f'f{r}')==u.find('ESP GND')
    assert u.find('b'+str(PORT_ROW[op]))==u.find(f'h{b}')
    assert u.find(f'h{b+1}')==u.find(f'j{b+1}')
    assert u.find(f'j{b+2}')==u.find('ESP GND')
    assert u.find('b'+str(PORT_ROW[ip])) not in [u.find('ESP GND'),u.find('ESP 3V3')]
assert u.find('c14')==u.find('ESP 3V3') and u.find('c15')==u.find('ESP GND')
assert u.find('c28')==u.find('ESP 3V3') and u.find('c24')==u.find('J1 RST')
occupied={}
def occupy(h,ref):
    if not (h[0] in X or h.startswith('R')):return
    assert h not in occupied,(h,ref,occupied.get(h));occupied[h]=ref
for i in range(20):occupy('a'+str(i+4),'MCP header')
for p in parts:
    for h in [p['a'],p['b']]:occupy(h,p['ref'])
    if p['kind']=='Taster':
        r=int(p['a'][1:]);occupy('e'+str(r+2),p['ref']);occupy('f'+str(r+2),p['ref'])
for j in jumpers:
    for h in [j['a'],j['b']]:occupy(h,j['id'])

photo_src=Path('C:/Users/HARZMA~1.EH-/AppData/Local/Temp/browser-use/assets/f25bc0fe-93c9-4739-b504-864683bc9cdd/56c9887c56a03353.jpg')
if photo_src.exists():Image.open(photo_src).convert('RGB').save(OUT/'MCP23017_B08YD61LFZ.png')

def board(p):
    p.rect(690,180,350,820,'#F1F1E9','#BBC3C8',2,14)
    p.rect(845,192,14,785,'#D9DED8','#D9DED8',0,2)
    for r in range(1,64):
        for c in X:
            xx,yy=point(c+str(r));p.rect(xx-2.6,yy-2.6,5.2,5.2,'#3A454B','#3A454B',0,0)
        p.text(771,rowY(r)+3,str(r),10,MUTED,False,'end')
        if r%5==0:p.text(934,rowY(r)+3,str(r),10,MUTED)
    for c,xx in X.items():p.text(xx,198,c,13,INK,True,'middle');p.text(xx,979,c,13,INK,True,'middle')
    for side,xx in [('+',972),('-',990)]:
        col=ORANGE if side=='+' else MUTED
        for i in range(1,51):
            _,yy=point(f'R{side}{i:02}');p.rect(xx-2.8,yy-2.8,5.6,5.6,'#3A454B','#3A454B',0,0)
            if i in (1,25,26,50):p.text(xx+18,yy+3,f'{side}{i:02}',10,col)
        for lo,hi in [(1,25),(26,50)]:p.line([(xx+7,point(f'R{side}{lo:02}')[1]-7),(xx+7,point(f'R{side}{hi:02}')[1]+7)],col,2)
    p.text(977,175,'3V3 / GND',16,ORANGE,True,'middle')
    # Left rail holes: unused and partly obscured by the overhanging module.
    for xx in [714,732]:
        for i in range(50):
            yy=rowY(3+i+i//5);p.rect(xx-2.4,yy-2.4,4.8,4.8,'#B2BAB8','#B2BAB8',0,0)
    p.text(720,991,'links unbenutzt',11,MUTED,False,'middle')
    # MCP right-side 1x20 header enters column a; PCB overhangs to the left.
    p.rect(682,179,112,307,'#237553','#125D43',1.7,3)
    p.rect(703,338,37,63,'#263738','#263738',0,2)
    for yy in [270,454]:p.circle(717,yy,11,'#F1F1E9','#DCE4DD',3)
    for i,name in enumerate(HEADER):
        yy=rowY(4+i);p.circle(X['a'],yy,3.8,'#EBD7A0','#CFBE8B',1);p.text(778,yy+3,name,10,'white',True,'end')
    for xx in range(695,768,12):
        for yy in [194,205]:p.circle(xx,yy,3,'#EBD7A0','#CFBE8B',1)
    p.text(735,223,'J1: Jumper nach oben',9,'white',False,'middle')
    # Components. Adjacent-row axial resistors are explicitly mounted upright.
    for k in range(8):
        r=30+4*k;b=3+3*k
        x1,y1=point(f'e{r}');x2,y2=point(f'f{r+2}')
        p.rect(x1-6,y1-5,x2-x1+12,y2-y1+10,'#4A5254','#283C46',1,3)
        p.circle((x1+x2)/2,(y1+y2)/2,10,'#D6C6A0','#333F44',1)
        for c in ['e','f']:
            for rr in [r,r+2]:p.circle(*point(c+str(rr)),2.8,'#D5DADB','#283C46',1)
        p.text(935,y1+17,'T'+str(k+1),13,BLUE,True)
        for c,rr,ref,col in [('c',r,'RP'+str(k+1),ORANGE),('h',b,'RL'+str(k+1),GREEN)]:
            xx,yy=point(c+str(rr));p.line([(xx,yy),(xx,yy+12)],col,2);p.rect(xx-3.5,yy+2,7,8,'#D4B281',col,1,1)
        ax,ay=point(f'j{b+1}');kx,ky=point(f'j{b+2}')
        p.line([(ax,ay),(ax+9,ay+3),(kx+9,ky-3),(kx,ky)],GREEN,1.5)
        p.circle(ax+10,(ay+ky)/2,8,'#90C996',GREEN,1.5);p.text(938,ay+3,'LED'+str(k+1),10,GREEN,True)
    p.line([point('c14'),point('c15')],ORANGE,1.8);xx,yy=point('c14');p.rect(xx-5,yy+3,10,6,'#D79D44',ORANGE,1,2)
    a,b=point('c24'),point('c28');p.line([a,b],ORANGE,2);p.rect(a[0]-4,(a[1]+b[1])/2-12,8,24,'#D4B281',ORANGE,1,2)

def dots(p,a,b,col):
    for h in [a,b]:
        if h[0] in X or h.startswith('R'):
            p.circle(*point(h),3.7,col,'white',.7)
def jdraw(p,j,route=None):
    a,b=j['a'],j['b'];
    if not (a[0] in X or a.startswith('R')) or not (b[0] in X or b.startswith('R')):return
    pts=route or [point(a),point(b)];p.line(pts,j['color'],2.3);dots(p,a,b,j['color'])
def power(p):
    for j in jumpers:
        if j['net']=='GND':
            if j['a']=='R-25':jdraw(p,j,[point(j['a']),(1030,rowY(31)),(1030,rowY(33)),point(j['b'])])
            else:jdraw(p,j)
        elif j['net']=='3V3':
            if j['a']=='R+25':jdraw(p,j,[point(j['a']),(1010,rowY(31)),(1010,rowY(33)),point(j['b'])])
            else:jdraw(p,j)
    # Actual control header pads (J1 is populated upward, not into the matrix).
    for name,origin,target,route,col in [
        ('GPIO7',(650,150),(731,194),[(650,150),(650,160),(731,160),(731,194)],BLUE),
        ('GPIO8',(800,150),(743,194),[(800,150),(800,170),(743,170),(743,194)],PURPLE),
        ('ESP 3V3',(950,150),point('R+01'),[(950,150),(960,150),(960,point('R+01')[1]),point('R+01')],ORANGE),
        ('ESP GND',(1100,150),point('R-01'),[(1100,150),(1030,150),(1030,point('R-01')[1]),point('R-01')],MUTED)]:
        p.line(route,col,2);p.circle(*origin,3.8,col,'white',.7);p.circle(*target,3.8,col,'white',.7);p.text(origin[0],138,name,13,col,True,'middle')
    p.line([(719,194),(650,194),(650,rowY(24)),point('b24')],BLUE,2)
    p.circle(719,194,3.8,BLUE,'white',.7);p.circle(*point('b24'),3.8,BLUE,'white',.7);p.text(643,310,'RST',12,BLUE,True,'end')
def flags(p):
    for k,(ip,op) in enumerate(zip(INPUTS,OUTPUTS)):
        for h,t,col,dx in [(f'b{PORT_ROW[ip]}',f'I{k+1}',COLORS[k],40),(f'a{30+4*k}',f'I{k+1}',COLORS[k],-36),(f'f{3+3*k}',f'O{k+1}',COLORS[k],-12)]:
            xx,yy=point(h);p.rect(xx+dx-18,yy-10,23,17,'white','white',0,2);p.text(xx+dx,yy+2,t,10,col,True,'end')
    p.text(1045,1030,'Farbmarkierung I/O ist keine zusätzliche Bauteilposition.',12,MUTED,False,'end')

pages=[]
def add(t,sub):p=Page(t,sub);pages.append(p);return p
p=add('Ein Breadboard · MCP23017 mit 8 Tastern und 8 LEDs','Passend zur Firmware und Aufbauanleitung V0.7 | Modul B08YD61LFZ | PA = GPA, PB = GPB')
board(p);power(p);flags(p)
p.box(45,155,500,235,'ALLES AUF EINEM STECKBRETT','63 Reihen, a–j. Modul links überstehend an a4–a23, LEDs oben rechts, Taster unten. Linke Stromschienen bleiben unbenutzt.',BLUE,'io')
p.box(45,425,500,280,'AN DIE ZENTRALE','3V3 → R+01<br/>GND → R−01<br/>GPIO7 → J1 SDA<br/>GPIO8 → J1 SCL<br/><br/>SDA/SCL teilen sich I²C0 mit der RTC. Keine 5 V oder 24 V an diese I/O-Simulation.',ORANGE,'cpu')
p.box(45,740,500,245,'SO LIEST DU DIE ZEICHNUNG','I1–I8 und O1–O8 kennzeichnen die Signalleitungen. Ihre vollständigen Wege stehen auf Blatt 3/4 und in der Drahtliste. Elektrische Kontakte sind nur an den Endpunkten markiert.',GREEN,'shield')
p.table(1095,160,[220,240],['Bereich','Position'],[('MCP-Hauptleiste','a4–a23'),('Reset-Pull-up RR','c24–c28 / 10 kΩ'),('C1 / 100 nF','c14–c15'),('LEDs 1–8','j4/j5 bis j25/j26'),('Taster 1–8','e/f30–32 bis e/f58–60'),('Versorgung','rechte Schienen: 3V3 / GND')],18)
p.para(1095,640,450,'<b>Montage:</b> Nur die lange 1×20-Leiste nach unten in Spalte a stecken. Die Platine ragt nach links über und benötigt eine isolierende Auflage/Abstand. J1 wird mit Jumpern angeschlossen; die 2×7-Pins nicht flach in verbundene Breadboard-Reihen stecken.',19)
p.para(1095,865,450,'<b>Bauteile:</b> 8 kleine 6×6-mm-Taster, 8 LEDs, 8× 1 kΩ, 9× 10 kΩ, 1× 100 nF. Axiale Widerstände zwischen benachbarten Reihen stehend montieren.',19)

p=add('1 · Modul orientieren, Header und Versorgung prüfen','Die verwendete Platine hat eine 1×20-Hauptleiste und oben den separaten I²C-/Reset-Anschluss J1')
if (OUT/'MCP23017_B08YD61LFZ.png').exists():p.photos.append((OUT/'MCP23017_B08YD61LFZ.png',45,150,550,450))
p.table(650,150,[220,220,210],['a-Reihe','Modulaufdruck','Funktion'],[(f'a{4+i}',name,'3V3' if name=='VCC' else 'GND' if name=='GND' else ('T'+str(INPUTS.index(name)+1) if name in INPUTS else 'LED'+str(OUTPUTS.index(name)+1))) for i,name in enumerate(HEADER)],15)
p.para(45,640,545,'<b>J1-Aufdrucke:</b> ITB, ITA, RST, SDA, SCL, GND, VCC. ITA/ITB bleiben frei. SDA → GPIO7, SCL → GPIO8. RST über RR nach 3,3 V. Die Versorgung läuft bereits über die Hauptleiste.',20)
p.para(45,800,545,'<b>Adresse:</b> Die gezeigten 0-Ω-Brücken A0/A1/A2 stehen zur GND-Seite. Zieladresse 0x20 per I²C-Scan bestätigen. PA7 und PB7 werden ausschließlich als Ausgänge genutzt.',20)
p.para(1370,160,185,'Leistenpositionen gelten bei J1 oben und sichtbarer Bauteilseite. Die gelieferten Modulaufdrucke vor dem Einstecken mit diesem Plan vergleichen.',17)
p.para(1370,650,185,'Produktabbildung: verlinktes Amazon-Angebot. Die technische Zuordnung erfolgt nach sichtbarer Pinbeschriftung; mechanische Maße wurden nicht am realen Modul gemessen.',16,MUTED)

p=add('2 · Acht Taster mit Pull-ups anschließen','Taster drücken verbindet den Eingang mit GND | Jeder Eingang hat einen eigenen 10-kΩ-Pull-up nach 3,3 V')
board(p);power(p)
for k,j in enumerate([j for j in jumpers if j['net'].startswith('I')]):
    lane=570+10*k;a=point(j['a']);b=point(j['b']);jdraw(p,j,[a,(lane,a[1]),(lane,b[1]),b])
flags(p)
p.table(45,155,[120,150,220],['Taster','MCP','Signalpunkt'],[(f'T{k+1}',ip,f'b{PORT_ROW[ip]} → a{30+4*k}') for k,ip in enumerate(INPUTS)],18)
p.para(45,650,485,'<b>Vierbeinige Taster:</b> Links eR/e(R+2), rechts fR/f(R+2). Innerhalb jedes Seitenpaars muss bereits ohne Tastendruck Durchgang bestehen. Beim Drücken werden links und rechts verbunden. Vorher mit dem Multimeter prüfen und bei Bedarf passend drehen.',19)
p.para(45,860,485,'<b>RP1–RP8:</b> cR → c(R+1), jeweils 10 kΩ. Der zweite Anschluss b(R+1) führt zur rechten 3V3-Schiene. Das rechte Tasterpaar führt nach GND. Alle acht Eingänge bleiben im Ruhezustand HIGH.',19)
p.box(1095,160,460,270,'T1 ALS BEISPIEL','PA0 an a16 → b16-Jumper → a30.<br/>T1: e30/e32 und f30/f32.<br/>RP1: c30–c31.<br/>b31 → zugewiesener 3V3-Kontakt.<br/>g30 → zugewiesener GND-Kontakt.',BLUE,'button')
p.para(1095,470,455,'Die Leitungswege sind Führungsbeispiele für flexible Jumper. Kreuzungen ohne Kontaktpunkt sind elektrisch nicht verbunden. Die Endpunkte und die Drahtliste bestimmen die Verdrahtung.',19)
p.para(1095,690,455,'Für andere Tasterbauformen bleiben die elektrischen Paare gleich; der gezeichnete Steckplatz ist für kleine 6×6-mm-Taster vorgesehen. Die mechanische Beinform muss zum Raster passen.',19)

p=add('3 · Acht LED-Ausgänge mit Vorwiderständen anschließen','Ausgang → 1 kΩ → LED-Anode → LED-Kathode → GND | Jede LED erhält einen eigenen Widerstand')
board(p);power(p)
for k,j in enumerate([j for j in jumpers if j['net'].startswith('O')]):
    lane=848+2.6*k;a=point(j['a']);b=point(j['b']);jdraw(p,j,[a,(lane,a[1]),(lane,b[1]),b])
flags(p)
p.table(45,155,[100,120,155,155],['LED','MCP','Jumper','RL / 1 kΩ'],[(str(k+1),op,f'b{PORT_ROW[op]} → f{3+3*k}',f'h{3+3*k}–h{4+3*k}') for k,op in enumerate(OUTPUTS)],17)
p.para(45,760,500,'<b>Polarität:</b> Langes Bein = Anode, kurzes Bein/Abflachung = Kathode. Die Anode steckt in j(Basis+1), die Kathode in j(Basis+2). Die rechte GND-Schiene erhält den Kathoden-Jumper über f(Basis+2).',19)
p.box(1095,160,460,270,'LED1 ALS BEISPIEL','PA7 liegt an a23.<br/>b23 → f3.<br/>RL1: h3 → h4, 1 kΩ stehend.<br/>LED1 A → j4, K → j5.<br/>f5 → zugewiesener GND-Kontakt.',GREEN,'io')
p.para(1095,490,450,'Eine waagerecht auf derselben Kontaktreihe eingesteckte Widerstandsbrücke wäre kurzgeschlossen. Deshalb liegen die beiden Widerstandsbeine in unterschiedlichen Reihen.',19,RED)
p.para(1095,725,450,'Bei 3,3 V und 1 kΩ fließen je nach LED etwa 1–2 mA. Diese Ausgänge treiben ausschließlich die Test-LEDs. Relais oder 12/24-V-Verbraucher gehören nicht an diesen Aufbau.',19)

p=add('4 · Bauteilpositionen und feste Versorgungsverbindungen','Matrixkoordinaten: a–e und f–j sind je Reihe intern verbunden; der Mittelgraben trennt beide Seiten')
p.table(45,155,[160,280,280,770],['Bauteil','Position 1','Position 2','Hinweis'],[(p0['ref']+' / '+p0['kind'],p0['a'],p0['b'],p0['note']) for p0 in parts[:2]],18)
p.table(45,335,[100,250,220,220,700],['Nr.','Tasterbeine','RP 10 kΩ','RL 1 kΩ','LED A / K'],[(k+1,f'e{r}, e{r+2}, f{r}, f{r+2}',f'c{r}–c{r+1}',f'h{b}–h{b+1}',f'j{b+1} / j{b+2}') for k,(r,b) in enumerate([(30+4*k,3+3*k) for k in range(8)])],18)
p.para(60,840,1480,'<b>Rechte Schienen:</b> R+01…R+50 und R−01…R−50 werden hier von oben nach unten gezählt. Diese Zahlen sind keine Matrix-Reihennummern. R+25 mit R+26 und R−25 mit R−26 brücken, damit eine mögliche mittige Unterbrechung überbrückt ist. Zusätzliche Unterbrechungen am vorhandenen Steckbrett vorher durchmessen.',20)
p.para(60,970,1480,'Spannungsfrei prüfen: kein Durchgang zwischen 3V3 und GND. PA0–PA6/PB0 jeweils nur am zugehörigen Taster. PA7/PB1–PB7 jeweils nur vor dem zugehörigen LED-Vorwiderstand. Erst danach mit der Zentrale verbinden.',19,RED)

p=add('5 · Jumperliste und Softwareprüfung','Die ergänzende CSV enthält alle Endpunkte; die wichtigsten Einzelzuordnungen stehen hier vollständig')
rows=[]
for k in range(8):
    r=30+4*k;b=3+3*k;sel=[j for j in jumpers if j['a'] in [f'b{r+1}',f'g{r}',f'f{b+2}']]
    def dest(src):return next(j['b'] for j in sel if j['a']==src)
    rows.append([k+1,f'b{PORT_ROW[INPUTS[k]]} → a{r}',f'b{r+1} → {dest(f"b{r+1}")}',f'g{r} → {dest(f"g{r}")}',f'b{PORT_ROW[OUTPUTS[k]]} → f{b}',f'f{b+2} → {dest(f"f{b+2}")}'])
p.table(45,155,[70,290,280,280,290,280],['Nr.','Eingang','Pull-up nach 3V3','Taster nach GND','LED-Signal','LED nach GND'],rows,18)
p.table(45,675,[380,1110],['Software / Prüfung','Erwartung'],[('USB-Konfiguration → I²C-Scan','MCP23017 an I²C0 bei 0x20, RTC bei 0x68. LCD an I²C1 getrennt.'),('Taster spiegeln','Alle offen: Eingangsbyte 0xFF, LEDs aus. T1 gedrückt: 0xFE / LED1 an. T8 gedrückt: 0x7F / LED8 an.'),('LED-Test 1–8','Einzelne Checkbox setzt das jeweilige Ausgangsbit. „Taster spiegeln“ aktiviert die automatische Zuordnung wieder.')],19)
p.para(60,975,1480,'Die Kontaktgruppen, Bauteilbelegung und Drahtliste wurden rechnerisch auf Kurzschlüsse, Mehrfachbelegung und Kanalzuordnung geprüft. Der konkrete Modul- und Tasteraufbau ist noch am Gerät zu prüfen.',19)

pdf=export(OUT,'Breadboard_MCP23017_8Taster_8LED_V07.pdf',pages,'Breadboard-I/O V0.7 · ein Steckbrett',paper=(1190.551,841.89),scale=2200)
import pymupdf
with pymupdf.open(pdf) as doc:(OUT/'Breadboard_Gesamtansicht.svg').write_text(doc[0].get_svg_image(text_as_path=True),encoding='utf-8')
with (OUT/'Drahtliste_Breadboard_V07.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Draht','Von','Nach','Netz','Hinweis']);w.writerows([[j['id'],j['a'],j['b'],j['net'],j['note']] for j in jumpers])
with (OUT/'Bauteilpositionen_V07.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Bauteil','Wert','Anschluss 1','Anschluss 2','Hinweis']);w.writerows([[v['ref'],v['kind'],v['a'],v['b'],v['note']] for v in parts])
(OUT/'Netzlistenpruefung.json').write_text(json.dumps({'one_breadboard':True,'rows':63,'module':'B08YD61LFZ','io_inputs':INPUTS,'io_outputs':OUTPUTS,'jumpers':len(jumpers),'components':len(parts),'no_power_short':True,'no_double_occupied_holes':True,'all_channels_match_firmware':True,'physical_test':'ausstehend'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pdf':str(pdf),'pages':len(pages),'jumpers':len(jumpers),'parts':len(parts)},ensure_ascii=False))
