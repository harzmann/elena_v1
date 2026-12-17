"""Re-place real native symbols and re-route local schematic conductors.
Copyright © 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Native electrical equivalence and ERC must pass before adoption.
"""
from pathlib import Path
import sys,copy,re,json,uuid,math,textwrap,collections,heapq,xml.etree.ElementTree as ET,shutil,time,random,os
from qualify_erc_v03 import parse,dump,kids,one,prop,Q,walk
import pcbnew as k
R=Path(__file__).resolve().parents[1];LAB=Path(os.environ.get('ELENA_CAD_LAB',str(Path.home()/'AppData/Local/Temp/notruf-pcb-elektrisch-v02')));SRC=LAB/'SMT4';DST=LAB/'READABLE4'
N={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G/LTE'};GRID=1.0
def pagecount(v):return 2 if v=='M' else 3
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'ELENA/SER02/readable/'+str(s)))
def q(a):return round(float(a))
def fx(a):return f'{float(a):.4f}'.rstrip('0').rstrip('.') if float(a) else '0'
_font_board=k.BOARD();_metrics={}
def text_width(s,size=1.6):
 key=(s,size)
 if key not in _metrics:
  t=k.PCB_TEXT(_font_board);t.SetText(s);t.SetTextSize(k.VECTOR2I(k.FromMM(size),k.FromMM(size)));t.SetTextThickness(k.FromMM(.15));_metrics[key]=t.GetBoundingBox().GetWidth()/1e6+.5
 return _metrics[key]
def wrap_native(s,width,size=1.6):
 out=[]
 for paragraph in s.split('\n'):
  line=''
  for word in paragraph.split():
   if line and text_width(line+' '+word,size)>width:out.append(line);line=''
   while text_width(word,size)>width and len(word)>1:
    n=max(1,len(word)-1)
    while n>1 and text_width(word[:n],size)>width:n-=1
    out.append(word[:n]);word=word[n:]
   line=(line+' '+word).strip()
  if line:out.append(line)
 return out or ['']
def visible_value(ref,value):
 if ref.startswith('R'):
  nominal=value.split('/')[0].strip();power=re.search(r'(\d+(?:[.,]\d+)?)\s*W\b',value)
  return nominal+(' /'+power[0] if power else '')
 if ref.startswith('C'):
  nominal=value.split('/')[0].strip();voltage=re.search(r'\b\d+(?:[.,]\d+)?\s*V\b',value)
  return nominal+('/'+voltage[0] if voltage else '')+('\nPolymer' if 'polymer' in value.lower() else '\nC0G' if 'C0G' in value else '')
 short={'U4000':'LT3748IMS','U4001':'TL431A / OVP','U4002':'VO617A-3 / OVP','Q4000':value.split('-')[0]}
 if ref in short:return short[ref]
 if ref=='T4000':return value.replace(' / ','\n')
 return value.split('/')[0].strip()
def compact_ic(lib):
 lib=copy.deepcopy(lib)
 for u in kids(lib,'symbol'):
  pp=kids(u,'pin');u[:]=u[:2]+pp
  if not pp:continue
  sides={a:[] for a in [0,90,180,270]}
  for p in pp:sides[int(float(one(p,'at')[3]))%360].append(p)
  for a in [0,180]:sides[a].sort(key=lambda p:-float(one(p,'at')[2]))
  for a in [90,270]:sides[a].sort(key=lambda p:float(one(p,'at')[1]))
  rows=max(len(sides[0]),len(sides[180]),1);cols=max(len(sides[90]),len(sides[270]),1)
  lw=max((text_width(str(one(p,'name')[1]),1.25) for p in sides[0]),default=0);rw=max((text_width(str(one(p,'name')[1]),1.25) for p in sides[180]),default=0)
  hw=math.ceil(max(10,(lw+rw+4)/2,cols+2))
  top=rows-1+math.ceil(max(3,max((text_width(str(one(p,'name')[1]),1.25)+2 for p in sides[270]),default=3)))
  bottom=rows-1+math.ceil(max(3,max((text_width(str(one(p,'name')[1]),1.25)+2 for p in sides[90]),default=3)))
  for a,items in sides.items():
   for i,p in enumerate(items):
    if a in [0,180]:x=-hw-2 if a==0 else hw+2;y=(len(items)-1)-2*i
    else:x=2*i-(len(items)-1);y=-bottom-2 if a==90 else top+2
    one(p,'at')[:]=['at',fx(x),fx(y),str(a)];one(p,'length')[1]='2'
    for field,size in [('name',1.25),('number',1.2)]:one(one(one(one(p,field),'effects'),'font'),'size')[1:]=[str(size)]*2
  u.append(['rectangle',['start',fx(-hw),fx(top)],['end',fx(hw),fx(-bottom)],['stroke',['width','.15'],['type','default']],['fill',['type','background']]])
 return lib
def xy(p):return ['xy',fx(p[0]),fx(p[1])]
def at(p,angle=0):return ['at',fx(p[0]),fx(p[1]),str(angle)]
def effect(size,justify=None):return ['effects',['font',['size',str(size),str(size)]],*([['justify',*justify]] if justify else [])]
def text(s,x,y,size=1.8):return ['text',Q(s),at((x,y)),effect(size,['left']),['uuid',uid(('text',s,x,y))]]
def line(a,b,token):return ['wire',['pts',xy(a),xy(b)],['stroke',['width','0'],['type','default']],['uuid',uid(('wire',token,a,b))]]
def pins(lib,unit):
 out=[]
 for u in kids(lib,'symbol'):
  m=re.search(r'_(\d+)_(\d+)$',str(u[1]))
  if m and int(m[1]) not in [0,unit]:continue
  out+=kids(u,'pin')
 return out
def rects_pack(items,width,height):
 free=[(0,0,width,height)];out={}
 for key,w,h in sorted(items,key=lambda a:max(a[1:]),reverse=True):
  opts=[(min(rw-w,rh-h),rw*rh-w*h,i,x,y,rw,rh) for i,(x,y,rw,rh) in enumerate(free) if rw>=w and rh>=h]
  if not opts:return None
  _,_,i,x,y,rw,rh=min(opts);free.pop(i);out[key]=(x,y)
  if rw-w>rh-h:free += [(x+w,y,rw-w,rh),(x,y+h,w,rh-h)]
  else:free += [(x+w,y,rw-w,h),(x,y+h,rw,rh-h)]
 return out
def subtract_rects(free,p):
 px,py,pw,ph=p;out=[]
 for x,y,w,h in free:
  if px>=x+w or px+pw<=x or py>=y+h or py+ph<=y:out.append((x,y,w,h));continue
  if px>x:out.append((x,y,px-x,h))
  if px+pw<x+w:out.append((px+pw,y,x+w-px-pw,h))
  if py>y:out.append((x,y,w,py-y))
  if py+ph<y+h:out.append((x,py+ph,w,y+h-py-ph))
 return [r for i,r in enumerate(out) if r[2]>0 and r[3]>0 and not any(i!=j and a<=r[0] and b<=r[1] and a+c>=r[0]+r[2] and b+d>=r[1]+r[3] and (a,b,c,d)!=r for j,(a,b,c,d) in enumerate(out))]
def maxrects_pack(items,width,height):
 free=[(0,0,width,height)];out={}
 for key,w,h in sorted(items,key=lambda a:max(a[1:]),reverse=True):
  opts=[(min(rw-w,rh-h),max(rw-w,rh-h),rw*rh-w*h,x,y) for x,y,rw,rh in free if rw>=w and rh>=h]
  if not opts:return None
  _,_,_,x,y=min(opts);out[key]=(x,y);free=subtract_rects(free,(x,y,w,h))
 return out
rects_pack=maxrects_pack
def multi_pack(groups,pages):
 free=[[(0,0,396,240)] for _ in range(pages)];out={}
 for i,versions in sorted(enumerate(groups),key=lambda a:min(v['w']*v['h'] for v in a[1]),reverse=True):
  opts=[]
  for j,ff in enumerate(free):
   for k,(x,y,rw,rh) in enumerate(ff):
    for v in versions:
     w,h=v['w'],v['h']
     if rw>=w and rh>=h:opts.append((min(rw-w,rh-h)*500+w*h,j,k,x,y,rw,rh,v))
  if not opts:return None
  _,j,k,x,y,rw,rh,v=min(opts,key=lambda a:a[0]);w,h=v['w'],v['h'];free[j]=subtract_rects(free[j],(x,y,w,h))
  out[i]=(j,x,y,v)
 return out
class DSU:
 def __init__(self):self.p={}
 def root(self,a):
  self.p.setdefault(a,a)
  if self.p[a]!=a:self.p[a]=self.root(self.p[a])
  return self.p[a]
 def join(self,a,b):self.p[self.root(a)]=self.root(b)
def baseline_flags(tree,libs,netmap):
 pts=set();mp={};nc={tuple(map(float,one(a,'at')[1:3])) for a in kids(tree,'no_connect')}
 for s in kids(tree,'symbol'):
  ref=str(prop(s,'Reference')[2]);unit=int(one(s,'unit')[1]);x,y=map(float,one(s,'at')[1:3]);assert float(one(s,'at')[3])==0 and one(s,'mirror') is None
  for p in pins(libs[str(one(s,'lib_id')[1])],unit):
   px,py=map(float,one(p,'at')[1:3]);point=(round(x+px,5),round(y-py,5));pts.add(point);mp[(str(one(s,'uuid')[1]),str(one(p,'number')[1]))]=point
 wires=[]
 for w in kids(tree,'wire'):
  a,b=[tuple(round(float(v),5) for v in x[1:3]) for x in kids(one(w,'pts'),'xy')];pts.update([a,b]);wires.append((a,b))
 for a in kids(tree,'junction'):pts.add(tuple(map(float,one(a,'at')[1:3])))
 labels=[]
 for key in ['label','global_label']:
  for a in kids(tree,key):point=tuple(map(float,one(a,'at')[1:3]));pts.add(point);labels.append((str(a[1]),point))
 for s in kids(tree,'symbol'):
  if str(prop(s,'Reference')[2]).startswith('#PWR'):labels.append((str(prop(s,'Value')[2]),tuple(map(float,one(s,'at')[1:3]))))
 uf=DSU();bx=collections.defaultdict(list);by=collections.defaultdict(list)
 for p in pts:bx[p[0]].append(p);by[p[1]].append(p);uf.root(p)
 for a,b in wires:
  ps=sorted([p for p in bx[a[0]] if min(a[1],b[1])<=p[1]<=max(a[1],b[1])]) if a[0]==b[0] else sorted([p for p in by[a[1]] if min(a[0],b[0])<=p[0]<=max(a[0],b[0])])
  for p in ps:uf.join(a,p)
 names={}
 for n,p in labels:
  if n in names:uf.join(p,names[n])
  else:names[n]=p
 known={}
 for s in kids(tree,'symbol'):
  ref=str(prop(s,'Reference')[2]);sid=str(one(s,'uuid')[1])
  if ref.startswith('#'):continue
  for pin in pins(libs[str(one(s,'lib_id')[1])],int(one(s,'unit')[1])):
   n=str(one(pin,'number')[1]);point=mp[(sid,n)]
   if (ref,n) in netmap:known[uf.root(point)]=netmap[(ref,n)]
 flags=[];nc_keys=set()
 for s in kids(tree,'symbol'):
  ref=str(prop(s,'Reference')[2]);sid=str(one(s,'uuid')[1])
  for pin in pins(libs[str(one(s,'lib_id')[1])],int(one(s,'unit')[1])):
   n=str(one(pin,'number')[1]);point=mp[(sid,n)]
   if point in nc:nc_keys.add((sid,n))
   if ref.startswith('#FLG'):flags.append((s,known[uf.root(point)]))
 return flags,nc_keys
def adapt_lib(lib):
 lib=copy.deepcopy(lib);allpins=[p for u in kids(lib,'symbol') for p in kids(u,'pin')];sx=1.;sy=.75 if len(allpins)>8 else 1.
 if len(allpins)>8 and not str(lib[1]).endswith(':Transformer'):return compact_ic(lib)
 sy=1.
 if len(allpins)>8:
  left=[len(str(one(p,'name')[1])) for p in allpins if float(one(p,'at')[3])==0];right=[len(str(one(p,'name')[1])) for p in allpins if float(one(p,'at')[3])==180]
  bodies=[a for u in kids(lib,'symbol') for a in kids(u,'rectangle')]
  widths=[abs(float(one(a,'start')[1])-float(one(a,'end')[1])) for a in bodies]
  if widths:sx=max(1,(max(left,default=0)+max(right,default=0))*.65/max(widths)+6/max(widths))
 for u in kids(lib,'symbol'):
  for a in u[2:]:
   if not isinstance(a,list):continue
   if a[0]=='pin':
    pt=one(a,'at');x,y,angle=map(float,pt[1:4]);length=float(one(a,'length')[1]);dx=round(math.cos(math.radians(angle)));dy=round(math.sin(math.radians(angle)));newlength=2 if len(allpins)>8 else q(length);pt[1]=fx(q((x+length*dx)*sx)-newlength*dx);pt[2]=fx(q((y+length*dy)*sy)-newlength*dy);one(a,'length')[1]=fx(newlength)
    for field,size in [('name',1.25),('number',1.2)]:
     eff=one(one(a,field),'effects');one(one(eff,'font'),'size')[1:]=[str(size)]*2
   else:
    for node in walk(a):
     if node and node[0] in ['xy','start','end','center','mid','at'] and len(node)>=3:
      node[1]=fx(q(float(node[1])*sx));node[2]=fx(q(float(node[2])*sy))
 return lib
def box(lib,unit):
 xs=[];ys=[]
 for u in kids(lib,'symbol'):
  m=re.search(r'_(\d+)_(\d+)$',str(u[1]))
  if m and int(m[1]) not in [0,unit]:continue
  for a in u[2:]:
   if not isinstance(a,list) or a[0]=='pin':continue
   for x in walk(a):
    if x and x[0] in ['xy','start','end','center','mid'] and len(x)>=3:xs.append(float(x[1]));ys.append(-float(x[2]))
 return [min(xs,default=-3),min(ys,default=-3),max(xs,default=3),max(ys,default=3)]
def model(v):
 p=next((SRC/v).glob('*.kicad_pcb')).with_suffix('.kicad_sch');t=parse(p.read_text(encoding='utf-8'));oldlibs={str(x[1]):x for x in kids(one(t,'lib_symbols'),'symbol')}
 xml=ET.parse(DST/v/'Baseline.xml');netmap={(a.attrib['ref'],a.attrib['pin']):n.attrib['name'] for n in xml.findall('.//net') for a in n.findall('node')};flags,nc=baseline_flags(t,oldlibs,netmap)
 groups=json.loads((LAB/'SER2'/v/'Schematic_Export_Audit.json').read_text(encoding='cp1252'))['groups'];groups=[dict(g,parts=[]) for g in groups];parts=[]
 power_refs=set();power_file=SRC/v/'Power_SMT.kicad_sch'
 if power_file.exists():
  child=parse(power_file.read_text(encoding='utf-8'))
  for lib in kids(one(child,'lib_symbols'),'symbol'):oldlibs[str(lib[1])]=copy.deepcopy(lib)
  groups.append({'title':'Isolierte SMD-Versorgung / LT3748 / Ausgangsschutz','parts':[]})
  cfg=json.loads((SRC/v/'Power_Contract.json').read_text())
  for old in kids(child,'symbol'):
   ref=str(prop(old,'Reference')[2]);s=copy.deepcopy(old)
   if ref.startswith('#FLG'):
    flags.append((s,cfg['output'] if ref=='#FLG4000' else cfg['secondary_ground']));continue
   if ref.startswith('#'):continue
   power_refs.add(ref);one(s,'at')[3]='0';s[:]=[a for a in s if not isinstance(a,list) or a[0]!='mirror'];t.append(s)
  t[:]=[a for a in t if not isinstance(a,list) or a[0]!='sheet']
 newlibs={n:adapt_lib(l) for n,l in oldlibs.items()}
 for s in kids(t,'symbol'):
  ref=str(prop(s,'Reference')[2]);sid=str(one(s,'uuid')[1]);unit=int(one(s,'unit')[1]);lid=str(one(s,'lib_id')[1])
  if ref.startswith('#'):continue
  ox,oy=map(float,one(s,'at')[1:3]);matches=[(i,g) for i,g in enumerate(groups) if 'clip_pt' in g and g['clip_pt'][0]<=ox*72/25.4<=g['clip_pt'][2] and g['clip_pt'][1]<=oy*72/25.4<=g['clip_pt'][3]]
  if ref in power_refs:gi=len(groups)-1
  else:
   assert matches,(v,ref,'unassigned');gi=min(matches,key=lambda a:(a[1]['clip_pt'][2]-a[1]['clip_pt'][0])*(a[1]['clip_pt'][3]-a[1]['clip_pt'][1]))[0]
  pp=[]
  for a in pins(newlibs[lid],unit):
   n=str(one(a,'number')[1]);x,y,angle=map(float,one(a,'at')[1:4]);net=netmap.get((ref,n));pp.append({'n':n,'p':(x,-y),'angle':angle,'net':net,'nc':(sid,n) in nc or a[1]=='no_connect'})
  b=box(newlibs[lid],unit);value=str(prop(s,'Value')[2]);lines=wrap_native(visible_value(ref,value),32 if len(pp)>8 else 18);tw=max(max(text_width(a) for a in lines),text_width(ref,1.8))
  if len(pp)==2 and abs(pp[0]['p'][0]-pp[1]['p'][0])<1:
   fieldx=b[2]+3;fy=b[1]+1;tb=[fieldx,fy-2,fieldx+tw,fy+2.7*(len(lines)+1)];align='left'
  else:
   fieldx=(b[0]+b[2])/2-tw/2;last=min(b[1],min(pin['p'][1] for pin in pp))-5;fy=last-2.7*len(lines);tb=[fieldx,fy-1.4,fieldx+tw,last+1.4];align='left'
  pinpoints=[a['p'] for a in pp];bounds=[min(b[0],tb[0],min(x for x,y in pinpoints)-3),min(b[1],tb[1],min(y for x,y in pinpoints)-3),max(b[2],tb[2],max(x for x,y in pinpoints)+3),max(b[3],tb[3],max(y for x,y in pinpoints)+3)]
  part={'s':s,'ref':ref,'sid':sid,'unit':unit,'lib':lid,'pins':pp,'body':b,'text_box':tb,'fieldx':fieldx,'fy':fy,'value_lines':lines,'bounds':bounds,'group':gi,'oldpos':[ox,oy]};parts.append(part);groups[gi]['parts'].append(part)
 # Local autogenerated nets are wired directly without redundant printed labels.
 net_groups=collections.defaultdict(set)
 for gi,g in enumerate(groups):
  for a in g['parts']:
   for pin in a['pins']:
    if pin['net'] and not pin['nc']:net_groups[pin['net']].add(gi)
 flag_nets={n for s,n in flags}
 # One name anchor per local group/net. Remaining same-net pins are wired directly.
 for g in groups:
  nn=collections.defaultdict(list)
  for a in g['parts']:
   for pin in a['pins']:
    if pin['net'] and not pin['nc']:nn[pin['net']].append((a,pin))
  g['nets']=nn
  for net,ends in nn.items():
   if net.startswith('unconnected-') or (net.startswith('Net-') and len(net_groups[net])==1 and net not in flag_nets):continue
   a,pin=min(ends,key=lambda ap:(0 if ap[1]['angle'] in [0,180] else 1,-len(ap[0]['pins']),len(ap[0]['ref'])))
   pin['label']=net;px,py=pin['p'];angle=pin['angle'];dx=-round(math.cos(math.radians(angle)));dy=round(math.sin(math.radians(angle)));ex,ey=px+dx*2,py+dy*2;pin['stub']=(ex,ey);w=text_width(net[1:] if net.startswith('/') else net,1.4)+4
   lb=[ex-w,ey-1.8,ex,ey-.3] if dx<0 else [ex,ey-1.8,ex+w,ey-.3]
   if dy:lb=[ex+1,ey-1.8,ex+w+1,ey-.3]
   a.setdefault('label_boxes',[]).append(lb);a['bounds']=[min(a['bounds'][0],lb[0]-1),min(a['bounds'][1],lb[1]-1),max(a['bounds'][2],lb[2]+1),max(a['bounds'][3],lb[3]+1)]
  for a in g['parts']:
   b=a['bounds'];a['w']=math.ceil(b[2]-b[0]+3);a['h']=math.ceil(b[3]-b[1]+3)
 return p,t,newlibs,[g for g in groups if g['parts']],parts,flags
def layouts(groups,pages):
 versions=[]
 for gi,g in enumerate(groups):
  items=[(a['sid'],a['w'],a['h']) for a in g['parts']];opts=[]
  for width in [65,80,95,110,125,140,155,175,195,220,250,290,330,390]:
   if max((a[1] for a in items),default=0)>width:continue
   for height in range(max(20,int(max((a[2] for a in items),default=0))),220,2):
    layout=rects_pack(items,width,height)
    if layout:
     usedw=max((layout[k][0]+w for k,w,h in items),default=0);usedh=max((layout[k][1]+h for k,w,h in items),default=0)
     opts.append({'w':usedw+6,'h':usedh+12,'parts':layout});break
  assert opts,(gi,'group cannot fit')
  versions.append(opts)
 print('minimum packed area mm2',sum(min(a['w']*a['h'] for a in o) for o in versions),'capacity',396*230*pages,flush=True)
 result=multi_pack(versions,pages)
 if result is None:
  (DST/'Layout_failed.json').write_text(json.dumps([[{'w':v['w'],'h':v['h']} for v in o] for o in versions],indent=2));raise RuntimeError('three A3 page packing failed')
 return result
def label(net,point,angle,token):
 name=net[1:] if net.startswith('/') else net
 if net.startswith('Net-'):return ['global_label',Q(name),['shape','input'],at(point,angle),effect(1.4,['right'] if angle==180 else ['left']),['uuid',uid(('label',token,net,point))]]
 return ['label',Q(name),at(point,angle),effect(1.4,['right','bottom'] if angle==180 else ['left','bottom']),['uuid',uid(('label',token,net,point))]]
def write_tree(p,t):p.write_text(re.sub(r'("(?:\\.|[^"\\])*")|(\()',lambda m:m.group(1) if m.group(1) else '\n(',dump(t)).lstrip('\n')+'\n',encoding='utf-8')
def route_group(g,version,attempt=0):
 width,height=version['w'],version['h'];W,H=round(width/GRID),round(height/GRID);blocked=set();own=collections.defaultdict(dict);special={};physical=set();edges=collections.defaultdict(set);pins_by_net=collections.defaultdict(list);label_nodes=[]
 def cell(p):return (round(p[0]/GRID),round(p[1]/GRID))
 def obstacle(rect,pad=.2):
  x0,y0,x1,y1=rect
  for x in range(math.ceil((x0-pad)/GRID),math.floor((x1+pad)/GRID)+1):
   for y in range(math.ceil((y0-pad)/GRID),math.floor((y1+pad)/GRID)+1):blocked.add((x,y))
 def add_edge(a,b,net):
  if a==b:return
  dx=0 if a[0]==b[0] else (1 if b[0]>a[0] else -1);dy=0 if a[1]==b[1] else (1 if b[1]>a[1] else -1);axis=0 if dx else 1;p=a
  while p!=b:
   q=(p[0]+dx,p[1]+dy);edges[net].add(tuple(sorted([p,q])));own[p][net]=own[p].get(net,set())|{axis};own[q][net]=own[q].get(net,set())|{axis};p=q
 for a in g['parts']:
  tx,ty=version['parts'][a['sid']];bx0,by0,bx1,by1=a['bounds'];a['pos']=(q(tx+3-bx0),q(ty+9-by0));ox,oy=a['pos']
  for b in [a['body'],a['text_box']]:obstacle((ox+b[0],oy+b[1],ox+b[2],oy+b[3]))
  for b in a.get('label_boxes',[]):obstacle((ox+b[0],oy+b[1],ox+b[2],oy+b[3]),0)
  for pin in a['pins']:
   px,py=pin['p'];start=cell((ox+px,oy+py));pin['point']=(start[0]*GRID,start[1]*GRID)
   if pin['nc'] or not pin['net']:continue
   dx=-round(math.cos(math.radians(pin['angle'])));dy=round(math.sin(math.radians(pin['angle'])));ex,ey=pin.get('stub',(px+dx*2,py+dy*2));end=cell((ox+ex,oy+ey));pin['end']=end
   # Pin escape is immutable; other nets may never touch a pin or an escape bend.
   add_edge(start,end,pin['net']);special[start]=pin['net'];special[end]=pin['net'];physical.add(start);blocked.discard(start);blocked.discard(end);pins_by_net[pin['net']].append(end)
   if 'label' in pin:
    label_nodes.append((pin['net'],end,180 if dx<0 else 0))
 # Start/end escapes must not collide with another net's pin.
 for p,owners in own.items():
  if len(owners)>1:raise RuntimeError(('overlapping pin escapes',g['title'],p,list(owners)))
 directions=[(1,0),(-1,0),(0,1),(0,-1)]
 def astar(start,targets,net):
  targets={p for p in targets if not any(n!=net for n in own[p])}
  if not targets:return None
  # A single nearest target keeps the admissible heuristic cheap.
  goal=min(targets,key=lambda p:abs(p[0]-start[0])+abs(p[1]-start[1]));queue=[];dist={};parent={}
  for direction in range(4):dist[(start,direction)]=0;heapq.heappush(queue,(abs(goal[0]-start[0])+abs(goal[1]-start[1]),0,start,direction))
  end=None
  while queue:
   _,cost,p,di=heapq.heappop(queue);state=(p,di)
   if cost!=dist.get(state):continue
   if p in targets:end=state;break
   foreign=[axes for n,axes in own[p].items() if n!=net]
   for nd,(dx,dy) in enumerate(directions):
    z=(p[0]+dx,p[1]+dy);axis=0 if dx else 1
    if not (1<=z[0]<W-1 and round(7/GRID)<=z[1]<H-1):continue
    if z in blocked and z not in targets and z!=start and net not in own[z]:continue
    if z in special and special[z]!=net:continue
    # Foreign crossings are straight/perpendicular, never bends or endpoints.
    if foreign and (nd!=di or any(axis in a or len(a)>1 for a in foreign)):continue
    zforeign=[axes for n,axes in own[z].items() if n!=net]
    if any(axis in a or len(a)>1 for a in zforeign):continue
    step=1+(2.2 if nd!=di else 0)+(5 if zforeign else 0)+(0 if net not in own[z] else -.7)
    nc=cost+step;ns=(z,nd)
    if nc<dist.get(ns,1e20):dist[ns]=nc;parent[ns]=state;heapq.heappush(queue,(nc+abs(z[0]-goal[0])+abs(z[1]-goal[1]),nc,z,nd))
  if end is None:return None
  result=[]
  while end in parent:result.append(end[0]);end=parent[end]
  result.append(start);return result[::-1]
 stats={'nets':len(pins_by_net),'routes':0,'crossings':0};fail=[]
 order=sorted(pins_by_net.items(),key=lambda z:(len(z[1]),z[0]),reverse=attempt==1)
 if attempt>1:random.Random(7300+attempt).shuffle(order)
 for net,ends in order:
  ends=list(dict.fromkeys(ends));tree={ends[0]};remaining=set(ends[1:])
  while remaining:
   p=min(remaining,key=lambda p:min(abs(p[0]-z[0])+abs(p[1]-z[1]) for z in tree));path=astar(p,tree,net)
   if not path:fail.append([net,p,len(remaining)]);break
   for x,y in zip(path,path[1:]):add_edge(x,y,net)
   tree.update(path);remaining.remove(p);stats['routes']+=1
 if fail:
  if attempt<15:return route_group(g,version,attempt+1)
  from PIL import Image,ImageDraw
  im=Image.new('RGB',(W*5,H*5),'white');dr=ImageDraw.Draw(im)
  for x,y in blocked:dr.rectangle((x*5,y*5,x*5+4,y*5+4),fill='#dddddd')
  for i,(net,ee) in enumerate(edges.items()):
   color=['blue','green','purple','orange','black','cyan'][i%6]
   for a,b in ee:dr.line((a[0]*5,a[1]*5,b[0]*5,b[1]*5),fill=color,width=2)
  for net,(x,y),_ in fail:dr.ellipse((x*5-6,y*5-6,x*5+6,y*5+6),outline='red',width=3);dr.text((x*5+7,y*5),net,fill='red')
  im.save(DST/'Routing_Failure.png');raise RuntimeError(('route failed',g['title'],fail))
 # Compress collinear grid edges. Branches become explicit T-junctions.
 result=[];junctions=[]
 for net,ee in edges.items():
  adj=collections.defaultdict(set)
  for a,b in ee:adj[a].add(b);adj[b].add(a)
  anchors=physical|{p for n,p,a in label_nodes if n==net}
  leaves=collections.deque(p for p in adj if len(adj[p])==1 and p not in anchors)
  while leaves:
   p=leaves.popleft()
   if len(adj[p])!=1 or p in anchors:continue
   z=next(iter(adj[p]));adj[z].remove(p);adj[p].clear()
   if len(adj[z])==1 and z not in anchors:leaves.append(z)
  adj={p:zz for p,zz in adj.items() if zz}
  is_node=lambda p:len(adj[p])!=2 or len({z[0] for z in adj[p]})!=1 and len({z[1] for z in adj[p]})!=1 or p in special
  nodes={p for p in adj if is_node(p)};seen=set()
  for a in nodes:
   for b in adj[a]:
    if tuple(sorted([a,b])) in seen:continue
    old=a;cur=b;seen.add(tuple(sorted([old,cur])))
    while cur not in nodes:
     nxt=next(z for z in adj[cur] if z!=old);seen.add(tuple(sorted([cur,nxt])));old,cur=cur,nxt
    result.append((net,(a[0]*GRID,a[1]*GRID),(cur[0]*GRID,cur[1]*GRID)))
  junctions += [(net,(p[0]*GRID,p[1]*GRID)) for p in adj if len(adj[p])>=3]
 return result,junctions,label_nodes,stats
def generate(v,p,t,libs,groups,parts,flags,placement):
 out=copy.deepcopy(t);out[:]=[a for a in out if not isinstance(a,list) or a[0] not in ['symbol','wire','junction','label','global_label','no_connect','text','polyline','bus','bus_entry']];one(out,'paper')[:]=['paper',Q('User'),str(pagecount(v)*420),'297'];one(out,'lib_symbols')[:]=['lib_symbols',*libs.values()]
 allstats=[];newpos={}
 for gi,g in enumerate(groups):
  page,gx,gy,version=placement[gi];gx+=page*420+12;gy+=26;w,h=version['w'],version['h'];print(v,gi,g['title'],len(g['parts']),'routing',flush=True)
  wires,junctions,labels,stats=route_group(g,version);allstats.append(stats)
  title=g['title'].replace('�','-').replace('RJ45-Ethernet / WIZ850io-Modul','Ethernet-Host / SPI').replace('SIM7600E-H / VoLTE, UART und PCM','EC200U / VoLTE, UART und PCM')
  for ti,tl in enumerate(wrap_native(f'{gi+1:02d} {title}',w-2,1.6)):out.append(text(tl,gx+1,gy+2+ti*2.3,1.6))
  out.append(['polyline',['pts',xy((gx,gy+8)),xy((gx+w,gy+8))],['stroke',['width','.2'],['type','default']],['fill',['type','none']],['uuid',uid((v,gi,'rule'))]])
  for a in g['parts']:
   s=copy.deepcopy(a['s']);ox,oy=a['pos'];ox+=gx;oy+=gy;one(s,'at')[:]=at((ox,oy));newpos[a['sid']]=(ox,oy)
   for project in kids(one(s,'instances'),'project'):
    for path in kids(project,'path'):path[1]=Q('/'+str(one(out,'uuid')[1]))
   for pr in kids(s,'property'):
    one(pr,'at')[:]=at((ox,oy));eff=one(pr,'effects');eff[:]=effect(1.8 if pr[1]=='Reference' else 1.6,['left'])
    if pr[1]!='Reference':eff.append(['hide','yes'])
    else:one(pr,'at')[:]=at((ox+a['fieldx'],oy+a['fy']))
   out.append(s)
   for i,ln in enumerate(a['value_lines']):out.append(text(ln,ox+a['fieldx'],oy+a['fy']+2.7*(i+1),1.6))
   for pin in a['pins']:
    if pin['nc']:out.append(['no_connect',at((gx+pin['point'][0],gy+pin['point'][1]))[:3],['uuid',uid((v,a['sid'],pin['n'],'NC'))]])
  for net,a,b in wires:out.append(line((a[0]+gx,a[1]+gy),(b[0]+gx,b[1]+gy),(v,gi,net)))
  for net,(x,y) in junctions:out.append(['junction',at((x+gx,y+gy))[:3],['diameter','0'],['color','0','0','0','0'],['uuid',uid((v,gi,net,x,y,'j'))]])
  for net,(x,y),angle in labels:out.append(label(net,(x*GRID+gx,y*GRID+gy),angle,(v,gi)))
 # Preserve global power naming and the exact verified PWR_FLAG drivers.
 declarations={}
 for s in kids(t,'symbol'):
  if str(prop(s,'Reference')[2]).startswith('#PWR'):declarations.setdefault(str(prop(s,'Value')[2]),s)
 entries=[(s,n) for n,s in sorted(declarations.items())]+flags
 for i,(old,net) in enumerate(entries):
  page=i//12;col=i%12;x=12+page*420+col*32;y=273;s=copy.deepcopy(old);one(s,'at')[:]=at((x,y));
  for project in kids(one(s,'instances'),'project'):
   for path in kids(project,'path'):path[1]=Q('/'+str(one(out,'uuid')[1]))
  for pr in kids(s,'property'):
   one(pr,'at')[:]=at((x,y));one(pr,'effects')[:]=effect(1.5);one(pr,'effects').append(['hide','yes'])
  out.append(s);out.append(line((x,y),(x,y+3),(v,'declaration',i)));out.append(label(net,(x,y+3),0,(v,'declaration',i)))
 for page in range(pagecount(v)):
  x=page*420+12;out.append(text('ELENA '+N[v]+' | SMT-04 | Stromlaufplan',x,12,3));out.append(text(f'A3 quer | Blatt {page+1}/{pagecount(v)} | native Neuanordnung; keine Verkleinerung',x,20,1.8));out.append(text('Copyright 2026 Jörg Harzmann | Kommerzielle Nutzung nur mit vorheriger Zustimmung.',x,289,1.8))
 folder=DST/v;folder.mkdir(exist_ok=True,parents=True);target=folder/p.name;write_tree(target,out)
 for name in ['.kicad_pro','.kicad_pcb','.kicad_dru']:
  s=p.with_suffix(name)
  if s.exists():shutil.copy2(s,folder/s.name)
 project=folder/p.with_suffix('.kicad_pro').name;settings=json.loads(project.read_text(encoding='utf-8'));settings['schematic']['connection_grid_size']=GRID/25.4*1000;project.write_text(json.dumps(settings,indent=2)+'\n',encoding='utf-8')
 # Project-local symbol libraries match their embedded drawing geometry.
 names=collections.defaultdict(list)
 for lid,lib in libs.items():
  namespace,symbol=lid.split(':',1);c=copy.deepcopy(lib);c[1]=Q(symbol);names[namespace].append(c)
 table=['sym_lib_table',['version','7']]
 for name,syms in names.items():
  write_tree(folder/(name+'.kicad_sym'),['kicad_symbol_lib',['version','20231120'],['generator','kicad_symbol_editor'],*syms]);table.append(['lib',['name',Q(name)],['type',Q('KiCad')],['uri',Q('${KIPRJMOD}/'+name+'.kicad_sym')],['options',Q('')],['descr',Q('ELENA qualified pins; readable drawing geometry')]])
 (folder/'sym-lib-table').write_text(dump(table)+'\n',encoding='utf-8');shutil.copy2(p.parent/'fp-lib-table',folder/'fp-lib-table')
 (folder/'Reflow_Audit.json').write_text(json.dumps({'native_schematic':target.name,'symbol_instances':len(parts),'page_count':pagecount(v),'physical_plot_scale':1,'font_mm':{'references':1.8,'values':1.6,'net_names':1.4,'pin_names':1.25,'pin_numbers':1.2},'groups':allstats,'component_UUIDs_preserved':True,'pin_roles_preserved':True,'status':'candidate - requires native netlist/ ERC / DRC checks'},indent=2)+'\n',encoding='utf-8')
 return target
if __name__=='__main__':
 for v in sys.argv[1:] or N:
  p,t,libs,groups,parts,flags=model(v);placement=layouts(groups,pagecount(v));print(v,'packed',len(parts),'symbol instances',len(groups),'groups',len(flags),'power flags',flush=True)
  (DST/v/'Layout_Model.json').write_text(json.dumps({'groups':[{'title':g['title'],'symbols':[a['ref'] for a in g['parts']]} for g in groups],'placement':placement},indent=2),encoding='utf-8')
  if '--layout-only' not in sys.argv:generate(v,p,t,libs,groups,parts,flags,placement)






