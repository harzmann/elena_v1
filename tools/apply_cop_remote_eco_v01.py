"""Apply remote-enable ECO using exact native pin nets; preserve routed copper.
No external load on LTC9111 STBY during SCCP classification.
"""
from pathlib import Path
import pcbnew as k,json,re,xml.etree.ElementTree as ET,math
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};xml=ET.parse(S/'E.xml');m=json.loads((S/'engineering/Qualifiziertes_Modell.json').read_text());pd={p['ref']:p for sh in m['sheets'] for p in sh['parts']};oldsets={};oldnets={}
for f in fs.values():
 for pp in f.Pads():
  if pp.GetNumber():oldsets.setdefault(pp.GetNetCode(),set()).add((f.GetReference(),pp.GetNumber()));oldnets[pp.GetNetCode()]=pp.GetNet()
stby=next(pp.GetNetCode() for pp in fs['R507'].Pads() if pp.GetNumber()=='1');nodes={};assigned={}
for n in xml.findall('./nets/net'):
 ps={(q.get('ref'),q.get('pin')) for q in n.findall('node') if q.get('ref') in pd and not pd[q.get('ref')].get('off_board')};existing={q for q in ps if q[0]!='DZ508'}
 if not ps:continue
 cand=sorted([(len(existing&v),code) for code,v in oldsets.items() if code],reverse=True)
 if cand and cand[0][0]:net=oldnets[cand[0][1]];net.SetNetname(n.get('name'))
 else:net=k.NETINFO_ITEM(b,n.get('name'));b.Add(net)
 for point in ps:nodes[point]=net
 assigned[n.get('name')]=net
for ref in ['Q46','R507']:fs[ref].SetValue(pd[ref]['value'])
for f in fs.values():
 for pp in f.Pads():
  if (f.GetReference(),pp.GetNumber()) in nodes:pp.SetNet(nodes[f.GetReference(),pp.GetNumber()])
z=pd['DZ508'];fp=k.FootprintLoad(str(S/'KiCad/COP.pretty'),z['footprint'].split(':')[1]);fp.SetReference('DZ508');fp.SetValue(z['value']);fp.SetFPID(k.LIB_ID(*z['footprint'].split(':')));root=re.search(r'\(uuid\s+\"?([^\"\s()]+)',(p.with_suffix('.kicad_sch')).read_text()).group(1);c=next(c for c in xml.findall('./components/comp') if c.get('ref')=='DZ508');fp.SetPath(k.KIID_PATH('/'+root+'/'+c.findtext('tstamps').strip('/')));b.Add(fp);fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
for pp in fp.Pads():
 if pp.GetNumber():pp.SetNet(nodes['DZ508',pp.GetNumber()])
def rect(f):
 qq=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not qq:qq=[f.GetBoundingBox(False,False)]
 return [min(q.GetX() for q in qq)/1e6,min(q.GetY() for q in qq)/1e6,max(q.GetRight() for q in qq)/1e6,max(q.GetBottom() for q in qq)/1e6]
def pose(x,y,a,l):
 if fp.GetLayer()!=l:fp.Flip(fp.GetPosition(),False)
 fp.SetOrientationDegrees(a);q=rect(fp);fp.Move(k.VECTOR2I(k.FromMM(x-(q[0]+q[2])/2),k.FromMM(y-(q[1]+q[3])/2)));return rect(fp)
def overlap(a,z,g=.35):return a[0]<z[2]+g and a[2]>z[0]-g and a[1]<z[3]+g and a[3]>z[1]-g
q=rect(fs['Q46']);target=((q[0]+q[2])/2,(q[1]+q[3])/2);best=None
for l in [k.B_Cu,k.F_Cu]:
 blocked=[rect(f) for f in fs.values() if f.GetLayer()==l]
 for f in fs.values():
  if f.GetLayer()==l:continue
  for pp in f.Pads():
   if pp.GetAttribute()==k.PAD_ATTRIB_PTH and pp.GetDrillSize().x:
    bb=pp.GetBoundingBox();blocked.append([bb.GetX()/1e6,bb.GetY()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6])
 for a in [0,90]:
  q=pose(0,0,a,l);w,h=q[2]-q[0],q[3]-q[1]
  for xx in range(12,50):
   for yy in range(18,170):
    x,y=xx*.5,yy*.5;v=[x-w/2,y-h/2,x+w/2,y+h/2]
    if v[0]<4.8 or v[2]>25.8 or v[1]<.8 or v[3]>87:continue
    if any(overlap(v,z) for z in blocked):continue
    score=(x-target[0])**2+(y-target[1])**2+(4 if l==k.F_Cu else 0)
    if best is None or score<best[0]:best=(score,x,y,a,l)
assert best
_,x,y,a,l=best;pose(x,y,a,l)
remove=[t for t in b.GetTracks() if t.GetNetCode()==stby]
for t in remove:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('Remote ECO applied; DZ508',x,y,'F' if l==k.F_Cu else 'B','old STBY copper removed',len(remove))
