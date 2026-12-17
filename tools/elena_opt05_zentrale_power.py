"""OPT-05 central 24-V / 5-V synchronous buck ECO, isolated SPE PDs retained.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
TI LM76005 reference design: 400 kHz, 6.8 uH, 5 V; independent OVP retained.
Run once in the isolated /work/OPT5 tree. Native ERC/DRC remain mandatory.
"""
from pathlib import Path
import sys,copy,uuid,json,math,collections,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
import reflow_elena_schematics_smt04 as r
from elena_opt05_eco import write,sp,field,sync
S=Path('/work/OPT5');p=next((S/'Z').glob('*.kicad_pcb'));pr=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));t=r.parse(p.with_suffix('.kicad_sch').read_text());fs={f.GetReference():f for f in b.GetFootprints()};ss={str(r.prop(s,'Reference')[2]):s for s in r.kids(t,'symbol')};libs={str(s[1]):s for s in r.kids(r.one(t,'lib_symbols'),'symbol')}
assert fs['U4000'].GetValue().startswith('LT3748')
oldrefs={ref for ref in fs if __import__('re').fullmatch(r'[A-Z]+40[01][0-9]',ref)}
oldnets={ref:{q.GetNumber():q.GetNetname() for q in f.Pads() if q.GetNumber()} for ref,f in fs.items() if ref in oldrefs}
uid=lambda x:str(uuid.uuid5(uuid.NAMESPACE_URL,'ELENA/OPT05/power/'+str(x)))
V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
parts=[]
def add(ref,template,value,mpn,mfr,footprint,nets,xy,side='F',angle=0,lcsc=''):
 parts.append(dict(ref=ref,template=template,value=value,mpn=mpn,manufacturer=mfr,stock=footprint,footprint=footprint if footprint.startswith('OPT5:') else 'SMT:'+footprint.split(':')[1],nets={str(n):s for n,s in nets.items()},xy=xy,side=side,angle=angle,lcsc=lcsc))
sw='/BK_SW';boot='/BK_BOOT';fb='/BK_FB';vcc='/BK_VCC';vin='/V24_PROT';g='GND_IN';out='+5V';en=oldnets['R4003']['2']
mp={str(n):sw for n in range(1,6)}
mp.update({'6':boot,'7':None,'8':vcc,'9':out,'10':None,'11':None,'12':fb,'16':None,'17':g,'18':en,'23':None})
mp.update({str(n):g for n in [13,14,15,19,24,25,26,27,28,29,30,31]});mp.update({str(n):vin for n in [20,21,22]})
add('U4000',None,'LM76005RNPR / 5V 4A','LM76005RNPR','Texas Instruments','Package_DFN_QFN:Texas_RNP0030B_WQFN-30-1EP_4x6mm_P0.5mm_EP1.8x4.5mm',mp,[181,48],angle=270,lcsc='C2866241')
add('L4000','R4000','6u8 / Isat18A','SRP1265A-6R8M','Bourns','OPT5:SRP1265A',{1:sw,2:out},[185,35],angle=90,lcsc='C2041326')
for ref,y in [('C4001',54.5),('C4002',54.5)]:add(ref,'C4001','4u7 /100V X7R','GRM32ER72A475KE14L','Murata','Capacitor_SMD:C_1210_3225Metric',{1:vin,2:g},[182 if ref=='C4001' else 176,y],angle=270)
add('C4000','C4000','470n /25V X7R','CC0805KKX7R8BB474','Yageo','Capacitor_SMD:C_0805_2012Metric',{1:boot,2:sw},[182,44],angle=0)
add('C4003','C4000','2u2 /10V X7R','GRM21BR71A225KA01L','Murata','Capacitor_SMD:C_0805_2012Metric',{1:vcc,2:g},[178,44],side='B',angle=0)
add('C4005','C4000','1u /25V X7R','C0805C105K3RACTU','KEMET','Capacitor_SMD:C_0805_2012Metric',{1:out,2:g},[176.5,43.5],angle=90)
add('C4004','C4006','47p /50V C0G','C0603C470J5GACTU','KEMET','Capacitor_SMD:C_0603_1608Metric',{1:out,2:fb},[172,47],angle=90)
add('C4008','C4008','330u /10V polymer','10SVPC330M','Panasonic','Capacitor_SMD:CP_Elec_8x6.9',{1:out,2:'GND'},[191,30],side='B')
for ref,y in [('C4006',31),('C4007',36)]:add(ref,'C4001','22u /10V X7R','C1206C226K8RAC7800','KEMET','Capacitor_SMD:C_1206_3216Metric',{1:out,2:g},[194,y],angle=90)
add('R4000','R4000','100k /1%','RC0603FR-07100KL','Yageo','Resistor_SMD:R_0603_1608Metric',{1:out,2:fb},[175.5,47])
add('R4001','R4000','24k9 /1%','RC0603FR-0724K9L','Yageo','Resistor_SMD:R_0603_1608Metric',{1:fb,2:g},[174,50])
for ref in ['R4003','R4004','U4001','U4002','R4014','R4015','R4016','C4011']:
 f=fs[ref];add(ref,ref,f.GetValue(),f.GetFieldText('MPN'),f.GetFieldText('Manufacturer'),f.GetFPIDAsString(),oldnets[ref], [f.GetPosition().x/1e6,f.GetPosition().y/1e6],side='B' if f.IsFlipped() else 'F',angle=f.GetOrientationDegrees())
add('R4020','R4000','0R / masse commun / >=2A','RC2512JR-070RL','Yageo','Resistor_SMD:R_2512_6332Metric',{1:g,2:'GND'},[179,60])
# Reuse the factory-qualified OVP network; its optocoupler pulls the EN divider low.
# 11k8/10k and TL431 give a nominal 5.44-V independent shutdown threshold.
official=r.parse(Path('/usr/share/kicad/symbols/Regulator_Switching.kicad_sym').read_text())
ls=copy.deepcopy(next(q for q in r.kids(official,'symbol') if q[1]=='LM76002'));ls[1]=r.Q('OPT5:LM76005')
for q in r.kids(ls,'symbol'):q[1]=r.Q(str(q[1]).replace('LM76002','LM76005'))
ls=r.adapt_lib(ls);libs['OPT5:LM76005']=ls
# Remove only the old isolated-power group. Other groups keep their native geometry.
def in_slot(a):
 at=r.one(a,'at')
 if at:return 127<=float(at[1])<213 and 26<=float(at[2])<266
 pts=r.one(a,'pts')
 if pts:return all(127<=float(q[1])<=213 and 26<=float(q[2])<266 for q in r.kids(pts,'xy'))
 return False
t[:]=[a for a in t if not(isinstance(a,list) and ((a[0]=='symbol' and str(r.prop(a,'Reference')[2]) in oldrefs) or (a[0] in ['wire','junction','label','global_label','no_connect','text','polyline'] and in_slot(a))))]
G=dict(title='24 V -> 5 V / LM76005 / OVP',parts=[])
root=str(r.one(t,'uuid')[1])
for d in parts:
 ref=d['ref'];s=copy.deepcopy(ss[d['template'] or 'U4000']);r.one(s,'uuid')[1]=uid(ref);s[:]=[a for a in s if not(isinstance(a,list) and a[0] in ['pin','mirror'])];r.one(s,'at')[:]=['at','0','0','0'];r.one(s,'unit')[1]='1'
 if ref=='U4000':r.one(s,'lib_id')[1]=r.Q('OPT5:LM76005')
 lid=str(r.one(s,'lib_id')[1]);lib=libs[lid]
 for n,val in [('Reference',ref),('Value',d['value']),('MPN',d['mpn']),('Manufacturer',d['manufacturer']),('Footprint',d['footprint']),('LCSC',d['lcsc'])]:sp(s,n,val)
 for project in r.kids(r.one(s,'instances'),'project'):
  for path in r.kids(project,'path'):path[1]=r.Q('/'+root);r.one(path,'reference')[1]=r.Q(ref)
 pp=[]
 for q in r.pins(lib,1):
  n=str(r.one(q,'number')[1]);x,y,a=map(float,r.one(q,'at')[1:4]);net=d['nets'].get(n);pp.append(dict(n=n,p=(x,-y),angle=a,net=net,nc=net is None));s.append(['pin',r.Q(n),['uuid',uid((ref,n))]])
 body=r.box(lib,1);lines=r.wrap_native(d['value'].split(' / ')[0],32 if ref=='U4000' else 18);tw=max(max(r.text_width(q) for q in lines),r.text_width(ref,1.8))
 if len(pp)==2 and abs(pp[0]['p'][0]-pp[1]['p'][0])<1:fieldx=body[2]+3;fy=body[1]+1;tb=[fieldx,fy-2,fieldx+tw,fy+2.7*(len(lines)+1)]
 else:fieldx=(body[0]+body[2])/2-tw/2;last=min(body[1],min(q['p'][1] for q in pp))-5;fy=last-2.7*len(lines);tb=[fieldx,fy-1.4,fieldx+tw,last+1.4]
 bounds=[min(body[0],tb[0],min(q['p'][0] for q in pp)-3),min(body[1],tb[1],min(q['p'][1] for q in pp)-3),max(body[2],tb[2],max(q['p'][0] for q in pp)+3),max(body[3],tb[3],max(q['p'][1] for q in pp)+3)]
 a=dict(s=s,ref=ref,sid=uid(ref),pins=pp,body=body,text_box=tb,fieldx=fieldx,fy=fy,value_lines=lines,bounds=bounds)
 G['parts'].append(a)
# Label only interfaces to other native groups; all internal nets are wired directly.
for net in [vin,g,out,'GND']:
 a,q=next((a,q) for a in G['parts'] for q in a['pins'] if q['net']==net);q['label']=net;px,py=q['p'];dx=-round(math.cos(math.radians(q['angle'])));dy=round(math.sin(math.radians(q['angle'])));ex,ey=px+dx*2,py+dy*2;q['stub']=(ex,ey);w=r.text_width(net.lstrip('/'),1.4)+4;lb=[ex-w,ey-1.8,ex,ey-.3] if dx<0 else [ex,ey-1.8,ex+w,ey-.3];a.setdefault('label_boxes',[]).append(lb);a['bounds']=[min(a['bounds'][0],lb[0]-1),min(a['bounds'][1],lb[1]-1),max(a['bounds'][2],lb[2]+1),max(a['bounds'][3],lb[3]+1)]
for a in G['parts']:a['w']=math.ceil(a['bounds'][2]-a['bounds'][0]+3);a['h']=math.ceil(a['bounds'][3]-a['bounds'][1]+3)
items=[(a['sid'],a['w'],a['h']) for a in G['parts']];layout=r.rects_pack(items,80,208);assert layout,'Power group does not fit retained A3 slot'
version=dict(w=86,h=230,parts=layout);wires,junctions,labels,stats=r.route_group(G,version);gx,gy=127,26
t.append(r.text('21 24-V-Versorgung / LM76005 / OVP',gx+1,gy+2,1.6))
for a in G['parts']:
 s=a['s'];ox,oy=a['pos'];ox+=gx;oy+=gy;r.one(s,'at')[:]=r.at((ox,oy))
 for prp in r.kids(s,'property'):
  r.one(prp,'at')[:]=r.at((ox,oy));r.one(prp,'effects')[:]=r.effect(1.8 if prp[1]=='Reference' else 1.6,['left'])
  if prp[1]!='Reference':r.one(prp,'effects').append(['hide','yes'])
  else:r.one(prp,'at')[:]=r.at((ox+a['fieldx'],oy+a['fy']))
 t.append(s)
 for i,ln in enumerate(a['value_lines']):t.append(r.text(ln,ox+a['fieldx'],oy+a['fy']+2.7*(i+1),1.6))
 for q in a['pins']:
  if q['nc']:t.append(['no_connect',r.at((gx+q['point'][0],gy+q['point'][1]))[:3],['uuid',uid((a['ref'],q['n'],'NC'))]])
for net,a,z in wires:t.append(r.line((a[0]+gx,a[1]+gy),(z[0]+gx,z[1]+gy),('OPT05',net)))
for net,(x,y) in junctions:t.append(['junction',r.at((x+gx,y+gy))[:3],['diameter','0'],['color','0','0','0','0'],['uuid',uid((net,x,y,'j'))]])
for net,(x,y),angle in labels:t.append(r.label(net,(x+gx,y+gy),angle,('OPT05',)))
r.one(t,'lib_symbols')[:]=['lib_symbols',*libs.values()];sync(t,p.parent)
table=r.parse((p.parent/'sym-lib-table').read_text());table.append(['lib',['name',r.Q('OPT5')],['type',r.Q('KiCad')],['uri',r.Q('${KIPRJMOD}/OPT5.kicad_sym')],['options',r.Q('')],['descr',r.Q('ELENA OPT05 qualified power')]]);write(p.parent/'sym-lib-table',table)
write(p.with_suffix('.kicad_sch'),t)
# Retire old power copper, retaining unrelated input and signal routes.
power_internal={n for ref,nets in oldnets.items() for n in nets.values() if n not in [vin,g,out,'GND']}
retired=[]
for q in list(b.GetTracks()):
 pos=q.GetPosition() if isinstance(q,k.PCB_VIA) else q.GetStart();x,y=pos.x/1e6,pos.y/1e6
 if q.GetNetname() in power_internal or (163<x<199 and 28<y<66 and q.GetNetname() in [g,out,'GND']):retired.append(q);b.Remove(q)
for z in list(b.Zones()):
 if not z.GetIsRuleArea() and z.GetNetname() in power_internal:retired.append(z);b.Remove(z)
for ref in oldrefs:retired.append(fs[ref]);b.Remove(fs[ref])
ld=S/'OPT5.pretty';ld.mkdir(exist_ok=True)
def inductor():
 f=k.FOOTPRINT(b);f.SetAttributes(k.FP_SMD);f.SetFPID(k.LIB_ID('OPT5','SRP1265A'))
 for n,x in [('1',-5.55),('2',5.55)]:
  q=k.PAD(f);q.SetNumber(n);q.SetAttribute(k.PAD_ATTRIB_SMD);q.SetShape(k.PAD_SHAPE_RECT);q.SetPosition(V(x,0));q.SetSize(V(3.1,5));ls=k.LSET()
  for ly in [k.F_Cu,k.F_Paste,k.F_Mask]:ls.AddLayer(ly)
  q.SetLayerSet(ls);f.Add(q)
 for ly,w,h in [(k.F_Fab,14,12.8),(k.F_CrtYd,14.7,13.3)]:
  q=k.PCB_SHAPE(f);q.SetShape(k.SHAPE_T_RECT);q.SetStart(V(-w/2,-h/2));q.SetEnd(V(w/2,h/2));q.SetWidth(k.FromMM(.05));q.SetLayer(ly);f.Add(q)
 k.FootprintSave(str(ld),f);return f
for d in parts:
 ref=d['ref'];lib,name=d['stock'].split(':')
 if ref=='L4000':f=inductor()
 elif lib in ['SMT','Series','NotrufV02','NotrufV03']:f=k.FootprintLoad(str(S/(lib+'.pretty')),name)
 else:f=k.FootprintLoad('/usr/share/kicad/footprints/'+lib+'.pretty',name)
 assert f,(ref,d['footprint']);f.SetFPID(k.LIB_ID(*d['footprint'].split(':')))
 if not d['footprint'].startswith('OPT5:'):k.FootprintSave(str(S/'SMT.pretty'),f)
 f.SetParent(b);f.SetReference(ref);f.SetValue(d['value']);f.SetPath(k.KIID_PATH('/'+root+'/'+uid(ref)));b.Add(f)
 if d['side']=='B':f.Flip(V(0,0),False)
 f.SetOrientationDegrees(d['angle']);f.SetPosition(V(*d['xy']));f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for n,val in [('MPN',d['mpn']),('Manufacturer',d['manufacturer']),('LCSC',d['lcsc'])]:field(f,n,val)
 for q in f.Pads():
  n=q.GetNumber()
  if not n:continue
  name=d['nets'].get(n) or ('unconnected-(U4000-'+{'7':'NC','23':'NC','10':'RT','11':'SS{slash}TRK','16':'PGOOD'}[n]+'-Pad'+n+')')
  net=b.FindNet(name)
  if net is None:net=k.NETINFO_ITEM(b,name);b.Add(net)
  q.SetNet(net)
# New footprint library is explicitly project-relative.
tab=r.parse((p.parent/'fp-lib-table').read_text());tab.append(['lib',['name',r.Q('OPT5')],['type',r.Q('KiCad')],['uri',r.Q('${KIPRJMOD}/../OPT5.pretty')],['options',r.Q('')],['descr',r.Q('Bourns manufacturer land pattern')]]);write(p.parent/'fp-lib-table',tab)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_Power_Contract.json').write_text(json.dumps(dict(input_v=[18,30],output_v=5,design_continuous_a=4,ic_limit_a=5,frequency_khz=400,inductance_uh=6.8,ovp_nominal_v=5.44,central_input_isolation_removed=True,required_input='24-V SELV UPS',spe_pd_isolation_retained=True,old_components=len(oldrefs),new_components=len(parts),parts=parts,routing_pending=True,prototype_qualification_required=True),ensure_ascii=False,indent=2)+'\n')
print('Z central buck integrated;',len(oldrefs),'->',len(parts),'parts; routing pending',flush=True)
