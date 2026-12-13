"""Native KiCad single-sheet circuit drawings, with local orthogonal wiring.

Electrical input is the checked V01 KiCad netlist model. Geometry is separate
from that model; final native KiCad XML must match every component and pin.
"""
from pathlib import Path
import json, math, re, uuid, subprocess, shutil, heapq, itertools, collections, random
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-stromlauf-v02-20261212')
STAGE.mkdir(exist_ok=True,parents=True)
OUT=ROOT/'output/schaltplaene_stromlauf_v02'
MODEL=json.loads((ROOT/'output/schaltplaene_serie_v01/Schaltungsmodell_V01.json').read_text(encoding='utf-8'))
U=1.0  # drawing grid in mm; all electrical geometry on this grid
RAILS={'GND','GND_IN','PSE_GND','PD_GND','F_GND','CHASSIS','+3V3','+5V','+55V_PSE','F_3V3','F_5V','RAIL5','RAIL12','RAIL24','VBAT','M_1V8'}
TITLES={'Z':'Zentrale','S':'Sprechstelle','I':'8 DI / 8 DO','M':'LTE / VoLTE'}
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'notruf/stromlauf/v02/'+str(s)))
def q(s):return json.dumps(str(s),ensure_ascii=False)
def n(v):return f'{float(v):.5f}'.rstrip('0').rstrip('.') or '0'
def xy(x,y):return n(x*U)+' '+n(y*U)
def effects(size=1.4,just='',hide=False):return '(effects (font (size '+n(size)+' '+n(size)+'))'+(' (justify '+just+')' if just else '')+(' hide' if hide else '')+')'
def txt(s,x,y,size=1.4,just='left',tag=''):
    return '(text '+q(s)+' (at '+xy(x,y)+' 0) '+effects(size,just)+' (uuid '+uid(('t',s,x,y,tag))+'))'
def line(points,width=.2):
    return '(polyline (pts '+' '.join('(xy '+xy(x,y)+')' for x,y in points)+') (stroke (width '+n(width)+') (type default)) (fill (type none)))'
def circle(x,y,r,width=.2):return '(circle (center '+xy(x,y)+') (radius '+n(r*U)+') (stroke (width '+n(width)+') (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2,width=.2):return '(rectangle (start '+xy(x1,y1)+') (end '+xy(x2,y2)+') (stroke (width '+n(width)+') (type default)) (fill (type none)))'
def numbers(ref):return int(re.search(r'\d+',ref)[0]) if re.search(r'\d+',ref) else 0

def cells_for(b):
    """Functional circuit groups. Every input part must occur exactly once."""
    parts={p['ref']:p for s in MODEL[b]['sheets'] for p in s['parts']}
    cells=[]
    def take(title,refs):
        refs=refs.split() if isinstance(refs,str) else refs
        pp=[parts.pop(r) for r in refs if r in parts]
        if pp:cells.append(dict(title=title,parts=pp))
    def sheet(sid,title=None):
        s=next(s for s in MODEL[b]['sheets'] if s['id']==sid)
        take(title or s['title'],[p['ref'] for p in s['parts']])
    if b=='Z':
        take('24-V-Eingang, Schutz und isolierte 5-V-Versorgung','J1 F1 D1 D2 C1 C2 U1 C3 C4 C5')
        take('3,3-V-Abwaertswandler','U2 L3 C8 C9 C6 R3 R4')
        take('55-V-PSE-Versorgung / externes DIN-Modul','A2 J2 F2 C7 R1')
        take('Erweiterungsanschluesse / LTE, I/O und Anzeige','J3 J4 J5')
        take('USB-C-Konfiguration und ESD-Schutz','J100 U100 R100 R101 R102 R103 C100 R104 R105')
        take('Reset, Boot und externer Watchdog','R110 C110 SW110 R111 SW111 U11 JP11 C114')
        sheet('Z02','ESP32-S3 / SPI, I2C, PCM und Steuerung')
        take('RJ45-Ethernet / WIZ850io-Modul','A20 C200 C201 C202 R200')
        take('microSD / SPI','J20 C203 C204')
        take('RTC und Pufferbatterie','U20 BT20 C205')
        sheet('Z03','I2C-Portexpander / Modemsteuerung')
        take('ADIN2111 / Quarz, Konfiguration und SPI','U30 Y30 C300 C301 R300 R301 R302 R303 R304 U31 C340')
        sheet('Z04','ADIN2111 / Versorgung und Entkopplung')
        sheet('Z05')
        sheet('Z06')
        for sid,base in [('Z07',540),('Z08',580)]:
            take('SPE-Port '+('1' if base==540 else '2')+' / CMC, DMI und Datenuebertrager',[f'{r}{i}' for r,i in [('L',base),('L',base+1),('T',base),('R',base),('R',base+1),('C',base),('C',base+1),('R',base+2),('R',base+3)]])
            sheet(sid,'SPE-Port '+('1' if base==540 else '2')+' / Snubber und SCCP-TX/RX')
    elif b=='S':
        sheet('S01')
        take('USB-C-Konfiguration und ESD-Schutz','J100 U100 R100 R101 R102 R103 C100 R104 R105')
        take('Reset und Boot','R110 C110 SW110 R111 SW111')
        sheet('S02')
        take('ADIN1110 / Quarz, SPI und Konfiguration','U20 Y20 C200 C201 R200 R201 R202 R203 R204')
        sheet('S03','ADIN1110 / Versorgung und Entkopplung')
        take('I2S-Mikrofon','U30 C300 R300')
        take('I2S-Verstaerker und Lautsprecher','U31 R301 R302 C301 C302 C303 J30')
        sheet('S04','Notruftaster und LED-Anzeigen')
        sheet('S05')
        sheet('S06')
    elif b=='M':
        take('Steckverbinder zur Zentrale und Messpunkte','J1 R1 TP1')
        take('3,8-V-Modemversorgung / Lastspruenge','U1 C1 C2 C3 L1 R2 R3 C4 C5 C6 C7')
        take('PWRKEY und RESET / Open Drain','Q1 R11 Q2 R12')
        take('UART / 3,3 V <-> 1,8 V','U10 C20 C22')
        take('PCM-Audio / 3,3 V <-> 1,8 V','U11 C21 C23')
        sheet('M02','Pegelwandler-Freigabe und Modemstatus')
        take('SIM-Karte / Serienwiderstaende und ESD','J20 R30 R31 R32 C30 D30 D31 D32')
        take('HF-Anschluesse und USB-Service','J21 J22 J23')
        sheet('M03','SIM7600E-H / VoLTE, UART und PCM')
    else:
        take('Feldversorgung / 5 V, 12 V und 24 V','J2 F1 F2 F3 C1 C2 C3 D4 U1 C4 C5')
        take('Host-Schnittstelle und galvanische SPI-Trennung','J1 U2 U3 C10 C11 C12 R1 R2')
        sheet('I01','Power-on-Reset und Heartbeat-Pegel')
        take('SPI-Portexpander / DI1...8 und DO1...8','U10 C100 R100')
        take('SPI-Portexpander / Fehlerdiagnose','U11 C101')
        take('Hardware-Watchdog / retriggerbares Monoflop','U12 R101 C102 C103')
        take('Ausgangsfreigabe DO1...4','U13 C104 R111 R112 R113 R114')
        sheet('I02','Ausgangsfreigabe DO5...8')
        for ch in range(1,9):
            base=200+ch*20
            take(f'DI{ch} / 5...30 V, isoliert, LED',[f'J{20+ch}',f'U{base}',f'U{base+1}',f'Q{base}']+[f'R{base+i}' for i in range(6)]+[f'D{base+i}' for i in range(4)]+[f'C{base}'])
        for ch in range(1,9):
            base=500+ch*20
            take(f'DO{ch} / einzeln 5 / 12 / 24 V, High Side',[f'SW{ch}',f'F{10+ch}',f'U{base}',f'J{40+ch}']+[f'C{base+i}' for i in range(3)]+[f'R{base+i}' for i in range(4)]+[f'D{base+i}' for i in range(3)])
    assert not parts,(b,'unassigned',list(parts))
    return cells

def symbol(p):
    """Correct terminal numbers, conventional IEC component graphics."""
    kind=p['kind'];pins=p['pins'];value=p['value'];ref=p['ref'];draw=[];pp=[]
    name=p['_id'];simple=kind in ['R','C','F','L','D','TVS','LED','SW','Y'] and len(pins)==2
    def pin(src,x,y,angle,length=3,shown=True):
        pp.append(dict(**src,x=x,y=-y,angle=angle,length=length,shown=shown))
    def pl(points,w=.2):draw.append(line([(x,-y) for x,y in points],w))
    def ci(x,y,r):draw.append(circle(x,-y,r))
    if simple:
        pin(pins[0],-6,0,0,3);pin(pins[1],6,0,180,3)
        if kind in ['R','F']:
            draw.append(rect(-3,-1,3,1))
            if kind=='F':pl([(-3,0),(3,0)])
        elif kind=='C':
            pl([(-3,0),(-.7,0)]);pl([(.7,0),(3,0)])
            pl([(-.7,-2),(-.7,2)],.35);pl([(.7,-2),(.7,2)],.35)
        elif kind=='L':
            # A coil, rather than the previous rectangular placeholder.
            pts=[(-3,0)]
            for i in range(4):
                for j in range(9):
                    a=math.pi*j/8;pts.append((-3+i*1.5+.75*(1-math.cos(a)),-1.3*math.sin(a)))
            pl(pts)
        elif kind=='Y':
            draw.append(rect(-1.5,-2,1.5,2));pl([(-2.2,-2.5),(-2.2,2.5)]);pl([(2.2,-2.5),(2.2,2.5)]);pl([(-3,0),(-2.2,0)]);pl([(2.2,0),(3,0)])
        elif kind=='SW':
            ci(-3,0,.35);ci(3,0,.35);pl([(-2.7,-.2),(2,-2)])
        else:
            # Anode and cathode follow named terminals, never assumed pad order.
            aa=next(i for i,t in enumerate(pins) if t['name']=='A') if any(t['name']=='A' for t in pins) else 0
            sx=1 if aa==0 else -1
            pl([(sx*-3,0),(sx*-1.5,0)]);pl([(sx*-1.5,-1.8),(sx*1.5,0),(sx*-1.5,1.8),(sx*-1.5,-1.8)])
            pl([(sx*1.5,-1.8),(sx*1.5,1.8)]);pl([(sx*1.5,0),(sx*3,0)])
            if kind=='LED':
                for a in [0,1.7]:pl([(-.7+a,-2.6),(.6+a,-4)]);pl([(.6+a,-4),(.6+a,-3.3)]);pl([(.6+a,-4),(-.1+a,-4)])
            if kind=='TVS' or 'BZT' in value:
                pl([(sx*1.5,-1.8),(sx*.7,-2.3)]);pl([(sx*1.5,1.8),(sx*2.3,2.3)])
        bw=max(18,math.ceil(len(value)*.55/U));bh=14
        body=(-3,-4 if kind=='LED' else -2.5,3,2.5)
        fields=[(0,-8),(0,-5.5)]
    elif ref.startswith('Q') and set(t['name'] for t in pins)>={'B','E','C'}:
        # BJT: emitter arrow points in for PNP, out for NPN.
        base=next(t for t in pins if t['name']=='B');em=next(t for t in pins if t['name']=='E');col=next(t for t in pins if t['name']=='C')
        pin(base,-7,0,0,3);pin(col,4,-6,270,2);pin(em,4,6,90,2)
        pl([(-4,0),(-1,0)]);pl([(-1,-3),(-1,3)],.4);pl([(-1,-2),(4,-4)]);pl([(-1,2),(4,4)])
        if '857' in value:pl([(2.2,2.4),(.8,2.72),(1.6,3.8)])
        else:pl([(2.0,4.0),(3.6,3.84),(2.8,2.5)])
        ci(1,0,5)
        bw=max(22,math.ceil(len(value)*.56/U));bh=22;body=(-5,-5,6,5);fields=[(0,-11),(0,-8.5)]
    elif ref.startswith('Q') and {'G','S','D'}<=set(t['name'] for t in pins):
        gate=next(t for t in pins if t['name']=='G');drain=next(t for t in pins if t['name']=='D');sources=[t for t in pins if t['name']=='S']
        pin(gate,-7,0,0,3);pin(drain,4,-6,270,2)
        for i,t in enumerate(sources):pin(t,4,6,90,2,shown=i==0)
        pl([(-4,0),(-2,0)]);pl([(-2,-3),(-2,3)])
        for ya,yz in [(-3,-1.7),(-.65,.65),(1.7,3)]:pl([(0,ya),(0,yz)],.4)
        pl([(0,-2),(4,-2),(4,-4)]);pl([(0,2),(4,2),(4,4)])
        # Body diode and substrate connection, NMOS.
        pl([(4,-2),(7,-2),(7,2),(4,2)]);pl([(6,1),(8,1),(7,-1),(6,1)]);pl([(6,-1),(8,-1)])
        bw=max(24,math.ceil(len(value)*.56/U));bh=22;body=(-5,-5,8,5);fields=[(0,-11),(0,-8.5)]
    elif len(pins)==4 and (ref.startswith('T') or any('DOT' in t['name'] for t in pins)):
        # Separate coupled windings, with dot polarity taken from pin names.
        if ref.startswith('T'):
            pairs=[[t for t in pins if t['name'].startswith('P_')],[t for t in pins if t['name'].startswith('S_')]]
            if not all(pairs):pairs=[pins[:2],pins[2:]]
        elif any(t['name'].startswith('A_') for t in pins):pairs=[[t for t in pins if t['name'].startswith('A_')],[t for t in pins if t['name'].startswith('B_')]]
        else:pairs=[[t for t in pins if t['name'].startswith('W1_')],[t for t in pins if t['name'].startswith('W2_')]]
        for side,pa in enumerate(pairs):
            x=-4 if side==0 else 4;ex=-9 if side==0 else 9
            for i,t in enumerate(pa):pin(t,ex,-5 if i==0 else 5,0 if side==0 else 180,5)
            pts=[(x,-5)]
            for j in range(33):
                yy=-5+j*10/32;xx=x+(1 if side==0 else -1)*1.5*abs(math.sin((yy+5)*math.pi/2.5));pts.append((xx,yy))
            pl(pts)
            dot=next(i for i,t in enumerate(pa) if 'DOT' in t['name']);ci(x+(-1.7 if side==0 else 1.7),-4.3 if dot==0 else 4.3,.45)
        pl([(-.6,-5.5),(-.6,5.5)]);pl([(.6,-5.5),(.6,5.5)])
        bw=max(26,math.ceil(len(value)*.55/U));bh=22;body=(-6,-6,6,6);fields=[(0,-11),(0,-8.5)]
    elif p['kind']=='SELECT':
        for i,t in enumerate(pins[:3]):pin(t,-8,(i-1)*4,0,3);ci(-5,(i-1)*4,.4)
        pin(pins[3],8,0,180,3);ci(5,0,.4);pl([(4.7,0),(-4.3,-3.8)])
        for i,t in enumerate(pins[:3]):draw.append('(text '+q(t['name'])+' (at '+xy(-2,-(i-1)*4)+' 0) '+effects(1.)+')')
        bw=30;bh=22;body=(-5.5,-5,5.5,5);fields=[(0,-11),(0,-8.5)]
    elif ref.startswith('BT'):
        pin(pins[0],-6,0,0,3);pin(pins[1],6,0,180,3)
        pl([(-3,0),(-1,0)]);pl([(1,0),(3,0)]);pl([(-1,-3),(-1,3)],.35);pl([(1,-1.6),(1,1.6)],.5)
        draw.append('(text "+" (at '+xy(-2,4.2)+' 0) '+effects(1.5)+')')
        bw=25;bh=17;body=(-3,-4,3,4);fields=[(0,-9),(0,-6.5)]
    elif re.match(r'SN74LVC1G(125|17)',value):
        # Standard buffer / Schmitt-trigger symbol with explicit supply pins.
        positions={'A':(-8,0,0),'Y':(8,0,180),'GND':(0,8,90),'VCC':(0,-8,270),'OE_N':(-3,-8,270),'NC':(-8,6,0)}
        for t in pins:
            xx,yy,aa=positions[t['name']];pin(t,xx,yy,aa,3)
        pl([(-5,-4),(5,0),(-5,4),(-5,-4)])
        if '125' in value:ci(-3,-5,.55)
        else:pl([(-2,-1),(0,-1),(0,1),(2,1)])
        bw=max(26,math.ceil(len(value)*.55/U));bh=26;body=(-5,-5,5,5);fields=[(0,-22),(0,-19.5)]
    elif value.startswith('ISO7762'):
        # Host domain on the left, field domain on the right: four forward
        # channels A...D and two reverse channels E/F, with separate supplies.
        byname={t['name']:t for t in pins}
        for side,names in [(-1,['INA','INB','INC','IND','OUTE','OUTF']),(1,['OUTA','OUTB','OUTC','OUTD','INE','INF'])]:
            for j,nn in enumerate(names):pin(byname[nn],side*17,-5+j*2,0 if side<0 else 180,3)
        for nn,xx,yy,aa in [('VCC1',-8,-12,270),('VCC2',8,-12,270),('GND1',-8,12,90),('GND2',8,12,90)]:pin(byname[nn],xx,yy,aa,4)
        draw.append(rect(-14,8,14,-8))
        for yy in range(-8,8,3):pl([(0,yy),(0,yy+1)])
        for j in range(6):
            yy=-5+j*2;sgn=1 if j<4 else -1
            pl([(-3,yy),(3,yy)]);pl([(sgn*3,yy),(sgn*1.7,yy-.7)]);pl([(sgn*3,yy),(sgn*1.7,yy+.7)])
        bw=44;bh=45;body=(-14,-8,14,8);fields=[(0,-25),(0,-22.5)]
    else:
        # ICs use functional pin arrangement; connectors use a pin row.
        grounds=[];supplies=[];left=[];right=[]
        for t in pins:
            nn=t['name']
            if re.match(r'^(GND|VSS|EP/GND|CGND|PAD)',nn) and t['net'] in RAILS:grounds.append(t)
            elif re.match(r'^(VCC|VDD|3V3|DVCC|AVDD|VBAT)',nn) and t['net'] in RAILS:supplies.append(t)
            elif kind=='J' or ref.startswith('TP'):left.append(t)
            elif re.match(r'^(Y$|[1-4]Y$|VO$|OUT|Q[12]|SO$|SDO|RXD|TXD|GP[AB]|DO|PCM_OUT|UART_TX|INT|FAULT)',nn):right.append(t)
            else:left.append(t)
        # Balance general ICs while preserving each side's functional order.
        if kind!='J' and not ref.startswith('TP'):
            while len(left)>len(right)+4:right.insert(0,left.pop())
            while len(right)>len(left)+4:left.append(right.pop(0))
        half=10 if kind!='J' else 8
        if any(len(t['name'])>15 for t in pins):half=16
        elif any(len(t['name'])>10 for t in pins):half=13
        rows=max(len(left),len(right),3);top=-math.ceil(rows/2)*2;bottom=top+(rows-1)*2
        groups=[]
        for tt in [supplies,grounds]:
            dd=collections.OrderedDict()
            for t in tt:dd.setdefault((t['name'],t['net']),[]).append(t)
            groups.append(list(dd.values()))
        half=max(half,math.ceil(max(len(g) for g in groups)*2.5))
        for ts,x,ang in [(left,-half-3,0),(right,half+3,180)]:
            for i,t in enumerate(ts):
                yy=top+1+i*4 if 'SN74LVC08' in value and ts is right else top+i*2
                pin(t,x,yy,ang)
        for group,yy,ang in [(groups[0],top-7,270),(groups[1],bottom+7,90)]:
            for j,tt in enumerate(group):
                xx=(j-(len(group)-1)/2)*6
                for k,t in enumerate(tt):pin(t,xx,yy,ang,3,shown=k==0)
        draw.append(rect(-half,-(top-4),half,-(bottom+4)))
        if value.startswith('H11L1'):
            # Optocoupler LED, optical arrows, isolation barrier and Schmitt block.
            cy=top+1;cx=-half+3.5;outy=next(-t['y'] for t in pp if t['name']=='VO')
            pl([(cx-1.2,cy-.8),(cx+1.2,cy-.8),(cx,cy+.8),(cx-1.2,cy-.8)]);pl([(cx-1.2,cy+.8),(cx+1.2,cy+.8)])
            pl([(-half,top),(cx,top),(cx,cy-.8)]);pl([(-half,top+2),(cx,top+2),(cx,cy+.8)])
            for delta in [0,1.5]:pl([(-3,cy+delta),(1,cy+delta-1.4)]);pl([(-.3,cy+delta-1.6),(1,cy+delta-1.4),(.1,cy+delta-.4)])
            for yy in range(int(top),int(bottom)+2,3):pl([(1,yy),(1,yy+1)])
            draw.append(rect(4,-outy+2,half-2,-outy-2));pl([(half-2,outy),(half,outy)])
            pl([(5,outy-1),(6.5,outy-1),(6.5,outy+1),(7.5,outy+1)])
        elif value.startswith('ISO7762'):
            for yy in range(int(top)-2,int(bottom)+3,3):pl([(0,yy),(0,yy+1)])
            for yy in [top+3,top+9,top+15]:pl([(-4,yy),(4,yy)]);pl([(4,yy),(2,yy-1)]);pl([(4,yy),(2,yy+1)])
        elif 'SN74LVC08' in value:
            for j in range(4):
                cy=top+1+j*4
                draw.append(rect(-4,-cy+2,4,-cy-2));draw.append('(text "&" (at '+xy(0,-cy)+' 0) '+effects(1.8)+')')
                pl([(-half,cy-1),(-4,cy-1)]);pl([(-half,cy+1),(-4,cy+1)]);pl([(4,cy),(half,cy)])
        elif 'LM334' in value:
            ci(0,0,3.5);pl([(0,-2),(0,2)]);pl([(0,2),(-1,1)]);pl([(0,2),(1,1)])
        elif re.match(r'SN74LVC1G(125|17)',value):
            pl([(-5,-4),(5,0),(-5,4),(-5,-4)])
            if '17' in value:pl([(-2,-1),(0,-1),(0,1),(2,1)])
        if kind=='J':
            for t in pp:ci(t['x']+3 if t['x']<0 else t['x']-3,-t['y'],.45)
        bw=half*2+16;bh=(bottom-top)+30
        body=(-half,top-4,half,bottom+4);fields=[(0,top-23),(0,top-20.5)]
    # A full symbol is embedded per actual component, with no external library dependency.
    sidefields=ref.startswith('Q') and len(pins)>=3
    p['_sidefields']=sidefields
    if sidefields:fields=[(12,-2.5),(12,0)]
    ground0=bool(pins[0]['net'] in RAILS and 'GND' in pins[0]['net'])
    ground1=bool(pins[1]['net'] in RAILS and 'GND' in pins[1]['net']) if len(pins)>1 else False
    vertical=simple and kind in ['C','R','LED','TVS','D'] and (ground1 or (kind=='C' and pins[1]['net'] in RAILS) or (kind in ['TVS','D'] and ground0))
    p['_vertical']=bool(vertical)
    if vertical:
        # Shunt components are conventionally vertical, with their value beside
        # the symbol. This also makes capacitor banks actual parallel circuits.
        def turn(match):
            a,b=map(float,match.group(2,3));return '('+match.group(1)+' '+(n(-b)+' '+n(a) if ground0 else n(b)+' '+n(-a))+')'
        draw=[re.sub(r'\((xy|start|end|center) (-?[0-9.]+) (-?[0-9.]+)\)',turn,g) for g in draw]
        for t in pp:
            t['x'],t['y']=(-t['y'],t['x']) if ground0 else (t['y'],-t['x'])
            t['angle']=(t['angle']+(90 if ground0 else 270))%360
        x1,y1,x2,y2=body;body=(-y2,x1,-y1,x2)
        fields=[(5,-2.5),(5,0)]
        bw=max(18,math.ceil(len(value)*.7/U)+8)
    symbols=['(symbol '+q('NotrufV02:'+name), '(pin_names (offset 0.508))', '(in_bom yes) (on_board yes)',
             '(property "Reference" '+q(re.sub(r'\d.*','',ref))+' (at 0 0 0) '+effects(1.5)+')',
             '(property "Value" '+q(value)+' (at 0 0 0) '+effects(1.3)+')',
             '(symbol '+q(name+'_0_1')]+draw+[')','(symbol '+q(name+'_1_1')]
    if simple:symbols.insert(1,'(pin_names hide) (pin_numbers hide)')
    elif (len(pins)==4 and (ref.startswith('T') or any('DOT' in t['name'] for t in pins))) or re.match(r'SN74LVC1G(125|17)',value) or value.startswith('H11L1') or kind=='SELECT' or (kind=='J' and all(t['name'].startswith('PIN') for t in pins)):
        symbols[1]='(pin_names hide)'
    for t in pp:
        nm='~' if simple else t['name']
        symbols.append('(pin passive line (at '+xy(t['x'],t['y'])+' '+str(t['angle'])+') (length '+n(t['length']*U)+')'+(' hide' if not t['shown'] else '')+' (name '+q(nm)+' '+effects(1.1)+') (number '+q(t['num'])+' '+effects(.95)+'))')
    symbols+=['))']
    # Conservative placement envelope (fields above, supply symbols at top/bottom).
    xs=[t['x'] for t in pp]+[body[0],body[2],-bw/2,bw/2]
    if vertical:xs+=[5+math.ceil(len(value)*.7/U)]
    if sidefields:xs+=[12+math.ceil(len(value)*.7/U)]
    ys=[-t['y'] for t in pp]+[body[1],body[3],fields[0][1]-2,fields[1][1]+2]
    xmin=math.floor(min(xs))-2;xmax=math.ceil(max(xs))+2
    ymin=math.floor(min(ys))-4;ymax=math.ceil(max(ys))+6
    p['_sym']='\n'.join(symbols);p['_pins']=pp;p['_body']=body;p['_fields']=fields
    p['_box']=(xmin,ymin,xmax,ymax);p['_simple']=simple
    return p

def prepare():
    data={}
    for b in ['Z','S','I','M']:
        cells=cells_for(b)
        for j,c in enumerate(cells):
            c['id']=f'{b}_{j:02d}'
            for p in c['parts']:p['_id']=b+'_'+p['ref'];symbol(p)
            lines=['digraph G { graph [rankdir=LR, nodesep=0.28, ranksep=0.38, margin=0, pad=0]; node [shape=box, fixedsize=true, label=""]; edge [arrowhead=none];']
            for p in c['parts']:
                x1,y1,x2,y2=p['_box'];w=(x2-x1)*U/25.4;h=(y2-y1)*U/25.4
                lines.append(q(p['ref'])+f' [width={w},height={h}];')
            nets=collections.defaultdict(list)
            for p in c['parts']:
                for t in p['pins']:
                    if t['net'] and t['net'] not in RAILS and p['ref'] not in nets[t['net']]:nets[t['net']].append(p['ref'])
            seen=set()
            for net,refs in nets.items():
                for a,z in zip(refs,refs[1:]):
                    edge=tuple(sorted([a,z]))
                    if edge not in seen:lines.append(q(a)+' -> '+q(z)+';');seen.add(edge)
            lines.append('}')
            (STAGE/(c['id']+'.dot')).write_text('\n'.join(lines),encoding='utf-8')
        data[b]=cells
    (STAGE/'cells.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    run="for f in /work/*.dot; do dot -Tjson \"$f\" -o \"${f%.dot}.layout.json\" || exit 1; done"
    result=subprocess.run(['docker','run','--rm','--mount',f'type=bind,source={STAGE},target=/work','dtco-k3-kicad:20261102','sh','-c',run],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    print('Prepared',sum(len(v) for v in data.values()),'functional groups',flush=True)

def placement(c):
    d=json.loads((STAGE/(c['id']+'.layout.json')).read_text(encoding='utf-8'))
    ptu=U*72/25.4
    height=float(d['bb'].split(',')[3])/ptu
    objects={o['name']:o for o in d['objects'] if 'pos' in o}
    for p in c['parts']:
        xx,yy=map(float,objects[p['ref']]['pos'].split(','));x1,y1,x2,y2=p['_box']
        p['_at']=[round(xx/ptu-(x1+x2)/2)+24,round(height-yy/ptu-(y1+y2)/2)+24]
    # Disconnected bypass capacitors are placed as a bank, not a long column.
    wired_refs=set()
    nets=collections.defaultdict(set)
    for p in c['parts']:
        for t in p['pins']:
            if t['net'] and t['net'] not in RAILS:nets[t['net']].add(p['ref'])
    for refs in nets.values():
        if len(refs)>1:wired_refs|=refs
    isolated=[p for p in c['parts'] if p['ref'] not in wired_refs]
    core=[p for p in c['parts'] if p['ref'] in wired_refs]
    if isolated and core:
        # Place connected part arrangement first; bank below with a compact shelf.
        minx=min(p['_at'][0]+p['_box'][0] for p in core)
        miny=min(p['_at'][1]+p['_box'][1] for p in core)
        for p in core:p['_at'][0]+=24-minx;p['_at'][1]+=24-miny
        maxx=max(p['_at'][0]+p['_box'][2] for p in core)
        maxy=max(p['_at'][1]+p['_box'][3] for p in core)
        bankw=max(maxx-24,100);cx=24;cy=maxy+14;rowh=0
        for p in isolated:
            x1,y1,x2,y2=p['_box'];w=x2-x1+10;h=y2-y1+10
            if cx+w>24+bankw and cx>24:cx=24;cy+=rowh;rowh=0
            p['_at']=[cx-x1,cy-y1];cx+=w;rowh=max(rowh,h)
    elif isolated and not core:
        cx=24;cy=24;rowh=0
        for p in isolated:
            x1,y1,x2,y2=p['_box'];w=x2-x1+10;h=y2-y1+10
            if cx+w>210 and cx>24:cx=24;cy+=rowh;rowh=0
            p['_at']=[cx-x1,cy-y1];cx+=w;rowh=max(rowh,h)
    # A predictable repeated-channel layout is easier to service than auto layout.
    if c['id'].startswith('I_') and c['title'].startswith('DI'):
        ch=int(re.match(r'DI(\d+)',c['title'])[1]);base=200+ch*20
        pos={f'J{20+ch}':(35,42),f'R{base}':(65,30),f'D{base}':(100,30),f'D{base+1}':(100,70),
             f'U{base}':(145,42),f'R{base+1}':(145,85),f'D{base+2}':(185,85),
             f'U{base+1}':(205,42),f'C{base}':(205,105),f'R{base+2}':(260,30),
             f'R{base+3}':(245,65),f'R{base+4}':(280,95),f'Q{base}':(285,57),
             f'D{base+3}':(320,35),f'R{base+5}':(320,85)}
        for p in c['parts']:p['_at']=[round(x*.6) for x in pos[p['ref']]]
    elif c['id'].startswith('I_') and c['title'].startswith('DO'):
        ch=int(re.match(r'DO(\d+)',c['title'])[1]);base=500+ch*20
        pos={f'SW{ch}':(30,30),f'F{10+ch}':(65,30),f'D{base}':(100,30),
             f'U{base}':(150,55),f'C{base}':(100,75),f'C{base+1}':(100,110),
             f'R{base}':(30,85),f'R{base+1}':(150,110),f'C{base+2}':(190,110),
             f'R{base+2}':(190,20),f'D{base+1}':(230,85),f'R{base+3}':(230,30),
             f'D{base+2}':(270,30),f'J{40+ch}':(300,120)}
        for p in c['parts']:p['_at']=[round(x*.7) for x in pos[p['ref']]]
    # Normalize and leave routing channels around the group.
    minx=min(p['_at'][0]+p['_box'][0] for p in c['parts']);miny=min(p['_at'][1]+p['_box'][1] for p in c['parts'])
    for p in c['parts']:p['_at'][0]+=22-minx;p['_at'][1]+=24-miny
    c['w']=math.ceil(max(p['_at'][0]+p['_box'][2] for p in c['parts']))+15
    c['h']=math.ceil(max(p['_at'][1]+p['_box'][3] for p in c['parts']))+15

DIR=[(1,0),(0,1),(-1,0),(0,-1)]
ANGLE_DIR={0:2,90:1,180:0,270:3}
def edge(a,b):return tuple(sorted([a,b]))
class Router:
    def __init__(self,c):
        self.c=c;self.block=set();self.reserved={};self.used=collections.defaultdict(dict);self.edges=collections.defaultdict(set)
        self.terminals=collections.defaultdict(list);self.powers=[];self.nc=[];self.stubs=[];self.capbanks=collections.defaultdict(list);self.groundbanks=collections.defaultdict(list)
        for p in c['parts']:
            x,y=p['_at'];bx1,by1,bx2,by2=p['_body']
            for xx in range(math.floor(x+bx1)-1,math.ceil(x+bx2)+2):
                for yy in range(math.floor(y+by1)-1,math.ceil(y+by2)+2):self.block.add((xx,yy))
            # Reference and value fields are routing obstacles too.
            for field,(fx,fy),size in zip([p['ref'],p['value']],p['_fields'],[1.5,1.3]):
                hw=math.ceil(len(field)*size*.30/U)+1
                sided=p.get('_vertical') or p.get('_sidefields')
                low=round(x+fx)-(0 if sided else hw)
                high=round(x+fx)+(2*hw if sided else hw)
                for xx in range(low,high+1):
                    for yy in range(math.floor(y+fy)-1,math.ceil(y+fy)+2):self.block.add((xx,yy))
            for t in p['_pins']:
                pt=(round(x+t['x']),round(y-t['y']));net=t['net'];di=ANGLE_DIR[t['angle']];dx,dy=DIR[di]
                self.reserved[pt]=net or '!NC'
                if net is None:self.nc.append(pt);continue
                # Short lead to the routing channel, always outside the symbol.
                end=(pt[0]+dx*4,pt[1]+dy*4)
                if net in RAILS:
                    if p['kind']=='C' and p['_vertical'] and all(z['net'] in RAILS for z in p['pins']):self.capbanks[(net,di,end[1])].append((pt,end,di,net))
                    elif 'GND' in net and di==1:self.groundbanks[(p['ref'],net)].append((pt,end,di,net))
                    else:self.powers.append((pt,end,di,net))
                    self.add_path(net,[pt,end])
                else:
                    self.add_path(net,[pt,end]);self.terminals[net].append(end)
                    self.stubs.append((net,pt,end,di))
                for k in range(5):self.block.discard((pt[0]+dx*k,pt[1]+dy*k))
                self.reserved[end]=net
        for (net,di,yy),tt in self.capbanks.items():
            tt.sort(key=lambda t:t[1][0])
            for a,b in zip(tt,tt[1:]):self.add_path(net,[a[1],b[1]])
            self.powers.append(tt[0])
        for (ref,net),tt in self.groundbanks.items():
            tt.sort(key=lambda t:t[1][0])
            for a,b in zip(tt,tt[1:]):self.add_path(net,[a[1],b[1]])
            self.powers.append(tt[0])
        self.reserve_power_text()
    def reserve_power_text(self):
        for start,end,di,net in self.powers:
            dx,dy=DIR[di];tx,ty=end[0]+dx*4,end[1]+dy*4;wid=math.ceil(len(net)*.72)
            x1=tx if di==0 else tx-wid if di==2 else tx-wid/2
            for xx in range(math.floor(x1),math.ceil(x1+wid)+1):
                for yy in range(round(ty)-1,round(ty)+2):self.block.add((xx,yy))
    def add_path(self,net,points):
        for a,b in zip(points,points[1:]):
            dx=0 if a[0]==b[0] else (1 if b[0]>a[0] else -1);dy=0 if a[1]==b[1] else (1 if b[1]>a[1] else -1)
            prev=a
            for k in range(1,abs(b[0]-a[0])+abs(b[1]-a[1])+1):
                cur=(a[0]+dx*k,a[1]+dy*k);e=edge(prev,cur);self.edges[net].add(e)
                mask=1 if dx else 2
                self.used[prev][net]=self.used[prev].get(net,0)|mask
                self.used[cur][net]=self.used[cur].get(net,0)|mask
                prev=cur
    def route(self,net,start,goals):
        goalset=set(goals)
        if start in goalset:return [start]
        minx=min(x for x,y in goals);maxx=max(x for x,y in goals);miny=min(y for x,y in goals);maxy=max(y for x,y in goals)
        def heur(x,y):return max(minx-x,0,x-maxx)+max(miny-y,0,y-maxy)
        serial=itertools.count();queue=[];best={};prev={}
        seed=(*start,4);best[seed]=0;heapq.heappush(queue,(heur(*start),0,next(serial),seed))
        finish=None
        while queue:
            _,cost,_,state=heapq.heappop(queue);x,y,last=state
            if cost!=best.get(state):continue
            if (x,y) in goalset:finish=state;break
            current_others={k:v for k,v in self.used.get((x,y),{}).items() if k!=net}
            for di,(dx,dy) in enumerate(DIR):
                if last!=4 and di==(last+2)%4:continue
                if current_others and di!=last:continue
                nx,ny=x+dx,y+dy;pt=(nx,ny)
                if not(1<=nx<self.c['w']-1 and 14<=ny<self.c['h']-1):continue
                if pt in self.block and pt not in goalset:continue
                if pt in self.reserved and self.reserved[pt]!=net:continue
                mask=1 if dx else 2
                others={k:v for k,v in self.used.get(pt,{}).items() if k!=net}
                if any(v==3 or v==mask for v in others.values()):continue
                # Other-net endpoints are not safe wire crossings.
                if others:
                    if any(sum(pt in ee for ee in self.edges[k])!=2 for k in others):continue
                nc=cost+10+(9 if di!=last and last!=4 else 0)+(45 if others else 0)
                ns=(nx,ny,di)
                if nc<best.get(ns,10**18):
                    best[ns]=nc;prev[ns]=state;heapq.heappush(queue,(nc+heur(nx,ny)*10,nc,next(serial),ns))
        if finish is None:raise RuntimeError(('route failed',self.c['id'],net,start,len(goals)))
        path=[];cur=finish
        while cur!=seed:path.append(cur[:2]);cur=prev[cur]
        return [start]+path[::-1]
    def run(self):
        # Route short local connections first, then join larger nets to their tree.
        jobs=sorted(self.terminals.items(),key=lambda z:(len(set(z[1]))>3, len(set(z[1])),z[0]))
        for net,tt in jobs:
            ts=list(dict.fromkeys(tt))
            if len(ts)<2:continue
            a,b=min(itertools.combinations(ts,2),key=lambda ab:abs(ab[0][0]-ab[1][0])+abs(ab[0][1]-ab[1][1]))
            path=self.route(net,a,[b]);self.add_path(net,path);tree=set(path)|{a,b}
            for p in sorted((p for p in ts if p not in [a,b]),key=lambda p:min(abs(p[0]-v[0])+abs(p[1]-v[1]) for v in tree)):
                goals=[v for v in tree if not any(k!=net for k in self.used.get(v,{}))]
                path=self.route(net,p,goals);self.add_path(net,path);tree.update(path)
        return self
    def segments(self):
        segs=[];dots=[]
        for net,edges in self.edges.items():
            adj=collections.defaultdict(set)
            for a,b in edges:adj[a].add(b);adj[b].add(a)
            def stop(pt):
                # KiCad attaches pins and labels at wire endpoints. Never
                # merge a segment across one of those electrical terminals.
                if pt in self.reserved:return True
                ns=adj[pt]
                if len(ns)!=2:return True
                a,b=ns;return a[0]!=b[0] and a[1]!=b[1]
            stops={pt for pt in adj if stop(pt)};seen=set()
            for a in sorted(stops):
                if len(adj[a])>2:dots.append(a)
                for first in sorted(adj[a]):
                    if edge(a,first) in seen:continue
                    cur=first;last=a;seen.add(edge(a,cur))
                    while cur not in stops:
                        nxt=next(v for v in adj[cur] if v!=last);seen.add(edge(cur,nxt));last,cur=cur,nxt
                    segs.append((net,a,cur))
        return segs,dots
    def label_positions(self,netcells):
        # Local labels sit above a wire. Allocate a small clear area for each
        # group port; nearby coil terminals must not receive overlapping text.
        labels=[]
        self.reserve_power_text()
        for net,tt in self.terminals.items():
            if not (len(netcells[net])>1 or len(tt)==1):continue
            stubs=[z for z in self.stubs if z[0]==net]
            width=math.ceil(len(net)*.75)+1;choices=[]
            for _,_,anchor,di in stubs:
                preferred=180 if di==2 else 0
                for shift in [0,-3,3,-6,6,-9,9,-12,12,-18,18,-24,24,-30,30]:
                    for outward in [0,4,8,12,18]:
                        dx=-outward if preferred==180 else outward
                        pt=(anchor[0]+dx,anchor[1]+shift)
                        for angle in [preferred,180-preferred]:
                            left=pt[0]-width if angle==180 else pt[0]
                            box={(xx,pt[1]-1) for xx in range(left-2,left+width+3)}
                            if left<4 or left+width>=self.c['w']-4 or pt[1]<16 or pt[1]>=self.c['h']-3:continue
                            if box & self.block:continue
                            if any(p in self.used for p in box):continue
                            if pt in self.block and pt!=anchor:continue
                            if pt in self.reserved and self.reserved[pt]!=net:continue
                            if any(k!=net for k in self.used.get(pt,{})):continue
                            score=abs(shift)+outward+(0 if angle==preferred else 8)
                            choices.append((score,pt,angle,anchor,box))
            placed=False
            for _,pt,angle,anchor,box in sorted(choices,key=lambda a:a[0]):
                oldblock=self.block.copy();self.block|=box
                try:
                    if pt!=anchor:self.add_path(net,self.route(net,pt,[anchor]))
                except RuntimeError:
                    self.block=oldblock;continue
                self.reserved[pt]=net;labels.append((net,pt,angle));placed=True;break
            if not placed:raise RuntimeError(('no clear label position',self.c['id'],net))
        return labels

def power_library(net,di):
    dx,dy=DIR[di];px,py=-dy,dx
    name='PWR_'+uid((net,di)).replace('-','')[:12]
    def pt(a,b):return (dx*a+px*b,-dy*a-py*b)
    gr=[]
    if 'GND' in net or net=='CHASSIS':
        for a,half in [(0,1.6),(1,1.1),(2,.5)]:gr.append(line([pt(a,-half),pt(a,half)]))
    else:gr.append(line([pt(-1,-1.2),pt(0,0),pt(-1,1.2)]))
    return name,'\n'.join(['(symbol '+q('NotrufV02:'+name)+' (power) (pin_names hide) (pin_numbers hide) (in_bom no) (on_board no)',
        '(property "Reference" "#PWR" (at 0 0 0) '+effects(1,hide=True)+')',
        '(property "Value" '+q(net)+' (at 0 0 0) '+effects(1.15)+')',
        '(symbol '+q(name+'_0_1')]+gr+[')','(symbol '+q(name+'_1_1')+' (pin power_in line (at 0 0 90) (length 0) (name '+q(net)+' '+effects(1)+') (number "1" '+effects(1)+'))))'])

def draw_power(end,di,net,token,b,rootuuid,project):
    x,y=end;dx,dy=DIR[di];px,py=-dy,dx
    def pt(a,b):return (x+dx*a+px*b,y+dy*a+py*b)
    tx,ty=pt(4,0)
    if di==2:just='right'
    elif di==0:just='left'
    else:just=''
    name,_=power_library(net,di);ref='#PWR'+str(int(uuid.UUID(uid(token)))%10**15)
    return ['(symbol (lib_id '+q('NotrufV02:'+name)+') (at '+xy(x,y)+' 0) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid '+uid((token,'power'))+')',
        '(property "Reference" '+q(ref)+' (at '+xy(x,y)+' 0) '+effects(1,hide=True)+')',
        '(property "Value" '+q(net)+' (at '+xy(tx,ty)+' 0) '+effects(1.15,just)+')',
        '(pin "1" (uuid '+uid((token,'powerpin'))+'))',
        '(instances (project '+q(project)+' (path '+q('/'+rootuuid)+' (reference '+q(ref)+') (unit 1))))',')']

def draw_cell(c,b,offset,rootuuid,project,netcells):
    ox,oy=offset;r=Router(c).run();out=[]
    def point(pt):return (pt[0]+ox,pt[1]+oy)
    for p in c['parts']:
        x,y=point(p['_at']);token=b+':'+p['ref'];out+=['(symbol (lib_id '+q('NotrufV02:'+p['_id'])+') (at '+xy(x,y)+' 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid '+uid(token)+')']
        for field,value,(fx,fy),size in zip(['Reference','Value'],[p['ref'],p['value']],p['_fields'],[1.5,1.3]):
            out.append('(property '+q(field)+' '+q(value)+' (at '+xy(x+fx,y+fy)+' 0) '+effects(size,'left' if p.get('_vertical') or p.get('_sidefields') else '')+')')
        for field,value in [('Footprint',p.get('footprint','')),('Datasheet','')]:out.append('(property '+q(field)+' '+q(value)+' (at '+xy(x,y)+' 0) '+effects(1.2,hide=True)+')')
        for t in p['_pins']:out.append('(pin '+q(t['num'])+' (uuid '+uid((token,t['num']))+'))')
        out+=['(instances (project '+q(project)+' (path '+q('/'+rootuuid)+' (reference '+q(p['ref'])+') (unit 1))))',')']
    labels=r.label_positions(netcells)
    segments,dots=r.segments()
    for i,(net,a,z) in enumerate(segments):out.append('(wire (pts (xy '+xy(*point(a))+') (xy '+xy(*point(z))+')) (stroke (width 0) (type default)) (uuid '+uid((c['id'],'wire',i))+'))')
    for i,pt in enumerate(dots):out.append('(junction (at '+xy(*point(pt))+') (diameter 0) (color 0 0 0 0) (uuid '+uid((c['id'],'dot',i))+'))')
    for i,pt in enumerate(r.nc):out.append('(no_connect (at '+xy(*point(pt))+') (uuid '+uid((c['id'],'nc',i))+'))')
    for i,(start,end,di,net) in enumerate(r.powers):out+=draw_power(point(end),di,net,(c['id'],i),b,rootuuid,project)
    for net,pt,angle in labels:
        just='right bottom' if angle==180 else 'left bottom'
        out.append('(label '+q(net)+' (at '+xy(*point(pt))+' '+str(angle)+') '+effects(1.2,just)+' (uuid '+uid((c['id'],'label',net))+'))')
    c['_route_stats']=dict(wire_segments=len(segments),junctions=len(dots),local_nets=len(r.terminals),direct_nets=sum(len(set(v))>1 for v in r.terminals.values()))
    return out

def pack_cells(cells,w,h):
    # MaxRects packing keeps varied functional circuit sizes on one sheet.
    free=[(0,0,w,h)];positions={}
    for c in sorted(cells,key=lambda c:(-max(c['w'],c['h']),-c['w']*c['h'])):
        cw,ch=c['w']+6,c['h']+6
        choices=[(min(fw-cw,fh-ch),max(fw-cw,fh-ch),i) for i,(x,y,fw,fh) in enumerate(free) if cw<=fw and ch<=fh]
        if not choices:break
        _,_,i=min(choices);x,y,fw,fh=free[i];positions[c['id']]=(x,y);nf=[]
        for a,b,ww,hh in free:
            if x>=a+ww or x+cw<=a or y>=b+hh or y+ch<=b:nf.append((a,b,ww,hh));continue
            if x>a:nf.append((a,b,x-a,hh))
            if x+cw<a+ww:nf.append((x+cw,b,a+ww-x-cw,hh))
            if y>b:nf.append((a,b,ww,y-b))
            if y+ch<b+hh:nf.append((a,y+ch,ww,b+hh-y-ch))
        free=[r for i,r in enumerate(nf) if not any(j!=i and a<=r[0] and b<=r[1] and a+ww>=r[0]+r[2] and b+hh>=r[1]+r[3] and (nf[j]!=r or j<i) for j,(a,b,ww,hh) in enumerate(nf))]
    if len(positions)==len(cells):return positions
    # Shelf layouts are a useful fallback for repeated I/O channels.
    options=[]
    for mode in ['height','area','width']:
        order=sorted(cells,key=lambda c:-(c['h'] if mode=='height' else c['w']*c['h'] if mode=='area' else c['w']))
        shelves=[];positions={}
        for c in order:
            cw,ch=c['w']+6,c['h']+6
            choices=[(s[1]-ch,w-s[2]-cw,i) for i,s in enumerate(shelves) if ch<=s[1] and s[2]+cw<=w]
            if choices:
                _,_,i=min(choices);s=shelves[i];positions[c['id']]=(s[2],s[0]);s[2]+=cw
            else:
                y=sum(s[1] for s in shelves)
                if cw>w or y+ch>h:break
                shelves.append([y,ch,cw]);positions[c['id']]=(0,y)
        if len(positions)==len(cells):options.append((sum(s[1] for s in shelves),positions))
    return min(options,key=lambda o:o[0])[1] if options else None

def pack_search(cells,w,h):
    result=pack_cells(cells,w,h)
    if result:return result
    if sum((c['w']+6)*(c['h']+6) for c in cells)>w*h:return None
    rng=random.Random(44)
    for trial in range(250):
        order=list(cells);rng.shuffle(order)
        if trial%3==0:order.sort(key=lambda c:-c['h'])
        free=[(0,0,w,h)];positions={}
        for c in order:
            cw,ch=c['w']+6,c['h']+6
            choices=[]
            for i,(x,y,fw,fh) in enumerate(free):
                if cw<=fw and ch<=fh:
                    key=(fw*fh-cw*ch,min(fw-cw,fh-ch)) if trial%2 else (min(fw-cw,fh-ch),max(fw-cw,fh-ch))
                    choices.append((*key,y,x,i))
            if not choices:break
            *_,i=min(choices);x,y,fw,fh=free[i];positions[c['id']]=(x,y);nf=[]
            for a,b,ww,hh in free:
                if x>=a+ww or x+cw<=a or y>=b+hh or y+ch<=b:nf.append((a,b,ww,hh));continue
                if x>a:nf.append((a,b,x-a,hh))
                if x+cw<a+ww:nf.append((x+cw,b,a+ww-x-cw,hh))
                if y>b:nf.append((a,b,ww,y-b))
                if y+ch<b+hh:nf.append((a,y+ch,ww,b+hh-y-ch))
            free=[r for i,r in enumerate(nf) if not any(j!=i and a<=r[0] and b<=r[1] and a+ww>=r[0]+r[2] and b+hh>=r[1]+r[3] and (nf[j]!=r or j<i) for j,(a,b,ww,hh) in enumerate(nf))]
        if len(positions)==len(cells):return positions
    return None

def layout_io(cells,w,h):
    byid={c['id']:c for c in cells};pos={}
    columns=[[8,9,10,11],[12,13,14,15],[16,17,18,19],[20,21,22,23]]
    pitch=max(byid[f'I_{j:02d}']['h']+6 for j in range(8,24));x=0
    for column in columns:
        cw=max(byid[f'I_{j:02d}']['w']+2 for j in column)
        for row,j in enumerate(column):pos[f'I_{j:02d}']=(x,row*pitch)
        x+=cw
    right=x;y=0
    for j in [0,1,3,2]:
        c=byid[f'I_{j:02d}'];pos[c['id']]=(right,y);y+=c['h']+6
    x=0
    for j in [4,5,6,7]:
        c=byid[f'I_{j:02d}'];pos[c['id']]=(x,pitch*4);x+=c['w']+6
    if any(x+byid[k]['w']>w or y+byid[k]['h']>h for k,(x,y) in pos.items()):return None
    return pos

def frame(pw,ph,b,parts):
    out=[]
    def gl(pts,tag):return line(pts,.18)[:-1]+' (uuid '+uid((b,'frame',tag))+'))'
    out.append(gl([(5,5),(pw-5,5),(pw-5,ph-5),(5,ph-5),(5,5)],'outline'))
    for i in range(1,17):
        x=5+(pw-10)*i/16
        out.extend([gl([(x,5),(x,8)],('top',i)),gl([(x,ph-8),(x,ph-5)],('bottom',i)),txt(str(i),x-(pw-10)/32,6.6,1.2,'',b+'top'+str(i)),txt(str(i),x-(pw-10)/32,ph-6.6,1.2,'',b+'bottom'+str(i))])
    for i in range(12):
        y=8+(ph-16)*(i+.5)/12
        out.append(txt(chr(65+i),6.4,y,1.2,'',b+'side'+str(i)))
        out.append(txt(chr(65+i),pw-6.4,y,1.2,'',b+'rightside'+str(i)))
    x=pw-160;y=ph-40
    out.append(gl([(x,y),(pw-8,y),(pw-8,ph-8),(x,ph-8),(x,y)],'title'))
    out.append(gl([(x,y+12),(pw-8,y+12)],'titleline'))
    out += [txt('NOTRUF / '+TITLES[b],x+3,y+5,2.4),txt('Stromlaufplan | V02 | 12.12.2026 | Blatt 1/1',x+3,y+17,1.5),txt(f'{parts} Bauteile | KiCad 9 | '+b+'-SCH-V02',x+3,y+22,1.4),txt('Entwicklungsentwurf / elektrische Freigabe offen',x+3,y+28,1.2)]
    out += [txt('Leitungen innerhalb der Funktionsgruppen; gleichnamige Netze verbinden die Gruppen.',12,ph-23,1.5),txt('I/O: 0,5 A je Ausgang vorlaeufig. Magnetics: funktionale Klemmen; Padzuordnung offen.',12,ph-18,1.3),txt('GND, GND_IN, PSE_GND, PD_GND, F_GND und CHASSIS gemaess Netzliste getrennt behandeln.',12,ph-13,1.3)]
    return out

def generate():
    D=json.loads((STAGE/'cells.json').read_text(encoding='utf-8'));report=[]
    for b,cells in D.items():
        for c in cells:placement(c)
        chosen=None
        for name,mmw,mmh in [('A3',420,297),('A2',594,420),('A1',841,594),('A0',1189,841),('2A0',1682,1189)]:
            pw,ph=mmw/U,mmh/U
            pos=(layout_io(cells,pw-24,ph-58) if b=='I' else None) or pack_search(cells,pw-24,ph-58)
            if pos:chosen=(name,mmw,mmh,pw,ph,pos);break
        assert chosen,b
        name,mmw,mmh,pw,ph,pos=chosen
        netcells=collections.defaultdict(set)
        for c in cells:
            for p in c['parts']:
                for t in p['pins']:
                    if t['net']:netcells[t['net']].add(c['id'])
        rootuuid=uid((b,'root'));project=b+'_Stromlauf_V02';dest=STAGE/b;dest.mkdir(exist_ok=True)
        doc=['(kicad_sch (version 20231120) (generator eeschema) (uuid '+rootuuid+')',
             '(paper '+q(name)+')' if name!='2A0' else '(paper "User" 1682 1189)',
             '(title_block (title '+q(TITLES[b]+' / Stromlaufplan')+') (date "2026-12-12") (rev "V02"))',
             '(lib_symbols']+[p['_sym'] for c in cells for p in c['parts']]+[power_library(net,di)[1] for net in sorted(RAILS) for di in range(4)]+[')']
        for i,c in enumerate(cells):
            x,y=pos[c['id']];x+=12;y+=18
            print('Routing',c['id'],len(c['parts']),flush=True)
            doc+=draw_cell(c,b,(x,y),rootuuid,project,netcells)
            doc.append(txt(f'{i+1:02d}  '+c['title'],x+6,y+8,2.0))
            # Only a light group heading rule; circuit remains visually continuous.
            doc.append(line([(x+5,y+12),(x+c['w']-5,y+12)],.12)[:-1]+' (uuid '+uid((c['id'],'heading'))+'))')
        doc+=frame(pw,ph,b,sum(len(c['parts']) for c in cells))
        doc+=['(sheet_instances (path "/" (page "1")))',')']
        (dest/(project+'.kicad_sch')).write_text('\n'.join(doc)+'\n',encoding='utf-8')
        (dest/(project+'.kicad_pro')).write_text('{}\n',encoding='utf-8')
        report.append(dict(board=b,format=name,width_mm=mmw,height_mm=mmh,parts=sum(len(c['parts']) for c in cells),groups=len(cells),routing={c['id']:c['_route_stats'] for c in cells},layout=[dict(id=c['id'],title=c['title'],x=pos[c['id']][0]+12,y=pos[c['id']][1]+18,w=c['w'],h=c['h']) for c in cells]))
        print('Generated',b,name,flush=True)
    (STAGE/'report_geometry.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

def export():
    def run(b):
        cmd=['docker','run','--rm','--mount',f'type=bind,source={STAGE},target=/work','dtco-k3-kicad:20261102','kicad-cli','sch','export']
        src=f'/work/{b}/{b}_Stromlauf_V02.kicad_sch'
        for typ,args in [('pdf',['--exclude-drawing-sheet','--no-background-color','--output',f'/work/{b}_Stromlauf_V02.pdf']),('netlist',['--format','kicadxml','--output',f'/work/{b}_Stromlauf_V02.xml'])]:
            r=subprocess.run(cmd+[typ]+args+[src],capture_output=True,text=True)
            assert r.returncode==0,(b,typ,r.stdout,r.stderr)
        print('Exported',b,flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,['Z','S','I','M']))

def verify_and_package():
    import xml.etree.ElementTree as ET
    import importlib.util, csv, zipfile, hashlib
    from pypdf import PdfReader,PdfWriter
    # Independently re-read the legacy KiCad sources, not only the JSON model.
    spec=importlib.util.spec_from_file_location('legacy',ROOT/'tools/export_kicad_a4_v01.py')
    legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
    geometry=json.loads((STAGE/'report_geometry.json').read_text(encoding='utf-8'))
    result=[];allpins=[];merger=PdfWriter();totalpins=0;totalparts=0
    for row in geometry:
        b=row['board'];expected={p['ref']:p for s in MODEL[b]['sheets'] for p in s['parts']}
        old={};folder=legacy.SRC/b
        for fn in re.findall(r'^F1 "([^"]+\.sch)"',(folder/(b+'_START.sch')).read_text(encoding='utf-8'),re.M):
            sh=legacy.legacy_sheet(folder/fn,legacy.readlib(folder/'Notruf.lib'))
            for p in sh['parts']:old[p['ref']]=p
        assert set(old)==set(expected),(b,'legacy references')
        expected_nodes=collections.defaultdict(set)
        for ref,p in expected.items():
            for t in p['pins']:
                if t['net'] is not None:expected_nodes[t['net']].add((ref,t['num']))
        for ref,p in expected.items():
            assert p['value']==old[ref]['value'],(b,ref,'source value')
            assert {t['num']:t['net'] for t in p['pins']}==old[ref]['nets'],(b,ref,'source pins')
        tree=ET.parse(STAGE/(b+'_Stromlauf_V02.xml'))
        actual_parts={c.get('ref'):c for c in tree.findall('.//components/comp') if not c.get('ref').startswith('#')}
        assert set(actual_parts)==set(expected),(b,'native component set')
        actual={};netnodes={}
        for net in tree.findall('.//nets/net'):
            nn=net.get('name').removeprefix('/');nodes=[(t.get('ref'),t.get('pin')) for t in net.findall('node') if not t.get('ref').startswith('#')]
            netnodes[nn]=nodes
            for pt in nodes:actual[pt]=nn
        checked=0
        for ref,p in expected.items():
            assert actual_parts[ref].findtext('value')==p['value'],(b,ref,'native value')
            for t in p['pins']:
                want=t['net'];got=actual.get((ref,t['num']))
                if want is None:assert got is None or len(netnodes[got])==1,(b,ref,t['num'],'NC')
                else:
                    assert got is not None and set(netnodes[got])==expected_nodes[want],(b,ref,t['num'],want,got,'connectivity')
                allpins.append([b,ref,p['value'],t['num'],t['name'],want or 'NC',got or 'NC']);checked+=1
        native=STAGE/(b+'_Stromlauf_V02.pdf');pdf=PdfReader(native)
        assert len(pdf.pages)==1,(b,'page count')
        page=pdf.pages[0]
        assert abs(float(page.mediabox.width)*25.4/72-row['width_mm'])<.1
        assert abs(float(page.mediabox.height)*25.4/72-row['height_mm'])<.1
        for c in row['layout']:
            assert c['x']>=8 and c['y']>=8 and c['x']+c['w']<row['width_mm']-8 and c['y']+c['h']<row['height_mm']-35
        for a,z in itertools.combinations(row['layout'],2):
            assert a['x']+a['w']<=z['x'] or z['x']+z['w']<=a['x'] or a['y']+a['h']<=z['y'] or z['y']+z['h']<=a['y'],(b,'group overlap',a['id'],z['id'])
        merger.append(str(native));totalpins+=checked;totalparts+=len(expected)
        result.append(dict(board=b,title=TITLES[b],format=row['format'],pages=1,parts=len(expected),pins_checked=checked,wire_segments=sum(z['wire_segments'] for z in row['routing'].values()),direct_local_nets=sum(z['direct_nets'] for z in row['routing'].values()),legacy_source='identical components, values and pin nets',native_kicad='exact same sets of component pins on every net; purely internal nets may use native automatic names',pdf_sha256=hashlib.sha256(native.read_bytes()).hexdigest()))
    assert totalparts==630 and totalpins==2146
    merger.add_metadata({'/Title':'Notruf V02 - vollstaendige Stromlaufplaene','/Subject':'Zentrale / Sprechstelle / 8 DI-8 DO / LTE-VoLTE; nativer KiCad-Export'})
    combined='Schaltplaene_Notruf_V02_Stromlauf.pdf';merger.write(STAGE/combined)
    assert len(PdfReader(STAGE/combined).pages)==4
    check=dict(version='V02',kicad='9.0.2',parts=totalparts,pins_checked=totalpins,pdf_pages=4,boards=result,scope='Zeichnerische Ueberarbeitung; elektrischer Entwurfsstand V01 erhalten',limits='Keine Fertigungsfreigabe. Eigene Symbole mit passiven IC-Pintypen: ERC-Elektriktypen noch zu qualifizieren. Footprints, Magnetics-Padzuordnung, Auslegung und Hardwaretests weiterhin offen.')
    (STAGE/'Pruefbericht_Stromlauf_V02.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
    with (STAGE/'Pinabgleich_Stromlauf_V02.csv').open('w',encoding='utf-8-sig',newline='') as f:
        cw=csv.writer(f,delimiter=';');cw.writerow(['Baugruppe','Referenz','Wert','Pin','Pinfunktion','Originalnetz','KiCad-Netz']);cw.writerows(allpins)
    readme='''# Notruf V02 - vollstaendige Einblatt-Stromlaufplaene

Je Baugruppe eine eigenstaendige, bearbeitbare KiCad-9-Schaltung mit eingebetteten Symbolen. Die PDFs werden direkt mit kicad-cli exportiert. Das Gesamt-PDF enthaelt vier Seiten.

## Darstellung

IEC-Widerstaende, Kondensatoren, Dioden, LEDs, Sicherungen, Schalter, MOSFETs, Bipolartransistoren, gekoppelte Wicklungen mit Punktmarkierung, Puffer und Optokoppler. Lokale Signalnetze sind innerhalb der Funktionsgruppen direkt verdrahtet. Abblockkondensatoren gleicher Versorgung sind in parallelen Baenken zusammengefasst. Versorgung und Masse verwenden eigene KiCad-Powersymbole. Netzlabels verbinden entfernte Gruppen auf demselben Blatt. Die sechzehn I/O-Kanaele sind einzeln dargestellt.

Die grossen ICs und Module verwenden eigene funktional angeordnete Symbole mit den bisherigen Pinnummern. Gleichartige Versorgungsanschluesse koennen als gestapelte Pins dargestellt sein; alle physischen Pins sind in der KiCad-Netzliste und der Pinabgleich-CSV enthalten. Magnetics-Klemmen bleiben funktionale Wicklungsbezeichnungen; die Zuordnung zu Package-Pads ist offen.

## Pruefung und Entwurfsstand

Alle 630 Bauteile und 2146 Pins wurden erst mit den urspruenglichen Legacy-KiCad-Dateien und anschliessend mit dem nativen KiCad-XML-Export verglichen. Fuer jedes Netz muss die Menge seiner angeschlossenen Bauteilpins exakt gleich sein. Bauteilwerte und elektrische Verbindungen sind unveraendert. Beabsichtigte NC-Pins bleiben isoliert. Rein interne, direkt verdrahtete Netze verwenden teilweise automatische KiCad-Namen, damit keine unnoetigen Netztexte in den Schaltungsgruppen stehen. Die CSV dokumentiert die Zuordnung zwischen Original- und KiCad-Netznamen.

Die Pin-Elektriktypen der eigenen IC-Symbole sind noch passiv. Der Netzlistenabgleich ist deshalb kein bestandener elektrischer ERC und kein Funktionsnachweis. Footprint-Zuordnung, Datenblatt-/Padpruefung, Magnetics, Leistungs-/Schutzdimensionierung und Hardwaretests bleiben Aufgaben vor einer Fertigungsfreigabe. I/O-Ausgangsstrom weiterhin vorlaeufig 0,5 A je Kanal.

## Dateien

KiCad/<Baugruppe>/<Baugruppe>_Stromlauf_V02.kicad_sch: native Schaltung; daneben das Projekt.
PDF/<Baugruppe>_Stromlauf_V02.pdf: ein Blatt je Baugruppe.
Netzlisten/: direkte KiCad-XML-Exporte.
Pruefbericht_Stromlauf_V02.json und Pinabgleich_Stromlauf_V02.csv: vollstaendige Vergleichsergebnisse.

Generator im Projekt: tools/build_stromlauf_v02.py. Voraussetzungen: vorhandene V01-Quellen und die lokale Docker-Installation mit dem KiCad-Image dtco-k3-kicad:20261102.
'''
    readme+='\n## Blattgroessen\n\n'+''.join('- '+TITLES[r['board']]+': '+r['format']+' quer.\n' for r in geometry)
    (STAGE/'README_Stromlauf_V02.md').write_text(readme,encoding='utf-8')
    # Network writes only after the PDF is finished locally (pypdf seeks often).
    OUT.mkdir(exist_ok=True,parents=True)
    for b in ['Z','S','I','M']:
        shutil.copytree(STAGE/b,OUT/'KiCad'/b,dirs_exist_ok=True)
        for sub,ext in [('PDF','pdf'),('Netzlisten','xml')]:
            dest=OUT/sub;dest.mkdir(exist_ok=True);shutil.copyfile(STAGE/(b+'_Stromlauf_V02.'+ext),dest/(b+'_Stromlauf_V02.'+ext))
    for fn in [combined,'Pruefbericht_Stromlauf_V02.json','Pinabgleich_Stromlauf_V02.csv','README_Stromlauf_V02.md']:shutil.copyfile(STAGE/fn,OUT/fn)
    shutil.copyfile(STAGE/combined,ROOT/'output'/combined)
    archive='Schaltplaene_Notruf_V02_KiCad_Stromlauf.zip'
    with zipfile.ZipFile(STAGE/archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in OUT.rglob('*'):
            if f.is_file():z.write(f,Path('schaltplaene_stromlauf_v02')/f.relative_to(OUT))
        z.write(Path(__file__),'tools/build_stromlauf_v02.py')
    with zipfile.ZipFile(STAGE/archive) as z:assert z.testzip() is None
    shutil.copyfile(STAGE/archive,ROOT/'output'/archive)
    print(json.dumps(check,ensure_ascii=True,indent=2),flush=True)

if __name__=='__main__':
    import sys
    if '--package' not in sys.argv:
        if '--route' not in sys.argv and '--export' not in sys.argv:prepare()
        if '--export' not in sys.argv:generate()
        export()
    verify_and_package()
