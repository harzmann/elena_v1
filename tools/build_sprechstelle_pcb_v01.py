"""Run in KiCad container /work; concrete BoTouch board landpatterns and placement.

Copyright © 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
KiCad-derived footprints retain their upstream license and attribution ledger.
"""
from pathlib import Path
import json,sys,copy,csv,math,xml.etree.ElementTree as ET,importlib.util,shutil
import pcbnew as k
S=Path('/work');O=S/'S_BoTouch';E=O/'engineering';F=O/'KiCad/NotrufS.pretty';F.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('base',S/'build_electrical_pcb_v02.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
original=base.select
model=json.loads((E/'Schaltungsmodell.json').read_text());parts={p['ref']:p for sh in model['sheets'] for p in sh['parts']}
V=base.V;MM=base.MM
def select(p,b):
 v=p['value'];r=p['ref']
 if v.startswith('ESP32'):return 'RF_Module:ESP32-S3-WROOM-1U',{},'Espressif ESP32-S3-WROOM-1U, pin compatible wired SPE module; RF disabled, no antenna fitted'
 if v.startswith('ADIN1110'):return 'Package_DFN_QFN:VQFN-40-1EP_6x6mm_P0.5mm_EP3.5x3.5mm_ThermalVias',{},'ADI CP-40-29, Rev C p108: EP3.5 square, pitch0.5; identity1..40/EP41'
 if v.startswith('LTC9111'):return 'Package_DFN_QFN:DFN-12-1EP_3x4mm_P0.5mm_EP1.7x3.3mm',{},'ADI DE12 05-08-1733; EP13 PD_GND'
 if v.startswith('MAX98357'):return 'Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm_ThermalVias',{},'MAX98357A ETE, T1633+2; EP17 GND'
 if v.startswith('INMP441'):return 'NotrufV02:INMP441_BottomPort',{},'TDK INMP441 pp17/19; TOP-view mirrored bottom, port pad5 annulus'
 if v.startswith('BUK9M'):return 'Package_TO_SOT_SMD:LFPAK33',{'5':'mb'},'Nexperia LFPAK33: S1/2/3,G4,D5→mb'
 if v.startswith('PMEG10020'):return 'Diode_SMD:Nexperia_CFP3_SOD-123W',{},'Nexperia CFP3/SOD123W, cathode1 anode2'
 if v.startswith('PTVS58'):return 'Diode_SMD:D_SOD-128',{},'Nexperia CFP5/SOD128, cathode1 anode2'
 if r in ['J40','J41']:return 'Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal',{'MP':''},'JST GH6: pin1=3V3,2/4=GND,3=BCLK,5=WS,6=SD; MP mechanical'
 if r=='J10':return 'Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal',{'MP':''},'JST GH4; power crossing to STEMMA QT documented in harness'
 if r in ['D310','D311']:return 'LED_THT:LED_D5.0mm',{},'Kingbright low-current 5mm, 25mm minimum untrimmed leads; cathode1 anode2'
 return original(p,b)
base.select=select
# Own bottom-port microphone landpattern. Annulus has no copper across sound hole.
name='INMP441_BottomPort'
pads=[]
for n,x,y in [(1,1.575,-1.33),(2,.525,-1.33),(3,-.525,-1.33),(4,-1.575,-1.33),(9,1.575,1.33),(8,.525,1.33),(7,-.525,1.33),(6,-1.575,1.33)]:
 pads.append(f'(pad "{n}" smd rect (at {x} {y}) (size 0.4 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))')
pads.extend(['(pad "5" smd custom (at -0.945 0) (size 0.3 0.3) (layers "F.Cu" "F.Mask") (options (clearance outline) (anchor circle)) (primitives (gr_circle (center -0.63 0) (end 0 0) (width 0.3) (fill none))))',
 '(pad "" np_thru_hole circle (at -1.575 0) (size 0.5 0.5) (drill 0.5) (layers "*.Cu" "*.Mask"))'])
extra='\n'.join(pads)
for start,mid,end in [(10,90,170),(190,270,350)]:
 points=[(-1.575+.6375*math.cos(math.radians(a)),.6375*math.sin(math.radians(a))) for a in [start,mid,end]]
 extra+='\n(fp_arc '+ ' '.join(f'({label} {xy[0]:.6f} {xy[1]:.6f})' for label,xy in zip(['start','mid','end'],points))+' (stroke (width 0.225) (type default)) (layer "F.Paste"))'
base.custom(name,4.72,3.76,[],'INMP441, datasheet top-view PCB pp17/19; port0.5, annulus OD1.56 ID0.96, own landpattern',extra)
shutil.copyfile(base.FP/(name+'.kicad_mod'),F/(name+'.kicad_mod'))
mapping=[];qualified={}
for ref,p in parts.items():
 if ref in ['A1','LS1','SW1']:continue
 fp=base.load_selected(p,'S')
 # Make thermal-hole fabrication explicit in the local library, not hidden per instance.
 for pad in fp.Pads():
  if pad.GetAttribute()==k.PAD_ATTRIB_PTH and 0<pad.GetDrillSize().x<300000:
   pad.SetDrillSize(V(.3,.3));pad.SetSize(V(.6,.6))
 local=p['footprint'].split(':')[1];fp.SetFPID(k.LIB_ID('NotrufS',local));p['footprint']='NotrufS:'+local
 k.FootprintSave(str(F),fp);qualified[ref]=fp
 pd={q['num']:q for q in p['pins']}
 for physical,logical,x,y in p['physical_pad_ledger']:
  if not physical:continue
  pin=pd.get(logical,{'name':'mechanical','net':''})
  mapping.append([ref,p['value'],p['footprint'],p['footprint_source'],physical,logical or 'mechanical',pin['name'],pin['net'] or 'NC',p['footprint_note']])
(E/'Qualifiziertes_Modell.json').write_text(json.dumps(model,ensure_ascii=False,indent=2))
with (E/'Padzuordnung.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Referenz','Bauteil','Footprint','Ursprung','Physischer_Kontakt','Symbol_Pin','Funktion','Sollnetz','Nachweis']);w.writerows(mapping)
netxml=ET.parse(E/'S_Netlist.xml');netmap={}
for net in netxml.findall('./nets/net'):
 for node in net.findall('node'):netmap[(node.attrib['ref'],node.attrib['pin'])]=net.attrib['name'].replace('/','{slash}') if net.attrib['name'].startswith(('Net-(','unconnected-')) else net.attrib['name']
paths=json.loads((E/'Symbolpfade.json').read_text())
def mount(b,x,y,diameter):
 fp=k.FOOTPRINT(b);fp.SetReference('H'+str(round(x*10))+'_'+str(round(y*10)));fp.SetAttributes(k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
 p=k.PAD(fp);p.SetAttribute(k.PAD_ATTRIB_NPTH);p.SetShape(k.PAD_SHAPE_CIRCLE);p.SetSize(V(diameter,diameter));p.SetDrillSize(V(diameter,diameter));p.SetLayerSet(k.LSET.AllCuMask());fp.Add(p);b.Add(fp);fp.SetPosition(V(x,y))
 fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
 return fp
def board(boardname,basefile,refs,w,h):
 folder=O/'KiCad'/boardname;b=k.BOARD();b.SetCopperLayerCount(6 if boardname=='Hauptplatine' else 2);b.GetDesignSettings().SetBoardThickness(k.FromMM(1.6 if boardname=='Hauptplatine' else .8))
 for name in sorted(set(netmap[(r,p['num'])] for r in refs for p in parts[r]['pins'] if (r,p['num']) in netmap)):b.Add(k.NETINFO_ITEM(b,name))
 fs={}
 for r in refs:
  fp=k.FootprintLoad(str(F),parts[r]['footprint'].split(':')[1]);fp.SetFPID(k.LIB_ID(*parts[r]['footprint'].split(':')));fp.SetReference(r);fp.SetValue(parts[r]['value']);fp.SetPath(k.KIID_PATH('/'+'/'.join(paths[r])));b.Add(fp)
  for pad in fp.Pads():
   if pad.GetNumber() and (r,pad.GetNumber()) in netmap:pad.SetNet(b.FindNet(netmap[(r,pad.GetNumber())]))
  fs[r]=fp
 return b,fs,folder
def center(fp,x,y,a=0):
 fp.SetOrientationDegrees(a);box=base.rect(fp);cx=(box[0]+box[2])/2;cy=(box[1]+box[3])/2;fp.Move(V(x-cx,y-cy));return base.rect(fp)
def save(b,folder,filename):
 b.BuildConnectivity();k.SaveBoard(str(folder/(filename+'.kicad_pcb')),b)
 p=folder/(filename+'.kicad_pcb');p.write_text(p.read_text().replace('(paper "A4")','(paper "A3")'))
 k.ExportSpecctraDSN(b,str(folder/(filename+'.dsn')))
def build_main():
 refs=[r for r in qualified if r not in ['U30','C300','R300','J41']];b,fs,folder=board('Hauptplatine','S_Hauptplatine_V01',refs,122,80)
 shape=[(0,0),(122,0),(122,80),(103,80),(103,83),(85,83),(85,80),(0,80)];base.shape(b,shape)
 holes=[(3,5),(119,5),(55,67),(119,67),(3,76)]
 occupied=[(x-3,y-3,x+3,y+3) for x,y in holes]
 for x,y in holes:mount(b,x,y,2.7)
 # Real cable aperture, not a graphics-only rectangle.
 base.shape(b,[(61.25,72.75),(72.25,72.75),(72.25,76.75),(61.25,76.75)])
 occupied.append((60.75,72.25,72.75,77.25))
 anchors={'U10':(106,16,0),'U20':(77,37,0),'U31':(91,53,0),'U1':(77,18,0),'U40':(25,41,90),'J1':(23,75,0),'J100':(94,79.8,0),'J10':(85,8,180),'J30':(61,50,90),'J31':(109,53,90),'J40':(66.75,67.75,0),'TP1':(116,40,90),'SW110':(115,30,0),'SW111':(115,37,0),'Y20':(69,37,90), 'D310':(76.75,74.75,0),'D311':(115.75,74.75,0)}
 # Rotate isolated converter so its input/output rows face separate board domains.
 u=fs['U41'];u.SetOrientationDegrees(90);u.SetPosition(V(40,29));occupied.append(base.rect(u))
 ub=base.rect(u);placed={'U41'};placements=[{'ref':'U41','courtyard':ub,'center':[(ub[0]+ub[2])/2,(ub[1]+ub[3])/2],'angle':90}]
 for r in ['U10','U20','U40','U31','U1','J100','J1','J10','J30','J31','J40','D310','D311','TP1','SW110','SW111','Y20']:
  f=fs[r];x,y,a=anchors[r]
  if r=='TP1':x,y=106,40
  if r in ['D310','D311']:f.Flip(V(0,0),False)
  bb=center(f,x,y,a)
  # Connectors at mechanical targets are fixed; report every overlap rather than silently moving them.
  if any(base.overlap(bb,ob,.15) for ob in occupied):print('FIXED-PLACEMENT REVIEW',r,bb,flush=True)
  occupied.append(bb);placed.add(r);placements.append({'ref':r,'courtyard':bb,'center':[x,y],'angle':a})
 # Primary/front-end parts are confined left of the isolation corridor.
 primarynets={'PD_GND','PD_VIN','PD_OUT','PD_FILT','PD_RECT','PD_GATE','PD_STBY','SPE_A','SPE_B','PD_SNS1','PD_SNS2'}
 def primary(p):return any(q['net'] and (q['net'].startswith('PD_') or q['net'] in ['SPE_A','SPE_B','SPE_AP','SPE_BP']) for q in p['pins'])
 rest=sorted((r for r in refs if r not in placed),key=lambda r:-(base.rect(fs[r])[2]-base.rect(fs[r])[0])*(base.rect(fs[r])[3]-base.rect(fs[r])[1]))
 for r in rest:
  f=fs[r];p=parts[r];pr=primary(p)
  linked=[q for q in placements if set(x['net'] for x in p['pins'] if x['net'] not in ['GND','+3V3','+5V','PD_GND'])&set(x['net'] for x in parts[q['ref']]['pins'])]
  if linked:ax=sum(q['center'][0] for q in linked)/len(linked);ay=sum(q['center'][1] for q in linked)/len(linked)
  else:ax,ay=(24,45) if pr else (86,40)
  if r.startswith(('C20','C21','C22','R20')):ax,ay=77,37
  if r.startswith(('R31','C30')):ax,ay=91,53
  if r in ['R100','R101','R102','R103','R104','R105','C100','U100']:ax,ay=94,74
  candidates=[(x*.5,y*.5) for x in range(5,241) for y in range(5,156)]
  found=None
  for a in [0,90]:
   for x,y in sorted(candidates,key=lambda q:(q[0]-ax)**2+(q[1]-ay)**2):
    bb=center(f,x,y,a)
    if bb[0]<1 or bb[1]<1 or bb[2]>121 or bb[3]>79:continue
    if any(base.overlap(bb,ob,.35) for ob in occupied):continue
    if pr and bb[2]>48:continue
    if not pr and bb[0]<57:continue
    found=(x,y,a,bb);break
   if found:break
  if not found:raise ValueError(('No placement',r,pr))
  x,y,a,bb=found;occupied.append(bb);placements.append({'ref':r,'center':[x,y],'angle':a,'courtyard':bb})
 base.text(b,'ELENA Sprechstelle S-V01',74,3,layer=k.B_SilkS,size=.9)
 base.text(b,'© 2026 Jörg Harzmann',72,79,layer=k.B_SilkS,size=.7)
 save(b,folder,'S_Hauptplatine_V01');(E/'Bestueckung_Hauptplatine.json').write_text(json.dumps(placements,indent=2));print('Saved S main',len(refs),flush=True)
def build_mic():
 b,fs,folder=board('Mikrofon','S_Mikrofon_V01',['U30','C300','R300','J41'],22,14)
 base.shape(b,[(0,0),(22,0),(22,14),(0,14)])
 for x,y in [(2,2),(2,12)]:mount(b,x,y,2.2)
 fs['U30'].SetPosition(V(5.575,7))
 center(fs['J41'],15.6,3.8,180);center(fs['C300'],9.5,11.8,90);center(fs['R300'],5.5,2,0)
 base.text(b,'ELENA MIC',13,10,layer=k.B_SilkS,size=.7)
 save(b,folder,'S_Mikrofon_V01');print('Saved S mic 4 parts',flush=True)
if __name__=='__main__':build_main();build_mic()
