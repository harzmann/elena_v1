"""Expose the external 55-V converter's protected 24-V feed at Z:J1 pins4/5."""
from pathlib import Path
import json,copy,sys,uuid
from qualify_erc_v03 import parse,dump,kids,one,prop,Q
S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02')
uid=lambda v:str(uuid.uuid5(uuid.NAMESPACE_URL,'notruf/pcb/v02/'+v))
m=json.loads((S/'qualified_model.json').read_text(encoding='utf-8'))
p=next(p for sh in m['Z']['sheets'] for p in sh['parts'] if p['ref']=='J1')
p['value']='24V USV IN / geschuetzter A2-Abgang'
if len(p['pins'])==3:p['pins'] += [dict(num='4',name='A2_24V_OUT',net='V24_PROT'),dict(num='5',name='A2_RETURN',net='GND_IN')]
p['footprint']='NotrufV02:TerminalBlock_Phoenix_TerminalBlock_Phoenix_MKDS-1_5-5-5.08_1x05_P5.08mm_Horizontal'
p['footprint_source']='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-5-5.08_1x05_P5.08mm_Horizontal'
p['footprint_note']='5-pole:1 USV+,2 USV-,3 chassis,4 protected24V feed to external A2,5 input return for A2. Existing first three pins unchanged.'
(S/'qualified_model.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')

def extend(lib):
    unit=next(x for x in kids(lib,'symbol') if str(x[1]).endswith('_1_1'));body=next(x for x in kids(lib,'symbol') if str(x[1]).endswith('_0_1'))
    if len(kids(unit,'pin'))==3:
        for n in [4,5]:
            pin=copy.deepcopy(kids(unit,'pin')[-1]);one(pin,'number')[1]=Q(str(n));one(pin,'name')[1]=Q('PIN'+str(n));one(pin,'at')[2]=str(-2*(n-3));unit.append(pin)
            circle=copy.deepcopy(kids(body,'circle')[-1]);one(circle,'center')[2]=str(-2*(n-3));body.append(circle)
        one(kids(body,'rectangle')[0],'end')[2]='-8'
    fp=prop(lib,'Footprint')
    if fp:fp[2]=Q(p['footprint'])
    prop(lib,'Value')[2]=Q(p['value'])

path=S/'Z/Z_Layout_V02.kicad_sch';tree=parse(path.read_text(encoding='utf-8'));lib=next(x for x in kids(one(tree,'lib_symbols'),'symbol') if x[1]=='NotrufV03:Z_J1');extend(lib)
sym=next(x for x in kids(tree,'symbol') if prop(x,'Reference')[2]=='J1');prop(sym,'Value')[2]=Q(p['value']);prop(sym,'Footprint')[2]=Q(p['footprint'])
if len(kids(sym,'pin'))==3:
    assert one(sym,'at')[1:]==['184','725','0']
    for n,net in [(4,'V24_PROT'),(5,'GND_IN')]:
        y=str(725+2*(n-3));sym.append(['pin',Q(str(n)),['uuid',uid('Z-J1-pin'+str(n))]])
        tree.append(['wire',['pts',['xy','166',y],['xy','173',y]],['stroke',['width','0'],['type','default']],['uuid',uid('Z-J1-wire'+str(n))]])
        tree.append(['label',Q(net),['at','166',y,'0'],['effects',['font',['size','.9','.9']],['justify','right','bottom']],['uuid',uid('Z-J1-label'+str(n))]])
path.write_text(dump(tree)+'\n',encoding='utf-8')
path=S/'Z/NotrufV03.kicad_sym';tree=parse(path.read_text(encoding='utf-8'));extend(next(x for x in kids(tree,'symbol') if x[1]=='Z_J1'));path.write_text(dump(tree)+'\n',encoding='utf-8')
print('Z:J1 extended to five poles; added protected external-A2 supply takeoff; pins1..3 retained')
