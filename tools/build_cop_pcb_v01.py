"""Function-aware common COP placement: short analogue/decoupling loops first.
Copyright © 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,math,re,xml.etree.ElementTree as ET,importlib.util,collections
import numpy as np
import pcbnew as k
from shapely.geometry import box,LineString
from shapely import STRtree
S=Path('/work');O=S/'COP';E=O/'engineering';F=O/'KiCad/COP.pretty';model=json.loads((E/'Qualifiziertes_Modell.json').read_text());parts={p['ref']:p for sh in model['sheets'] for p in sh['parts'] if not p.get('off_board')};groups={p['ref']:sh['id'] for sh in model['sheets'] for p in sh['parts']}
sp=importlib.util.spec_from_file_location('base',S/'build_electrical_pcb_v02.py');base=importlib.util.module_from_spec(sp);sp.loader.exec_module(base);V=base.V
path=O/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=path.with_suffix('.kicad_pro').read_bytes();b=k.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(k.FromMM(1.2));title=b.GetTitleBlock();title.SetTitle('ELENA COP-E / mechanischer Ersatz919640E');title.SetRevision('COP-V01');title.SetDate('2026-12-13');title.SetCompany('J\u00f6rg Harzmann');title.SetComment(0,'Copyright2026 J\u00f6rg Harzmann / LicenseRef-ELENA-NC-1.0');title.SetComment(1,'65x130mm /6L HDI1+4+1 /1.2mm / Class14 / Prototyp')
xml=ET.parse(O/'E.xml');netmap={};netraw={};ncraw={}
for net in xml.findall('./nets/net'):
 name=net.get('name');name=name.replace('/','{slash}') if name.startswith(('Net-(','unconnected-')) else name;n=k.NETINFO_ITEM(b,name);b.Add(n)
 for node in net.findall('node'):
  ref,pin=node.get('ref'),node.get('pin')
  if ref in parts:
   netmap[ref,pin]=n
   logical=next((x['net'] for x in parts[ref]['pins'] if x['num']==pin),None)
   if logical:netraw[logical]=n;ncraw[n.GetNetCode()]=logical
root=re.search(r'\(uuid\s+\"?([^\"\s()]+)',path.with_suffix('.kicad_sch').read_text()).group(1);paths={c.get('ref'):'/'+root+'/'+c.findtext('tstamps').strip('/') for c in xml.findall('./components/comp')};fs={};cache={}
for ref,p in parts.items():
 name=p['footprint'].split(':')[1]
 if name not in cache:cache[name]=k.FootprintLoad(str(F),name)
 fp=k.FOOTPRINT(cache[name]);assert fp;fp.SetFPID(k.LIB_ID('COP',name));fp.SetReference(ref);fp.SetValue(p['value']);fp.SetPath(k.KIID_PATH(paths[ref]));b.Add(fp);fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
 for pad in fp.Pads():
  if pad.GetNumber() and (ref,pad.GetNumber()) in netmap:pad.SetNet(netmap[ref,pad.GetNumber()])
 fs[ref]=fp
base.shape(b,[(0,0),(65,0),(65,130),(0,130)])
mounts=[(4,4),(61,4),(4,126),(61,126)];occupied={l:[] for l in [k.F_Cu,k.B_Cu]};copper={l:[] for l in occupied};through=[];leads={l:[] for l in occupied};placed={};proof=[]
for i,(x,y) in enumerate(mounts,1):
 f=k.FOOTPRINT(b);f.SetReference('H'+str(i));f.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES);p=k.PAD(f);p.SetAttribute(k.PAD_ATTRIB_NPTH);p.SetShape(k.PAD_SHAPE_CIRCLE);p.SetSize(V(4.5,4.5));p.SetDrillSize(V(4.5,4.5));p.SetLayerSet(k.LSET.AllCuMask());f.Add(p);b.Add(f);f.SetPosition(V(x,y));f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for l in occupied:occupied[l].append([x-4.6,y-4.6,x+4.6,y+4.6])
def rect(f):
 qq=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not qq:qq=[f.GetBoundingBox(False,False)]
 return [min(q.GetX() for q in qq)/1e6,min(q.GetY() for q in qq)/1e6,max(q.GetRight() for q in qq)/1e6,max(q.GetBottom() for q in qq)/1e6]
def pose(f,x,y,a,side):
 if f.GetLayer()!=side:f.Flip(f.GetPosition(),False)
 f.SetOrientationDegrees(a);q=rect(f);f.Move(V(x-(q[0]+q[2])/2,y-(q[1]+q[3])/2));return rect(f)
def true_lead(ref):return ref.startswith('J') or ref in ['U41','TP1']
def padbox(p):
 q=p.GetBoundingBox();return [q.GetX()/1e6,q.GetY()/1e6,q.GetRight()/1e6,q.GetBottom()/1e6]
def register(ref,x,y,a,side):
 f=fs[ref];q=rect(f);occupied[side].append(q)
 for pp in f.Pads():
  z=padbox(pp);nc=pp.GetNetCode();copper[side].append((z,nc));isth=pp.GetAttribute()==k.PAD_ATTRIB_PTH and pp.GetDrillSize().x
  if isth:
   other=k.B_Cu if side==k.F_Cu else k.F_Cu;copper[other].append((z,nc));through.append((z,nc))
   if true_lead(ref):leads[other].append(z)
 placed[ref]={'ref':ref,'center':[x,y],'angle':a,'side':'F' if side==k.F_Cu else 'B','courtyard':q}
def fixed(ref,x,y,a=0,side=k.B_Cu,orientation=None):
 f=fs[ref]
 if orientation:
  best=None
  for aa in [0,90,180,270]:
   pose(f,x,y,aa,side);pp={q.GetNumber():q.GetPosition() for q in f.Pads()};metric=sum(pp[n].y for n in ['1','2'])-sum(pp[n].y for n in ['3','4'])
   if best is None or metric<best[0]:best=(metric,aa)
  a=best[1]
 q=pose(f,x,y,a,side)
 if any(base.overlap(q,z,.2) for z in occupied[side]):print('FIXED OVERLAP',ref,q,flush=True)
 register(ref,x,y,a,side)
for args in [('J1',16,8,0),('J800',36,8,0),('J820',49,8,0),('J750',58,43,270),('J760',58,56,270),('J770',58,69,270),('J850',58,100,270),('J940',17,123.5,180),('J950',48,123.5,180),('J100',32.5,125,180),('U10',42.4,58,0),('U20',43,39,0),('U40',14,54,0),('L400',13,21,0),('L401',13,35,0),('T400',29.5,40,180),('U700',34,111,0),('U600',37,94,0),('U620',34,100,0,k.F_Cu),('K1',23,99,0),('K2',23,111,0),('J30',27.1,108.6,0,k.F_Cu),('J700',34.4,116,0,k.F_Cu),('J900',14,100,0,k.F_Cu),('J910',14,115,0,k.F_Cu),('J970',49.6,94,0,k.F_Cu),('U100',32.5,118.5,0),('U701',24,118,0,k.F_Cu),('U640',52,64,0,k.F_Cu),('TP1',49,73,90),('JP640',48,81,0),('J10',40,74.75,0)]:fixed(*args)
fixed('U41',32.5,80,90,k.F_Cu);fixed('C501',11,65,0,k.F_Cu);fixed('U800',38,25,side=k.B_Cu,orientation='input_up');fixed('U820',49,25,side=k.B_Cu,orientation='input_up')
PRI={'SPE_A','SPE_B','SP_A','SP_B','SP_AC_A','SP_AC_B'}
def netdomain(nc):
 n=ncraw.get(nc,'')
 if n.startswith('PD_') or n in PRI:return 'PRIMARY'
 if n.startswith('ALARM1_VIN'):return 'FIELD1'
 if n.startswith('CANCEL_VIN'):return 'FIELD2'
 return 'SECONDARY'
def domain(p):
 ds={netdomain(netmap[p['ref'],q['num']].GetNetCode()) for q in p['pins'] if (p['ref'],q['num']) in netmap}
 for d in ['FIELD1','FIELD2','PRIMARY']:
  if d in ds:return d
 return 'SECONDARY'
def clearance(a,z):
 if a and a==z:return 0
 aa,zz=netdomain(a),netdomain(z);an=ncraw.get(a,'');zn=ncraw.get(z,'')
 if {aa,zz}=={'FIELD1','FIELD2'}:return 2.0
 if aa!=zz:
  if ('CHASSIS' in [an,zn]) and any(n in ['SPE_A','SPE_B'] for n in [an,zn]):return 2.0
  return 3.0
 return .25
# Anchors are physical IC pins, not the centroid of every device on a power rail.
manual={
 'C111':('U10','2'),'C112':('U10','2'),'C113':('U10','2'),'C110':('U10','3'),
 'R100':('J100','A5'),'R101':('J100','B5'),'R102':('U10','14'),'R103':('U10','13'),'C100':('U100','5'),'R104':('J100','A4'),'R105':('U10','8'),
 'R120':('U20','29'),'R121':('U20','5'),'C200':('U20','8'),'C201':('U20','9'),'Y20':('U20','8'),
 'C210':('U20','16'),'C211':('U20','17'),'C212':('U20','16'),'C213':('U20','22'),'C214':('U20','22'),'C215':('U20','22'),'C220':('U20','19'),'C221':('U20','20'),'C222':('U20','23'),'C223':('U20','24'),'C224':('U20','35'),'FB20':('U20','16'),'FB21':('U20','22'),
 'C700':('U701','5'),'C701':('U701','1'),'C702':('U700','2'),'C703':('U700','3'),'C704':('U700','21'),'C705':('U700','24'),'C706':('U700','21'),'C707':('U700','17'),'C712':('U700','28'),'C713':('U700','17'),'R700':('U700','31'),'R701':('U700','12'),'C708':('U700','13'),'C709':('J700','1'),
 'C640':('U640','5'),'R931':('U930','1'),'C930':('U930','5')}
for n in [600,620]:
 for rr,pin in [('L',2),('C',6),('CIN',3),('RF',4),('RG',4)]:
  ref=(rr+str(n)) if rr in ['L','C'] else ('C'+str(n+1)) if rr=='CIN' else ('R'+str(n)) if rr=='RF' else ('R'+str(n+1));manual[ref]=('U'+str(n),str(pin))
 for i in [2,3]:manual['C'+str(n+i)]=('L'+str(n),'2')
for n in [850,860,870,880]:
 manual['C'+str(n+1)]=('U'+str(n),'8');manual['R'+str(n)]=('U'+str(n),'4');manual['R'+str(n+5)]=('U'+str(n),'5')
for n,pin in [(850,1),(860,3),(870,5),(880,7)]:manual['U'+str(n)]=('J850',str(pin))
for n,j in [(900,'J900'),(910,'J910')]:
 for pre,off in [('Q',0),('R',0),('R',1)]:manual[pre+str(n+off)]=(j,'1')
for n,relay in [(940,'K1'),(950,'K2')]:
 for pre in ['Q','R','D']:manual[pre+str(n)]=(relay,'8')
for n in [750,760,770]:
 manual['D'+str(n)]=('J'+str(n),'2')
for n,j in [(800,'J800'),(820,'J820')]:
 for off in range(4):manual['D'+str(n+off)]=(j,'1')
 for off in [0,1]:manual['R'+str(n+off)]=(j,'1')
for r in ['C970','R970','R971']:manual[r]=('J970','1')
manual['C1']=('L600','2');manual['C2']=('L600','2');manual['C3']=('L620','2');manual['C4']=('L620','2')
owner={ref:('U20' if g=='S03' or ref in ['R410','R411','R412','R413','R414','R415','R120','R121'] else 'U10' if g=='S02' else 'U40' if g in ['S06','C15'] else 'U700' if g in ['C08','C13'] else None) for ref,g in groups.items()}
def point(ref,pin):
 pp=next(q for q in fs[ref].Pads() if q.GetNumber()==pin);return pp.GetPosition().x/1e6,pp.GetPosition().y/1e6
rail_exclude={'GND','PD_GND','+5V','+3V3','+12V_ISO'};netrefs=collections.defaultdict(set)
for ref,p in parts.items():
 for q in p['pins']:
  if q['net'] not in rail_exclude:netrefs[q['net']].add(ref)
def anchor(ref):
 if ref in manual and manual[ref][0] in placed:return point(*manual[ref]),manual[ref]
 ow=owner.get(ref)
 if ow in placed:
  candidates=[q for q in parts[ow]['pins'] if q['net'] and q['net']!='GND' and q['net'] in {n['net'] for n in parts[ref]['pins']}]
  if candidates:return point(ow,candidates[0]['num']),(ow,candidates[0]['num'])
  return tuple(placed[ow]['center']),(ow,'center')
 linked={rr for pp in parts[ref]['pins'] for rr in netrefs[pp['net']] if rr in placed and rr!=ref}
 if linked:return tuple(np.mean([placed[q]['center'] for q in linked],axis=0)),('network','')
 d=domain(parts[ref]);return (13,55) if d=='PRIMARY' else (36,15) if d=='FIELD1' else (49,15) if d=='FIELD2' else (44,95),('domain','')
def preferred(ref):
 if ref in ['L600','L620']:return fs['U600' if ref=='L600' else 'U620'].GetLayer()
 if ref in ['C600','C601','R600','R601']:return k.B_Cu
 if ref in ['C620','C621','R620','R621']:return k.F_Cu
 if ref=='Y20' or ref in ['C200','C201']:return k.B_Cu
 if groups[ref]=='S03' or ref in ['R410','R411','R412','R413','R414','R415','C111','C112','C113','R102','R103','R120','R121']:return k.F_Cu
 if groups[ref]=='C08' and parts[ref]['kind'] in ['C','R','L']:return k.F_Cu
 return k.B_Cu
def height(ref):
 p=parts[ref];name=p['footprint'];v=p['value']
 if 'CP_Elec_10x10.5' in name:return 10.5
 if 'CP_Elec_6.3x7.7' in name:return 7.7
 if 'C_1210' in name:return 2.8
 if ref in ['L600','L620']:return 3.0
 if ref=='Y20':return 1.3
 return 1.5 if p['kind']=='C' else 1.2 if p['kind']=='IC' else .8
critical=set(manual)|{r for r,g in groups.items() if g=='S03'}|{'R410','R411','R412','R413','R414','R415'}
def priority(ref):
 p=parts[ref];g=groups[ref]
 if ref in ['L600','L620'] or p['kind']=='IC':return 0
 if ref in ['Y20','FB20','FB21']:return 1
 if p['kind']=='C' and ref in critical:return 2
 if ref in critical:return 3
 return 4
xs,ys=np.meshgrid(np.arange(1,64.1,.5),np.arange(1,129.1,.5));positions=np.column_stack([xs.ravel(),ys.ravel()]);xc,yc=positions[:,0],positions[:,1]
rest=sorted([r for r in fs if r not in placed],key=lambda r:(priority(r),-((rect(fs[r])[2]-rect(fs[r])[0])*(rect(fs[r])[3]-rect(fs[r])[1]))))
for ref in rest:
 p=parts[ref];dom=domain(p);(ax,ay),attachment=anchor(ref);best=None;ow=owner.get(ref);pref=preferred(ref)
 # Copper trees distinguish flush vias from real connector/converter leads.
 trees={l:STRtree([box(*q) for q,nc in copper[l]]) for l in copper};thtree=STRtree([box(*q) for q,nc in through]);thgeoms=[box(*q) for q,nc in through]
 for side in [pref,k.B_Cu if pref==k.F_Cu else k.F_Cu]:
  opposite=k.B_Cu if side==k.F_Cu else k.F_Cu;oppgeoms=[box(*q) for q,nc in copper[opposite]]
  for angle in [0,90,180,270]:
   q=pose(fs[ref],0,0,angle,side);w,h=q[2]-q[0],q[3]-q[1];loX=xc-w/2;hiX=xc+w/2;loY=yc-h/2;hiY=yc+h/2;valid=(loX>=.8)&(hiX<=64.2)&(loY>=.8)&(hiY<=129.2)
   if dom=='PRIMARY':valid&=(loX>=4.8)&(hiX<=25.8)&(hiY<=87)
   elif dom in ['FIELD1','FIELD2']:
    ll,rr=(30.5,41.6) if dom=='FIELD1' else (43.8,55.6);valid&=(loX>=ll)&(hiX<=rr)&(hiY<=22.6)
   else:valid&=((loX>=31.5)&(loY>=29.5))|((loY>=92.5)&(loX>=.8))
   if side==k.F_Cu:
    dx=np.maximum(np.maximum(loX-32.5,32.5-hiX),0);dy=np.maximum(np.maximum(loY-27.5,27.5-hiY),0)
    if height(ref)>2:valid&=(dx*dx+dy*dy>=25.5**2)
    if dom in ['PRIMARY','FIELD1','FIELD2']:valid&=(dx*dx+dy*dy>=11**2)
    for px,py,pr,backz in [(22.5,113,2.8,8.6),(42.5,113,2.8,8.6),(32.5,123,5.1,6.6)]:
     if 13.6-height(ref)<backz+.5:
      dx=np.maximum(np.maximum(loX-px,px-hiX),0);dy=np.maximum(np.maximum(loY-py,py-hiY),0);valid&=(dx*dx+dy*dy>pr*pr)
   for z in occupied[side]+leads[side]:valid&=~((loX<z[2]+.35)&(hiX>z[0]-.35)&(loY<z[3]+.35)&(hiY>z[1]-.35))
   ids=np.flatnonzero(valid)
   if not len(ids):continue
   # Optimise the functional terminal itself when its net matches the anchor.
   aps=[pp for pp in fs[ref].Pads() if pp.GetNumber() and attachment[0] in fs and attachment[1]!='center' and pp.GetNetCode()==next((qq.GetNetCode() for qq in fs[attachment[0]].Pads() if qq.GetNumber()==attachment[1]),-1)]
   off=(aps[0].GetPosition().x/1e6,aps[0].GetPosition().y/1e6) if aps else (0,0);scores=(xc[ids]+off[0]-ax)**2+(yc[ids]+off[1]-ay)**2+(16 if side!=pref else 0)
   order=ids[np.argsort(scores)];pads=[(padbox(pp),pp.GetNetCode(),pp.GetAttribute()==k.PAD_ATTRIB_PTH and bool(pp.GetDrillSize().x)) for pp in fs[ref].Pads()]
   for idx in order:
    x,y=float(xc[idx]),float(yc[idx]);score=(x+off[0]-ax)**2+(y+off[1]-ay)**2+(16 if side!=pref else 0)
    if best is not None and score>=best[0]:break
    ok=True
    for pb,nc,pth in pads:
     shape=box(pb[0]+x,pb[1]+y,pb[2]+x,pb[3]+y)
     for j in thtree.query(shape.buffer(3.01)):
      ob,oc=through[int(j)];cl=clearance(nc,oc)
      if cl and shape.distance(thgeoms[int(j)])<cl+.01:ok=False;break
     if not ok:break
     if pth:
      for j in trees[opposite].query(shape.buffer(3.01)):
       ob,oc=copper[opposite][int(j)];cl=clearance(nc,oc)
       if cl and shape.distance(oppgeoms[int(j)])<cl+.01:ok=False;break
      if true_lead(ref) and any(shape.buffer(.35).intersects(box(*ob)) for ob in occupied[opposite]):ok=False
     if not ok:break
    if ok:best=(score,x,y,angle,side,off);break
 if best is None:raise ValueError(('No placement',ref,dom,p['value'],attachment,ax,ay))
 score,x,y,a,side,off=best;q=pose(fs[ref],x,y,a,side);register(ref,x,y,a,side);distance=math.hypot(x+off[0]-ax,y+off[1]-ay);proof.append({'ref':ref,'attachment':attachment,'terminal_distance_mm':round(distance,3),'side':placed[ref]['side'],'priority':priority(ref)});print('Placed',ref,attachment,round(distance,2),'F' if side==k.F_Cu else 'B',flush=True)
for pts in [[(26,0),(31,0),(31,88),(26,88)],[(2,88),(31,88),(31,91),(2,91)],[(31,23),(64.5,23),(64.5,26),(31,26)]]:
 z=base.zone(b,'GND',pts,keepout=True);z.SetLayerSet(k.LSET.AllCuMask(6))
for x,y in mounts:
 pts=[(x+4.6*math.cos(a*math.pi/12),y+4.6*math.sin(a*math.pi/12)) for a in range(24)];z=base.zone(b,'GND',pts,keepout=True);z.SetLayerSet(k.LSET.AllCuMask(6))
base.text(b,'ELENA COP E/XE V01',33,127,k.F_Fab,.8);base.text(b,'Copyright2026 J.Harzmann',33,129,k.F_Fab,.6)
b.BuildConnectivity();k.SaveBoard(str(path),b);path.with_suffix('.kicad_pro').write_bytes(pro);(E/'Bestueckung.json').write_text(json.dumps(list(placed.values()),indent=2));(E/'Platzierungsnachweis.json').write_text(json.dumps(proof,indent=2));print('Saved function-aware COP placement:',len(placed),'parts',flush=True)
