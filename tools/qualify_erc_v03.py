"""Qualify V02 electrical pin roles, repair verified issues and run native ERC.

No ERC rule is disabled. Power flags are only permitted at listed physical
supply feeds. Datasheet-supported NCs remain explicit, never blanket excluded.
"""
from pathlib import Path
import json,re,uuid,copy,subprocess,importlib.util,collections,csv,shutil,sys
ROOT=Path(__file__).resolve().parents[1]
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-erc-v03-20261212')
STAGE.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'output/schaltplaene_erc_v03'
IMAGE='dtco-k3-kicad:20261102'
SOURCES={
 'ESP':'https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf',
 'TPS54302':'https://www.ti.com/lit/ds/symlink/tps54302.pdf',
 'ADIN2111':'https://www.analog.com/media/en/technical-documentation/data-sheets/adin2111.pdf',
 'ADIN1110':'https://www.analog.com/media/en/technical-documentation/data-sheets/adin1110.pdf',
 'LTC4296':'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4296-1.pdf',
 'LTC9111':'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc9111.pdf',
 'DS3231':'https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231.pdf',
 'MCP':'https://ww1.microchip.com/downloads/en/DeviceDoc/20001952C.pdf',
 'AXC':'https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf',
 'SIM':'https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/4998/SIM7600_Series_Hardware_Design.pdf',
 'ISO':'https://www.ti.com/lit/ds/symlink/iso7762.pdf',
 'TPS1H200':'https://www.ti.com/lit/ds/symlink/tps1h200a-q1.pdf',
 'LVC125':'https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf',
 'LVC17':'https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf',
 'LVC08':'https://www.ti.com/lit/ds/symlink/sn74lvc08a.pdf',
 'HC123':'https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf',
 'TPS3828':'https://www.ti.com/lit/ds/symlink/tps3828.pdf',
 'MAX98357':'https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf',
 'INMP441':'https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf',
 'H11L1':'https://www.onsemi.com/pdf/datasheet/h11l3m-d.pdf',
 'LM334':'https://www.ti.com/lit/ds/symlink/lm134.pdf',
 'LDL1117':'https://www.st.com/resource/en/datasheet/ldl1117.pdf',
 'USBLC6':'https://www.st.com/resource/en/datasheet/usblc6-2.pdf',
 'THN30WI':'https://www.tracopower.com/products/thn30wi.pdf',
 'THN30':'https://www.tracopower.com/products/thn30.pdf',
 'DDR120':'https://www.meanwell.com/Upload/PDF/DDR-120/DDR-120-SPEC.PDF',
 'WIZ':'https://docs.wiznet.io/Product/ioModule/wiz850io',
}
def ident(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'notruf/erc/v03/'+str(s)))
class Q(str):pass
def parse(text):
    tokens=re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+',text);stack=[];root=None
    for t in tokens:
        if t=='(':
            a=[]
            if stack:stack[-1].append(a)
            else:root=a
            stack.append(a)
        elif t==')':stack.pop()
        else:stack[-1].append(Q(json.loads(t)) if t.startswith('"') else t)
    assert not stack
    return root
def dump(x):
    if isinstance(x,list):return '('+' '.join(dump(y) for y in x)+')'
    if isinstance(x,Q):return json.dumps(str(x),ensure_ascii=False)
    return str(x)
def kids(node,key):return [x for x in node[1:] if isinstance(x,list) and x and x[0]==key]
def one(node,key):return next((x for x in node[1:] if isinstance(x,list) and x and x[0]==key),None)
def walk(node):
    if isinstance(node,list):
        yield node
        for x in node:yield from walk(x)
def prop(node,key):return next((x for x in kids(node,'property') if x[1]==key),None)
def setprop(node,key,value):
    pp=prop(node,key)
    if pp:pp[2]=Q(value)
def fxy(at):return tuple(round(float(x),6) for x in at[1:3])

def add_copyright(tree,b):
    notice='© 2026 Jörg Harzmann'
    title=one(tree,'title_block')
    if title is None:title=['title_block'];tree.append(title)
    title[:]=[v for v in title if not (isinstance(v,list) and v[0]=='comment' and str(v[1])=='1')]
    title.append(['comment','1',Q(notice)])
    tree[:]=[v for v in tree if not (isinstance(v,list) and v[0]=='text' and ('2026 Jörg Harzmann' in str(v[1]) or '2026 Joerg Harzmann' in str(v[1])))]
    paper=one(tree,'paper');height={'A0':841,'A1':594,'A2':420,'A3':297}.get(str(paper[1]))
    if height is None:height=float(paper[3])
    tree.append(['text',Q(notice),['at','12',str(height-9.5),'0'],['effects',['font',['size','1.4','1.4']],['justify','left']],['uuid',ident((b,'copyright-2026'))]])

def stamp_pdf_copyright(path):
    # KiCad's Unicode stroke-font text mapping is unreliable for © / ö in
    # some PDF readers. Use a standard PDF font for this isolated footer.
    from pypdf import PdfReader,PdfWriter
    from reportlab.pdfgen.canvas import Canvas
    from io import BytesIO
    reader=PdfReader(path);writer=PdfWriter();writer.clone_document_from_reader(reader)
    for page in writer.pages:
        overlay=BytesIO();c=Canvas(overlay,pagesize=(float(page.mediabox.width),float(page.mediabox.height)));u=72/25.4
        c.setFillColorRGB(1,1,1);c.rect(11*u,7.5*u,70*u,4*u,stroke=0,fill=1)
        c.setFillColorRGB(.10,.18,.28);c.setFont('Helvetica',7);c.drawString(12*u,8.7*u,'© 2026 Jörg Harzmann');c.save();overlay.seek(0)
        page.merge_page(PdfReader(overlay).pages[0])
    writer.add_metadata({'/Author':'Jörg Harzmann','/Keywords':'© 2026 Jörg Harzmann'})
    temp=path.with_suffix('.copyright.pdf');writer.write(temp);temp.replace(path)
def run_cli(args):
    r=subprocess.run(['docker','run','--rm','--mount',f'type=bind,source={STAGE},target=/work',IMAGE,'kicad-cli']+args,capture_output=True,text=True)
    assert r.returncode in [0,5],(args,r.returncode,r.stdout,r.stderr)
    return r

def corrected_model():
    m=json.loads((ROOT/'output/schaltplaene_serie_v01/Schaltungsmodell_V01.json').read_text(encoding='utf-8'))
    z=next(p for s in m['Z']['sheets'] for p in s['parts'] if p['ref']=='U20')
    for t in z['pins']:
        if 5<=int(t['num'])<=12:t['name']='GND_NC';t['net']='GND'
    sh=next(s for s in m['S']['sheets'] if s['id']=='S03')
    u=next(p for p in sh['parts'] if p['ref']=='U20')
    next(t for t in u['pins'] if t['num']=='26')['net']='PHY_TEST1'
    assert not any(p['ref']=='R205' for s in m['S']['sheets'] for p in s['parts'])
    sh['parts'].append(dict(ref='R205',value='1k5 / TEST1 Pflicht-Pull-up',kind='R',source='ADIN1110',status='V03 Datenblattkorrektur',footprint='',pins=[dict(num='1',name='1',net='+3V3'),dict(num='2',name='2',net='PHY_TEST1')]))
    # This host-side pin never crossed the isolator in V01/V02. The field
    # reset is generated by U4 POR. Mark the unused connector reserve NC.
    j=next(p for s in m['I']['sheets'] for p in s['parts'] if p['ref']=='J1')
    next(t for t in j['pins'] if t['num']=='11')['net']=None
    # Actively isolate the open-drain PSE SDO from push-pull tri-state MISO
    # drivers. This is a real hardware change, not an ERC type exemption.
    zs=next(s for s in m['Z']['sheets'] if any(p['ref']=='U40' for p in s['parts']))
    zp={p['ref']:p for s in m['Z']['sheets'] for p in s['parts']}
    assert 'U41' not in zp and 'C450' not in zp
    next(t for t in zp['U40']['pins'] if t['num']=='10')['net']='PSE_MISO_RAW'
    next(t for t in zp['R350']['pins'] if t['num']=='2')['net']='PSE_MISO_RAW'
    buf=copy.deepcopy(zp['U31']);buf.update(ref='U41',status='V03 SPI-Busentkopplung')
    for t in buf['pins']:t['net']={'1':'PSE_CS_N','2':'PSE_MISO_RAW','3':'GND','4':'SPI_MISO','5':'+3V3'}[t['num']]
    cap=dict(ref='C450',value='100n / 16V',kind='C',source='LVC125',status='V03 U41 Abblockung',footprint='',pins=[dict(num='1',name='1',net='+3V3'),dict(num='2',name='2',net='GND')])
    zs['parts'].extend([buf,cap])
    return m

def pin_roles(p):
    """Exhaustive per-family pin role maps; unknown active parts fail closed."""
    v=p['value'];pins=p['pins'];ref=p['ref'];kind=p['kind'];src='';notes={}
    role={t['num']:'passive' for t in pins}
    def assign(nums,typ):
        for n in str(nums).split():
            assert n in role,(v,n);role[n]=typ
    def pwr():
        for t in pins:
            if re.match(r'^(GND|VSS|EP/GND|VCC|VDD|3V3|AVDD|DVDD)',t['name']):role[t['num']]='power_in'
    if ref.startswith('BT'):
        assign('1','power_out');return role,'battery','Primary battery positive source; return passive.'
    if kind!='IC':return role,'passive','Passive component, switch, connector or magnetic winding.'
    if ref.startswith('Q') or any('DOT' in t['name'] for t in pins):return role,'discrete','Discrete transistor / coupled winding: passive electrical terminals, no fictional logic driver.'
    if v.startswith('ESP32-S3'):
        src='ESP';role={t['num']:'bidirectional' for t in pins};pwr();assign('3 16','input')
        notes['28 29 30']='GPIO35/36/37 reserved for Octal PSRAM in N16R8; explicit NC retained.'
    elif v.startswith('TPS54302'):
        src='TPS54302';assign('1 3','power_in');assign('2','power_out');assign('4 5','input');assign('6','passive')
        notes['6']='Analog bootstrap supply terminal; external BOOT-SW capacitor, not an external supply output.'
    elif v.startswith('THN30'):
        src='THN30WI' if 'WI' in v else 'THN30';assign('1 2','power_in');assign('3 5','power_out');assign('4 6','input')
    elif v.startswith('DDR-120'):
        src='DDR120';assign('TB1.3 TB1.2','power_in');assign('TB2.3 TB2.1','power_out')
        notes['TB2.4 TB2.2']='Parallel terminal of same internal output; passive alias of the respective driven rail.'
    elif v.startswith('USBLC6'):
        src='USBLC6';notes['all']='Passive diode steering array, including VBUS and GND terminals.'
    elif v.startswith('TPS3828'):
        src='TPS3828';assign('1','open_collector');assign('2 5','power_in');assign('3 4','input')
    elif v.startswith('WIZ850io'):
        src='WIZ';assign('J1.1 J1.2 J2.1 J2.2 J2.3','power_in');assign('J1.3 J1.4 J1.5 J2.5','input');assign('J1.6','output');assign('J2.6','tri_state');assign('J2.4','no_connect')
    elif v=='DS3231SN':
        src='DS3231';assign('1 3 4','open_collector');assign('2 13 14','power_in');assign('15','bidirectional');assign('16','input')
        notes['5 6 7 8 9 10 11 12']='Datasheet requires GND despite NC naming; passive tied ground pads, not DNC.'
        notes['4']='RST is open-drain reset output with pushbutton input capability; output drive type retained.'
    elif v.startswith('MCP23'):
        src='MCP';pwr()
        for t in pins:
            if t['name'].startswith(('GPA','GPB')):role[t['num']]='bidirectional'
        assign('15 16 17 18','input');assign('19 20','open_collector')
        if 'MCP23017' in v:assign('11 14','no_connect');assign('12','input');assign('13','bidirectional')
        else:assign('11 12 13','input');assign('14','tri_state')
        notes['19 20']='Wired interrupt outputs require IOCON.ODR=1 before interrupt enable; firmware contract.'
    elif v.startswith('ADIN2111'):
        src='ADIN2111';pwr();assign('1 20 23 40 41 42 44 45','input');assign('4 5 27 28 19 21 43 47 48','bidirectional');assign('22 24','output');assign('39','open_collector');assign('14 37','power_out');assign('15 38','power_in')
        assign('2 3 8 11 25 26 31 34 16 17','no_connect');notes['9 10 32 33']='Analog bypass/reference terminals, passive; must not power external loads.'
        notes['43']='SDO is tri-stated during CS high and samples SPI_CFG0 at reset: bidirectional strap/data function.'
    elif v.startswith('ADIN1110'):
        src='ADIN1110';pwr();assign('1 5 8 13 14 26 29 31 33 37 38 40','input');assign('2 30','bidirectional');assign('3 4 6 7 9 12 15','output');assign('25','open_collector');assign('23','power_out');assign('24','power_in');assign('10 11 18 21 28 32 34 36 39 27','no_connect')
        notes['19 20']='Analog reference bypass terminals, passive; not external supply outputs.'
        notes['26']='TEST1 requires 1.5 kohm pull-up to VDDIO (R205 added in V03).'
    elif v.startswith('SN74LVC1G125'):
        src='LVC125';assign('1 2','input');assign('3 5','power_in');assign('4','tri_state')
    elif v.startswith('SN74LVC1G17'):
        src='LVC17';assign('1','no_connect');assign('2','input');assign('3 5','power_in');assign('4','output')
    elif v.startswith('LTC4296'):
        src='LTC4296';assign('6 21 49','power_in');assign('7 8','power_out');assign('2 23 34 38 42 46','output');assign('10 16 17 18 19 20','open_collector');assign('14','bidirectional')
        assign('1 3 4 9 11 12 13 24 25 26 27 28 29 30 31 32 33 35 36 37 39 40 41 43 44 45 47 48','input');assign('5 15','no_connect')
        notes['22']='RT analog timing resistor terminal, passive.'
    elif v.startswith('LTC9111'):
        src='LTC9111';assign('1 2 5 10 11','input');assign('3 13','power_in');assign('4','power_out');assign('6 7 8 9 12','output')
    elif v.startswith('LDL1117'):
        src='LDL1117';assign('1 3','power_in');assign('2','power_out')
    elif v.startswith('INMP441'):
        src='INMP441';assign('1 3 4 8','input');assign('2','tri_state');assign('5 6 7 9','power_in')
    elif v.startswith('MAX98357'):
        src='MAX98357';pwr();assign('1 2 4 14 16','input');assign('9 10','output');assign('5 6 12 13','no_connect')
    elif v.startswith('SN74AXC4T774'):
        src='AXC';assign('1 2 7 8 9','input');assign('3 4 5 6 11 12 13 14','bidirectional');assign('10 15 16','power_in')
        notes['3 4 5 6 11 12 13 14']='Hardware bidirectional translators; DIR1...4 straps define run-time direction. PCM CLK/SYNC flow modem to ESP.'
    elif v.startswith('SIM7600'):
        src='SIM';pwr();assign('15 20 44','power_out');assign('38 39 62 63','power_in')
        assign('3 4 7 11 16 46 47 54 67 68 72 74 85','input')
        assign('6 8 9 18 19 21 26 29 32 49 51 66 69 70 71 73 75 76','output')
        assign('12 13 17 22 23 24 25 27 28 30 31 33 34 35 36 48 50 52 53 56 83 84 86 87','bidirectional');assign('45 55','open_collector');assign('42','no_connect')
        notes['59 79 82']='RF antenna terminals: passive analog ports.'
    elif v.startswith('ISO7762'):
        src='ISO';assign('1 8 9 16','power_in');assign('2 3 4 5 10 11','input');assign('6 7 12 13 14 15','output')
    elif v.startswith('74HC123'):
        src='HC123';assign('1 2 3 13 14 15','input');assign('4 5 11 12','output');assign('8 16','power_in');notes['6 7 9 10']='External timing RC analog terminals, passive.'
    elif v.startswith('SN74LVC08'):
        src='LVC08';assign('1 2 4 5 9 10 12 13','input');assign('3 6 8 11','output');assign('7 14','power_in')
    elif v.startswith('LM334'):
        src='LM334';assign('5 8','no_connect');notes['1 2 3 4 6 7']='Two-terminal analog current regulator and set resistor; passive electrical current-path terminals.'
    elif v.startswith('H11L1'):
        src='H11L1';assign('3','no_connect');assign('4','open_collector');assign('5 6','power_in');notes['1 2']='Passive optocoupler LED anode/cathode.'
    elif v.startswith('TPS1H200'):
        src='TPS1H200';assign('1 2','input');assign('3','open_collector');assign('4','output');assign('5','bidirectional');assign('6 8 9','power_in');assign('7','power_out')
        notes['4 5']='CL analog current source output; DELAY bidirectional timing/configuration node.'
    else:raise ValueError(('unqualified active part',ref,v))
    assert set(role)=={t['num'] for t in pins}
    return role,src,json.dumps(notes,ensure_ascii=False)

def build_geometry():
    spec=importlib.util.spec_from_file_location('v02',ROOT/'tools/build_stromlauf_v02.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    v.MODEL=corrected_model();v.STAGE=STAGE/'geometry';v.STAGE.mkdir(exist_ok=True)
    v.prepare();v.generate()
    (STAGE/'model_v03.json').write_text(json.dumps(v.MODEL,ensure_ascii=False,indent=2),encoding='utf-8')
    shutil.copyfile(v.STAGE/'report_geometry.json',STAGE/'report_geometry.json')

def convert():
    model=corrected_model();audit=[]
    for b in ['Z','S','I','M']:
        project=b+'_Stromlauf_V03';dest=STAGE/b;dest.mkdir(exist_ok=True)
        tree=parse((STAGE/'geometry'/b/(b+'_Stromlauf_V02.kicad_sch')).read_text(encoding='utf-8'))
        for node in walk(tree):
            for i,val in enumerate(node):
                if isinstance(val,Q):node[i]=Q(str(val).replace('V02','V03'))
        pp={p['ref']:p for s in model[b]['sheets'] for p in s['parts']}
        libs=one(tree,'lib_symbols')
        for lib in kids(libs,'symbol'):
            ref=str(lib[1]).split(':',1)[1].removeprefix(b+'_')
            if ref not in pp:continue
            p=pp[ref];roles,source,note=pin_roles(p)
            for unit in kids(lib,'symbol'):
                for pin in kids(unit,'pin'):
                    num=str(one(pin,'number')[1]);pin[1]=roles[num]
            for t in p['pins']:audit.append([b,ref,p['value'],t['num'],t['name'],t['net'] or 'NC',roles[t['num']],SOURCES.get(source,source),note])
            if source in SOURCES:setprop(lib,'Datasheet',SOURCES[source])
        for sym in kids(tree,'symbol'):
            ref=str(prop(sym,'Reference')[2])
            if ref in pp:
                _,source,_=pin_roles(pp[ref])
                if source in SOURCES:
                    ds=prop(sym,'Datasheet')
                    if ds:ds[2]=Q(SOURCES[source])
        add_copyright(tree,b)
        (dest/(project+'.kicad_sch')).write_text(dump(tree)+'\n',encoding='utf-8')
        (dest/(project+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':project+'.kicad_pro','version':1},'schematic':{'connection_grid_size':1000/25.4}},indent=2),encoding='utf-8')
        save_library(tree,dest)
    with (STAGE/'Pin_Typen_V03.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Board','Referenz','Bauteil','Pin','Funktion','Netz','Elektrischer Typ','Datenblatt','Modellhinweis']);w.writerows(audit)
    (STAGE/'Datenblattquellen_V03.json').write_text(json.dumps(SOURCES,indent=2),encoding='utf-8')
    print('Qualified',len(audit),'physical pins',flush=True)

def save_library(tree,dest):
    libs=copy.deepcopy(one(tree,'lib_symbols'))
    syms=kids(libs,'symbol')
    for s in syms:s[1]=Q(str(s[1]).split(':',1)[1])
    lib=['kicad_symbol_lib',['version','20231120'],['generator','kicad_symbol_editor']]+syms
    (dest/'NotrufV03.kicad_sym').write_text(dump(lib)+'\n',encoding='utf-8')
    table=['sym_lib_table',['version','7'],['lib',['name',Q('NotrufV03')],['type',Q('KiCad')],['uri',Q('${KIPRJMOD}/NotrufV03.kicad_sym')],['options',Q('')],['descr',Q('Projektlokale ERC-qualifizierte Symbole V03')]]]
    (dest/'sym-lib-table').write_text(dump(table)+'\n',encoding='utf-8')

def erc_export(tag):
    counts={}
    for b in ['Z','S','I','M']:
        src=f'/work/{b}/{b}_Stromlauf_V03.kicad_sch'
        erc=run_cli(['sch','erc','--format','json','--severity-all','--exit-code-violations','--output',f'/work/{b}_{tag}.json',src])
        data=json.loads((STAGE/(b+'_'+tag+'.json')).read_text(encoding='utf-8'))
        vv=[v for s in data['sheets'] for v in s['violations']]
        counts[b]=collections.Counter((v['type'],v['severity']) for v in vv)
        print(b,tag,len(vv),str(counts[b]),flush=True)
        run_cli(['sch','export','netlist','--format','kicadxml','--output',f'/work/{b}_Netzliste_V03.xml',src])
    return counts

def pin_positions(tree):
    libs={str(x[1]):x for x in kids(one(tree,'lib_symbols'),'symbol')};out={}
    for inst in kids(tree,'symbol'):
        ref=str(prop(inst,'Reference')[2]);at=one(inst,'at');x,y=fxy(at)
        assert float(at[3])==0
        for unit in kids(libs[str(one(inst,'lib_id')[1])],'symbol'):
            for pin in kids(unit,'pin'):
                px,py=fxy(one(pin,'at'));out[(ref,str(one(pin,'number')[1]))]=(round(x+px,6),round(y-py,6))
    return out

FEEDS={
 'Z':{'CHASSIS':('J1','3'),'GND_IN':('J1','2'),'V24_PROT':('D1','1'),'+55V_PSE':('F2','2'),'+3V3':('L3','2'),
      'SPE_AH1':('FB30','2'),'SPE_AL1':('FB31','2'),'SPE_AH2':('FB32','2'),'SPE_AL2':('FB33','2')},
 'S':{'CHASSIS':('J1','3'),'PD_IN':('D41','1'),'PD_GND':('Q41','1'),'PD_OUT':('Q45','1'),'PHY_AH':('FB20','2'),'PHY_AL':('FB21','2')},
 'I':{'CHASSIS':('J2','5'),'F_GND':('J2','4'),'RAIL5':('F1','2'),'RAIL12':('F2','2'),'RAIL24':('F3','2'),'F_5V':('D4','1'),
      '+5V':('J1','1'),'+3V3':('J1','3'),'GND':('J1','2'),
      **{f'DO{i}_VS':(f'D{520+(i-1)*20}','1') for i in range(1,9)}},
 'M':{'GND':('J1','3'),'+5V':('J1','1'),'+3V3':('J1','17'),'VBAT':('L1','2')}
}

def trim_tails(tree):
    """Split at electrical anchors and prune only open, unloaded wire leaves."""
    wires=kids(tree,'wire');anchors=set(pin_positions(tree).values())
    anchors|={fxy(one(x,'at')) for key in ['label','global_label','hierarchical_label'] for x in kids(tree,key)}
    points=anchors|{fxy(pt) for w in wires for pt in kids(one(w,'pts'),'xy')}
    bx=collections.defaultdict(list);by=collections.defaultdict(list)
    for x,y in points:bx[x].append(y);by[y].append(x)
    edges={};adj=collections.defaultdict(set)
    for w in wires:
        a,z=[fxy(p) for p in kids(one(w,'pts'),'xy')]
        assert a[0]==z[0] or a[1]==z[1]
        ps=sorted(([(a[0],y) for y in bx[a[0]] if min(a[1],z[1])<=y<=max(a[1],z[1])]) if a[0]==z[0] else [(x,a[1]) for x in by[a[1]] if min(a[0],z[0])<=x<=max(a[0],z[0])])
        for p,r in zip(ps,ps[1:]):
            key=tuple(sorted([p,r]));edges[key]=w;adj[p].add(key);adj[r].add(key)
    todo=collections.deque(p for p,ee in adj.items() if len(ee)==1 and p not in anchors);removed=0
    while todo:
        p=todo.popleft()
        if p in anchors or len(adj[p])!=1:continue
        e=next(iter(adj[p]));del edges[e];removed+=1
        for v in e:
            adj[v].remove(e)
            if len(adj[v])==1 and v not in anchors:todo.append(v)
    tree[:]=[x for x in tree if not isinstance(x,list) or x[0]!='wire']
    for i,((a,z),w) in enumerate(edges.items()):
        tree.append(['wire',['pts',['xy',str(a[0]),str(a[1])],['xy',str(z[0]),str(z[1])]],copy.deepcopy(one(w,'stroke')),['uuid',ident(('pruned',one(w,'uuid')[1],a,z))]])
    return removed

def repair():
    model=corrected_model();audit=[];changes=[]
    flag=parse('(symbol "NotrufV03:PWR_FLAG" (power) (pin_names hide) (pin_numbers hide) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 0 0) (effects (font (size 1 1)) hide)) (property "Value" "PWR_FLAG" (at 0 0 0) (effects (font (size 1 1)) hide)) (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy -0.8 0.8) (xy 0 1.6) (xy 0.8 0.8) (xy 0 0)) (stroke (width 0.15) (type default)) (fill (type none)))) (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))')
    for b in ['Z','S','I','M']:
        path=STAGE/b/f'{b}_Stromlauf_V03.kicad_sch';tree=parse(path.read_text(encoding='utf-8'));lib=one(tree,'lib_symbols')
        # Hidden stacked power inputs acquire global net names in KiCad. Keep
        # the physical pins stacked, but hide their text rather than the pin.
        for sym in kids(lib,'symbol'):
            for un in kids(sym,'symbol'):
                for pin in kids(un,'pin'):
                    if 'hide' in pin:
                        pin.remove('hide')
                        for k in ['name','number']:
                            eff=one(one(pin,k),'effects')
                            if 'hide' not in eff:eff.append('hide')
                            # KiCad pin text ignores effects.hide while plotting;
                            # zero text size suppresses only duplicate graphics.
                            size=one(one(eff,'font'),'size');size[1:]=['0','0']
        data=json.loads((STAGE/f'{b}_typed.json').read_text(encoding='utf-8'))
        vv=[v for s in data['sheets'] for v in s['violations']]
        dangling={it['uuid'] for v in vv if v['type']=='label_dangling' for it in v['items']}
        for lab in kids(tree,'label'):
            if str(one(lab,'uuid')[1]) in dangling:
                assert b=='I' and lab[1]=='IO_RST_H_N'
                z=pin_positions(tree)[('J1','11')]
                tree.remove(lab)
                tree.append(['no_connect',['at',str(z[0]),str(z[1])],['uuid',ident((b,'reserved-reset-terminal-NC'))]])
        removed=trim_tails(tree);changes.append({'board':b,'unloaded_wire_leaves_removed':removed,'unused_reserved_connector_pins_marked_NC':len(dangling)})
        positions=pin_positions(tree);pp={p['ref']:p for s in model[b]['sheets'] for p in s['parts']}
        lib.append(copy.deepcopy(flag));root=str(one(tree,'uuid')[1]);project=b+'_Stromlauf_V03'
        for i,(net,(ref,num)) in enumerate(FEEDS[b].items(),1):
            assert next(t['net'] for t in pp[ref]['pins'] if t['num']==num)==net,(b,net,ref,num)
            x,y=positions[(ref,num)];fid=ident((b,'flag',net));rr=f'#FLG{i:03}'
            inst=parse(f'(symbol (lib_id "NotrufV03:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid {fid}) (property "Reference" "{rr}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (property "Value" "PWR_FLAG" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (pin "1" (uuid {ident((b,net,"pin"))})) (instances (project "{project}" (path "/{root}" (reference "{rr}") (unit 1)))))')
            tree.append(inst);audit.append([b,rr,net,ref,num,'Externe Einspeisung / Versorgung hinter passivem Schutz-, Filter- oder Schaltelement; keine neue Energiequelle.'])
        path.write_text(dump(tree)+'\n',encoding='utf-8');save_library(tree,STAGE/b)
    with (STAGE/'Versorgungseinspeisungen_V03.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Board','Flag','Netz','Einspeisepunkt','Pin','Begruendung']);w.writerows(audit)
    (STAGE/'Zeichnungsbereinigung_V03.json').write_text(json.dumps(changes,indent=2),encoding='utf-8')
    print('Repair',changes,flush=True)

def verify_native():
    import xml.etree.ElementTree as ET
    model=corrected_model();result=[];audit=[];total=0
    for b in ['Z','S','I','M']:
        expected={p['ref']:p for s in model[b]['sheets'] for p in s['parts']};nets=collections.defaultdict(set)
        for ref,p in expected.items():
            for t in p['pins']:
                if t['net']:nets[t['net']].add((ref,t['num']))
        tree=ET.parse(STAGE/f'{b}_Netzliste_V03.xml');actual={};ng={};ptypes={}
        comps={c.get('ref'):c for c in tree.findall('.//components/comp') if not c.get('ref').startswith('#')}
        assert set(comps)==set(expected),(b,'component set')
        for net in tree.findall('.//nets/net'):
            name=net.get('name');ns={(n.get('ref'),n.get('pin')) for n in net.findall('node') if not n.get('ref').startswith('#')};ng[name]=ns
            for n in net.findall('node'):
                if n.get('ref').startswith('#'):continue
                k=(n.get('ref'),n.get('pin'));actual[k]=name;ptypes[k]=n.get('pintype')
        count=0
        for ref,p in expected.items():
            assert comps[ref].findtext('value')==p['value'],(b,ref,'value')
            roles,_,_=pin_roles(p)
            for t in p['pins']:
                key=(ref,t['num']);got=actual.get(key);want=t['net']
                if want:assert got is not None and ng[got]==nets[want],(b,key,want,got,'net pins differ')
                else:assert got is None or ng[got]=={key},(b,key,'NC joined')
                if key in ptypes:assert ptypes[key].split('+')[0]==roles[t['num']],(b,key,ptypes[key],roles[t['num']])
                audit.append([b,ref,p['value'],t['num'],t['name'],want or 'NC',got or 'NC',roles[t['num']]]);count+=1
        # Ensure project-local and embedded definitions stay exactly equal.
        sch=parse((STAGE/b/f'{b}_Stromlauf_V03.kicad_sch').read_text(encoding='utf-8'))
        ext=parse((STAGE/b/'NotrufV03.kicad_sym').read_text(encoding='utf-8'))
        libmap={str(s[1]):s for s in kids(ext,'symbol')}
        for lib in kids(one(sch,'lib_symbols'),'symbol'):
            cp=copy.deepcopy(lib);cp[1]=Q(str(cp[1]).split(':',1)[1]);assert cp==libmap[str(cp[1])]
        result.append(dict(board=b,parts=len(expected),pins=count,net_pin_sets='exact match',pin_types='verified in native XML',project_library='identical to embedded symbols'));total+=count
    assert sum(r['parts'] for r in result)==633 and total==2155
    with (STAGE/'Pinabgleich_V03.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Board','Referenz','Bauteil','Pin','Funktion','Sollnetz','KiCad-Netz','Pintyp']);w.writerows(audit)
    print('Native validation',result,flush=True)
    return result

def final_export():
    # Put the observed ERC state into the drawing, then recheck the delivered
    # files themselves. All rules retain KiCad defaults; there are no waivers.
    for b in ['Z','S','I','M']:
        data=json.loads((STAGE/f'{b}_repaired.json').read_text(encoding='utf-8'))
        assert not [v for s in data['sheets'] for v in s['violations']],(b,'ERC must be clean')
        p=STAGE/b/f'{b}_Stromlauf_V03.kicad_sch';tree=parse(p.read_text(encoding='utf-8'))
        for li in kids(one(tree,'lib_symbols'),'symbol'):
            if str(li[1]).split(':',1)[1].startswith(b+'_BT'):
                names=one(li,'pin_names')
                if names is None:li.append(['pin_names','hide'])
                elif 'hide' not in names:names.append('hide')
            for un in kids(li,'symbol'):
                for pin in kids(un,'pin'):
                    for key in ['name','number']:
                        eff=one(one(pin,key),'effects')
                        if eff and 'hide' in eff:
                            size=one(one(eff,'font'),'size');size[1:]=['0','0']
        for tx in kids(tree,'text'):
            if tx[1]=='Entwicklungsentwurf / elektrische Freigabe offen':tx[1]=Q('ERC: 0 Fehler / 0 Warnungen | Entwicklungsentwurf')
        add_copyright(tree,b)
        p.write_text(dump(tree)+'\n',encoding='utf-8')
        save_library(tree,STAGE/b)
    counts=erc_export('final')
    assert all(not c for c in counts.values())
    for b in ['Z','S','I','M']:
        src=f'/work/{b}/{b}_Stromlauf_V03.kicad_sch'
        for args in [
            ['sch','erc','--format','report','--severity-all','--exit-code-violations','--output',f'/work/{b}_ERC_V03.rpt',src],
            ['sch','export','pdf','--exclude-drawing-sheet','--no-background-color','--output',f'/work/{b}_Stromlauf_V03.pdf',src]]:
            r=run_cli(args);assert r.returncode==0,(args,r.stdout,r.stderr)
        stamp_pdf_copyright(STAGE/f'{b}_Stromlauf_V03.pdf')
    boards=verify_native()
    from pypdf import PdfReader,PdfWriter
    import hashlib
    geo={r['board']:r for r in json.loads((STAGE/'report_geometry.json').read_text())};merged=PdfWriter()
    for r in boards:
        b=r['board'];p=STAGE/f'{b}_Stromlauf_V03.pdf';pdf=PdfReader(p);assert len(pdf.pages)==1
        page=pdf.pages[0];g=geo[b]
        assert abs(float(page.mediabox.width)*25.4/72-g['width_mm'])<.1
        assert abs(float(page.mediabox.height)*25.4/72-g['height_mm'])<.1
        r.update(format=g['format'],pages=1,erc_errors=0,erc_warnings=0,erc_exclusions=0,pdf_sha256=hashlib.sha256(p.read_bytes()).hexdigest());merged.append(p)
    merged.add_metadata({'/Title':'Notruf V03 - ERC-gepruefte Stromlaufplaene','/Author':'Jörg Harzmann','/Subject':'Zentrale / Sprechstelle / 8 DI-8 DO / LTE-VoLTE; nativer KiCad-Export','/Keywords':'© 2026 Jörg Harzmann'})
    merged.write(STAGE/'Schaltplaene_Notruf_V03_ERC.pdf')
    assert len(PdfReader(STAGE/'Schaltplaene_Notruf_V03_ERC.pdf').pages)==4
    (STAGE/'Schaltungsmodell_V03.json').write_text(json.dumps(corrected_model(),ensure_ascii=False,indent=2),encoding='utf-8')
    original=json.loads((ROOT/'output/schaltplaene_serie_v01/Schaltungsmodell_V01.json').read_text(encoding='utf-8'));diff=[]
    for b in ['Z','S','I','M']:
        old={p['ref']:p for s in original[b]['sheets'] for p in s['parts']};new={p['ref']:p for s in corrected_model()[b]['sheets'] for p in s['parts']}
        assert not set(old)-set(new)
        assert set(new)-set(old)=={'Z':{'U41','C450'},'S':{'R205'},'I':set(),'M':set()}[b]
        for ref,p in new.items():
            if ref not in old:diff.append([b,ref,'Neues Bauteil','',p['value']]);continue
            assert p['value']==old[ref]['value']
            op={t['num']:t for t in old[ref]['pins']}
            for t in p['pins']:
                if t['net']!=op[t['num']]['net']:diff.append([b,ref,'Pin '+t['num'],op[t['num']]['net'] or 'NC',t['net'] or 'NC'])
    with (STAGE/'Schaltungsaenderungen_V03.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Board','Referenz','Aenderung','Vorher','Nachher']);w.writerows(diff)
    report=dict(version='V03',date='2026-12-12',copyright='© 2026 Jörg Harzmann',kicad='9.0.2',parts=633,physical_pins=2155,erc_errors=0,erc_warnings=0,erc_exclusions=0,disabled_rules=[],connection_grid_mm=1.0,boards=boards,changes=diff,
        method='Native KiCad CLI ERC --severity-all --exit-code-violations. Jede Netz-Pinmenge gegen das korrigierte Schaltungsmodell geprueft. Bauteile, Werte, Pin-Typen und Projektbibliotheken abgeglichen.',
        limits='ERC ist keine Fertigungsfreigabe. Footprints, Magnetics-Padzuordnung, Leistungs-/Schutzauslegung sowie Hardware-, EMV- und Systempruefung bleiben offen.')
    (STAGE/'Pruefbericht_ERC_V03.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    readme='''# Notruf V03 - elektrische Pin-Typen und ERC

© 2026 Jörg Harzmann

Vier bearbeitbare Einblatt-Schaltplaene mit projektlokalen Symbolbibliotheken und nativen KiCad-PDF-Exporten. Gesamt-PDF: vier Seiten. KiCad CLI 9.0.2.

## Ergebnis

Alle vier gelieferten Schaltplaene: 0 ERC-Fehler, 0 ERC-Warnungen, 0 Ausschluesse. Alle Standardregeln bleiben aktiv. Das Verbindungsraster ist passend zur bestehenden Zeichnung auf 1,0 mm eingestellt. Die erste Pin-Typ-Pruefung und die abschliessenden nativen JSON-/Textberichte liegen unter ERC/.

633 Bauteile und 2155 physische Pins. Jede elektrische Netz-Pinmenge wurde gegen das korrigierte Schaltungsmodell verglichen, einschliesslich aller gestapelten Pins und beabsichtigten NC-Anschluesse. Die nativen XML-Pin-Typen und eingebetteten/lokalen Bibliotheksdefinitionen stimmen ueberein. Pin_Typen_V03.csv und Pinabgleich_V03.csv enthalten die vollstaendige Zuordnung mit Datenblattquellen.

## Konkrete Aenderungen

- Zentrale U20 / DS3231SN: Pins 5...12 gemaess Datenblatt an GND. Die vorherige NC-Kennzeichnung war falsch.
- Sprechstelle U20 / ADIN1110: TEST1, Pin 26, erhaelt den vorgeschriebenen 1,5-kOhm-Pull-up R205 nach VDDIO / +3V3. TEST2 bleibt unbeschaltet.
- Zentrale U40 / LTC4296: SDO Pin 10 und Pull-up R350 liegen jetzt auf PSE_MISO_RAW. Neuer U41 / SN74LVC1G125 puffert diesen Rueckkanal auf SPI_MISO; /OE wird durch PSE_CS_N gesteuert. C450 = 100 nF ist die lokale Abblockung. Der Open-Drain-Ausgang wird damit physisch vom gemeinsamen Tri-State-Bus entkoppelt, ohne seinen korrekten ERC-Typ umzudeklarieren.
- I/O J1 Pin 11: im bisherigen Entwurf nur als unbenutztes IO_RST_H_N-Einzelnetz vorhanden, ohne Verbindung ueber den Isolator. Jetzt explizit NC / Reserve. Der Feldreset IO_RST_N entsteht weiterhin lokal durch U4 aus POR_RC. Es wurde keine bisher vorhandene Host-Reset-Funktion entfernt.
- Offene, unbelastete Leitungsenden wurden entfernt. Echte Einspeisepunkte und Versorgungen hinter passiven Filtern, Schutzdioden, Sicherungen oder Schaltstufen besitzen dokumentierte PWR_FLAG-Symbole. Diese markieren Versorgungsquellen fuer ERC; sie ueberbruecken keine Bauteile und erzeugen keine physische Spannungsquelle.
- Gestapelte Versorgungspins bleiben elektrisch explizit angeschlossen. Nur ihre doppelten Texte sind verborgen; versteckte power_in-Pins erzeugen dadurch keine ungewollten globalen Aliasnamen mehr.

## Elektrische Modellierung und Firmwarebedingungen

Digitale Ein-/Ausgaenge, bidirektionale GPIOs, Tri-State-SPI-Ausgaenge, Open-Drain-Ausgaenge sowie power_in/power_out sind nach Funktion getrennt. Nur echte NC/DNC-Pins verwenden no_connect. Analoge Referenz-/Bootstrap-/RC-Anschluesse und passive Strompfade werden passend als passive modelliert; kein pauschales Passivsetzen aktiver ICs.

Die zusammengeschalteten MCP23017/MCP23S17-Interruptausgaenge erfordern IOCON.ODR=1 vor dem Aktivieren der Interrupts. Alle SPI-Chip-Selects muessen gegenseitig verriegelt sein; PSE-Zugriffe beachten die LTC4296-Timinggrenzen. SIM7600 liefert PCM_CLK und PCM_SYNC; der ESP32 wird hierfuer als PCM/I2S-Slave betrieben. Die AXC-DIR-Beschaltung bleibt erhalten.

## Entwurfsgrenzen

ERC prueft die elektrischen Verbindungsregeln des Schemas und ersetzt keine Fertigungs- oder Systemfreigabe. Footprints, konkrete Magnetics-Padzuordnung, Strom-/Spannungs-/Schutzdimensionierung, Leiterplattenlayout und praktische Funktions-, Audio-, EMV- und Notrufpruefungen sind weiterhin offen. Ausgangsstrom bisher vorlaeufig 0,5 A je Kanal. Die Normen- und Serienqualifikation ist kein Bestandteil dieses ERC-Schrittes.

## Verwendung

Je Baugruppe KiCad/<Z|S|I|M>/<Kennung>_Stromlauf_V03.kicad_pro oeffnen. NotrufV03.kicad_sym und sym-lib-table liegen daneben und gehoeren zum Projekt. Die Bibliotheken verwenden KIPRJMOD; es ist keine zentrale Bibliotheksinstallation erforderlich.

PDF/ enthaelt die vier Einzelblaetter. Netzlisten/ enthaelt native XML-Exporte. ERC/ enthaelt native Abschlussberichte und die erste Pruefung nach Pin-Typ-Zuweisung. CSV/JSON-Dateien dokumentieren alle Pin-Typen, Einspeisepunkte und Schaltungsaenderungen. Generatoren im Ursprungsprojekt: tools/build_stromlauf_v02.py und tools/qualify_erc_v03.py. Die Regeneration benoetigt die V01-Projektquellen und das lokale KiCad-Docker-Image.
'''
    readme+='\n## Blattgroessen\n\n'+''.join(f'- {r["board"]}: {r["format"]}, ein Blatt.\n' for r in boards)
    (STAGE/'README_ERC_V03.md').write_text(readme,encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

def package():
    import zipfile,hashlib
    # A second native validation immediately before publishing the artifacts.
    verify_native();OUT.mkdir(parents=True,exist_ok=True)
    combined='Schaltplaene_Notruf_V03_ERC.pdf'
    for b in ['Z','S','I','M']:
        data=json.loads((STAGE/f'{b}_final.json').read_text());assert not [v for s in data['sheets'] for v in s['violations']]
        shutil.copytree(STAGE/b,OUT/'KiCad'/b,dirs_exist_ok=True)
        for sub,src,name in [('PDF',f'{b}_Stromlauf_V03.pdf',f'{b}_Stromlauf_V03.pdf'),('Netzlisten',f'{b}_Netzliste_V03.xml',f'{b}_Netzliste_V03.xml'),('ERC',f'{b}_final.json',f'{b}_ERC_V03.json'),('ERC',f'{b}_ERC_V03.rpt',f'{b}_ERC_V03.rpt'),('ERC',f'{b}_initial.json',f'{b}_ERC_Erste_PinTyp_Pruefung.json')]:
            (OUT/sub).mkdir(exist_ok=True);shutil.copyfile(STAGE/src,OUT/sub/name)
    names=[combined,'Pin_Typen_V03.csv','Pinabgleich_V03.csv','Versorgungseinspeisungen_V03.csv','Schaltungsaenderungen_V03.csv','Zeichnungsbereinigung_V03.json','Pruefbericht_ERC_V03.json','Datenblattquellen_V03.json','Schaltungsmodell_V03.json','README_ERC_V03.md']
    for name in names:shutil.copyfile(STAGE/name,OUT/name)
    shutil.copyfile(STAGE/combined,ROOT/'output'/combined)
    archive='Schaltplaene_Notruf_V03_KiCad_ERC.zip'
    with zipfile.ZipFile(STAGE/archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in OUT.rglob('*'):
            if f.is_file():z.write(f,Path('schaltplaene_erc_v03')/f.relative_to(OUT))
        for f in ['build_stromlauf_v02.py','qualify_erc_v03.py']:z.write(ROOT/'tools'/f,Path('tools')/f)
    with zipfile.ZipFile(STAGE/archive) as z:assert z.testzip() is None
    shutil.copyfile(STAGE/archive,ROOT/'output'/archive)
    for p in [ROOT/'output'/combined,ROOT/'output'/archive]:
        assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((STAGE/p.name).read_bytes()).digest()
        print(str(p),p.stat().st_size,flush=True)

if __name__=='__main__':
    if '--finalize' in sys.argv:final_export()
    elif '--package' in sys.argv:package()
    elif '--full' in sys.argv:
        for b in ['Z','S','I','M']:
            if not (STAGE/f'{b}_initial.json').exists() and (STAGE/f'{b}_typed.json').exists():shutil.copyfile(STAGE/f'{b}_typed.json',STAGE/f'{b}_initial.json')
        build_geometry();convert();erc_export('typed')
        for b in ['Z','S','I','M']:
            if not (STAGE/f'{b}_initial.json').exists():shutil.copyfile(STAGE/f'{b}_typed.json',STAGE/f'{b}_initial.json')
        repair();erc_export('repaired')
    elif '--repair' in sys.argv:convert();repair();erc_export('repaired')
    elif '--erc' in sys.argv:erc_export('typed')
    else:build_geometry();convert();erc_export('typed')
