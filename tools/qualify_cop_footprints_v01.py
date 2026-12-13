"""Qualify all COP physical pads in KiCad9 (run in /work container).
Copyright 2026 Joerg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,importlib.util,copy,csv,shutil
import pcbnew as k
S=Path('/work');O=S/'COP';E=O/'engineering';E.mkdir(exist_ok=True,parents=True);F=O/'KiCad/COP.pretty';F.mkdir(exist_ok=True,parents=True)
spec=importlib.util.spec_from_file_location('base',S/'build_electrical_pcb_v02.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
model=json.loads((E/'Schaltungsmodell.json').read_text());old=json.loads((S/'S_BoTouch/engineering/Qualifiziertes_Modell.json').read_text());op={p['ref']:p for sh in old['sheets'] for p in sh['parts']};parts={p['ref']:p for sh in model['sheets'] for p in sh['parts']};V=base.V
# Own pad patterns derived from the dimensioned manufacturer land patterns.
base.custom('Coilcraft_MSD1048H',10.3,10.3,[(str(n),x,y,1.25,2.4,0) for n,x,y in [(2,-1.025,-3.9),(1,1.025,-3.9),(3,-1.025,3.9),(4,1.025,3.9)]],'Coilcraft1582-1: land outside width3.3, pad1.25x2.4, vertical inside gap5.4; windings1-3 and2-4, dots1/2.')
base.custom('Vishay_VOS618A_SSOP4',7.0,2.6,[(str(n),x,y,1.25,.9,0) for n,x,y in [(1,-3.125,-.6),(2,-3.125,.6),(3,3.125,.6),(4,3.125,-.6)]],'Vishay83465 p7: land outside7.5, inside5.0, pitch1.2; pin1A2K3E4C; body max5.3x2.6.')
vp=base.FP/'Vishay_VOS618A_SSOP4.kicad_mod';vs=vp.read_text();vs=vs.replace('(fp_rect (start -3.5 -1.3) (end 3.5 1.3)', '(fp_rect (start -2.65 -1.3) (end 2.65 1.3)');vp.write_text(vs)
# Seed .pretty plugin selection before FootprintSave.
shutil.copyfile(base.FP/'Coilcraft_MSD1048H.kicad_mod',F/'Seed.kicad_mod')
base.custom('COP_Rail_Testpads_3',3.9,1.8,[(str(i+1),1.5*(i-1),0,.9,1.4,0) for i in range(3)],'Own unpopulated service test lands, pitch1.5; not an external supply input.')
selected={};ledger=[];licenses=[];cache={};saved=set()
def choice(p):
 r,v=p['ref'],p['value'];aliases={};note=''
 if r=='TP1':return 'NotrufV02:COP_Rail_Testpads_3',{},'Own unpopulated service measurement pads1..3,0.9x1.4mm pitch1.5; no connector lead'
 if v.startswith('SRF0905A'):return 'Filter:Filter_Bourns_SRF0905_6.0x9.2mm',{'1':'A1','4':'A2','2':'B1','3':'B2'},'BournsSRF0905A: windings1-4 /2-3, dots1/2; Class14 recommendation ADI9111 Table3'
 if v.startswith('MSD1048H'):return 'NotrufV02:Coilcraft_MSD1048H',{},'Coilcraft1582-1/2:68uH, both winding Irms0.71A; Class14 reference'
 if v.startswith('VOS618A'):return 'NotrufV02:Vishay_VOS618A_SSOP4',{},'Vishay83465 p1,p7; CTR100..200% at1mA for -3T; A1,K2,E3,C4'
 if r=='DZ508':return 'Diode_SMD:D_SOD-123',{'1':'2','2':'1'},'BZT52C12: logical1 anode PD_GND, logical2 cathode PD_INV; physical pad1 cathode -> logical2'
 if p.get('footprint_source') and r not in op:return p['footprint_source'],{},p.get('source','Explicit datasheet package')
 if r in ['J30','J700','J900','J910','J970']:return 'Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal',{'MP':''},'JST GH2 horizontal,1A; pin1/2 as labelled; metal fixing pads unnumbered'
 if p['kind']=='J' and r not in ['J100','J10','TP1']:
  n=len(p['pins']);return f'Connector_Phoenix_MC:PhoenixContact_MC_1,5_{n}-G-3.81_1x{n:02d}_P3.81mm_Horizontal',{},'Phoenix MC1.5/G3.81 horizontal mating; use matching plugs, original2N plugs not assumed compatible'
 if r in op:
  q=op[r];return q['footprint'],None,q.get('footprint_note','Inherited qualified ELENA S-V01')
 if p['kind']=='R' and '0.5W' in v:return 'Resistor_SMD:R_1210_3225Metric',{},'1210>=0.5W; two1k1 series resistors for6-30V input'
 if p['kind']=='D':return ('Diode_SMD:D_SOD-123F' if v.startswith('BAS21H') else 'Diode_SMD:D_SOD-123'),{'1':'2','2':'1'},'Physical1 cathode to logical2(K), physical2 anode to logical1(A)'
 if v.startswith(('BC847','BC857')):return 'Package_TO_SOT_SMD:SOT-23',{},'BC847/857:base1,emitter2,collector3; PNP857 /NPN847'
 if p['kind']=='R' and '/1W' in v:return 'Resistor_SMD:R_2010_5025Metric',{},'2010 >=1W, >=100V; MFVS three953R in series; max0.41W each at58V'
 if p['kind']=='R' and '2W' in v:return 'Resistor_SMD:R_2512_6332Metric',{},'2512 high-power2W /voltage>=100V; pulsed MFVS load; pulse derating to verify'
 if r.startswith('Q'):return 'Package_TO_SOT_SMD:SOT-23',{},'2N7002:gate1,source2,drain3'
 return base.select(p,'S')
for r,p in parts.items():
 if p.get('off_board'):continue
 libid,aliases,note=choice(p);lib,name=libid.split(':')
 folder=(S/'S_BoTouch/KiCad/NotrufS.pretty') if lib=='NotrufS' else base.FP if lib=='NotrufV02' else base.LIB/(lib+'.pretty')
 key=(str(folder),name)
 if key not in cache:cache[key]=k.FootprintLoad(str(folder),name)
 fp=k.FOOTPRINT(cache[key]);assert fp is not None,(r,libid)
 if 'LFPAK33' in name:
  for g in fp.GraphicalItems():
   if g.GetLayer()==k.F_SilkS:g.SetLayer(k.F_Fab)
 padledger=[]
 for pad in fp.Pads():
  physical=pad.GetNumber();logical=physical if aliases is None else aliases.get(physical,physical)
  if physical:pad.SetNumber(logical)
  if pad.GetAttribute()==k.PAD_ATTRIB_PTH and 0<pad.GetDrillSize().x<300000:pad.SetDrillSize(V(.3,.3));pad.SetSize(V(.6,.6))
  padledger.append((physical,logical,pad.GetPosition().x/1e6,pad.GetPosition().y/1e6))
 vip=[]
 power_rails={'+3V3','+5V','+12V_ISO','+1V8','USB_5V','PHY_AH','PHY_AL','PHY_1V1','PHY_C2','PHY_C3'}
 if p['kind']=='C' and len(p['pins'])==2 and p['pins'][0]['net'] in power_rails and p['pins'][1]['net']=='GND':vip=['1']
 if r in ['R102','R103','R120','R121','R200','R201','R202','R203','R204','R205','R410','R411','R412','R413','R414','R415']:vip=['1','2']
 for n in vip:
  pp=next(q for q in fp.Pads() if q.GetNumber()==n);q=k.PAD(fp);q.SetNumber(n);q.SetAttribute(k.PAD_ATTRIB_PTH);q.SetShape(k.PAD_SHAPE_CIRCLE);q.SetPosition(pp.GetPosition());q.SetSize(V(.5,.5));q.SetDrillSize(V(.2,.2));q.SetLayerSet(k.LSET.AllCuMask());q.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL);fp.Add(q);padledger.append(('VIP'+n,n,pp.GetPosition().x/1e6,pp.GetPosition().y/1e6))
 if vip:note+='; PCB via-in-pad '+','.join(vip)+'0.50/0.20mm, resin-filled/copper-capped IPC4761 typeVII, not a component lead'
 p['via_in_pad']=vip
 assert {x['num'] for x in p['pins']}=={q.GetNumber() for q in fp.Pads() if q.GetNumber()},(r,libid,[(q.GetNumber()) for q in fp.Pads()])
 local=(lib+'_'+name+('_alias' if aliases else '')+('_VIP'+''.join(vip) if vip else '')).replace(',','_');fp.SetFPID(k.LIB_ID('COP',local));fp.SetReference('REF**');fp.SetValue(p['value']);
 if local not in saved:k.FootprintSave(str(F),fp);saved.add(local)
 p['footprint']='COP:'+local;p['footprint_source']=libid;p['footprint_note']=note;p['pad_aliases']=aliases;p['physical_pad_ledger']=padledger;selected[r]=fp
 pins={q['num']:q for q in p['pins']}
 for physical,logical,x,y in padledger:
  if physical and logical:ledger.append([r,p['value'],p['footprint'],libid,physical,logical,pins[logical]['name'],pins[logical]['net'] or 'NC',note])
 licenses.append({'ref':r,'source':libid,'license':'LicenseRef-ELENA-NC-1.0 (own manufacturer-dimensional reconstruction)' if name in ['Vishay_VOS618A_SSOP4','Coilcraft_MSD1048H','COP_Rail_Testpads_3'] else 'KiCad CC-BY-SA-4.0 with library exception; inherited own footprints retain ELENA terms','note':note})
(E/'Qualifiziertes_Modell.json').write_text(json.dumps(model,ensure_ascii=False,indent=2));(E/'Footprint_Lizenzen.json').write_text(json.dumps(licenses,ensure_ascii=False,indent=2))
with (E/'Padzuordnung.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Ref','Bauteil','Footprint','Ursprung','Physischer_Kontakt','Symbol_Pin','Funktion','Sollnetz','Nachweis']);w.writerows(ledger)
for r in ['U41','L400','L401','U700','U800','K1','J1','J750']:
 f=selected[r];print(r,p['value'] if False else parts[r]['value'],'bbox',base.rect(f),'pads',[(q.GetNumber(),q.GetPosition().x/1e6,q.GetPosition().y/1e6) for q in f.Pads()],flush=True)
print('Qualified',len(parts),'parts /',len(ledger),'physical contacts',flush=True)
