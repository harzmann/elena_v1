"""Mechanical placement proposal, NOT a routed/fabrication-qualified PCB.

One shared dimension/placement model drives A3 drawings, KiCad mechanical
placeholders, product renders and the interactive exploded assembly.
"""
from pathlib import Path
import json,math,csv,hashlib,uuid,shutil,itertools
ROOT=Path(__file__).resolve().parents[1]
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-bopla-v01')
OUT=ROOT/'output/bopla_layout_v01'
COPYRIGHT='© 2026 Jörg Harzmann'
CABLE_CUTOUTS={'Z':[dict(side='links',y=0,z=14,width=20,height=6),dict(side='rechts',y=0,z=14,width=28,height=6)],'I':[dict(side='rechts',y=0,z=14,width=20,height=6)],'M':[dict(side='links',y=0,z=14,width=28,height=6)]}
SPEC={
 'Z':dict(name='Zentrale',case='CNC 210.0',order='65610210',cover='CNC 210.0 F / 65621210',width=210.2,depth=86.1,outer=213.8,outer_depth=89.8,drawing='1K 5465.023.02',source='https://www.bopla.de/fileadmin/product_data/Alle_CN-Control/65610210_CNC-210.0.pdf',color='#145c45'),
 'I':dict(name='IO Board',case='CNC 175.0',order='65610175',cover='CNC 175.0 F-G / 65622175',width=174.1,depth=86.1,outer=177.7,outer_depth=89.8,drawing='1K 5465.004.02',source='https://www.bopla.de/fileadmin/product_data/Alle_CN-Control/65610175_CNC-175.0.pdf',color='#15545a'),
 'M':dict(name='4G LTE / VoLTE',case='CNC 105.0',order='65610105',cover='CNC 105.0 F / 65621105',width=103.1,depth=86.1,outer=106.9,outer_depth=89.9,drawing='1K 5465.002.02',source='https://www.bopla.de/fileadmin/product_data/Alle_CN-Control/65610105_CNC-105.0.pdf',color='#1c4968')}

def dims(p):
    v=p['value'];r=p['ref'];k=p['kind'];n=len(p['pins'])
    if v.startswith('THN30'):return 25.4,25.4,9.9,'DCDC','Hersteller-Huellmass'
    if v.startswith('ESP32'):return 25.5,18,3.2,'RF','Hersteller-Huellmass / um 90 Grad gedreht'
    if v.startswith('WIZ850'):return 25,23,18,'ETH','Hersteller-Huellmass'
    if v.startswith('SIM7600'):return 30,30,2.9,'RF','Hersteller-Huellmass'
    if r.startswith('BT'):return 22,22,6,'BAT','Halter-Vorschlag, Typ offen'
    if r.startswith('TP'):return max(5,n*2.54),5,4,'TEST','Pruefstecker-Vorschlag'
    if r.startswith('SW'):return (7,8,4,'SWITCH','SP3T-Wahlelementvorschlag / DC-Lastfreigabe offen') if 'SP3T' in v else (6,6,3,'SWITCH','Tastervorschlag')
    if r.startswith(('L','T')):return (8,8,4,'MAG','Magnetics-Huellreserve, Wicklungs-/Padzuordnung offen') if n>2 else (6,6,4,'IND','Induktivitaet-Vorschlag / Stromfreigabe offen')
    if k=='J':
        if 'USB-C' in v:return 10,8,4,'USB','Steckverbinder-Typ offen'
        if 'microSD' in v:return 15,16,2.5,'SD','Sockel-Typ offen'
        if 'Nano-SIM' in v:return 15,13,2.5,'SIM','Sockel-Typ offen'
        if 'U.FL' in v:return 4,4,2,'COAX','Hersteller-Huellmass / Reserve'
        if 'USB-Service' in v:return 12.6,5,7,'HEADER','1x4 / 2,54-mm-Serviceheader-Vorschlag'
        if 'Statusanzeige' in v:return 12.6,5,7,'HEADER','I2C-Statusheader / Typ offen'
        if ('2x' in v or 'Erweiterung' in v or 'Zentrale J' in v):return 7,max(9,n/2*2.54+5),9,'HEADER','IDC-Header-Vorschlag, Typ offen'
        return max(8,n*5.08),10,12.5,'TERM','Klemme 5,08 mm, Typ offen'
    if r.startswith('TP'):return max(5,n*2.54),5,4,'TEST','Pruefstecker-Vorschlag'
    if k=='SW':return (7,8,4,'SWITCH','SP3T-Schaltervorschlag / DC-Lastfreigabe offen') if 'SP3T' in v else (6,6,3,'SWITCH','Tastervorschlag')
    if r.startswith('Q'):return (3.4,3.4,1.2,'IC','Gehause-Nennhuelle / Padmapping offen')
    if k=='IC':
        if v.startswith('MCP23'):return 18,10,2.6,'IC','SOIC-28-Planung / Landpattern offen'
        if v.startswith('ISO7762'):return 13,8,2.6,'IC','SOIC-16-Planung / Landpattern offen'
        if v.startswith('H11L'):return 8,8,4,'OPTO','DIP-6-Planung / Landpattern offen'
        if v.startswith('LM334'):return 6.2,5,1.8,'IC','SOIC-8-Planung / Landpattern offen'
        if v.startswith(('ADIN','LTC4296')):return 9,9,1.5,'IC','QFN-Huellreserve / Padmapping offen'
        if v.startswith(('74HC123','SN74LVC08','SN74AXC')):return 7,6,1.5,'IC','TSSOP/SOIC-Vorschlag / genaue Variante offen'
        if v.startswith('DS3231'):return 10.5,8,2.6,'IC','SOIC-16-Planung / Landpattern offen'
        if v.startswith('LDL1117'):return 7,7,2,'IC','SOT-223-Planung / Landpattern offen'
        return (5,4,1.5,'IC','Gehause-Huellreserve / Landpattern offen') if n>5 else (3.5,3.5,1.3,'IC','SOT/SMD-Huellreserve / Landpattern offen')
    if k in ['L'] or r.startswith('T'):return (8,8,4,'MAG','Magnetics-Huellreserve, Wicklungs-/Padzuordnung offen') if n>2 else (6,6,4,'IND','Induktivitaet-Vorschlag / Stromfreigabe offen')
    if k=='C':
        if any(s in v for s in ['470u','220u']):return 8,8,12.5,'CAP','Elko-Huellreserve, Typ offen'
        if '22u' in v:return 3.4,2,2,'CAP','SMD-Kondensator-Vorschlag'
        return 2.4,1.5,1,'CAP','0805/1206-Planung; Spannungs-/Deratingpruefung offen'
    if k in ['D','TVS']:
        return (5.5,3.8,2.5,'DIODE','SMB-Huellreserve / Typ offen') if any(t in v for t in ['SS','SMB','SMA','PMEG']) else (3,2,1.4,'DIODE','SMD-Dioden-Vorschlag')
    if k=='F':return 6,3.5,3,'FUSE','SMD-Sicherungsvorschlag / DC-Abschaltvermoegen offen'
    if k=='LED':return 2.5,2,1.2,'LED','0805-LED-Vorschlag'
    if k=='Y':return 5,3.5,1.5,'XTAL','Quarz-Vorschlag / CL offen'
    return 2.4,1.5,1,'R','0805-Vorschlag / Leistung und Spannungsfestigkeit offen'

def manual(b):
    if b=='Z':return {
      'J1':(188,8),'J2':(162,8),'J3':(202,43),'J4':(8,12),'J5':(75,77),
      'U1':(185,42),'U2':(176,17),'L3':(184,19),'U10':(16,45),'J100':(35,8),'SW110':(45,10),'SW111':(54,10),'U11':(31,35),
      'A20':(54,34),'J20':(80,13),'U20':(93,33),'BT20':(108,15),'U21':(65,57),'U30':(106,46),'U31':(117,46),
      'J30':(137,78),'J31':(181,78),'TP30':(153,63),'TP31':(112,67),'U40':(145,41),'Q41':(137,55),'Q42':(175,55),'U41':(149,29),
      'L540':(131,66),'L541':(141,66),'T540':(124,56),'L580':(176,66),'L581':(186,66),'T580':(173,43)}
    if b=='M':return {'J1':(8,43),'U1':(25,18),'L1':(34,18),'U10':(25,42),'U11':(25,54),'U20':(67,49),'J20':(52,15),'J21':(83,73),'J22':(94,73),'J23':(82,12),'TP1':(39,70)}
    d={'J1':(164,40),'J2':(150,78.5),'U1':(126,37),'U2':(141,40),'U3':(158,35),'U4':(10,40),'U10':(76,40),'U11':(103,40),'U12':(54,40),'U13':(30,40),'U14':(124,46)}
    for i in range(8):
        x=13+20.5*i;di=220+i*20;do=520+i*20
        d.update({f'J{21+i}':(10+15*i,78.5),f'U{di}':(x,71),f'U{di+1}':(x,62),f'Q{di}':(x-5,54.5),f'D{di+3}':(x+5,54.5),f'SW{i+1}':(x,28),f'U{do}':(x,18),f'J{41+i}':(x,7.5),f'D{do+2}':(x+7,34)})
    return d

def intersects(a,z,gap=0):
    return a[0]<z[2]+gap and a[2]>z[0]-gap and a[1]<z[3]+gap and a[3]>z[1]-gap

def build_model():
    model=json.loads((STAGE/'model.json').read_text(encoding='utf-8'));result={'revision':'V01','date':'2026-12-13','copyright':COPYRIGHT,'status':'MECHANISCHER BESTUECKUNGSENTWURF - NICHT GEROUTET - KEINE FERTIGUNGSFREIGABE','family':'BOPLA CombiNorm Control','board_datum_z':8.4,'board_datum_note':'Planungswert ab DIN-Unterseite; Rillendatum am Originalmuster abgleichen. Keine Original-STEP-Geometrie.','thickness':1.6,'gap':8,'modules':{},'external':[dict(ref='Z:A2',value='DDR-120B-48, externes DIN-Netzteil',reason='Bereits im Schaltplan als externes DIN-Modul vorgesehen; nicht auf Zentrale-PCB.')], 'sources':[
       {'title':v['case']+' Herstellerzeichnung','url':v['source'],'drawing':v['drawing'],'sha256':hashlib.sha256((STAGE/'sources'/('CNC'+{'Z':'210','I':'175','M':'105'}[b]+'.pdf')).read_bytes()).hexdigest()} for b,v in SPEC.items()]}
    result['sources'] += [dict(title='WIZ850io Produkt',url='https://wiznet.io/products/ethernet-modules/wiz850io'),dict(title='THN 30WI Datenblatt',url='https://www.tracopower.com/products/thn30wi.pdf'),dict(title='ESP32-S3-WROOM-1',url='https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf'),dict(title='SIM7600 Hardware Design',url='https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/4998/SIM7600_Series_Hardware_Design.pdf')]
    for b,spec in SPEC.items():
        w,h=spec['width'],spec['depth'];parts=[dict(p,sheet=sh['id']) for sh in model[b]['sheets'] for p in sh['parts'] if not (b=='Z' and p['ref']=='A2')];known=manual(b);occupied=[];placed=[]
        rf=(0,21,24.5,69) if b=='Z' else None
        def box(x,y,p):return (x-p['w']/2,y-p['d']/2,x+p['w']/2,y+p['d']/2)
        def ishost(p):return b=='I' and p['ref']!='U2' and (p['ref']=='J1' or any(t['net'] in ['GND','+3V3'] for t in p['pins']))
        def valid(x,y,p):
            a=box(x,y,p)
            if a[0]<2 or a[1]<2 or a[2]>w-2 or a[3]>h-2:return False
            if any(intersects(a,z,.45) for z in occupied):return False
            if rf and p['ref']!='U10' and intersects(a,rf,.2):return False
            if b=='I' and p['ref']!='U2':
                host=(147,30,172,51)
                if ishost(p):
                    if not (a[0]>=147 and a[2]<=172 and a[1]>=30 and a[3]<=51):return False
                elif intersects(a,host,1):return False
            if 10+p['height']>25:
                if max(abs(a[1]-h/2),abs(a[3]-h/2))>29.3:return False
            return True
        def anchor(p):
            if p['ref'] in known:return known[p['ref']]
            if b=='Z':return {'Z01':(183,28),'Z02':(34,40),'Z03':(80,30),'Z04':(105,46),'Z05':(135,72),'Z06':(147,41),'Z07':(134,61),'Z08':(181,61)}[p['sheet']]
            if b=='M':return {'M01':(30,22),'M02':(31,47),'M03':(70,50)}[p['sheet']]
            if ishost(p):return (158,42)
            rr=p['ref'];n=int(''.join(c for c in rr if c.isdigit()) or 0)
            if 220<=n<=365:return (13+20.5*((n-220)//20),65)
            if 520<=n<=665:return (13+20.5*((n-520)//20),19)
            return (110,40)
        for p in parts:
            p['w'],p['d'],p['height'],p['style'],p['dimension_status']=dims(p);p['host_domain']=ishost(p)
        order=sorted(parts,key=lambda p:(0 if p['ref'] in known and p['kind']=='J' else 1 if p['ref'] in known else 2,-p['w']*p['d']))
        for p in order:
            ax,ay=anchor(p);best=None
            if valid(ax,ay,p):best=(ax,ay)
            if best is None:
                candidates=((x/2,y/2) for x in range(5,int(w*2)-4) for y in range(5,int(h*2)-4))
                for x,y in sorted(candidates,key=lambda v:(v[0]-ax)**2+(v[1]-ay)**2):
                    if valid(x,y,p):best=(x,y);break
            if best is None:raise ValueError(('no space',b,p['ref']))
            p['x'],p['y']=best;p['body_box']=box(*best,p);p['rotation']=90 if p['value'].startswith('ESP32') else 0;p['z']=10
            occupied.append(p['body_box']);placed.append(p)
        assert len(placed)==len(parts)
        for a,z in itertools.combinations(placed,2):assert not intersects(a['body_box'],z['body_box'],.44),(b,a['ref'],z['ref'])
        result['modules'][b]=dict(spec,parts=sorted(placed,key=lambda p:p['ref']),rf_keepout=rf,height=65.2,pcb_z=8.4,pcb_thickness=1.6,end_cutouts=CABLE_CUTOUTS[b],approximate_body_clearance_checked=True)
        print(b,len(parts),'placed',flush=True)
    result['rail_order']=['I','Z','M'];result['rail_width']=sum(SPEC[b]['outer'] for b in SPEC)+16
    (STAGE/'layout_model.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (STAGE/'Bauteilpositionen_V01.csv').open('w',encoding='utf-8-sig',newline='') as f:
        cw=csv.writer(f,delimiter=';');cw.writerow(['Baugruppe','Ref','Wert','X_mm','Y_mm','B_mm','T_mm','H_mm','Rotation','Masseinordnung','Status'])
        for b,s in result['modules'].items():
            for p in s['parts']:cw.writerow([b,p['ref'],p['value'],p['x'],p['y'],p['w'],p['d'],p['height'],p['rotation'],p['dimension_status'],'Mechanischer Platzhalter; kein Footprint/Padmapping'])
    return result

def q(x):return json.dumps(str(x),ensure_ascii=False)
def uid(x):return str(uuid.uuid5(uuid.NAMESPACE_URL,'notruf/bopla/layout/v01/'+str(x)))
def export_kicad(data):
    dest=STAGE/'KiCad_Mechanik';dest.mkdir(exist_ok=True)
    for b,s in data['modules'].items():
        w,h=s['width'],s['depth'];ox,oy=30,30
        doc=['(kicad_pcb (version 20241229) (generator pcbnew)','(general (thickness 1.6)) (paper "A3")','(title_block (title '+q(s['name']+' / Mechanikentwurf V01')+') (date "2026-12-13") (rev "V01-MECH") (comment 1 '+q(COPYRIGHT)+') (comment 2 "KEINE PADS, KEINE LEITERBAHNEN, KEINE FERTIGUNGSDATEN"))',
             '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (37 "F.SilkS" user "f.silkscreen") (40 "Dwgs.User" user "user.drawings") (44 "Edge.Cuts" user) (47 "F.Fab" user "f.fabrication") (49 "F.CrtYd" user "f.courtyard"))',
             f'(gr_rect (start {ox} {oy}) (end {ox+w} {oy+h}) (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts") (uuid {uid((b,"outline"))}))',
             '(gr_text "MECHANISCHER PLATZIERUNGSENTWURF - NICHT GEROUTET" (at '+str(ox+w/2)+' '+str(oy+h+6)+') (layer "Dwgs.User") (effects (font (size 1.5 1.5) (thickness 0.2))))',
             '(gr_text '+q(COPYRIGHT)+' (at '+str(ox+w/2)+' '+str(oy+h+10)+') (layer "Dwgs.User") (effects (font (size 1.2 1.2) (thickness 0.15))))']
        for p in s['parts']:
            x,y=ox+p['x'],oy+h-p['y'];a,c=p['w']/2,p['d']/2;ref=p['ref']
            doc+=[f'(footprint "MECH_V01:{ref}" (layer "F.Cu") (at {x} {y}) (uuid {uid((b,ref))}) (attr board_only exclude_from_pos_files exclude_from_bom)',
               '(property "Reference" '+q(ref)+' (at 0 0) (layer "F.SilkS") (effects (font (size 0.65 0.65) (thickness 0.1))))',
               '(property "Value" '+q(p['value'])+' (at 0 0) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1)) hide))',
               f'(fp_rect (start {-a} {-c}) (end {a} {c}) (stroke (width 0.12) (type default)) (fill none) (layer "F.Fab"))',
               f'(fp_rect (start {-a-.2} {-c-.2}) (end {a+.2} {c+.2}) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd")))']
        doc.append(')');(dest/(b+'_Mechanikentwurf_V01.kicad_pcb')).write_text('\n'.join(doc),encoding='utf-8')
        # A footprint-free DXF makes the nominal guide-mounted outline reusable.
        dxf=['0','SECTION','2','ENTITIES']
        for a,z in [((0,0),(w,0)),((w,0),(w,h)),((w,h),(0,h)),((0,h),(0,0))]:dxf+=['0','LINE','8','PCB_OUTLINE','10',str(a[0]),'20',str(a[1]),'30','0','11',str(z[0]),'21',str(z[1]),'31','0']
        dxf+=['0','ENDSEC','0','EOF'];(dest/(b+'_PCB_Kontur_V01.dxf')).write_text('\n'.join(dxf)+'\n')

if __name__=='__main__':
    data=build_model();export_kicad(data)
