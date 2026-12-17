"""COP-E analog MEMS ECO: retain PCB-mounted microphone without via-in-pad.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Same Sky CMM-2718AB-38108-TR 2024-09-11 drawing, terminal 1 OUT,2/4 GND,3 VDD.
Old electret bias R701 is explicitly DNP. Gain/acoustic qualification is pending.
"""
from pathlib import Path
import sys,copy,uuid,math,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
import reflow_elena_schematics_smt04 as r
from elena_opt05_eco import write,sp,field,sync
p=next(Path('/work/OPT5/E').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();t=r.parse(p.with_suffix('.kicad_sch').read_text());fs={f.GetReference():f for f in b.GetFootprints()};ss={str(r.prop(q,'Reference')[2]):q for q in r.kids(t,'symbol')};uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'ELENA/OPT05/MEMS/'+s));V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y));hold=[]
assert fs['MIC1'].GetFieldText('MPN')=='CMC-4013-2-SMT-TR'
name='SameSky_CMM2718AB_BottomPort';url='https://www.sameskydevices.com/product/resource/cmm-2718ab-38108-tr.pdf';libdir=Path('/work/OPT5/OPT5.pretty');libdir.mkdir(exist_ok=True)
fp=['(footprint "'+name+'" (version 20241229) (generator pcbnew) (layer "F.Cu") (attr smd)', '(property "Reference" "REF**" (at 0 -1.5) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))','(property "Value" "'+name+'" (at 0 2.5) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
for layer,x0,y0,x1,y1 in [('F.Fab',-.925,-.875,.925,1.875),('F.CrtYd',-1.175,-1.125,1.175,2.125)]:fp.append(f'(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.05) (type default)) (fill none) (layer "{layer}"))')
for pin,x,net in [('1',.44,'/MIC_RAW'),('2',0,'GND'),('3',-.44,'+1V8')]:fp.append(f'(pad "{pin}" smd rect (at {x} 1.415) (size 0.30 0.55) (layers "F.Cu" "F.Mask" "F.Paste"))')
# Four ground sectors, 0.16-mm diagonal stencil gaps; acoustic origin at (0,0).
for angle in [0,90,180,270]:
 half=37;pts=[]
 for rad,aa in [(.7,list(range(angle-half,angle+half+1,2))),(.45,list(range(angle+half,angle-half-1,-2)))]:
  pts.extend((rad*math.cos(math.radians(a)),rad*math.sin(math.radians(a))) for a in aa)
 anchor=(.575*math.cos(math.radians(angle)),.575*math.sin(math.radians(angle)));coords=' '.join(f'(xy {x-anchor[0]:.6f} {y-anchor[1]:.6f})' for x,y in pts)
 fp.append(f'(pad "4" smd custom (at {anchor[0]:.6f} {anchor[1]:.6f}) (size 0.1 0.1) (layers "F.Cu" "F.Mask" "F.Paste") (options (clearance outline) (anchor circle)) (primitives (gr_poly (pts {coords}) (width 0) (fill yes))))')
fp.append('(pad "" np_thru_hole circle (at 0 0) (size 0.5 0.5) (drill 0.5) (layers "*.Cu" "*.Mask"))');fp.append(')');(libdir/(name+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
new=k.FootprintLoad(str(libdir),name);old=fs['MIC1'];new.SetFPID(k.LIB_ID('OPT5',name));new.SetParent(b);new.SetPath(old.GetPath());new.SetPosition(V(32.5,123));new.Flip(new.GetPosition(),False);new.SetOrientationDegrees(0);new.SetReference('MIC1');new.SetValue('CMM-2718AB-38108-TR / MEMS analog')
for n,val in [('MPN','CMM-2718AB-38108-TR'),('Manufacturer','Same Sky'),('LCSC',''),('Datasheet',url)]:field(new,n,val);sp(ss['MIC1'],n,val)
for q in new.Pads():
 if q.GetNumber():q.SetNet(b.FindNet({'1':'/MIC_RAW','2':'GND','3':'+1V8','4':'GND'}[q.GetNumber()]))
new.Reference().SetVisible(False);new.Value().SetVisible(False);hold.append(old);b.Remove(old);b.Add(new);sp(ss['MIC1'],'Footprint','OPT5:'+name);sp(ss['MIC1'],'Value',new.GetValue())
table=p.parent/'fp-lib-table';tt=table.read_text()
if '(name "OPT5")' not in tt:tt=tt.rstrip()[:-1]+' (lib (name "OPT5") (type "KiCad") (uri "${KIPRJMOD}/../OPT5.pretty") (options "") (descr "ELENA OPT05 manufacturer landpatterns")))';table.write_text(tt)
# Same-side decoupling capacitor; use the consolidated 100-nF 0805 catalogue part.
cap=k.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty','C_0805_2012Metric');cap.SetFPID(k.LIB_ID('SMT','Capacitor_SMD_C_0805_2012Metric') if False else fs['C111'].GetFPID());cap.SetParent(b);cap.SetPosition(V(30.4,124.3));cap.Flip(cap.GetPosition(),False);cap.SetOrientationDegrees(90);cap.SetReference('C714');cap.SetValue('100n /50V X7R')
cap1=next(q for q in cap.Pads() if q.GetNumber()=='1')
if cap1.GetPosition().y>cap.GetPosition().y:cap.SetOrientationDegrees(270)
for q in cap.Pads():q.SetNet(b.FindNet('+1V8' if q.GetNumber()=='1' else 'GND'))
for n,val in [('MPN','CL21B104KBCNNNC'),('Manufacturer','Samsung Electro-Mechanics'),('LCSC','C1711')]:field(cap,n,val)
cap.Reference().SetVisible(False);cap.Value().SetVisible(False);b.Add(cap)
# Move the old bead away from the back-mounted microphone towards its codec load.
fs['FB700'].SetPosition(V(41.5,113));fs['R701'].SetDNP(True);fs['R701'].SetAttributes(fs['R701'].GetAttributes()|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES);r.one(ss['R701'],'dnp')[1]='yes';r.one(ss['R701'],'in_bom')[1]='no';sp(ss['R701'],'Value','2k2 / DNP bei MEMS')
# Retain original OUT/GND pin positions and conductors, add separate MEMS supply.
lid=str(r.one(ss['MIC1'],'lib_id')[1]);lib=next(q for q in r.kids(r.one(t,'lib_symbols'),'symbol') if str(q[1])==lid);pin_unit=next(q for q in r.kids(lib,'symbol') if r.kids(q,'pin'));pins=r.pins(lib,1);template=copy.deepcopy(pins[0]);positions={str(r.one(q,'number')[1]):r.one(q,'at')[1:4] for q in pins}
for q in pins:q[1]='output' if str(r.one(q,'number')[1])=='1' else 'power_in';r.one(q,'name')[1]=r.Q('OUT' if str(r.one(q,'number')[1])=='1' else 'GND')
for n,nn,yy in [('3','VDD',2),('4','GND',-2)]:
 q=copy.deepcopy(template);q[1]='power_in';r.one(q,'number')[1]=r.Q(n);r.one(q,'name')[1]=r.Q(nn);r.one(q,'at')[:]=['at','10',str(yy),'180'];pin_unit.append(q);ss['MIC1'].append(['pin',r.Q(n),['uuid',uid('MIC1.'+n)]])
sx,sy=map(float,r.one(ss['MIC1'],'at')[1:3])
for yy,net in [(-2,'+1V8'),(2,'GND')]:t.append(r.line((sx+10,sy+yy),(sx+12,sy+yy),'MEMS'+net));t.append(r.label(net,(sx+12,sy+yy),0,'MEMS'+net))
for q in r.kids(t,'text'):
 at=r.one(q,'at')
 if at and 799<float(at[1])<815 and 129<float(at[2])<136:q[1]=r.Q('MEMS analog' if 'CMC' in str(q[1]) else '1.8 V / R701 DNP')
cs=copy.deepcopy(ss['C111']);r.one(cs,'uuid')[1]=uid('C714');r.one(cs,'at')[:]=r.at((811,145));cap.SetPath(k.KIID_PATH('/'+str(r.one(t,'uuid')[1])+'/'+uid('C714')))
for q in r.kids(cs,'pin'):r.one(q,'uuid')[1]=uid('C714.'+str(q[1]))
for n,val in [('Reference','C714'),('Value',cap.GetValue()),('MPN','CL21B104KBCNNNC'),('Manufacturer','Samsung Electro-Mechanics'),('LCSC','C1711')]:sp(cs,n,val)
for project in r.kids(r.one(cs,'instances'),'project'):
 for pa in r.kids(project,'path'):r.one(pa,'reference')[1]=r.Q('C714')
for prp in r.kids(cs,'property'):r.one(prp,'at')[:]=r.at((816,143));
t.append(cs);clib=next(q for q in r.kids(r.one(t,'lib_symbols'),'symbol') if str(q[1])==str(r.one(cs,'lib_id')[1]))
for q in r.pins(clib,1):
 n=str(r.one(q,'number')[1]);x,y,a=map(float,r.one(q,'at')[1:4]);start=(811+x,145-y);end=(start[0]-2,start[1]);net='+1V8' if n=='1' else 'GND';t.append(r.line(start,end,'C714'+n));t.append(r.label(net,end,180,'C714'+n))
t.append(r.text('100n/50V',816,146,1.6));sync(t,p.parent);write(p.with_suffix('.kicad_sch'),t)
dru=p.with_suffix('.kicad_dru');text=dru.read_text();text+='\n(rule "CMM2718 manufacturer 0.14-mm land gaps" (condition "A.Type == \'Pad\' && B.Type == \'Pad\' && A.memberOfFootprint(\'MIC1\') && B.memberOfFootprint(\'MIC1\')") (constraint clearance (min 0.14mm)))\n(rule "CMM2718 acoustic NPTH to ground ring" (condition "A.memberOfFootprint(\'MIC1\') && B.memberOfFootprint(\'MIC1\')") (constraint hole_clearance (min 0.15mm)))\n';dru.write_text(text)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_MEMS_ECO.json').write_text(json.dumps(dict(old_mpn='CMC-4013-2-SMT-TR',new_mpn='CMM-2718AB-38108-TR',datasheet=url,supply_V=1.8,bias_resistor='R701 DNP mandatory',bypass='C714 100 nF',sound_hole_xy_mm=[32.5,123],sound_NPTH_mm=.5,microphone_side='Bottom; sound through PCB towards front',pad_mapping={'1':'MIC_RAW','2':'GND','3':'+1V8','4':'GND'},gain_and_acoustic_qualification_pending=True,native_checks_pending=True),ensure_ascii=False,indent=2)+'\n');print('E: MEMS ECO applied; native ERC/DRC required',flush=True)
