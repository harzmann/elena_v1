"""Coordinate-based perfboard plan. All figures and solder lists share one netlist."""
from pathlib import Path
from collections import defaultdict
from html import escape
import json, math, ast
from urllib.parse import quote
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle

ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output'/'io_lochraster_v03';OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,1131
NAVY='#203E52';BLUE='#19789B';GREEN='#228565';ORANGE='#C78029';INK='#253C49';MUTED='#586E7A';BORDER='#B8CBD5';PALE='#EDF4F7';LIGHT='#F6F9FB'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))

parts={};pads={};occupied={};nets=defaultdict(list)
def add(ref,typ,pindata,info=''):
    parts[ref]=dict(ref=ref,type=typ,pins={},info=info)
    for pin,(c,r,net) in pindata.items():
        assert 1<=c<=61 and 1<=r<=37
        assert (c,r) not in occupied,(ref,pin,c,r,occupied.get((c,r)))
        pid=f'{ref}.{pin}';occupied[c,r]=pid
        p=dict(id=pid,ref=ref,pin=str(pin),c=c,r=r,net=net)
        pads[pid]=p;parts[ref]['pins'][str(pin)]=p
        if net:nets[net].append(pid)

def dip(ref,typ,n,c,r,pinnets,info=''):
    pd={}
    for pin in range(1,n+1):
        pd[pin]=(c if pin<=n//2 else c+3,r+pin-1 if pin<=n//2 else r+n-pin,pinnets.get(pin))
    add(ref,typ,pd,info)

def two(ref,typ,a,b,na,nb,pa='1',pb='2',info=''):
    add(ref,typ,{pa:(*a,na),pb:(*b,nb)},info)

u1={9:'3V3',10:'GND',12:'SCL',13:'SDA',15:'3V3',16:'GND',17:'GND',18:'RESET_N'}
u1.update({1+i:f'DI{i+1}_N' for i in range(8)})
u1.update({21+i:f'DO{i+1}_CTRL' for i in range(8)})
dip('U1','MCP23017-E/SP',28,43,16,u1,'Kerbe nach R01; Adresse 0x21. Entspricht IC2 im bisherigen Gesamtplan.')
for block,c in [(0,43),(1,50)]:
    n={}
    for k in range(4):
        ch=block*4+k+1
        n[1+2*k]=f'DI{ch}_LED';n[2+2*k]='GND';n[16-2*k]=f'DI{ch}_N';n[15-2*k]='GND'
    dip(f'U{block+2}','LTV-847',16,c,3,n,'Kerbe nach R01; vier Optokoppler je Gehäuse.')
u4={9:'GND',10:'24V'}
for k in range(8):u4[1+k]=f'DO{k+1}_CTRL';u4[18-k]=f'DO{k+1}_SINK'
dip('U4','ULN2803A ST',18,51,19,u4,'Kerbe nach R01. Pin10 COM an +24 V; Pin9 an GND.')
# Eight switches in one DIP-16 switch housing, long axis horizontal.
sp={}
for k in range(8):sp[k+1]=(3+k,3,'24V');sp[16-k]=(3+k,6,f'DI{k+1}')
add('SW1','NT 08, 8x SPST',sp,'Schalter 1 links; Paare 1-16, 2-15 ... 8-9. Pinzahlen hier eigene Planzählung, vor Einbau durchmessen.')
for k in range(8):
    ch=k+1;c=3+5*k
    two(f'R{ch}','1,2 kOhm / 1 W',(c,8),(c,15),f'DI{ch}',f'DI{ch}_PREZ',info='Axial, Körper <=12 mm; Anschlussabstand 17,78 mm.')
    two(f'Z{ch}','BZX79C6V8 / BZX55C6V8',(c,17),(c,20),f'DI{ch}_PREZ',f'DI{ch}_Y_A','K','A','Ring/Kathode zeigt zu R01.')
    two(f'LY{ch}','LED 3 mm gelb',(c,22),(c,23),f'DI{ch}_Y_A',f'DI{ch}_LED','A','K','Langes Bein Anode oben; kurzes Bein/Kathode unten.')
    two(f'D{ch}','1N4148',(c+2,21),(c+2,24),f'DI{ch}_Y_A','GND','K','A','Ring/Kathode oben; antiparallel zur gelben LED plus Opto-LED.')
    two(f'R{ch+8}','4,7 kOhm / >=0,5 W',(c,27),(c,32),'24V',f'DO{ch}_R',info='Axial, Anschlussabstand 12,70 mm.')
    two(f'LR{ch}','LED 3 mm rot',(c,34),(c,35),f'DO{ch}_R',f'DO{ch}_SINK','A','K','Rote LED als Testlast; Kathode zum ULN-Ausgang.')
add('RN1','SIL 9-8 10K',{i+1:(41,3+i,'3V3' if i==0 else f'DI{i}_N') for i in range(9)},'Punkt / gemeinsamer Pin1 nach R01. Acht Eingangs-Pull-ups.')
add('RN2','SIL 9-8 100K',{i+1:(41,16+i,'GND' if i==0 else f'DO{i}_CTRL') for i in range(9)},'Punkt / gemeinsamer Pin1 nach R01. Acht Ausgangs-Pull-downs.')
two('R17','10 kOhm',(48,13),(48,17),'3V3','RESET_N',info='Reset-Pull-up; 10,16-mm-Anschlussabstand.')
two('R18','4,7 kOhm, optional',(50,12),(50,16),'3V3','SDA',info='I2C-Pull-up. Einzeltest: bestücken. Zentrale: vorhandene Pull-ups berücksichtigen.')
two('R19','4,7 kOhm, optional',(53,12),(53,16),'3V3','SCL',info='I2C-Pull-up. Einzeltest: bestücken. Zentrale: vorhandene Pull-ups berücksichtigen.')
two('C1','100 nF / 50 V',(47,24),(48,24),'3V3','GND',info='Keramik RM2,54 nahe U1; ungepolt.')
two('C2','10 uF / >=16 V',(51,30),(52,30),'3V3','GND','+','-','Radial, RM2,5; Minusstreifen zur Spalte C52.')
two('C3','100 nF / 50 V',(58,30),(60,30),'24V','GND',info='Keramik RM5,08; ungepolt.')
jmap={1:'5V_RESERVE',2:'GND',3:'SDA',4:'GND',5:'SCL',6:'GND',7:'3V3',8:'GND',9:'24V',10:'GND'}
add('JIO','2x5 Stiftleiste, RM2,54',{i:(47+(i-1)%2,32+(i-1)//2,net) for i,net in jmap.items()},'Oberseitenansicht: ungerade links, gerade rechts; Pin1 = C47R32. 5-V-Reserve auf der Karte unbenutzt.')

def loc(p):return f"C{p['c']:02}R{p['r']:02}"
rail_cols={'3V3':56,'24V':58,'GND':60}
rail_rows={'3V3':(2,36),'24V':(2,36),'GND':(2,36)}
# Each wire joins two and only two stated holes. Crossings in drawings are insulated.
wires=[]
def wire(net,a,b,kind='isoliert'):
    wires.append(dict(id=f'W{len(wires)+1:03}',net=net,a=a,b=b,kind=kind))
def coord(pid):return pads[pid]['c'],pads[pid]['r']
def endpoint(pid):return dict(id=pid,**{k:pads[pid][k] for k in ['c','r']})
for net,c in rail_cols.items():
    # Solder bus first; taps do not require new holes or component leg changes.
    a,b=rail_rows[net]
    wire(net,dict(id=f'BUS_{net}_START',c=c,r=a),dict(id=f'BUS_{net}_END',c=c,r=b),'Busschiene')
    byrow=defaultdict(list)
    for pid in nets[net]:byrow[pads[pid]['r']].append(pid)
    for row,ids in sorted(byrow.items()):
        previous=dict(id=f'BUS_{net}',c=c,r=row)
        for pid in sorted(ids,key=lambda x:pads[x]['c'],reverse=True):
            p=endpoint(pid)
            if p['c']==c:previous=p;continue
            wire(net,previous,p);previous=p
for net,ids in nets.items():
    if net in rail_cols or len(ids)<2:continue
    # Minimum-length tree of point-to-point jumpers, deterministic.
    connected=[ids[0]];todo=ids[1:]
    while todo:
        _,a,b=min((abs(coord(a)[0]-coord(b)[0])+abs(coord(a)[1]-coord(b)[1]),a,b) for a in connected for b in todo)
        wire(net,endpoint(a),endpoint(b));connected.append(b);todo.remove(b)

# Netlist checks: no overlapping component leads, no used NC pins, connectivity per net.
assert len([p for p in parts.values() if p['type'].startswith('LED')])==16
assert len(parts['SW1']['pins'])==16
for net,ids in nets.items():
    if net in rail_cols:
        covered={w['a']['id'] for w in wires if w['net']==net}|{w['b']['id'] for w in wires if w['net']==net}
        assert all(pid in covered or pads[pid]['c']==rail_cols[net] for pid in ids)
    else:
        graph=defaultdict(set)
        for w in wires:
            if w['net']==net:graph[w['a']['id']].add(w['b']['id']);graph[w['b']['id']].add(w['a']['id'])
        seen={ids[0]};stack=[ids[0]]
        while stack:
            for b in graph[stack.pop()]-seen:seen.add(b);stack.append(b)
        assert set(ids)<=seen

COLORS=['#00789B','#8C3A8D','#3A8050','#C06B19']
def color(net):
    if net=='24V':return '#C36B16'
    if net=='3V3':return '#B07D00'
    if net=='GND':return '#344550'
    if net=='SDA':return '#19789B'
    if net=='SCL':return '#78629C'
    if net.startswith(('DI','DO')):return COLORS[(int(net[2])-1)%4]
    return '#A13070'

GX=95;GY=205;STEP=22;COLS=61;ROWS=37
def xy(c,r,bottom=False):return GX+((COLS-c) if bottom else (c-1))*STEP,GY+(r-1)*STEP
def board(s,bottom=False,body=True):
    s.rect(GX-20,GY-20,STEP*60+40,STEP*36+40,'#FAFBF8',BORDER,1,1)
    for c in range(1,COLS+1):
        x,_=xy(c,1,bottom);s.text(x,GY-30,f'{c:02}',10,MUTED,False,'middle')
    for r in range(1,ROWS+1):
        _,y=xy(1,r,bottom);s.text(GX-32,y+4,f'{r:02}',11,MUTED,False,'end')
        for c in range(1,COLS+1):
            x,y=xy(c,r,bottom);s.circle(x,y,1.5,'white','#D1D8D6',.7)
    for ref,part in parts.items():
        ps=list(part['pins'].values());coords=[xy(p['c'],p['r'],bottom) for p in ps]
        xs,ys=zip(*coords)
        if not bottom and body:
            if ref.startswith('U'):
                s.rect(min(xs)+9,min(ys)-8,max(xs)-min(xs)-18,max(ys)-min(ys)+16,'#E7EDF1',NAVY,1,3)
                s.text((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,ref,14,NAVY,True,'middle')
                s.circle((min(xs)+max(xs))/2,min(ys)-3,4,'white',NAVY,1)
            elif ref=='SW1':
                s.rect(min(xs)-10,min(ys)-12,max(xs)-min(xs)+20,max(ys)-min(ys)+24,'#F1E2E0','#9A5A57',1,3)
                for k in range(8):
                    x,y=xy(3+k,4.5);s.rect(x-6,y-12,12,24,'white',MUTED,.7,1);s.text(x,y-20,str(k+1),10,NAVY,True,'middle')
                s.text(max(xs)+25,min(ys)+20,'SW1: 8 Schalter',16,NAVY,True)
            elif ref.startswith(('LY','LR')):
                x=(min(xs)+max(xs))/2;y=(min(ys)+max(ys))/2
                s.circle(x,y,10,'#E7B63B' if ref.startswith('LY') else '#D95750',INK,.8)
                s.text(x-13 if ref.startswith('LY') else x+13,y+4,ref,11,NAVY,True,'end' if ref.startswith('LY') else 'start')
            elif ref.startswith('RN'):
                s.rect(min(xs)-6,min(ys)-8,12,max(ys)-min(ys)+16,'#607B89',NAVY,1,2)
                s.text(min(xs)-10,min(ys)-14,ref,12,NAVY,True,'middle')
            elif ref=='JIO':
                s.rect(min(xs)-8,min(ys)-8,max(xs)-min(xs)+16,max(ys)-min(ys)+16,'#D6E8EF',BLUE,1.3,1)
                s.text(min(xs)-12,min(ys)-15,'J_IO',14,BLUE,True)
            else:
                x1,y1=coords[0];x2,y2=coords[-1]
                s.line([(x1,y1),(x2,y2)],MUTED,1)
                fill='#E8D8B8' if ref.startswith('R') else ('#F5C9B6' if ref.startswith(('D','Z')) else '#C5DDD4')
                midy=(y1+y2)/2;midx=(x1+x2)/2
                if x1==x2:
                    s.rect(midx-5,min(y1,y2)+8,10,abs(y2-y1)-16,fill,MUTED,.7,1)
                    if ref.startswith('D'):s.text(midx,min(y1,y2)-10,ref,11,NAVY,True,'middle')
                    else:s.text(midx+9,midy+4,ref,11,NAVY,True)
                    if ref.startswith(('D','Z')):s.line([(midx-5,min(y1,y2)+13),(midx+5,min(y1,y2)+13)],INK,2)
                else:
                    s.rect(min(x1,x2)+4,midy-5,abs(x2-x1)-8,10,fill,MUTED,.7,1)
                    s.text(midx,midy-12,ref,11,NAVY,True,'middle')
        for p,(x,y) in zip(ps,coords):
            s.circle(x,y,3,'white',INK,.8)
            if not bottom and (ref.startswith('U') or ref=='JIO'):
                s.text(x-5 if p['c']==min(q['c'] for q in ps) else x+5,y+3,p['pin'],8,INK,False,'end' if p['c']==min(q['c'] for q in ps) else 'start')
        # Pin-1 / polarity anchors remain visible even in mirrored solder views.
        p=ps[0];x,y=xy(p['c'],p['r'],bottom);s.circle(x,y,5,'white',BLUE,1)

def heading(s,t,sub,num):
    s.text(35,47,t,29,NAVY,True);s.text(35,79,sub,17,MUTED)
    s.text(35,122,'Koordinate C = Spalte, R = Reihe. C01R01 ist das oberste linke Lötauge in der Bestückungsansicht.',17,INK)
    s.text(35,150,'61 x 37 genutzte Rasterpunkte, RM 2,54 mm. Alle übrigen Randlöcher bleiben frei. Keine Streifenrasterplatine verwenden.',16,MUTED)
    s.text(35,1109,'I/O-Lochraster V0.3 | 11.12.2026 | Konstruktionsplan, noch nicht aufgebaut oder elektrisch vermessen.',13,MUTED)
    s.text(1565,1109,f'Blatt {num}/8',13,MUTED,False,'end')

scenes=[]
s=Scene();heading(s,'Bestückungsplan - Blick auf die Bauteile','Platine: FR4 160 x 100 mm, z.B. Reichelt UP 832EP. Oben markieren: C01R01 und die Seite mit den acht Schaltern.',1)
board(s)
s.lines(65,1055,['U1: MCP23017 | U2/U3: LTV-847 | U4: ULN2803A | RN1: 8x10k | RN2: 8x100k | LY: gelb | LR: rot',
                  'K = Kathode / Ring bei Dioden. IC-Kerben und RN-Pin1 zeigen nach oben (R01). J_IO Pin1 ist C47R32.'],16,24)
scenes.append((s,'01_Bestueckung'))

groups=[('Versorgung und I2C',lambda w:w['net'] in ['GND','24V','3V3','SDA','SCL','RESET_N'],'02_Loetseite_Versorgung'),
        ('Eingänge 1 bis 4',lambda w:w['net'].startswith(tuple(f'DI{i}' for i in range(1,5))),'03_Loetseite_DI1_4'),
        ('Eingänge 5 bis 8',lambda w:w['net'].startswith(tuple(f'DI{i}' for i in range(5,9))),'04_Loetseite_DI5_8'),
        ('Ausgänge 1 bis 4',lambda w:w['net'].startswith(tuple(f'DO{i}' for i in range(1,5))),'05_Loetseite_DO1_4'),
        ('Ausgänge 5 bis 8',lambda w:w['net'].startswith(tuple(f'DO{i}' for i in range(5,9))),'06_Loetseite_DO5_8')]
for num,(name,select,fname) in enumerate(groups,2):
    s=Scene();heading(s,'Lötseite - '+name,'ECHTE UNTERSEITENANSICHT: Platine um die senkrechte Achse wenden. C61 ist links, C01 rechts; R01 bleibt oben.',num)
    board(s,True,False)
    selected=[w for w in wires if select(w)]
    label_boxes=[]
    pin_points=[xy(p['c'],p['r'],True) for p in pads.values()]
    for i,w in enumerate(selected):
        a,b=w['a'],w['b'];x1,y1=xy(a['c'],a['r'],True);x2,y2=xy(b['c'],b['r'],True)
        col=color(w['net']);s.line([(x1,y1),(x2,y2)],col,1.7 if w['kind']=='isoliert' else 4)
        s.circle(x1,y1,3.8,'white',col,1.2);s.circle(x2,y2,3.8,'white',col,1.2)
        mx,my=(x1+x2)/2,(y1+y2)/2
        # Long jumpers get their ID; short ties are unambiguously specified in the table.
        if abs(x2-x1)+abs(y2-y1)>90:
            tw=pdfmetrics.stringWidth(w['id'],'CustomerBold',9)
            for dx,dy in [(0,-3),(0,-15),(0,14),(18,-3),(-32,-3),(0,-27)]:
                tx,ty=mx+dx,my+dy;box=(tx-2,ty-10,tx+tw+2,ty+2)
                overlap=any(not(box[2]<b[0] or box[0]>b[2] or box[3]<b[1] or box[1]>b[3]) for b in label_boxes)
                hits_pin=any(box[0]-4<px<box[2]+4 and box[1]-4<py<box[3]+4 for px,py in pin_points)
                if not overlap and not hits_pin:
                    s.text(tx,ty,w['id'],9,col,True);label_boxes.append(box);break
    s.lines(65,1055,[f'{len(selected)} Verbindungen in diesem Blatt. Jeder Draht ist in der Lötverbindungsliste mit beiden Endpunkten angegeben.',
                      'Linien sind isolierte Drahtbrücken, keine Kupferbahnen. Kreuzungen haben keine Verbindung; nur angegebene Endpunkte löten.'],16,24)
    scenes.append((s,fname))

s=Scene();heading(s,'Steckverbinder J_IO und Anschlussvarianten','Der Stecker führt I2C mit 3,3-V-Pegeln und die getrennten Versorgungsanschlüsse. Kabellänge für den Tischversuch <=20 cm.',7)
s.parent(35,210,520,720,'J_IO - BLICK VON OBEN AUF DIE STIFTE')
labels={1:'+5 V Reserve: nicht benutzt',2:'GND',3:'SDA',4:'GND',5:'SCL',6:'GND',7:'+3,3 V für diese Karte',8:'GND',9:'+24 V, extern abgesichert',10:'GND / 24-V-Rückleiter'}
for k in range(5):
    y=320+k*105
    for pin,x in [(2*k+1,80),(2*k+2,310)]:
        s.circle(x,y,12,'white',BLUE,2);s.text(x,y+5,str(pin),15,BLUE,True,'middle')
        s.text(x+22,y+5,labels[pin],13,INK)
    s.text(80,y+31,f'C47R{32+k:02}',12,MUTED);s.text(310,y+31,f'C48R{32+k:02}',12,MUTED)
s.parent(600,210,965,720,'ZUR ZENTRALE ODER ZUM VORHANDENEN TEST-ESP32')
s.lines(625,295,['A: Neue Freenove-S3-Zentrale mit FNK0091','J3 -> GPIO7; J5 -> GPIO8; J7 -> 3V3_PER; GND -> zentrale Masse.',
                       'B: Vorhandener AZDelivery ESP32-WROOM-32 als I/O-Testcontroller','J3 -> GPIO21; J5 -> GPIO22; J7 -> Board3V3; GND -> BoardGND.',
                       'USB versorgt nur ESP32 und die 3,3-V-Logik. 24 V kommen separat an J9.',
                       'C: Freenove-S3-Einzeltest mit FNK0091','J3 -> S-Anschluss von GPIO7; J5 -> S-Anschluss von GPIO8;',
                       'J7 -> FNK +3V3-Ausgang; GND -> FNK GND. DC-Buchse bleibt frei.',
                       'S-Klemmen per Durchgangsmessung dem GPIO des gesteckten S3 zuordnen.',
                       'Nur eine der drei 3,3-V-Quellen verwenden; Regler nicht parallel schalten.',
                       '24 V niemals auf die FNK-S-Klemmen, DC-Buchse oder GPIOs legen.',
                       'J_IO ist kein direkt passender Stecker des Freenove-Breakouts:',
                       'ein 10-poliger Kabel-/Trägeradapter verbindet die aufgeführten Signale.'],18,43)
s.lines(55,1015,['Unterseitenansicht J_IO: gerade Pins links, ungerade rechts. Beim Kabel Gegenstecker durchmessen; keine Farbfolge voraussetzen.',
                  'Als Aufsteckkarte: gleiche 2x5-Belegung auf der Zentralen-Trägerplatine, codierte Führung und Abstandshalter vorsehen.'],17,30)
scenes.append((s,'07_JIO_Anschluss'))

# Genuine simple circuit symbols, rather than only rectangular functional blocks.
def resistor(s,x,y,label):
    s.line([(x,y),(x+18,y)],BLUE,2);s.rect(x+18,y-8,70,16,'white',BLUE,1.6,0);s.line([(x+88,y),(x+110,y)],BLUE,2);s.text(x+55,y-24,label,15,INK,False,'middle')
def diode(s,x,y,label,z=False,light=False):
    s.line([(x,y),(x+30,y)],BLUE,2)
    s.line([(x+30,y-12),(x+30,y+12),(x+58,y),(x+30,y-12)],BLUE,1.8)
    s.line([(x+58,y-13),(x+58,y+13)],BLUE,2)
    if z:s.line([(x+52,y-13),(x+58,y-13),(x+58,y+13),(x+64,y+13)],BLUE,2)
    if light:
        s.line([(x+45,y-18),(x+60,y-33)],ORANGE,1.7,arrow=True);s.line([(x+55,y-13),(x+70,y-28)],ORANGE,1.7,arrow=True)
    s.line([(x+58,y),(x+90,y)],BLUE,2);s.text(x+45,y+40,label,15,INK,False,'middle')
s=Scene();heading(s,'Kanalschaltungen und Signalrichtung','Die Eingangsstufe wird achtmal aufgebaut. Rote LEDs sind die einzigen Ausgangslasten dieses Bestückungsplans.',8)
s.parent(35,210,1530,365,'EINGANG DI1 - BEISPIEL')
s.text(65,365,'+24 V',19,ORANGE,True);s.line([(140,360),(170,360)],BLUE,2)
s.circle(170,360,3,'white',BLUE);s.circle(230,360,3,'white',BLUE);s.line([(173,360),(222,333)],BLUE,2);s.text(190,310,'SW1.1',16,INK)
s.line([(233,360),(280,360)],BLUE,2);resistor(s,280,360,'R1 1,2k / 1 W')
# Zener is reversed: cathode to the resistor, anode towards the yellow LED.
s.line([(390,360),(435,360)],BLUE,2)
s.line([(435,347),(435,373)],BLUE,2);s.line([(435,360),(465,347),(465,373),(435,360)],BLUE,1.8)
s.line([(429,347),(435,347),(435,373),(441,373)],BLUE,2);s.line([(465,360),(540,360)],BLUE,2)
s.text(450,400,'Z1 6,8 V: K links',15,INK,False,'middle')
diode(s,540,360,'LY1 gelb',light=True);s.line([(630,360),(710,360)],BLUE,2)
s.block(710,300,280,120,'U2 Optokoppler',['Anode1 / Kathode2','Kathode -> GND'])
s.line([(990,360),(1080,360)],BLUE,2,True)
s.block(1080,300,460,120,'U1 GPB0 / Pin1',['U2 Collector16 -> GPB0','Emitter15 -> GND; RN1: 10k nach 3,3 V'])
s.lines(65,490,['D1 (1N4148): Kathode an LY1-Anode, Anode an GND. Sie schützt beide LEDs des Eingangsstrompfades gegen Verpolung.',
                     '24-V-Eingang aktiv -> gelbe LED an -> GPB-Bit LOW. Die Firmware invertiert GPB für eine verständliche Anzeige.'],18,31)
s.parent(35,625,1530,355,'AUSGANG DO1 - BEISPIEL')
s.text(65,755,'+24 V',19,ORANGE,True);s.line([(140,750),(235,750)],BLUE,2)
resistor(s,235,750,'R9 4,7k / >=0,5 W');s.line([(345,750),(445,750)],BLUE,2)
diode(s,445,750,'LR1 rot',light=True);s.line([(535,750),(710,750)],BLUE,2)
s.block(710,690,280,120,'U4 ULN2803A',['OUT1 Pin18 -> LR1-K','Emitter Pin9 -> GND'])
s.block(1080,690,460,120,'U1 GPA0 / Pin21',['GPA0 -> U4 IN1 Pin1','RN2: 100k nach GND'])
s.line([(1080,750),(990,750)],BLUE,2,arrow=True)
s.lines(65,885,['U4 COM Pin10 -> +24 V. Bei GPA HIGH zieht der Transistor DO1 gegen GND, die rote LED leuchtet.',
                     'LED-Strom bei 24 V ca. 4,5 mA. Ausgänge des Versuchs insgesamt auf 50 mA je Kanal inklusive LED begrenzen.'],18,31)
scenes.append((s,'08_Schaltplan'))

c=canvas.Canvas(str(OUT/'IO_Bestueckung_Verdrahtung_A3.pdf'),pagesize=(1190.55,841.89))
for s,name in scenes:
    s.svg(OUT/(name+'.svg'));c.saveState();c.scale(1190.55/W,1190.55/W);s.pdf(c);c.restoreState();c.showPage()
c.save()

# Reuse the A4 report primitive without rerunning the earlier generator.
source=ast.parse((ROOT/'tools/build_esp32_bench.py').read_text(encoding='utf-8-sig').replace('ESP32-S3-Versuchsaufbau V0.1','I/O-Lochraster V0.3'))
ps=ParagraphStyle('normal',fontName='Customer',fontSize=9.4,leading=13,textColor=HexColor(INK),spaceAfter=7)
small=ParagraphStyle('small',parent=ps,fontSize=8,leading=10.4)
exec(compile(ast.Module(body=[x for x in source.body if isinstance(x,ast.ClassDef) and x.name=='Report'],type_ignores=[]),'Report','exec'))
r=Report(OUT/'IO_Loetliste_Aufbau_Pruefung.pdf')
r.new('I/O-Lochrasterkarte: Aufbau','V0.3 | 11.12.2026 | Gültig für die Koordinaten und Netze dieses Pakets')
r.p('Dieser Plan konkretisiert die bisherige 8/8-I/O-Karte. Es werden ein MCP23017, zwei LTV-847 und ein ULN2803A auf Lochraster aufgebaut. Acht Schalter in einer NT08-DIP-Bank simulieren 24-V-Eingänge; acht gelbe LEDs liegen im Eingangsstrompfad. Acht rote LEDs bilden die Ausgangstestlasten. Die logische Belegung und der 2x5-Stecker bleiben zum bisherigen Zentralenplan kompatibel.')
r.p('<b>Platine:</b> FR4, 160 x 100 mm, RM2,54, mindestens 61 x 37 einzelne Lötaugen, z.B. Reichelt UP832EP. Es werden 61 Spalten und 37 Reihen ab dem obersten linken regulären Lötauge der Bestückungsseite genutzt. Zusätzliche Randlöcher bleiben frei. Keine Leiterstreifen oder Dreiergruppen. Vor Aufbau jedes Lötauge auf unerwünschte Verbindung zum Nachbarn prüfen. Der Druck ist eine Orientierung, kein Bohrfilm; die Rasterkoordinaten sind verbindlich.')
r.p('<b>Ansichten:</b> Bestückungsseite C01 links / C61 rechts. Für die Lötseite um die senkrechte Achse wenden, obere Kante bleibt oben: C61 links / C01 rechts. Die Koordinaten heißen auf beiden Seiten gleich. Nicht ein zweites Mal spiegeln. C01R01 und J_IO-Pin1 mit Permanentmarker markieren. Keine Rasterlöcher durch Aufbohren für Befestigung verbrauchen; Platine in Randhaltern montieren.')
r.p('<b>Verdrahtung:</b> Drei gerade Busschienen auf der Lötseite: C56 = +3,3 V, C58 = +24 V, C60 = GND; jeweils R02 bis R36. Blankdraht ca.0,5-0,6 mm verwenden, sauber fixieren. Alle übrigen Verbindungen sind isolierte Punkt-zu-Punkt-Drahtbrücken. Drahtkreuzungen werden niemals verlötet. Nur die beiden in der Liste genannten Endpunkte eines Drahts verbinden. Keine langen Lötzinnraupen über unbenutzte Pads ziehen.')
r.p('Für Signalbrücken isolierten Draht etwa0,14 mm² bzw. AWG26 verwenden; Versorgung0,25 mm². An IC-Pads können bis zu drei Verbindungen zusammenkommen: Drahtenden außen an den gekürzten IC-Sockelanschluss anlöten, nicht mehrere dicke Drähte in ein 1-mm-Loch pressen. Brücken dürfen mit isolierten Bögen über bereits belegte Lötpunkte führen. Die gezeichnete Linie zeigt die Endpunkte, nicht eine zwingende Verlegehöhe.')
r.p('<b>Versorgung beim LED-Test:</b> J_IO Pin7 ausschließlich3,3 V, Pin9 nominal24 V aus abgesichertem SELV-Netzteil, GND gemeinsam. Für den LED-Test sind0,5-A-Sicherung im äußeren24-V-Abgang und zunächst250-mA-Strombegrenzung ausreichend. Pin1/+5 V bleibt auf dieser Karte unbenutzt. Niemals24 V in MCU- oder Breakout-Pins einspeisen. NT08-Schalter nur bei maximal24 V betreiben; die passive Eingangsstufe ist mit Reserve dimensioniert.')
r.p('Bauteilbezeichnungen dieses Plans: U1 = bisheriger I/O-Expander IC2, U2/U3 = bisher OP1/OP2, U4 = bisher Ausgangstreiber IC3. Adresse0x21 (A0 HIGH, A1/A2 LOW). RN1 und RN2 ersetzen je acht Einzelwiderstände; am gemeinsamen Pin1 ist jeweils ein Punkt aufgedruckt. Keine ungebussten Widerstandsnetzwerke einsetzen.')

r.new('Stecker und vorhandene Bauteile','Der vorhandene klassische ESP32 kann die Karte bereits unabhängig vom Notrufsystem prüfen.')
r.table(['J_IO-Pin','Signal','Loch'],[(str(i),labels[i],loc(pads[f'JIO.{i}'])) for i in range(1,11)],[70,320,125])
r.p('<b>Vorhanden B07Z83MF5W:</b> AZDelivery ESP32 Dev KitC V4 / ESP32-WROOM-32, kein ESP32-S3. Als I/O-Testcontroller geeignet: GPIO21 -> J3/SDA, GPIO22 -> J5/SCL, Board3V3 -> J7, BoardGND -> J2/4/6/8/10. 24Vminus ebenfalls an GND, +24 V an J9. USB versorgt ESP und Logik. Dadurch wird der vorhandene Controller sinnvoll genutzt; er ersetzt hier keine S3-Audio-Sprechstelle.')
r.p('<b>Vorhanden B0CD2512JV:</b> Freenove FNK0091. Nach Herstellerangabe nur zu Freenove-Pinbelegungen passend. AZDelivery-WROOM und Waveshare-Nano nicht direkt einstecken. Neue Festlegung: drei Freenove ESP32-S3-WROOM-Lite mit drei FNK0091, davon zwei Breakouts zusätzlich beschaffen. Für den Einzeltest S-Anschlüsse der tatsächlichen GPIO7/8 an J3/5 führen; FNK +3V3-Ausgang an J7, GND gemeinsam. Die DC-Buchse bleibt in dieser USB-Testvariante frei. FNK-GPIO-Status-LEDs ersetzen die 24-V-Kanal-LEDs nicht.')
r.p('J_IO wird über einen kurzen Kabeladapter mit dem Breakout verbunden; er passt nicht direkt in dessen MCU-Sockel. Die neue vollständige GPIO-Zuordnung steht in Freenove_Systemanschluss_V03.pdf. Im Zentralenbetrieb liefert der Traco-Regler3V3_PER an J7; im unabhängigen I/O-Einzeltest darf stattdessen der FNK+3V3-Ausgang verwendet werden. Diese Quellen niemals miteinander verbinden.')
r.p('<b>Optional B0D2NMCY7K:</b> Waveshare ESP32-S3-Touch-LCD-7. Als separates HMI sinnvoll, als direkter Ersatz der bisherigen Zentrale mit unverändertem GPIO-Plan ungeeignet: RGB-Display belegt zahlreiche Pins. Als HMI käme ein vierter Anwendungs-MCU und eine eigene Softwareverbindung hinzu. Für den hier festgelegten Drei-S3-Aufbau nicht in die Pflichtstückliste aufnehmen.')

posrows=[]
for ref,p in parts.items():
    ps0=list(p['pins'].values())
    coords='; '.join(f"{v['pin']}={loc(v)}" for v in ps0) if len(ps0)<=2 else f"Pin1={loc(ps0[0])}; siehe Pinliste"
    posrows.append((ref,p['type'],coords))
for start in range(0,len(posrows),23):
    r.new('Bestückungskoordinaten',f'Bauteile {start+1}-{min(start+23,len(posrows))}; A=Anode, K=Kathode, +/- bei Elko beachten')
    r.table(['Ref.','Bauteil','Lötaugen / Orientierung'],posrows[start:start+23],[48,183,284])

pinrows=[]
for ref in ['U1','U2','U3','U4','SW1','RN1','RN2','JIO']:
    pinrows.extend((ref+'.'+p['pin'],loc(p),p['net'] or 'NC - frei lassen') for p in parts[ref]['pins'].values())
for start in range(0,len(pinrows),25):
    r.new('IC- und Stecker-Pinliste','Alle Angaben beziehen sich auf das Bauteil von oben. Lötseite in den A3-Zeichnungen gespiegelt.')
    r.table(['Bauteil.Pin','Loch','Netz'],pinrows[start:start+25],[100,100,315])

for start in range(0,len(wires),30):
    r.new('Lötverbindungen',f'Jeder Eintrag ist genau eine Drahtbrücke. W{start+1:03} bis W{min(start+30,len(wires)):03}.')
    rows=[]
    for w in wires[start:start+30]:
        def ep(p):return p['id']+' / '+loc(p)
        rows.append((w['id'],w['net'],ep(w['a']),ep(w['b'])))
    r.table(['Draht','Netz','Von','Nach'],rows,[40,90,192,193])
    r.p('BUS_... bezeichnet einen Lötpunkt auf der zuvor eingebauten durchgehenden Busschiene. Nicht mit einem beliebigen Nachbarpad verbinden. Busschienen: +3V3 C56, +24V C58, GND C60, jeweils R02..R36. J_IO-Pin1/5V_RESERVE sowie die NC-Pins bleiben ohne Drahtbrücke.')

r.new('Aufbaufolge und erster Test','Elektrische Messungen folgen am realen Aufbau. Die beigefügte automatische Prüfung betrifft ausschließlich den Plan.')
for t in [
 '1. Raster und isolierte Lötaugen kontrollieren. C01R01, U-Kerben, RN-Pin1 und J_IO-Pin1 markieren. Sockel zuerst bestücken, ICs herauslassen. 28-poliger Sockel muss schmal (7,62 mm) sein.',
 '2. Alle Widerstände, Netzwerke, Dioden, LEDs und Kondensatoren nach Koordinaten bestücken. Bauteilkörper nicht direkt auf heißen Widerständen abstützen. LED- und Diodenpolung vor dem Löten mit Diodentest verifizieren.',
 '3. Busschienen W001 und die weiteren Busschienen zuerst aufbauen, danach jede nummerierte Verbindung abhaken. Die Busschienen liegen R02..R36 und dürfen sich nicht berühren; keine Kurzschlüsse an Überkreuzungen.',
 '4. Ohmmessung ohne Versorgung: kein Kurzschluss 24V-GND, 3V3-GND oder24V-3V3. J_IO9 nur am24V-Bus; J_IO7 nur am3V3-Bus. U1 Pin9 nach3V3, Pin10 nachGND, U4 Pin9 GND, Pin10 nach24V prüfen.',
 '5. Ohne ICs zunächst nur3,3 V einspeisen, alle Sockel-Powerpins messen. Dann24 V strombegrenzt anschließen: bei offenen SW1-Schaltern bleiben alle LEDs aus. Keine24 V dürfen an einem U1-Pin anliegen.',
 '6. Ausschalten, U1/U2/U3/U4 einsetzen. R18/R19 für den Einzeltest bestücken; bei bereits vorhandenen I2C-Pull-ups den Gesamtwert prüfen. I2C100 kHz verwenden; Adresse0x21 muss antworten.',
 '7. Nach Reset zuerst OLATA=0, dann IODIRA=0x00 (GPA-Ausgänge); IODIRB=0xFF (GPB-Eingänge). GPB-Eingänge besitzen externe10k-Pull-ups. SW1 alle offen: GPIOB=0xFF. Schalter1 EIN: gelbLY1 an und Bit0 wird0, also GPIOB=0xFE.',
 '8. OLATA=0x01: nur LR1 rot an; OLATA=0x80: nur LR8 an; OLATA=0xAA/0x55: abwechselnde LED-Muster. OLATA=0xFF: alle acht roten LEDs an. Danach0x00 schreiben und jeden Eingang einzeln prüfen.',
 '9. 24-V-Strom im LED-Test bei allen Kanälen messen: typ. ca.0,13 A bei24 V; Reserve bis ca.0,20 A bei der oberen Eingangs-Auslegungsgrenze. Widerstandstemperaturen prüfen. Bei Netzausfall/Reset muss der Startzustand wieder AUS sein.',
 '10. Danach erst an die Zentrale anschließen. Bei MCU-Absturz können bereits gesetzte MCP-Ausgänge anbleiben; das ist eine Grenze dieses LED-Versuchs. Für reale Lasten eine unabhängige Abschaltung vorsehen.'
]:r.p(t)
r.save()

data=dict(version='0.3',date='2026-12-11',board=dict(mm=[160,100],pitch_mm=2.54,used_grid=[61,37],origin='top-left regular hole, component view'),parts=parts,wires=wires,rails=rail_cols,checks=dict(component_pad_overlap=False,net_connectivity='passed',input_switches=8,leds=16,physical_test=False))
(OUT/'Netzliste_Positionen.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

css='body{font:15px/1.5 Arial;color:#203e52;max-width:1450px;margin:25px auto;padding:0 20px}a{color:#19789b}table{border-collapse:collapse;width:100%;margin-bottom:25px}th,td{padding:7px;border-bottom:1px solid #b8cbd5;text-align:left;vertical-align:top}th{background:#edf4f7}.note{background:#edf4f7;padding:15px}small{display:block;color:#586e7a}@media print{body{font-size:10px}tr{break-inside:avoid}input{display:none}}'
html=f'<!doctype html><html lang="de"><meta charset="utf-8"><title>I/O-Lötverbindungen</title><style>{css}</style><h1>I/O-Lochraster: Lötverbindungen</h1><p>V0.3 · 11.12.2026 · Koordinaten bleiben in der gespiegelten Lötseitenansicht unverändert.</p><p class="note">Alle Drahtbrücken isolieren; Kreuzungen nicht verbinden. Nur die angegebenen Endpunkte anlöten. Busschienen sind C56=3V3, C58=24V, C60=GND, jeweils R02 bis R36. Dies ist ein konstruktiv geprüfter Plan ohne physischen Aufbau.</p><p><a href="IO_Bestueckung_Verdrahtung_A3.pdf">A3-Zeichnungen</a> · <a href="IO_Loetliste_Aufbau_Pruefung.pdf">Aufbau, Positionen, Pinlisten und Prüfung</a></p>'
html+='<h2>Alle Bauteile</h2><table><tr><th>Ref.</th><th>Typ</th><th>Anschlüsse</th><th>Hinweis</th></tr>'
for ref,p in parts.items():html+='<tr><td>'+ref+'</td><td>'+escape(p['type'])+'</td><td>'+'<br>'.join(f"{v['pin']}: {loc(v)} = {escape(v['net'] or 'NC')}" for v in p['pins'].values())+'</td><td>'+escape(p['info'])+'</td></tr>'
html+='</table><h2>Drahtbrücken zum Abhaken</h2><table><tr><th>Fertig</th><th>ID</th><th>Netz</th><th>Von</th><th>Nach</th><th>Ausführung</th></tr>'
for w in wires:html+=f"<tr><td><input type='checkbox'></td><td>{w['id']}</td><td>{w['net']}</td><td>{w['a']['id']} / {loc(w['a'])}</td><td>{w['b']['id']} / {loc(w['b'])}</td><td>{w['kind']}</td></tr>"
html+='</table></html>';(OUT/'Loetverbindungen.html').write_text(html,encoding='utf-8')
print(json.dumps(dict(output=str(OUT),components=len(parts),pads=len(pads),wires=len(wires),a3_pages=len(scenes),a4_pages=r.page,netlist_checks='PASS'),ensure_ascii=False))
