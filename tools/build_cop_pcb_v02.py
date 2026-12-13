"""Incremental COP-V02 ECO on fully routed V01 copper (KiCad9 container).
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,math,re,uuid,sys,xml.etree.ElementTree as ET
import pcbnew as k
from shapely.geometry import box,Point
S=Path('/work/COP2');F=S/'KiCad/COP.pretty';V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))

def custom(name,pads,diam=None,size=None,mechanical=False):
 f=k.FOOTPRINT(None);f.SetReference('REF**');f.SetValue(name);f.SetFPID(k.LIB_ID('COP',name))
 f.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES if mechanical else k.FP_SMD|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES if size else k.FP_THROUGH_HOLE)
 for n,x,y,drill,w,h in pads:
  p=k.PAD(f);p.SetNumber(n);p.SetPosition(V(x,y));p.SetSize(V(w,h));p.SetShape(k.PAD_SHAPE_CIRCLE if w==h else k.PAD_SHAPE_OVAL)
  p.SetAttribute(k.PAD_ATTRIB_NPTH if mechanical else k.PAD_ATTRIB_PTH if drill else k.PAD_ATTRIB_SMD);p.SetDrillSize(V(drill,drill));ls=k.LSET.AllCuMask() if drill else k.LSET();ls.AddLayer(k.F_Mask)
  if drill:ls.AddLayer(k.B_Mask)
  else:ls.AddLayer(k.F_Cu)
  p.SetLayerSet(ls);f.Add(p)
  if n=='1' and drill and not mechanical:p.SetShape(k.PAD_SHAPE_RECT)
 for layer in [k.F_Fab,k.F_CrtYd]:
  g=k.PCB_SHAPE(f);g.SetWidth(k.FromMM(.1 if layer==k.F_Fab else .05));g.SetLayer(layer)
  if diam:g.SetShape(k.SHAPE_T_CIRCLE);g.SetCenter(V(0,0));g.SetEnd(V(diam/2+(.25 if layer==k.F_CrtYd else 0),0))
  else:g.SetShape(k.SHAPE_T_RECT);g.SetStart(V(-size[0]/2,-size[1]/2));g.SetEnd(V(size[0]/2,size[1]/2))
  f.Add(g)
 if mechanical:
  g=k.PCB_SHAPE(f);g.SetWidth(k.FromMM(.05));g.SetLayer(k.B_CrtYd);g.SetShape(k.SHAPE_T_CIRCLE);g.SetCenter(V(0,0));g.SetEnd(V(2.25,0));f.Add(g)
 k.FootprintSave(str(F),f)

custom('CMA4544PFW_THT',[('1',-2,-1.27,.9,1.7,1.7),('2',-2,1.27,.9,1.7,1.7)],diam=9.9)
custom('LED_D5_K1_A2',[('1',-1.27,0,1,1.8,1.8),('2',1.27,0,1,1.8,1.8)],diam=6)
custom('Speaker_Wirepads_P3.50',[('1',-1.75,0,0,2,2),('2',1.75,0,0,2,2)],size=[6.5,3])
custom('Mount_M2_Plastic',[('',0,0,2.2,2.2,2.2)],diam=4,mechanical=True)

def rect(f):
 a=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not a:a=[f.GetBoundingBox(False,False)]
 return [min(q.GetX() for q in a)/1e6,min(q.GetY() for q in a)/1e6,max(q.GetRight() for q in a)/1e6,max(q.GetBottom() for q in a)/1e6]
def pose(f,x,y,angle=None):
 if angle is not None:f.SetOrientationDegrees(angle)
 q=rect(f);f.Move(V(x-(q[0]+q[2])/2,y-(q[1]+q[3])/2))
def padgeo(p):
 q=p.GetBoundingBox();return box(q.GetX()/1e6,q.GetY()/1e6,q.GetRight()/1e6,q.GetBottom()/1e6)

for variant in [sys.argv[1]]:
 path=S/f'KiCad/{variant}/ELENA_COP_{variant}_V02.kicad_pcb';pro=path.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(path));fs={f.GetReference():f for f in b.GetFootprints()}
 oldsets={};oldnets={}
 for f in fs.values():
  for p in f.Pads():
   if p.GetNumber():oldsets.setdefault(p.GetNetCode(),set()).add((f.GetReference(),p.GetNumber()));oldnets[p.GetNetCode()]=p.GetNet()
 xml=ET.parse(S/f'{variant}.xml');model=json.loads((S/f'engineering/Schaltungsmodell_{variant}.json').read_text());pd={p['ref']:p for sh in model['sheets'] for p in sh['parts']};changed=set();removed=set();original={r:rect(f) for r,f in fs.items()}
 def drop(ref):
  removed.add(ref);f=fs.pop(ref);b.Remove(f)
 def new(ref,footprint,x,y):
  if ref in fs:drop(ref)
  f=k.FootprintLoad(str(F),footprint);f.SetFPID(k.LIB_ID('COP',footprint));f.SetReference(ref);f.SetValue(pd[ref]['value'] if ref in pd else 'M2 / PA66');f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f);f.SetPosition(V(x,y));fs[ref]=f;changed.add(ref);return f
 if variant=='E':
  for r in ['J700','J900','J910']:drop(r)
  new('J30','Speaker_Wirepads_P3.50',36.5,52)
  new('MIC1','CMA4544PFW_THT',32.5,123)
  new('D980','LED_D5_K1_A2',22.5,113);new('D981','LED_D5_K1_A2',42.5,113)
  for ref,x,y in [('H5',4.5,28),('H6',60.5,28),('H7',30,56)]:new(ref,'Mount_M2_Plastic',x,y)
 for r,x,y,a in [('J100',4.75,112,90),('U100',12,104.5,0),('C100',15.8,101,180),('R100',11,105,180),('R101',11,108,0)]+([('K2',33,99.7,0)] if variant=='E' else []):
  pose(fs[r],x,y,a);changed.add(r)
 # Identify true body/lead conflicts before rerouting. Front microphone/LED
 # keepouts are mechanical, not arbitrary electrical DRC suppressions.
 keep=[Point(32.5,123).buffer(5.2),Point(22.5,113).buffer(3.25),Point(42.5,113).buffer(3.25)] if variant=='E' else []
 fixed=set(changed)|{r for r in fs if r.startswith('H')}
 moves=[]
 for ref,f in list(fs.items()):
  if ref in fixed or f.GetLayer()!=k.F_Cu or not any(box(*rect(f)).intersects(z) for z in keep):continue
  q=rect(f);cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2;w,h=q[2]-q[0],q[3]-q[1];best=None
  blocked=[box(*rect(of)) for rr,of in fs.items() if rr!=ref and of.GetLayer()==k.F_Cu]
  backholes=[padgeo(p) for of in fs.values() if of.GetLayer()!=k.F_Cu for p in of.Pads() if p.GetAttribute()==k.PAD_ATTRIB_PTH and p.GetDrillSize().x]
  candidates=sorted(((x2*.5-cx)**2+(y2*.5-cy)**2,x2*.5,y2*.5) for x2 in range(10,125) for y2 in range(178,254))
  for score,x,y in candidates:
   g=box(x-w/2,y-h/2,x+w/2,y+h/2)
   if g.bounds[0]<.7 or g.bounds[2]>64.3 or g.bounds[1]<.7 or g.bounds[3]>129.3:continue
   if any(g.buffer(.15).intersects(z) for z in keep):continue
   if any(g.buffer(.2).intersects(z) for z in blocked):continue
   if any(g.buffer(.25).intersects(z) for z in backholes):continue
   best=(score,x,y);break
  assert best,ref
  _,x,y=best;pose(f,x,y);changed.add(ref);moves.append([ref,cx,cy,x,y])
 # Match the regenerated native schematic using actual point sets.
 nodes={};netmap={};used=set()
 for n in xml.findall('./nets/net'):
  points={(q.get('ref'),q.get('pin')) for q in n.findall('node') if q.get('ref') in fs}
  if not points:continue
  candidates=sorted([(len(points&ps),code) for code,ps in oldsets.items() if code and code not in used],reverse=True)
  if candidates and candidates[0][0]:code=candidates[0][1];net=oldnets[code];netmap[net.GetNetname()]=n.get('name');net.SetNetname(n.get('name'));used.add(code)
  else:net=k.NETINFO_ITEM(b,n.get('name'));b.Add(net)
  for point in points:nodes[point]=net
 schroot=re.search(r'\(uuid\s+"?([^"\s()]+)',path.with_suffix('.kicad_sch').read_text()).group(1)
 stamps={c.get('ref'):c.findtext('tstamps').strip('/') for c in xml.findall('./components/comp')}
 for r,f in fs.items():
  if r in stamps:f.SetPath(k.KIID_PATH('/'+schroot+'/'+stamps[r]))
  for p in f.Pads():
   if p.GetNumber():assert (r,p.GetNumber()) in nodes,(r,p.GetNumber());p.SetNet(nodes[r,p.GetNumber()])
  if r in pd:f.SetValue(pd[r]['value'])
 # Rip dedicated changed signal nets, but preserve shared power/ground copper.
 dedicated=set()
 common={'GND','/PD_GND','/+3V3','/+5V','/+12V_ISO','/+1V8','+3V3','+5V','+12V_ISO','+1V8','/PHY_AH','/PHY_AL'}
 for r in changed:
  for p in fs[r].Pads():
   if p.GetNumber() and p.GetNetname() not in common:dedicated.add(p.GetNetCode())
 # Include former connector signal branches; new MIC/LED nodes now own them.
 rip=[]
 for t in list(b.GetTracks()):
  if t.GetNetCode() in dedicated:rip.append(t);continue
  if isinstance(t,k.PCB_VIA):continue
  for ref in changed|removed:
   if ref not in original:continue
   q=box(*original[ref]).buffer(.3)
   if q.contains(Point(t.GetStart().x/1e6,t.GetStart().y/1e6)) or q.contains(Point(t.GetEnd().x/1e6,t.GetEnd().y/1e6)):rip.append(t);break
 for t in rip:b.Remove(t)
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b)
 # Loaded library footprints must have distinct board-instance identifiers.
 text=path.read_text();text=re.sub(r'\(uuid\s+"[^"]+"\)',lambda m:'(uuid "'+str(uuid.uuid4())+'")',text);path.write_text(text)
 project=json.loads(pro)
 for pat in project['net_settings']['netclass_patterns']:pat['pattern']=netmap.get(pat['pattern'],pat['pattern'])
 project['meta']['filename']=path.with_suffix('.kicad_pro').name;path.with_suffix('.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
 (S/f'engineering/ECO_{variant}.json').write_text(json.dumps({'changed':sorted(changed),'removed':sorted(removed),'mechanical_moves':moves,'removed_tracks':len(rip),'dedicated_net_count':len(dedicated)},indent=2)+'\n')
 print(variant,'changed',sorted(changed),'body moves',moves,'rip',len(rip),flush=True)
