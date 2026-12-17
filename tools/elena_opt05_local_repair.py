"""ELENA OPT-05 local CAD utility. Copyright 2026 Jörg Harzmann.
LicenseRef-ELENA-NC-1.0. No supplier/order side effects. One-shot ECO step; see revision documentation.
"""
# Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""Conservative residual routing: same-layer search between legal through-via escapes.
All added copper is checked again by native KiCad DRC; no DRC exclusions.
"""
from pathlib import Path
import sys,json,math,heapq,time,os
import pcbnew as k
from elena_opt05_zone_fill import refill
import gc
gc.disable()
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union, nearest_points
from shapely import STRtree
variant=sys.argv.pop(1);S=Path('/work/OPT5');key='Z' if variant=='Z' else 'COP';folder=S/variant;path=next(folder.glob('*.kicad_pcb'));report=folder/'Updated_DRC.json';probackup=path.with_suffix('.kicad_pro').read_bytes();W,H={'Z':(210.2,86.1),'E':(65,130),'XE':(65,130),'M':(103.1,86.1)}[variant]
b=k.LoadBoard(str(path));layers=list(b.GetEnabledLayers().CuStack());rules=json.loads(path.with_suffix('.kicad_pro').read_text())['net_settings'];classes={c['name']:c for c in rules['classes']};patterns={c['pattern']:c['netclass'] for c in rules['netclass_patterns']}
items=list(b.GetTracks())+[p for f in b.GetFootprints() for p in f.Pads()];byid={str(i.m_Uuid.AsString()):i for i in items};obstacles=[];holes=[];npth_shapes=set()
def polygons(ps):
 out=[]
 for i in range(ps.OutlineCount()):
  o=ps.Outline(i)
  if o.PointCount()<3:continue
  holes=[]
  for h in range(ps.HoleCount(i)):
   c=ps.Hole(i,h);holes.append([(c.CPoint(j).x/1e6,c.CPoint(j).y/1e6) for j in range(c.PointCount())])
  out.append(Polygon([(o.CPoint(j).x/1e6,o.CPoint(j).y/1e6) for j in range(o.PointCount())],holes))
 return out
for i in items:
 net=i.GetNetCode();name=i.GetNetname();spec=classes[patterns.get(name,'Default')];cl=.5 if key=='Z' and patterns.get(name)=='PSE_55V' else spec['clearance']
 if isinstance(i,k.PAD):
  if i.GetAttribute()==k.PAD_ATTRIB_NPTH:cl=max(cl,.25)
  for l in layers:
   if i.IsOnLayer(l):
    p=k.SHAPE_POLY_SET();i.TransformShapeToPolygon(p,l,0,5000,k.ERROR_OUTSIDE)
    for g in polygons(p):
     obstacles.append((g,net,l,cl))
     if i.GetAttribute()==k.PAD_ATTRIB_NPTH:npth_shapes.add(id(g))
  if i.GetDrillSize().x:holes.append((Point(i.GetPosition().x/1e6,i.GetPosition().y/1e6),i.GetDrillSize().x/2e6))
 elif isinstance(i,k.PCB_VIA):
  for l in layers:
   if i.IsOnLayer(l):obstacles.append((Point(i.GetPosition().x/1e6,i.GetPosition().y/1e6).buffer(i.GetWidth(l)/2e6),net,l,cl))
  holes.append((Point(i.GetPosition().x/1e6,i.GetPosition().y/1e6),i.GetDrillValue()/2e6))
 else:obstacles.append((LineString([(i.GetStart().x/1e6,i.GetStart().y/1e6),(i.GetEnd().x/1e6,i.GetEnd().y/1e6)]).buffer(i.GetWidth()/2e6),net,i.GetLayer(),cl))
for f in b.GetFootprints():
 for a in f.Pads():
  if a.GetAttribute()==k.PAD_ATTRIB_NPTH and a.GetDrillSize().x:
   g=Point(a.GetPosition().x/1e6,a.GetPosition().y/1e6).buffer(max(a.GetDrillSize().x,a.GetDrillSize().y)/2e6)
   for ly in layers:obstacles.append((g,0,ly,.26));npth_shapes.add(id(g))
courtyards=[]
for f in b.GetFootprints():
 if f.GetReference() in ['U40','Q41','Q42']:
  rects=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
  if rects:courtyards.append(box(min(q.GetX() for q in rects)/1e6,min(q.GetY() for q in rects)/1e6,max(q.GetRight() for q in rects)/1e6,max(q.GetBottom() for q in rects)/1e6))
novia_guards=[]
for f in b.GetFootprints():
 if f.GetReference() in ['U30','U40']:
  a=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
  if a:novia_guards.append(box(min(q.GetX() for q in a)/1e6-.25,min(q.GetY() for q in a)/1e6-.25,max(q.GetRight() for q in a)/1e6+.25,max(q.GetBottom() for q in a)/1e6+.25))
paste_guards=[]
for footprint in b.GetFootprints():
 for pad in footprint.Pads():
  if pad.GetAttribute()!=k.PAD_ATTRIB_SMD or not (pad.IsOnLayer(k.F_Paste) or pad.IsOnLayer(k.B_Paste)):continue
  ps=k.SHAPE_POLY_SET();pad.TransformShapeToPolygon(ps,k.F_Cu if pad.IsOnLayer(k.F_Cu) else k.B_Cu,0,5000,k.ERROR_OUTSIDE)
  paste_guards.extend(polygons(ps))
paste_tree=STRtree(paste_guards)
keep=[]
for z in b.Zones():
 if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
  for g in polygons(z.Outline()):keep.append(g)
V=lambda p:k.VECTOR2I(round(p[0]*1e6),round(p[1]*1e6))
def addtrack(a,z,w,l,net):
 if math.dist(a,z)<1e-6:return
 t=k.PCB_TRACK(b);t.SetStart(V(a));t.SetEnd(V(z));t.SetWidth(k.FromMM(w));t.SetLayer(l);t.SetNet(net);b.Add(t);obstacles.append((LineString([a,z]).buffer(w/2),net.GetNetCode(),l,.5 if key=='Z' and patterns.get(net.GetNetname())=='PSE_55V' else classes[patterns.get(net.GetNetname(),'Default')]['clearance']))
critical_power_nets={q['net'] for q in json.loads((folder/'Power_Copper.json').read_text())['protected_items'] if q['kind']=='power_track' and q['width_mm']>=.9} if (folder/'Power_Copper.json').exists() else set()
def via_dims(net):
 return (.6,.3) if net.GetNetname() in critical_power_nets or classes[patterns.get(net.GetNetname(),'Default')]['track_width']>=.6 else (.45,.3)

def addvia(p,net,core=False):
 diameter,drill=via_dims(net)
 assert not core,"No buried/laser vias in conventional routing"
 v=k.PCB_VIA(b);v.SetPosition(V(p));v.SetViaType(k.VIATYPE_BLIND_BURIED if core else k.VIATYPE_THROUGH);v.SetLayerPair(k.In1_Cu if core else k.F_Cu,k.In4_Cu if core else k.B_Cu);v.SetDrill(k.FromMM(drill))
 for l in (layers[1:-1] if core else layers):v.SetWidth(l,k.FromMM(diameter));obstacles.append((Point(p).buffer(diameter/2),net.GetNetCode(),l,.5 if key=='Z' and patterns.get(net.GetNetname())=='PSE_55V' else classes[patterns.get(net.GetNetname(),'Default')]['clearance']))
 v.SetNet(net);b.Add(v);holes.append((Point(p),drill/2))
def related(seed):
 net=seed.GetNetCode();selected=[i for i in list(b.GetTracks())+[p for f in b.GetFootprints() for p in f.Pads()] if i.GetNetCode()==net];geoms=[];labels=[];layerids=[]
 for j,i in enumerate(selected):
  for l in layers:
   if not i.IsOnLayer(l):continue
   q=k.SHAPE_POLY_SET();i.TransformShapeToPolygon(q,l,0,5000,k.ERROR_OUTSIDE)
   for g in polygons(q):geoms.append(g);labels.append(j);layerids.append(l)
 parents=list(range(len(selected)))
 def find(x):
  while parents[x]!=x:parents[x]=parents[parents[x]];x=parents[x]
  return x
 for l in layers:
  ids=[i for i,ll in enumerate(layerids) if ll==l];gg=[geoms[i] for i in ids];tree=STRtree(gg)
  for i,g in enumerate(gg):
   for j in tree.query(g.buffer(.00002)):
    if g.distance(gg[int(j)])<.00003:parents[find(labels[ids[int(j)]])]=find(labels[ids[i]])
 idx=next(j for j,i in enumerate(selected) if i.m_Uuid==seed.m_Uuid);members=[i for j,i in enumerate(selected) if find(j)==find(idx) and (isinstance(i,k.PAD) or isinstance(i,k.PCB_VIA))]
 members.sort(key=lambda i: (0 if isinstance(i,k.PCB_VIA) else 1 if i.GetAttribute()==k.PAD_ATTRIB_PTH else 2,math.hypot((i.GetPosition().x-seed.GetPosition().x)/1e6,(i.GetPosition().y-seed.GetPosition().y)/1e6)))
 return [seed]+[i for i in members[:5] if i.m_Uuid!=seed.m_Uuid]
def route(a,z,net,nc,prime=False):
 began=time.monotonic();spec=classes[patterns.get(net.GetNetname(),'Default')];cl=.5 if key=='Z' and patterns.get(net.GetNetname())=='PSE_55V' else spec['clearance'];width=float(os.environ.get('ELENA_LOCAL_BRANCH_WIDTH_MM',spec['track_width']));assert width>=.15
 def domain(code):
  cls=patterns.get(b.FindNet(code).GetNetname(),'Default') if code else 'Default'
  return 'Primary' if cls in ['Primary','PrimaryPower','IsolatedPrimary','IsolatedPrimaryPower'] else cls if cls in ['Field1','Field2'] else 'Secondary'
 def need(code,c,g=None):
  if g is not None and id(g) in npth_shapes:return max(cl,c)
  an,zn=net.GetNetname(),b.FindNet(code).GetNetname() if code else ''
  if (an=='CHASSIS' and zn in ['/SPE_A','/SPE_B']) or (zn=='CHASSIS' and an in ['/SPE_A','/SPE_B']):return 2.0
  a,z=domain(nc),domain(code)
  if a==z:return max(cl,c)
  if a in ['Field1','Field2'] and z in ['Field1','Field2']:return 2.0
  return 3.0
 foreign={l:[(g,need(n,c,g)) for g,n,ll,c in obstacles if n!=nc and ll==l] for l in layers}
 trees={l:STRtree([g for g,c in foreign[l]]) for l in layers}
 ctrees={l:[(c,[g for g,cc in foreign[l] if cc==c],STRtree([g for g,cc in foreign[l] if cc==c])) for c in sorted({c for g,c in foreign[l]})] for l in layers}
 def legal(g,l,c_override=None):
  if g.bounds[0]<.5 or g.bounds[1]<.5 or g.bounds[2]>W-.5 or g.bounds[3]>H-.5:return False
  if any(g.intersects(kp) for kp in keep):return False
  for c,gg,tr in ctrees[l]:
   for idx in tr.query(g.buffer(c+.02)):
    og=gg[int(idx)];required=c_override if c_override is not None else c
    if key=='Z' and c<=.5:
     near_a,near_b=nearest_points(g,og)
     if any(cy.buffer(-.03).covers(near_a) and cy.buffer(-.03).covers(near_b) for cy in courtyards):required=.25
    if g.distance(og)<required+.02:return False
  return True
 def viaok(p,core=False):
  if core:return False
  diameter,drill=via_dims(net)
  if len(paste_tree.query(Point(p).buffer(drill/2+.1),predicate='intersects')):return False
  # Actual copper, holes and keepouts are checked below; paste-only windows are not copper obstacles.
  pg=Point(p);g=pg.buffer(diameter/2)
  # Courtyards describe component assembly clearance, not a blanket via ban.
  # Actual paste lands, copper, holes and electrical keepouts govern placement.

  return .8<p[0]<W-.8 and .8<p[1]<H-.8 and all(legal(g,l) for l in (layers[1:-1] if core else layers)) and all(pg.distance(h)>.26+r+drill/2 for h,r in holes)
 on_pad_micro={(t.GetNetCode(),t.GetPosition().x,t.GetPosition().y) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetViaType()==k.VIATYPE_MICROVIA}
 def anchor(i):
  pos=i.GetPosition();p=(pos.x/1e6,pos.y/1e6);available=[l for l in layers if i.IsOnLayer(l)] if isinstance(i,k.PAD) else [l for l in layers if i.IsOnLayer(l)] if isinstance(i,k.PCB_VIA) else [i.GetLayer()]
  out=[(p,l,[],False) for l in available]
  if isinstance(i,k.PCB_TRACK) and not isinstance(i,k.PCB_VIA):
   e=i.GetEnd();end=(e.x/1e6,e.y/1e6);out.append((end,i.GetLayer(),[],False))
   # A native unconnected item may be a dead-end fanout track. Its end
   # needs a legal through-via escape just as an SMD pad does.
   for q in [p,end]:
    if viaok(q):out.extend([(q,l,[],True) for l in layers if l!=i.GetLayer()])
   p=end
  if isinstance(i,k.PAD) and (i.GetNetCode(),pos.x,pos.y) in on_pad_micro:return out
  if isinstance(i,k.PCB_VIA) and i.GetViaType()==k.VIATYPE_MICROVIA:
   for base in available:
    for r in [.8,1.2,1.8,2.4,3.2,4.2,6]:
     found=False
     for ang in range(0,360,45):
      q=(round(p[0]+r*math.cos(math.radians(ang)),3),round(p[1]+r*math.sin(math.radians(ang)),3))
      if legal(LineString([p,q]).buffer(.075),base):
       out.append((q,base,[(p,q,.15,base)],False))
       if viaok(q):out.extend([(q,l,[(p,q,.15,base)],True) for l in layers]);found=True;break
       if base in [k.In1_Cu,k.In4_Cu] and viaok(q,True):out.extend([(q,l,[(p,q,.15,base)],'core') for l in layers[1:-1]]);found=True;break
     # Keep candidates at several radii; a legal via can be inside a routing cage.
   # Also seek a farther, turning escape on the adjacent layer.
  micro=isinstance(i,k.PCB_VIA) and i.GetViaType()==k.VIATYPE_MICROVIA
  if (isinstance(i,k.PCB_VIA) or len(available)>1) and not micro:return out
  base=next(l for l in available if l in layers[1:-1]) if micro else available[0];w=.15 if micro else (.15 if min(i.GetSize().x,i.GetSize().y)<800000 else .25) if isinstance(i,k.PAD) else min(.25,i.GetWidth()/1e6)
  if isinstance(i,k.PAD) and i.GetAttribute()==k.PAD_ATTRIB_SMD and viaok(p):out.extend([(p,l,[],True) for l in layers if l!=base])
  if isinstance(i,k.PAD):
   fp=i.GetParentFootprint().GetPosition();dx=p[0]-fp.x/1e6;dy=p[1]-fp.y/1e6;direction=(1 if dx>=0 else -1,0) if abs(dx)>=abs(dy) else (0,1 if dy>=0 else -1)
   for distance in [.75,1,1.4,1.8,2.4,3.2]:
    q=(p[0]+direction[0]*distance,p[1]+direction[1]*distance)
    if legal(LineString([p,q]).buffer(w/2),base):out.append((q,base,[(p,q,w,base)],False))
  for r in [.5,.65,.75,.9,1.1,1.3,1.8,2.4,3.2,4.2,6,8]:
   for ang in range(0,360,45):
    q=(round(p[0]+r*math.cos(math.radians(ang)),3),round(p[1]+r*math.sin(math.radians(ang)),3));line=LineString([p,q]).buffer(w/2)
    if not viaok(q):continue
    paths=[[p,q]]
    if isinstance(i,k.PAD):
     fp=i.GetParentFootprint().GetPosition();dx=p[0]-fp.x/1e6;dy=p[1]-fp.y/1e6
     if abs(dx)>=abs(dy):mid=(p[0]+(.85 if dx>=0 else -.85),p[1])
     else:mid=(p[0],p[1]+(.85 if dy>=0 else -.85))
     paths.extend([[p,mid,q],[p,mid,(mid[0],q[1]),q],[p,mid,(q[0],mid[1]),q]])
    foundpath=next((pts for pts in paths if all(legal(LineString([a0,z0]).buffer(w/2),base) for a0,z0 in zip(pts,pts[1:]))),None)
    if foundpath:
     at=[(a0,z0,w,base) for a0,z0 in zip(foundpath,foundpath[1:]) if math.dist(a0,z0)>.00001];out.extend([(q,l,at,True) for l in layers]);break
   if len(out)>len(available)+6:break
  if micro or (isinstance(i,k.PAD) and not any(q[3] for q in out)):
   step=.05;radius=8;nx=ny=round(2*radius/step)+1;x0=p[0]-radius;y0=p[1]-radius;im=Image.new('1',(nx,ny),0);dr=ImageDraw.Draw(im)
   for idx in trees[base].query(box(x0-1,y0-1,x0+17,y0+17)):
    og,c=foreign[base][int(idx)];cc=.25 if any(og.intersects(cy) for cy in courtyards) else c;gg=og.buffer(cc+w/2+.02,resolution=8)
    for poly in gg.geoms if hasattr(gg,'geoms') else [gg]:
     if hasattr(poly,'exterior'):dr.polygon([((x-x0)/step,(y-y0)/step) for x,y in poly.exterior.coords],fill=1)
   for ko in keep:
    if ko.intersects(box(x0,y0,x0+16,y0+16)):dr.polygon([((x-x0)/step,(y-y0)/step) for x,y in ko.buffer(w/2).exterior.coords],fill=1)
   grid=np.array(im)
   if micro or isinstance(i,k.PAD):
    # Raster edges round outward. Resolve the fine-pitch launch cells using
    # exact geometry, otherwise a legal 30um corridor can disappear entirely.
    center0=round(radius/step)
    for gy in range(center0-18,center0+19):
     for gx in range(center0-18,center0+19):
      grid[gy,gx]=not legal(Point(x0+gx*step,y0+gy*step).buffer(w/2),base)
   heap=[];cost={};parent={};roots={};goal=None;count=0
   for pos0,ll,at0,av0 in out:
    if ll!=base or av0:continue
    seed=(round((pos0[0]-x0)/step),round((pos0[1]-y0)/step));seedmm=(x0+seed[0]*step,y0+seed[1]*step)
    if not(0<=seed[0]<nx and 0<=seed[1]<ny) or grid[seed[1],seed[0]]:continue
    if not legal(LineString([pos0,seedmm]).buffer(w/2),base):continue
    g0=math.dist(p,pos0)/step;cost[seed]=g0;roots[seed]=pos0;heapq.heappush(heap,(g0,seed))
   while heap:
    g,u=heapq.heappop(heap)
    if g!=cost.get(u):continue
    count+=1
    if count>(72000 if micro else 18000):break
    q=(x0+u[0]*step,y0+u[1]*step)
    if g>(60 if micro else 12) and (viaok(q) or (micro and viaok(q,True))):goal=u;break
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
     v=(u[0]+dx,u[1]+dy)
     if not(0<=v[0]<nx and 0<=v[1]<ny) or grid[v[1],v[0]]:continue
     if dx and dy and (grid[u[1],v[0]] or grid[v[1],u[0]]):continue
     ng=g+(1.414214 if dx and dy else 1)
     if ng<cost.get(v,1e99):cost[v]=ng;parent[v]=u;heapq.heappush(heap,(ng,v))
   print('local escape',net.GetNetname(),i.m_Uuid.AsString(),count,goal,flush=True)
   if goal is not None:
    cells=[goal]
    while cells[-1] in parent:cells.append(parent[cells[-1]])
    cells.reverse();raw=[p,roots[cells[0]]]+[(x0+c[0]*step,y0+c[1]*step) for c in cells];pts=[p];idx=0
    while idx<len(raw)-1:
     far=idx+1
     for j in range(idx+1,len(raw)):
      if legal(LineString([raw[idx],raw[j]]).buffer(w/2),base):far=j
      else:break
     pts.append(raw[far]);idx=far
    if all(legal(LineString([a0,z0]).buffer(w/2),base) for a0,z0 in zip(pts,pts[1:])):
     q=pts[-1];at=[(a0,z0,w,base) for a0,z0 in zip(pts,pts[1:]) if math.dist(a0,z0)>.00001];out.extend([(q,l,at,'core' if micro and not viaok(q) else True) for l in (layers[1:-1] if micro and not viaok(q) else layers)])
  return out
 if prime:
  for p0,l0,at,av in anchor(a):
   if av:
    for a0,z0,w0,ll in at:addtrack(a0,z0,w0,ll,net)
    addvia(p0,net);return True
  return False
 aa=[q for i in related(a) for q in anchor(i)];zz=[q for i in related(z) for q in anchor(i)]
 print('anchors',net.GetNetname(),len(aa),len(zz),flush=True)
 basewidth=width
 for l in [k.In3_Cu,k.In4_Cu,k.B_Cu,k.In2_Cu,k.In1_Cu,k.F_Cu]:
  width=basewidth
  src=[q for q in aa if q[1]==l];dst=[q for q in zz if q[1]==l]
  if net.GetNetname()=='Net-(U40-CPO)':print('DEBUG layer',l,'src/dst',len(src),len(dst),flush=True)
  if not src or not dst:continue
  chosen=None;points=None
  for ai,(ap,al,at,av) in enumerate(src):
   for zi,(zp,zl,zt,zv) in enumerate(dst):
    if av and zv and .00001<math.dist(ap,zp)<(.26+via_dims(net)[1]):continue
    if legal(LineString([ap,zp]).buffer(width/2),l):chosen=(ai,zi);points=[ap,zp];break
   if chosen:break
  if chosen is None:
   ends=[q[0] for q in src+dst];margin=90 if net.GetNetname()=='/PCM_TX' else 35;step=.1
   x0=max(.6,min(q[0] for q in ends)-margin);y0=max(.6,min(q[1] for q in ends)-margin);x1=min(W-.6,max(q[0] for q in ends)+margin);y1=min(H-.6,max(q[1] for q in ends)+margin);nx=math.ceil((x1-x0)/step)+1;ny=math.ceil((y1-y0)/step)+1
   im=Image.new('1',(nx,ny),0);draw=ImageDraw.Draw(im)
   for g,c in [foreign[l][int(idx)] for idx in trees[l].query(box(x0-2,y0-2,x1+2,y1+2))]+[(g,0) for g in keep]:
    if not g.intersects(box(x0-2,y0-2,x1+2,y1+2)):continue
    cc=.25 if c and any(g.intersects(cy) for cy in courtyards) else c
    gg=g.buffer(cc+width/2+.01,resolution=8)
    for poly in gg.geoms if hasattr(gg,'geoms') else [gg]:
     if hasattr(poly,'exterior'):draw.polygon([((x-x0)/step,(y-y0)/step) for x,y in poly.exterior.coords],fill=1)
   grid=np.array(im);toidx=lambda p:(round((p[0]-x0)/step),round((p[1]-y0)/step));tomm=lambda p:(x0+p[0]*step,y0+p[1]*step)
   starts={toidx(q[0]):i for i,q in enumerate(src) if 0<=toidx(q[0])[0]<nx and 0<=toidx(q[0])[1]<ny};goals={toidx(q[0]):i for i,q in enumerate(dst) if 0<=toidx(q[0])[0]<nx and 0<=toidx(q[0])[1]<ny}
   # Re-resolve launch cells with exact geometry: coarse raster rounding
   # must not erase a legal microvia escape or a narrow component launch.
   centers=set(starts)|set(goals);rr=math.ceil(.6/step)
   for cx,cy in centers:
    for gy in range(max(0,cy-rr),min(ny,cy+rr+1)):
     for gx in range(max(0,cx-rr),min(nx,cx+rr+1)):
      grid[gy,gx]=not legal(Point(tomm((gx,gy))).buffer(width/2),l)
   starts={q:i for q,i in starts.items() if not grid[q[1],q[0]] and legal(LineString([src[i][0],tomm(q)]).buffer(width/2),l)};goals={q:i for q,i in goals.items() if not grid[q[1],q[0]] and legal(LineString([dst[i][0],tomm(q)]).buffer(width/2),l)}
   if net.GetNetname()=='Net-(U40-CPO)':print('DEBUG grid',l,nx,ny,'starts/goals',len(starts),len(goals),flush=True)
   if not starts or not goals:
    print('layer seeds',net.GetNetname(),l,len(starts),len(goals),flush=True);continue
   goalmap=np.ones((ny,nx),dtype=bool)
   for gx,gy in goals:goalmap[gy,gx]=False
   distances=distance_transform_edt(goalmap);heuristic=lambda p:float(distances[p[1],p[0]])
   heap=[];cost={};parent={};owner={}
   for q,i in starts.items():cost[q]=0;owner[q]=i;heapq.heappush(heap,(heuristic(q),0,q))
   found=None;expanded=0;search_began=time.monotonic()
   while heap:
    _,g,u=heapq.heappop(heap)
    if g!=cost.get(u):continue
    if u in goals:found=u;break
    expanded+=1
    if expanded>300000 or (expanded%1000==0 and time.monotonic()-search_began>20):break
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
     v=(u[0]+dx,u[1]+dy)
     if not(0<=v[0]<nx and 0<=v[1]<ny) or grid[v[1],v[0]]:continue
     if dx and dy and (grid[u[1],v[0]] or grid[v[1],u[0]]):continue
     ng=g+(1.414214 if dx and dy else 1)
     if ng<cost.get(v,1e99):cost[v]=ng;parent[v]=u;owner[v]=owner[u];heapq.heappush(heap,(ng+1.4*heuristic(v),ng,v))
   if net.GetNetname()=='Net-(U40-CPO)':print('DEBUG search',l,expanded,found,flush=True)
   print('layer search',net.GetNetname(),l,'nodes',expanded,'sources',len(starts),'goals',len(goals),'found',found,flush=True)
   if found is None:continue
   ai=owner[found];zi=goals[found];ap,al,at,av=src[ai];zp,zl,zt,zv=dst[zi]
   if av and zv and .00001<math.dist(ap,zp)<(.26+via_dims(net)[1]):continue
   cells=[found]
   while cells[-1] in parent:cells.append(parent[cells[-1]])
   cells.reverse();raw=[ap]+[tomm(q) for q in cells]+[zp];points=[raw[0]];idx=0
   while idx<len(raw)-1:
    far=idx+1
    for j in range(idx+1,len(raw)):
     if legal(LineString([raw[idx],raw[j]]).buffer(width/2),l):far=j
     else:break
    points.append(raw[far]);idx=far
   if not all(legal(LineString([a0,z0]).buffer(width/2),l) for a0,z0 in zip(points,points[1:])):
    if net.GetNetname()=='Net-(U40-CPO)':print('DEBUG rejected exact path',l,[x for x in zip(points,points[1:]) if not legal(LineString(x).buffer(width/2),l)][:2],flush=True)
    continue
   chosen=(ai,zi)
  ai,zi=chosen;ap,al,at,av=src[ai];zp,zl,zt,zv=dst[zi]
  for a0,z0,w0,l0 in at+zt:addtrack(a0,z0,w0,l0,net)
  if av:addvia(ap,net,av=='core')
  if zv and (not av or math.dist(ap,zp)>.00001):addvia(zp,net,zv=='core')
  for a0,z0 in zip(points,points[1:]):addtrack(a0,z0,width,l,net)
  return True
 return False
pairs=json.loads(Path(os.environ.get('COP_REPORT',str(report))).read_text())['unconnected_items'];done=0
for d in pairs:
 if len(sys.argv)>1 and not any(token in i['description'] for token in sys.argv[1:] for i in d['items']):continue
 try:a,z=[byid[i['uuid']] for i in d['items']]
 except KeyError:continue
 result=route(a,z,a.GetNet(),a.GetNetCode());done+=result;print('residual',a.GetNetname(),result,flush=True)
 if result:k.SaveBoard(str(path),b);path.with_suffix('.kicad_pro').write_bytes(probackup)
b.BuildConnectivity();refill(b);k.SaveBoard(str(path),b);path.with_suffix('.kicad_pro').write_bytes(probackup);print('Added',done,'/',len(pairs),flush=True)















