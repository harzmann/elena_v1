"""KiCad 9 electrical prototype PCB development, executed in the KiCad container.

No waived DRC errors. Sources, mappings and routing status are exported separately.
"""
from pathlib import Path
import json, csv, re, math, collections, itertools, shutil, sys, hashlib
import pcbnew as k

S=Path('/work'); LIB=Path('/usr/share/kicad/footprints'); FP=S/'NotrufV02.pretty'
FP.mkdir(exist_ok=True)
MODEL=json.loads((S/'source_model.json').read_text())
PLACEMENT=json.loads((S/'placement_v01.json').read_text())
PLACEMENT['modules']['I'].update(width=210.2,outer=213.8,case='CNC 210.0',order='65610210',cover='CNC 210.0 F-G / 65622210',drawing='1K 5465.023.02')
V=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6))
MM=lambda x:x/1e6
COPYRIGHT='© 2026 Jörg Harzmann'


def custom(name,w,h,pads,description,extra=''):
    text=['(footprint "'+name+'" (version 20241229) (generator pcbnew) (layer "F.Cu")',
          '(descr '+json.dumps(description)+')',
          '(property "Reference" "REF**" (at 0 '+str(-h/2-1)+') (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
          '(property "Value" '+json.dumps(name)+' (at 0 '+str(h/2+1)+') (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
    for layer,margin,width in [('F.Fab',0,.1),('F.CrtYd',.5,.05)]:
        text.append(f'(fp_rect (start {-w/2-margin} {-h/2-margin}) (end {w/2+margin} {h/2+margin}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))')
    text.append(f'(fp_line (start {-w/2} {-h/2}) (end {-w/2+1} {-h/2}) (stroke (width 0.15) (type default)) (layer "F.SilkS"))')
    for num,x,y,pw,ph,drill in pads:
        typ='thru_hole' if drill else 'smd'; shape='rect' if num in ['1','J1.1'] else ('oval' if drill else 'roundrect')
        layers='"*.Cu" "*.Mask"' if drill else '"F.Cu" "F.Paste" "F.Mask"'
        text.append(f'(pad "{num}" {typ} {shape} (at {x} {y}) (size {pw} {ph}) '+(f'(drill {drill}) ' if drill else '')+f'(layers {layers})'+(' (roundrect_rratio 0.15)' if shape=='roundrect' else '')+')')
    text.extend([extra,')']);(FP/(name+'.kicad_mod')).write_text('\n'.join(text))


def custom_library():
    # Physical top views; numbering is deliberately nonsequential on SIM7600.
    pads=[]
    for i,n in enumerate(list(range(1,21))+[81]):pads.append((str(n),-15,-9.5+i,1.8,.6,0))
    for i,n in enumerate([84]+list(range(21,41))+[83]):pads.append((str(n),-10.5+i,15,.6,1.8,0))
    for i,n in enumerate([82]+list(range(41,61))+[85]):pads.append((str(n),15,10.5-i,1.8,.6,0))
    for i,n in enumerate([87]+list(range(61,81))+[86]):pads.append((str(n),10.5-i,-15,.6,1.8,0))
    assert len(pads)==87 and len({p[0] for p in pads})==87
    custom('SIMCom_SIM7600E-H_LCC87',30,30,pads,'SIM7600 hardware design V1.09 pp13/20; perimeter pads 1.8 x0.6, pitch1, nonsequential corner pins81..87.')
    custom('Bourns_DR334A',9,5.8,[(str(n),x,y,2,1.2,0) for n,x,y in [(1,-3.75,-1.25),(2,-3.75,1.25),(3,3.75,1.25),(4,3.75,-1.25)]],'Bourns DR334A recommended landpattern; winding1=1-4 winding2=2-3, dots1/2.')
    custom('TDK_ICI70CGI',9.4,6,[(str(n),x,y,2.85,1.2,0) for n,x,y in [(1,-3.675,-1.25),(4,-3.675,1.25),(3,3.675,1.25),(2,3.675,-1.25)]],'TDK ICI70CGI drawing IND0163-B; primary1-4 secondary2-3.')
    custom('Coilcraft_MSD7342',7.5,7.5,[(str(n),x,y,1.1,2.1,0) for n,x,y in [(2,-.85,-2.7),(1,.85,-2.7),(3,-.85,2.7),(4,.85,2.7)]],'Coilcraft document621-1 top landpattern; winding1=1-3 winding2=2-4, dots1/2. Keep corner metal areas clear.')
    pads=[(f'J{j}.{i+1}',x,-6.1+i*2.54,1.8,1.8,1.0) for j,x in [(1,-10.16),(2,10.16)] for i in range(6)]
    custom('WIZnet_WIZ850io_DirectTHT',23,25,pads,'WIZ850io manufacturer top-view drawing: header spacing20.32, pitch2.54, first pin6.4 from modulefront; modulefront y=-12.5; jack overhang2.7. Direct solder, no tall socket.')


def select(p,b):
    """Returns a concrete library landpattern and explicit physical-pad aliases."""
    v,r,t=p['value'],p['ref'],p['kind']; n=len(p['pins']); remap={}; note=''
    if v.startswith('SIM7600'):return 'NotrufV02:SIMCom_SIM7600E-H_LCC87',remap,'SIMCom hardware design V1.09 pp13,20'
    if v.startswith('WIZ850'):return 'NotrufV02:WIZnet_WIZ850io_DirectTHT',remap,'WIZnet mechanical drawing; direct solder, native RJ45 at lower edge'
    if v.startswith('DR334'):return 'NotrufV02:Bourns_DR334A',{'1':'A1','4':'A2','2':'B1','3':'B2'},'Bourns DR334A: dots1/2; logical A1/A2=1/4, B1/B2=2/3'
    if v.startswith('ICI70'):return 'NotrufV02:TDK_ICI70CGI',{'1':'P1','4':'P2','2':'S1','3':'S2'},'TDK IND0163-B, winding1-4 and2-3'
    if v.startswith('MSD7342'):return 'NotrufV02:Coilcraft_MSD7342',remap,'Coilcraft621-1, dots1/2 and winding1-3/2-4'
    if v.startswith('THN30'):f='Converter_DCDC:Converter_DCDC_TRACO_THN30-xxxx_THT';note='THN30WI 2026-04-15 p5; +VIN1,-VIN2,+OUT3,TRIM4,-OUT5,REMOTE6'
    elif v.startswith('ESP32'):f='RF_Module:ESP32-S3-WROOM-1';note='Espressif WROOM1; EP41 incl. thermal pad array; antenna keepout'
    elif v.startswith('ADIN2111'):f='Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm_ThermalVias';note='ADI CP-48-13; EP49 GND, 5.6mm square'
    elif v.startswith('LTC4296'):f='Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.3x5.3mm_ThermalVias';note='ADI UK48 05-08-7073; EP49 GND'
    elif v.startswith('TPS54302'):f='Package_TO_SOT_SMD:SOT-23-6';note='TI DDC6:1GND,2SW,3VIN,4FB,5EN,6BOOT'
    elif v.startswith(('TPS3828','SN74LVC1G')):f='Package_TO_SOT_SMD:SOT-23-5'
    elif v.startswith('MCP23'):f='Package_SO:SOIC-28W_7.5x17.9mm_P1.27mm';note='Microchip /SO wide SOIC28'
    elif v.startswith('DS3231'):f='Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm';note='DS3231SN wide SOIC; pins5..12 tied GND per data sheet'
    elif v.startswith('ISO7762'):f='Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm';note='TI ISO7762FDW wide SOIC16, input/output directions per V03'
    elif v.startswith('SN74AXC'):f='Package_SO:TSSOP-16_4.4x5mm_P0.65mm';note='TI PW16, 1..16 identity'
    elif v.startswith('SN74LVC08'):f='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
    elif v.startswith('74HC123'):f='Package_SO:TSSOP-16_4.4x5mm_P0.65mm';note='Nexperia 74HC123PW, SOT403-1'
    elif v.startswith('LM334'):f='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm';note='LM334M/NOPB standard M variant, not SM: R1,V-2/3/6/7,V+4,NC5/8'
    elif v.startswith('H11L1'):f='Package_DIP:DIP-6_W7.62mm';note='onsemi H11L1M DIP6; 1A2K3NC4VO5GND6VCC'
    elif v.startswith('TPS1H200'):f='Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.73x1.85mm_ThermalVias';note='TI DGN8 PowerPAD; EP9 GND'
    elif v.startswith('LDL1117'):f='Package_TO_SOT_SMD:SOT-223-3_TabPin2';note='ST SOT223:1GND2OUT/TAB3IN'
    elif v.startswith('USBLC6'):f='Package_TO_SOT_SMD:SOT-23-6'
    elif v.startswith('PSMN'):f='Package_TO_SOT_SMD:LFPAK33';remap={'5':'mb'};note='LFPAK33 physical drain5 maps to V03 mb; S1/2/3,G4'
    elif r.startswith('Q'):f='Package_TO_SOT_SMD:SOT-23';note='Concrete SOT23 pinout checked: B/G1,E/S2,C/D3'
    elif r.startswith('BT'):f='Battery:BatteryHolder_MYOUNG_BS-07-A1BJ001_CR2032'
    elif r.startswith('JP'):f='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
    elif r.startswith('SW') and ('SP3T' in v or 'Jumper 5/12/24V' in v):
        f='Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical';remap={'1':'1','3':'2','5':'3','2':'4','4':'4','6':'4'};note='Voltage selection implemented as ONE 2.54mm jumper per channel: physical1-2=5V,3-4=12V,5-6=24V; physical2/4/6 common. Configure power-off; 3A-rated header and jumper required.'
    elif r.startswith('SW'):f='Button_Switch_SMD:SW_SPST_TL3342';note='E-Switch TL3342, duplicate same-number switch terminals retained'
    elif t=='J':
        if 'USB-C' in v:f='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12';note='HRO TYPE-C-31-M-12; shared A/B power pads and S1 shield aliases retained'
        elif 'microSD' in v:f='Connector_Card:microSD_HC_Wuerth_693072010801';remap={'9':'S'}
        elif 'Nano-SIM' in v:f='Connector_Card:nanoSIM_GCT_SIM8060-6-0-14-00';remap={'SH':'5'};note='GCT SIM8060 shell tied GND through physical SH -> logical5; no detect switch'
        elif 'U.FL' in v:f='Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical';note='KiCad Hirose pad1 RF, two pad2 ground contacts; V03 logical2/3 are the same GND net'
        elif '2x9' in v:f='Connector_IDC:IDC-Header_2x09_P2.54mm_Vertical'
        elif '2x6' in v:f='Connector_IDC:IDC-Header_2x06_P2.54mm_Vertical'
        elif 'Messpunkte' in v or 'Statusanzeige' in v or 'USB-Service' in v:f=f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical'
        else:f=f'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-{n}-5.08_1x{n:02d}_P5.08mm_Horizontal';note='Phoenix MKDS1.5 pitch5.08; case terminal cover adaptation required'
    elif t=='R':
        pkg='2512' if '/ 1W' in v else '1210' if '/ 0.5W' in v else '1206' if any(s in v for s in ['0.25W','1206','1M /','0R68']) else '0805';dim={'2512':'6332','1210':'3225','1206':'3216','0805':'2012'}[pkg];f=f'Resistor_SMD:R_{pkg}_{dim}Metric';note='Resistance/tolerance per source; 2512>=1W,1210>=0.5W,1206>=0.25W; voltage rating separately in BOM'
    elif t=='C':
        if any(s in v for s in ['100u','220u','470u']) or ('47u' in v and '100V' in v):
            dia,h=('10',10.5) if '100V' in v else ('8',10.5) if '50V' in v or '470u' in v else ('6.3',7.7)
            f=f'Capacitor_SMD:CP_Elec_{dia}x{h}';note='Polarized aluminium capacitor: source1 plus,2 minus; voltage and capacitance per source'
        else:
            pkg='2220' if '160V' in v else '1210' if ('100V' in v and any(s in v for s in ['1u','220n','2u2'])) or '10u / 50V' in v else '1206' if any(s in v for s in ['22u','100V','1u / 50V']) else '0805'
            dim={'2220':'5750','1210':'3225','1206':'3216','0805':'2012'}[pkg];f=f'Capacitor_SMD:C_{pkg}_{dim}Metric';note='Unpolarized MLCC; rating per source, default16V, C0G for pF; DC-bias qualification required'
    elif t=='F':f='Fuse:Fuse_Littelfuse-NANO2-451_453';note='Littelfuse453 time-lag, source current, voltage>=125V; package6.1x2.69'
    elif t=='LED':f='LED_SMD:LED_0805_2012Metric';note='1 cathode,2 anode'
    elif t in ['D','TVS']:
        f='Diode_SMD:'+('D_SMC' if v.startswith('SS5100') else 'D_SMB' if v.startswith(('SMBJ','SS34')) else 'D_SMA' if v.startswith(('SMAJ','SS14')) else 'D_SOD-323' if v.startswith(('BAT54WS','BAV21')) else 'D_SOD-123' if v.startswith(('BZT52','1N4148')) else 'D_SOD-323');note='1 cathode,2 anode; SS5100 package SMC selected as SS5100-C'
    elif t=='Y':f='Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm';note='25MHz two-terminal 5032 crystal, CL10pF'
    elif t=='L':f='Inductor_SMD:L_Bourns_SRP6060FA' if '4u7' in v else 'Inductor_SMD:L_0805_2012Metric';note='SRP6060FA-4R7M Isat>=5A; ferrites0805 per rail current'
    else:raise ValueError(('No concrete package',b,r,t,v))
    return f,remap,note


def load_selected(p,b):
    libid,aliases,note=select(p,b);lib,name=libid.split(':');folder=FP if lib=='NotrufV02' else LIB/(lib+'.pretty')
    fp=k.FootprintLoad(str(folder),name)
    if fp is None:raise ValueError(('Missing footprint',libid,b,p['ref']))
    # The custom aliases preserve the V03 schematic pin identifiers. Physical
    # terminal IDs are kept as pad properties in the exported mapping ledger.
    ledger=[]
    for pad in fp.Pads():
        physical=pad.GetNumber();logical=aliases.get(physical,physical)
        if 'U.FL' in p['value'] and physical=='2' and pad.GetPosition().y>0:logical='3'
        ledger.append((physical,logical,MM(pad.GetPosition().x),MM(pad.GetPosition().y)))
        if physical:pad.SetNumber(logical)
    # Hirose connector uses one repeated physical ground pad, both V03 grounds
    # are on the same net. It is not permissible to invent an extra signal pad.
    pins={q['num']:q for q in p['pins']}; padnums={q.GetNumber() for q in fp.Pads() if q.GetNumber()}
    missing=set(pins)-padnums
    if missing:
        assert 'U.FL' in p['value'] and missing=={'3'} and pins['2']['net']==pins['3']['net'],(b,p['ref'],libid,missing,padnums)
    extra=padnums-set(pins)
    assert not extra,(b,p['ref'],libid,'unexpected pads',extra)
    # Store every selected landpattern locally, including aliased variants.
    localname=(lib+'_'+name+('_V03alias' if aliases else '')).replace(',','_')
    localid='NotrufV02:'+localname
    fp.SetFPID(k.LIB_ID('NotrufV02',localname));fp.SetReference('REF**');fp.SetValue(p['value'])
    if not (FP/(localname+'.kicad_mod')).exists():k.FootprintSave(str(FP),fp)
    p['footprint']=localid;p['footprint_source']=libid;p['footprint_note']=note;p['pad_aliases']=aliases;p['physical_pad_ledger']=ledger
    return fp


def qualify():
    custom_library();mapping=[];parts=[]
    for b in ['Z','I','M']:
        for sh in MODEL[b]['sheets']:
            for p in sh['parts']:
                if b=='Z' and p['ref']=='A2':continue
                p['sheet']=sh['id'];fp=load_selected(p,b);parts.append(p)
                pd={q['num']:q for q in p['pins']}
                for phys,log,x,y in p['physical_pad_ledger']:
                    if not phys:continue
                    pin=pd[log];mapping.append([b,p['ref'],p['value'],p['footprint'],phys,log,pin['name'],pin['net'] or 'NC',x,y,p['footprint_note']])
    (S/'qualified_model.json').write_text(json.dumps(MODEL,ensure_ascii=False,indent=2))
    with (S/'Padzuordnung_V02.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Board','Referenz','Bauteil','Footprint','Physischer_Kontakt','Symbol_Pin','Funktion','Sollnetz','Pad_X_mm','Pad_Y_mm','Nachweis']);w.writerows(mapping)
    print('Qualified',len(parts),'parts;',len(mapping),'physical pad mappings',flush=True)


def rect(fp):
    cs=[q.GetBoundingBox() for q in fp.GraphicalItems() if q.GetLayer()==k.F_CrtYd]
    if not cs:cs=[fp.GetBoundingBox(False,False)]
    return [min(MM(q.GetX()) for q in cs),min(MM(q.GetY()) for q in cs),max(MM(q.GetRight()) for q in cs),max(MM(q.GetBottom()) for q in cs)]


def overlap(a,b,g=.4):return a[0]<b[2]+g and a[2]>b[0]-g and a[1]<b[3]+g and a[3]>b[1]-g


def shape(board,points,layer=k.Edge_Cuts,width=.05):
    for a,z in zip(points,points[1:]+points[:1]):
        q=k.PCB_SHAPE(board);q.SetShape(k.SHAPE_T_SEGMENT);q.SetStart(V(*a));q.SetEnd(V(*z));q.SetLayer(layer);q.SetWidth(k.FromMM(width));board.Add(q)


def text(board,s,x,y,layer=k.F_SilkS,size=.8):
    t=k.PCB_TEXT(board);t.SetText(s);t.SetPosition(V(x,y));t.SetTextSize(V(size,size));t.SetTextThickness(k.FromMM(.12));t.SetLayer(layer);board.Add(t);return t


def zone(board,net,xy,layer=k.In1_Cu,keepout=False):
    q=k.ZONE(board);q.SetLayer(layer);q.SetIsRuleArea(keepout)
    if keepout:
        q.SetLayerSet(k.LSET.AllCuMask(4));q.SetDoNotAllowCopperPour(True);q.SetDoNotAllowTracks(True);q.SetDoNotAllowVias(True);q.SetDoNotAllowPads(False)
    else:
        q.SetNet(board.FindNet(net));q.SetLocalClearance(k.FromMM(.25));q.SetThermalReliefGap(k.FromMM(.25));q.SetThermalReliefSpokeWidth(k.FromMM(.3));q.SetMinThickness(k.FromMM(.2));q.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
    out=q.Outline();out.NewOutline()
    for x,y in xy:out.Append(int(x*1e6),int(y*1e6))
    out.Outline(0).SetClosed(True)
    board.Add(q);return q


def target_for(b,p):
    r=p['ref'];pl=PLACEMENT['modules'][b];h=pl['depth'];old=next(q for q in pl['parts'] if q['ref']==r);x,y=old['x'],h-old['y'];angle=0
    if b=='Z':
        if r=='A20':x,y,angle=72,h-14.2,180
        elif r=='J100':x,y,angle=40,h-3,0
        elif r=='U10':x,y,angle=20,38,90
        fixes={'U1':(185,44.1,180),'J3':(202,22,0),'U2':(151,64,0),'L3':(144,64,180),'C8':(151,60.5,180),'C5':(148.5,68,90),'C6':(138,70,0),'C9':(142.5,70,0),'R3':(155.5,67,180),'R4':(155.5,70,0),'C3':(162,58,0),'C4':(195,28.5,0),'C2':(185,62,0),'C1':(188,68,0)}
        if r in fixes:x,y,angle=fixes[r]
    if b=='M':
        fixes={'U20':(64,40,0),'U1':(21,64,0),'L1':(29,64,0),'U10':(29,40,0),'U11':(29,26,0),'J20':(64,68,0),'J21':(91,50.5,0),'J22':(91,31.5,0),'J23':(40,78,90),'J1':(8,43,0),'TP1':(29,12,90)}
        fixes.update({'L1':(14,63,180),'C1':(21,60.5,180),'C2':(18.5,67.5,90),'C3':(22,70,0),'R2':(25.5,67,180),'R3':(25.5,70,0),'C4':(10,69,0),'C5':(14.5,69,0),'C6':(78,64,0),'C7':(18,73,0),'C20':(35.5,36,90),'C22':(35.5,39,90),'C21':(35.5,22,90),'C23':(35.5,25,90),'C36':(45.5,41.5,90),'R30':(45.5,47.5,0),'R31':(45.5,50.5,0),'R32':(45.5,44.5,0),'C30':(45.5,53.5,0),'C31':(71.5,58,90),'C32':(75,58,90),'C33':(71.5,22,90),'C34':(75,22,90),'C35':(66,17.5,0)})
        fixes.update({'J23':(38,43,0),'C36':(45.5,44.5,180),'R32':(45.5,47.5,180),'R30':(45.5,50.5,180),'R31':(45.5,53.5,180),'C30':(51.5,58.5,180),'C22':(35.5,34,90)})
        if r in fixes:x,y,angle=fixes[r]
    if b=='I':
        n=int(re.search(r'\d+',r).group())
        if r=='J1':x,y,angle=198,52,0
        elif r=='U2':x,y,angle=183,51,180
        elif r in ['U10','U11']:x,y,angle=(67 if r=='U10' else 98),47,90
        elif r=='J2':x,y,angle=193,9,180
        elif r.startswith('J') and 21<=n<=28:x,y,angle=13+20.5*(n-21),7,180
        elif r.startswith('J') and 41<=n<=48:x,y,angle=13+20.5*(n-41),79,0
        elif r.startswith('SW') and 1<=n<=8:x,y,angle=13+20.5*(n-1),57.5,90
        elif r.startswith('U') and 220<=n<=361:
            i=(n-220)//20;x=13+20.5*i
            if n%20==1:y,angle=33,270
            else:y=20
        elif r.startswith('U') and 520<=n<=660:x,y=13+20.5*((n-520)//20),67
        elif r.startswith('Q') and 220<=n<=360:x,y=13+20.5*((n-220)//20)-4,43
        elif r.startswith('D') and 223<=n<=363 and (n-223)%20==0:x,y=13+20.5*((n-223)//20),39.4
        elif r.startswith('D') and 522<=n<=662 and (n-522)%20==0:x,y=19+20.5*((n-522)//20),62
        if r[0] in ['R','D'] and 220<=n<=362 and n%20 in [0,1,2]:
            cc=13+20.5*((n-220)//20)
            if r.startswith('R') and n%20==0:x,y,angle=cc+2.5,25.5,0
            elif r.startswith('R') and n%20==1:x,y,angle=cc-5.2,20,90
            elif r.startswith('D') and n%20==0:x,y,angle=cc-5,14.8,90
            elif r.startswith('D') and n%20==1:x,y,angle=cc-4,25.5,0
            elif r.startswith('D') and n%20==2:x,y,angle=cc+.5,14.8,0
    return x,y,angle


def netmap(b):
    import xml.etree.ElementTree as ET
    source=S/(b+'_Netzliste_V02.xml');source=source if source.exists() else S/(b+'_Netzliste_V03.xml')
    tree=ET.parse(source);result={}
    for net in tree.findall('./nets/net'):
        for pin in net.findall('node'):
            name=net.attrib['name'];name=name.replace('/','{slash}') if name.startswith(('Net-(','unconnected-')) else name
            result[(pin.attrib['ref'],pin.attrib['pin'])]=name
    return result


def configure(bd,b):
    settings=bd.GetDesignSettings();ns=settings.m_NetSettings
    pro={'net_settings':json.loads((S/'design_rules_v02.json').read_text())[b]}
    ns.ClearNetclasses();ns.ClearNetclassPatternAssignments()
    for spec in pro['net_settings']['classes']:
        nc=ns.GetDefaultNetclass() if spec['name']=='Default' else k.NETCLASS(spec['name'])
        nc.SetTrackWidth(k.FromMM(spec['track_width']));nc.SetClearance(k.FromMM(spec['clearance']));nc.SetViaDiameter(k.FromMM(spec['via_diameter']));nc.SetViaDrill(k.FromMM(spec['via_drill']));nc.SetPriority(spec.get('priority',1))
        if spec['name']!='Default':ns.SetNetclass(spec['name'],nc)
    for spec in pro['net_settings']['netclass_patterns']:ns.SetNetclassPatternAssignment(spec['pattern'],spec['netclass'])
    bd.SynchronizeNetsAndNetClasses(False)


def persist_project_rules(b):
    path=S/b/(b+'_Layout_V02.kicad_pro');d=json.loads(path.read_text());d['net_settings']=json.loads((S/'design_rules_v02.json').read_text())[b];d.setdefault('schematic',{})['connection_grid_size']=1000/25.4;path.write_text(json.dumps(d,ensure_ascii=False,indent=2))


def finish_placement(b):
    path=S/b/(b+'_Layout_V02.kicad_pcb');bd=k.LoadBoard(str(path));configure(bd,b)
    if b=='Z':
        mp=netmap(b);w=PLACEMENT['modules'][b]['width'];h=86.1
        if not any(z.GetNetname()==mp[('J1','2')] for z in bd.Zones() if not z.GetIsRuleArea()):
            zone(bd,mp[('J1','2')],[(171,47),(w-1,47),(w-1,h-1),(171,h-1)])
            zone(bd,mp[('J1','4')],[(171,47),(w-1,47),(w-1,h-1),(171,h-1)],k.In2_Cu)
    paths=json.loads((S/'schematic_paths.json').read_text())[b]
    for fp in bd.GetFootprints():
        pp=k.KIID_PATH()
        for uuid in paths[fp.GetReference()]:pp.push_back(k.KIID(uuid))
        fp.SetPath(pp);fp.Reference().SetLayer(k.F_Fab);fp.SetFPID(k.LIB_ID('NotrufV02',str(fp.GetFPID().GetLibItemName())))
        for pad in fp.Pads():
            if pad.GetAttribute()==k.PAD_ATTRIB_PTH and 0<pad.GetDrillSize().x<k.FromMM(.3):
                pad.SetDrillSize(V(.3,.3));pad.SetSize(V(max(.6,MM(pad.GetSize().x)),max(.6,MM(pad.GetSize().y))))
    # XML uses human-readable pin separators; native schematic parity uses
    # KiCad's escaped {slash} token in automatically generated net names.
    for net in bd.GetNetsByNetcode().values():
        name=net.GetNetname()
        if name.startswith(('Net-(','unconnected-')) and '/' in name:net.SetNetname(name.replace('/','{slash}'))
    for item in bd.GetDrawings():
        if isinstance(item,k.PCB_TEXT) and item.GetLayer()==k.B_SilkS:item.SetMirrored(True)
    if b=='M':
        fps={fp.GetReference():fp for fp in bd.GetFootprints()}
        getpad=lambda r,num:next(p for p in fps[r].Pads() if p.GetNumber()==num)
        for src,dst,ys in [('12','2',41.775),('13','3',42.225)]:
            a,z=getpad('U20',src),getpad('J23',dst)
            points=[(MM(a.GetPosition().x),MM(a.GetPosition().y)),(46,ys),(40.5,ys),(MM(z.GetPosition().x),MM(z.GetPosition().y))]
            for st,en in zip(points,points[1:]):
                tr=k.PCB_TRACK(bd);tr.SetStart(V(*st));tr.SetEnd(V(*en));tr.SetWidth(k.FromMM(.24));tr.SetLayer(k.F_Cu);tr.SetNet(a.GetNet());tr.SetLocked(True);bd.Add(tr)
        for num,j in [('82','J21'),('59','J22')]:
            a,z=getpad('U20',num),getpad(j,'1');q=k.PCB_TRACK(bd);q.SetStart(a.GetPosition());q.SetEnd(z.GetPosition());q.SetWidth(k.FromMM(.36));q.SetLayer(k.F_Cu);q.SetNet(a.GetNet());q.SetLocked(True);bd.Add(q)
            # Ground fence around straight 50-ohm prototype RF microstrip.
            for x in [81.5,83,84.5,86,87.5]:
                for dy in [-1.2,1.2]:
                    via=k.PCB_VIA(bd);via.SetPosition(V(x,MM(a.GetPosition().y)+dy));via.SetViaType(k.VIATYPE_THROUGH)
                    for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]:via.SetWidth(layer,k.FromMM(.6))
                    via.SetDrill(k.FromMM(.3));via.SetLayerPair(k.F_Cu,k.B_Cu);via.SetNet(bd.FindNet('GND'));via.SetLocked(True);bd.Add(via)
        zone(bd,'GND',[(80,27),(98,27),(98,55),(80,55)],k.F_Cu)
        a=zone(bd,'',[(50.2,29.3),(52.6,29.3),(52.6,31.7),(50.2,31.7)],keepout=True);layers=k.LSET();layers.AddLayer(k.F_Cu);a.SetLayerSet(layers)
    for z in bd.Zones():
        if not z.GetIsRuleArea():z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    bd.BuildConnectivity();k.ZONE_FILLER(bd).Fill(bd.Zones());k.SaveBoard(str(path),bd);persist_project_rules(b);k.ExportSpecctraDSN(bd,str(path.with_suffix('.dsn')))
    print('Placement prepared, classes, planes and critical RF paths',b,flush=True)


def build(b):
    model=json.loads((S/'qualified_model.json').read_text());mod=PLACEMENT['modules'][b];w,h=mod['width'],mod['depth'];bd=k.BOARD();bd.SetFileName(str(S/b/(b+'_Layout_V02.kicad_pcb')));bd.SetCopperLayerCount(4)
    title=bd.GetTitleBlock();title.SetTitle(mod['name']+' / Elektrisches PCB V02');title.SetDate('2026-12-13');title.SetRevision('V02-PROTOTYP');title.SetComment(0,COPYRIGHT);bd.SetTitleBlock(title)
    settings=bd.GetDesignSettings();settings.m_MinClearance=k.FromMM(.15);settings.m_TrackMinWidth=k.FromMM(.15);settings.m_CopperEdgeClearance=k.FromMM(.5);settings.m_HoleClearance=k.FromMM(.25);settings.m_ViasMinSize=k.FromMM(.6);settings.m_ViasMinAnnularWidth=k.FromMM(.15)
    default=settings.m_NetSettings.GetDefaultNetclass();default.SetClearance(k.FromMM(.2));default.SetTrackWidth(k.FromMM(.2));default.SetViaDiameter(k.FromMM(.6));default.SetViaDrill(k.FromMM(.3))
    mp=netmap(b);nets={n:k.NETINFO_ITEM(bd,n) for n in sorted(set(mp.values()))}
    for q in nets.values():bd.Add(q)
    allparts=[dict(p,sheet=sh['id']) for sh in model[b]['sheets'] for p in sh['parts'] if not(b=='Z' and p['ref']=='A2')]
    fpd={};pdict={p['ref']:p for p in allparts}
    for p in allparts:
        name=p['footprint'].split(':')[1];f=k.FootprintLoad(str(FP),name);assert f is not None,p['footprint'];f.SetReference(p['ref']);f.SetValue(p['value']);bd.Add(f)
        for pad in f.Pads():
            if pad.GetNumber():
                n=mp.get((p['ref'],pad.GetNumber()));assert n,(b,p['ref'],pad.GetNumber());pad.SetNet(nets[n])
        f.Reference().SetTextSize(V(.7,.7));f.Reference().SetTextThickness(k.FromMM(.1));f.Value().SetVisible(False)
        fpd[p['ref']]=f
    fixed=[r for r,p in pdict.items() if p['kind'] in ['J'] or r.startswith(('BT','U','A','L5','T5','SW'))]
    if b=='Z':fixed=['U1','J3','U2','L3','C8','C5','C6','C9','R3','R4','C3','C4','C2','C1']+[r for r in fixed if r not in ['U1','J3','U2']]
    if b=='M':fixed=['J1','U20','J21','J22','J20','J23','TP1','U1','L1','U10','U11','C1','C2','C3','R2','R3','C4','C5','C6','C7','C20','C21','C22','C23','C31','C32','C33','C34','C35','C36','R30','R31','R32','C30']
    if b=='I':fixed=['J1','U2','J2']+[f'J{n}' for n in range(21,29)]+[f'J{n}' for n in range(41,49)]+[f'U{221+20*i}' for i in range(8)]+[f'SW{n}' for n in range(1,9)]+[r for r in fixed if r not in ['J1','U2','J2'] and not r.startswith(('J','SW')) and not (r.startswith('U') and int(r[1:])%20==1 and int(r[1:])>=221)]
    order=list(dict.fromkeys(fixed))+[r for r in sorted(pdict,key=lambda r:-(rect(fpd[r])[2]-rect(fpd[r])[0])*(rect(fpd[r])[3]-rect(fpd[r])[1])) if r not in fixed]
    occupied=[]; placements=[]
    # Explicit all-layer isolation barriers; no copper may bridge through them.
    barrier=[]
    if b=='I':barrier=[(1,31.3,169,34.7),(181,37.5,185,67.7),(185,37.5,w-1,39.3),(185,64.7,w-1,67.7)]
    for ref in order:
        p=pdict[ref];f=fpd[ref];ax,ay,ang=target_for(b,p);host=b=='I' and ref!='U2' and any(pin['net'] in ['GND','+3V3'] for pin in p['pins']);isopto=b=='I' and p['value'].startswith('H11L1');primary=b=='I' and any(re.match(r'DI\d+_(PLUS|MINUS|SRC|PROT|LED_A|SET)',pin['net'] or '') for pin in p['pins'])
        channel=int(re.search(r'DI(\d+)_',next(pin['net'] for pin in p['pins'] if re.match(r'DI\d+_(PLUS|MINUS|SRC|PROT|LED_A|SET)',pin['net'] or ''))).group(1)) if primary else 0
        f.SetOrientationDegrees(ang);f.SetPosition(V(0,0));box=rect(f);cx,cy=(box[0]+box[2])/2,(box[1]+box[3])/2;rx1,ry1,rx2,ry2=[box[0]-cx,box[1]-cy,box[2]-cx,box[3]-cy]
        def good(x,y):
            bb=(x+rx1,y+ry1,x+rx2,y+ry2)
            edge_bottom=h+2 if b=='Z' and ref=='J100' else h-1
            if bb[0]<1 or bb[2]>w-1 or bb[1]<1 or bb[3]>edge_bottom:return False
            if any(overlap(bb,z,.4) for z in occupied):return False
            if b=='I':
                if host and not(bb[0]>=186 and bb[2]<=w-1 and bb[1]>=39.5 and bb[3]<=64.5):return False
                if not host and ref!='U2' and overlap(bb,(185,37.5,w,67.7),.4):return False
                if not isopto and ref!='U2' and any(overlap(bb,z,.15) for z in barrier):return False
                if isopto:
                    if abs(y-33)>.01:return False
                elif primary:
                    if bb[3]>30.3:return False
                    cc=13+20.5*(channel-1)
                    if bb[0]<cc-8 or bb[2]>cc+8:return False
                elif ref!='J2' and bb[1]<36:return False
            if b=='M' and ref not in ['U20','J21','J22'] and overlap(bb,(80,27,97,55),.5):return False
            if b=='Z' and ref not in ['U10'] and overlap(bb,(1,25,29,53),.5):return False
            if b=='Z' and ref!='U1':
                zprimary=any(pin['net'] in ['VIN24','V24_F','V24_PROT','GND_IN'] for pin in p['pins'])
                if overlap(bb,(171,42,199,46),.4):return False
                if zprimary:
                    if bb[0]<171 or bb[1]<46.5:return False
                elif bb[2]>169 and bb[3]>41:return False
            return bb
        found=good(ax,ay)
        if not found:
            # Scan a half-mm grid, biased to its functional anchor.
            candidates=((x/2,y/2) for x in range(4,int(w*2)-3) for y in range(4,int(h*2)-3))
            if b=='I' and primary and not isopto:
                cc=13+20.5*(channel-1);candidates=((x/2,y/2) for x in range(int((cc-8)*2),int((cc+8)*2)+1) for y in range(4,61))
            if isopto:candidates=((x/2,33) for x in range(4,int(w*2)-3))
            for x,y in sorted(candidates,key=lambda a:(a[0]-ax)**2+(a[1]-ay)**2):
                bb=good(x,y)
                if bb:ax,ay,found=x,y,bb;break
        if not found:
            (S/('placement_failure_'+b+'.json')).write_text(json.dumps(placements,indent=2));raise ValueError(('placement failed',b,ref,box,host,primary))
        f.SetPosition(V(ax-cx,ay-cy));f.Reference().SetPosition(V(ax,ay+ry1-.8));occupied.append(found);placements.append(dict(ref=ref,center=[ax,ay],angle=ang,courtyard=found))
    # Board coordinate origin (0,0) is top left, y down.
    shape(bd,[(0,0),(w,0),(w,h),(0,h)])
    for x1,y1,x2,y2 in barrier:zone(bd,'',[(x1,y1),(x2,y1),(x2,y2),(x1,y2)],keepout=True)
    if b=='Z':zone(bd,'',[(171,42),(199,42),(199,46),(171,46)],keepout=True)
    if b=='I':
        ng=mp[('J1','2')];nf=mp[('J2','4')]
        zone(bd,nf,[(1,35.8),(170,35.8),(170,1),(w-1,1),(w-1,36.5),(180,36.5),(180,68.7),(w-1,68.7),(w-1,h-1),(1,h-1)])
        zone(bd,ng,[(186,39.5),(w-1,39.5),(w-1,64.5),(186,64.5)])
    else:
        g=mp[('J1','3' if b=='M' else '3')] if b=='M' else mp[('U10','1')]
        if b=='Z':
            zone(bd,g,[(30,1),(w-1,1),(w-1,40),(168,40),(168,h-1),(1,h-1),(1,54),(30,54)])
            zone(bd,mp[('U1','3')],[(140,20),(198,20),(198,40),(168,40),(168,75),(140,75)],k.In2_Cu)
            zone(bd,mp[('U10','2')],[(30,1),(137,1),(137,h-1),(30,h-1)],k.In2_Cu)
            zone(bd,mp[('J1','2')],[(171,47),(w-1,47),(w-1,h-1),(171,h-1)])
            zone(bd,mp[('J1','4')],[(171,47),(w-1,47),(w-1,h-1),(171,h-1)],k.In2_Cu)
        else:
            zone(bd,g,[(1,1),(w-1,1),(w-1,h-1),(1,h-1)])
            zone(bd,mp[('U20','38')],[(8,18),(81,18),(81,74),(8,74)],k.In2_Cu)
    text(bd,mod['name']+' V02',w/2,3,layer=k.B_SilkS,size=1);text(bd,'PROTOTYP - '+COPYRIGHT,w/2,h-2,layer=k.B_SilkS,size=.8)
    bd.BuildConnectivity();bd.SynchronizeNetsAndNetClasses(False)
    dest=S/b;dest.mkdir(exist_ok=True);name=b+'_Layout_V02';native=dest/(name+'.kicad_pcb');k.SaveBoard(str(native),bd);persist_project_rules(b);native.write_text(native.read_text().replace('(paper "A4")','(paper "A3")'))
    print('Saved native PCB',b,flush=True)
    (dest/'placement_v02.json').write_text(json.dumps(placements,indent=2));k.ExportSpecctraDSN(bd,str(dest/(name+'.dsn')))
    print('BOARD',b,len(fpd),'footprints',len(nets),'nets',flush=True)


if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[2]=='finish':finish_placement(sys.argv[1])
    elif len(sys.argv)>1:build(sys.argv[1])
    else:qualify()
