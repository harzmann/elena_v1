"""Generate and qualify native COP circuit drawing from the sourced net model.
© 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import sys,json,copy,uuid,importlib.util,re
from qualify_erc_v03 import parse,dump,kids,one,prop,Q,pin_roles,pin_positions,trim_tails
R=Path(__file__).resolve().parents[1];H=R/'hardware/elena_cop_v02';E=H/'engineering';T=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP2');T.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('v',R/'tools/build_stromlauf_v02.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);v.STAGE=T/'geometry';v.STAGE.mkdir(exist_ok=True);VARIANT=sys.argv[1];model=json.loads((E/('Schaltungsmodell_'+VARIANT+'.json')).read_text(encoding='utf-8'));parts={p['ref']:p for s in model['sheets'] for p in s['parts']};v.MODEL={'S':model};v.TITLES['S']='ELENA COP-E /COP-XE';v.uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'elena/cop/v02/'+VARIANT+'/'+str(s)));v.RAILS |= {'+12V_ISO','+1V8','AUX_12V','LIGHT_12V','PICTO_Y','PICTO_G'}
def cells(b):
 if b!='S':return []
 out=[]
 for sh in model['sheets']:
  pp=copy.deepcopy(sh['parts']);pp.sort(key=lambda p:(1,tuple(str(x['net']) for x in p['pins'])) if p['kind']=='C' and all(x['net'] in v.RAILS for x in p['pins']) else (0,''));out.append({'title':sh['title'],'parts':pp})
 return out

orig_symbol=v.symbol
def specialised_symbol(p):
 if p['value'].startswith('BZT52'):
  pp=[dict(**q,x=(-10 if q['num']=='1' else 10),y=0,angle=(0 if q['num']=='1' else 180),length=3,shown=True) for q in p['pins']];p['_pins']=pp;p['_simple']=False;p['_vertical']=False;p['_sidefields']=False;p['_fields']=[(0,-9),(0,-6)];p['_body']=(-5,-4,5,4);p['_box']=(-24,-15,24,12);name=p['_id']
  gr=[v.line(pts) for pts in [[(-7,0),(-3,0)],[(-3,-3),(-3,3),(3,0),(-3,-3)],[(3,-3),(3,3)],[(3,3),(5,3)],[(3,-3),(1,-3)],[(3,0),(7,0)]]]
  doc=['(symbol '+v.q('NotrufV02:'+name)+' (pin_names (offset 0.508)) (in_bom yes) (on_board yes)','(property "Reference" "D" (at 0 0 0) '+v.effects(1.5)+')','(property "Value" '+v.q(p['value'])+' (at 0 0 0) '+v.effects(1.3)+')','(symbol '+v.q(name+'_0_1')]+gr+[')','(symbol '+v.q(name+'_1_1')]
  for q in pp:doc.append('(pin passive line (at '+v.xy(q['x'],q['y'])+' '+str(q['angle'])+') (length 3) (name '+v.q(q['name'])+' '+v.effects(1.1)+') (number '+v.q(q['num'])+' '+v.effects(.95)+'))')
  doc+=['))'];p['_sym']='\n'.join(doc);return p
 if not (p['value'].startswith('VOS618A') or p['kind'] in ['RELAY','LS','MIC']):return orig_symbol(p)
 name=p['_id'];relay=p['kind']=='RELAY';audio=p['kind'] in ['LS','MIC'];coords=({'1':(-12,5,0),'8':(-12,-5,0),'2':(12,8,180),'3':(12,4,180),'4':(12,0,180),'7':(12,-4,180),'6':(12,-8,180),'5':(12,-12,180)} if relay else {'1':(-10,2,0),'2':(-10,-2,0),'4':(10,2,180),'3':(10,-2,180)})
 if audio:coords={'1':(-10,2,0),'2':(-10,-2,0)}
 pp=[]
 for q in p['pins']:
  x,y,a=coords[q['num']];pp.append(dict(**q,x=x,y=y,angle=a,length=3,shown=True))
 p['_pins']=pp;p['_simple']=False;p['_vertical']=False;p['_sidefields']=False;p['_fields']=[(0,-22 if relay else -12),(0,-19 if relay else -9)];p['_body']=(-9,-16,9,10) if relay else (-7,-5,7,5);p['_box']=(-25,-26,28,21) if relay else (-24,-17,27,15)
 gr=[]
 def ln(pts):gr.append(v.line(pts))
 def ci(x,y):gr.append(v.circle(x,y,.4))
 if audio:
  if p['kind']=='LS':
   gr.append(v.rect(-5,-2,-3,2));ln([(-7,2),(-5,2)]);ln([(-7,-2),(-5,-2)]);ln([(-3,2),(3,4),(3,-4),(-3,-2)])
  else:
   gr.append(v.circle(0,0,3.5));ln([(-7,2),(-1,2)]);ln([(-7,-2),(-1,-2)]);ln([(-1,-2),(-1,2)]);ln([(0,-2),(0,2)]);ln([(4,2),(6,2)]);ln([(4,-2),(6,-2)])
 elif relay:
  gr.append(v.rect(-7,-4,-4,4));ln([(-9,5),(-5.5,5),(-5.5,4)]);ln([(-9,-5),(-5.5,-5),(-5.5,-4)])
  for y in [4,-8]:
   ci(0,y);ci(5,y+4);ci(5,y-4);ln([(9,y),(0,y)]);ln([(0,y),(5,y+4)]);ln([(9,y+4),(5,y+4)]);ln([(9,y-4),(5,y-4)])
  for y in range(-8,5,3):ln([(-1,y),(-1,y+1)])
 else:
  gr.append(v.rect(-7,-5,7,5));ln([(-7,2),(-4,2),(-4,1)]);ln([(-7,-2),(-4,-2),(-4,-1)]);ln([(-5,1),(-3,1),(-4,-1),(-5,1)]);ln([(-5,-1),(-3,-1)]);ln([(3,-1),(3,1)]);ln([(7,2),(5,2),(3,1)]);ln([(7,-2),(5,-2),(3,-1)]);ln([(4.7,-1.85),(4.1,-1.15),(3.8,-1.9),(4.7,-1.85)])
  for y in [-.5,1]:ln([(-1,y),(1,y-.6)]);ln([(1,y-.6),(.2,y-.8)]);ln([(1,y-.6),(.6,y+.1)])
 doc=['(symbol '+v.q('NotrufV02:'+name)+' (pin_names (offset 0.508)) (in_bom yes) (on_board yes)', '(property "Reference" '+v.q(p['ref'][0])+' (at 0 0 0) '+v.effects(1.5)+')','(property "Value" '+v.q(p['value'])+' (at 0 0 0) '+v.effects(1.3)+')','(symbol '+v.q(name+'_0_1')]+gr+[')','(symbol '+v.q(name+'_1_1')]
 for q in pp:doc.append('(pin passive line (at '+v.xy(q['x'],q['y'])+' '+str(q['angle'])+') (length 3) (name '+v.q(q['name'])+' '+v.effects(1.1)+') (number '+v.q(q['num'])+' '+v.effects(.95)+'))')
 doc+=['))'];p['_sym']='\n'.join(doc);return p
v.symbol=specialised_symbol
v.cells_for=cells;v.prepare();data=json.loads((v.STAGE/'cells.json').read_text());(v.STAGE/'cells.json').write_text(json.dumps({'S':data['S']},ensure_ascii=False),encoding='utf-8');v.generate()
t=parse((v.STAGE/'S/S_Stromlauf_V02.kicad_sch').read_text(encoding='utf-8'));lib=one(t,'lib_symbols');audit=[]
for sym in kids(lib,'symbol'):
 key=str(sym[1]).split(':')[-1]
 if not key.startswith('S_') or key[2:] not in parts:continue
 p=parts[key[2:]]
 if p.get('electrical_types'):roles=p['electrical_types'];src=p['source'];note='Explicit datasheet pin table'
 elif p['kind']=='RELAY':roles={x['num']:'passive' for x in p['pins']};src='Omron G6K';note='Coil and isolated mechanical contacts'
 else:roles,src,note=pin_roles(p)
 if p['value'].startswith('TLV320AIC3100'):
  for n in ['19','26']:roles[n]='passive'
 for unit in kids(sym,'symbol'):
  for pin in kids(unit,'pin'):
   pin[1]=roles[str(one(pin,'number')[1])]
   if 'hide' in pin:
    pin.remove('hide')
    for key in ['name','number']:
     eff=one(one(pin,key),'effects');eff.append(['hide','yes'])
 audit.append({'ref':p['ref'],'source':src,'roles':roles,'note':note})
# PWR_FLAG only at actual passive supply feeds, per inherited qualified design.
flag=parse('(symbol "NotrufV03:PWR_FLAG" (power) (pin_names hide) (pin_numbers hide) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 0 0) (effects (font (size 1 1)) hide)) (property "Value" "PWR_FLAG" (at 0 0 0) (effects (font (size 1 1)) hide)) (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy -0.8 0.8) (xy 0 1.6) (xy 0.8 0.8) (xy 0 0)) (stroke (width 0.15) (type default)) (fill (type none)))) (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))');lib.append(flag)
feeds={'CHASSIS':('J1','3'),'PD_IN':('D41','1'),'PD_GND':('Q41','1'),'PD_OUT':('Q45','1'),'PHY_AH':('FB20','2'),'PHY_AL':('FB21','2'),'+5V':('L600','2'),'+3V3':('L620','2')};pos=pin_positions(t);root=str(one(t,'uuid')[1])
for i,(net,point) in enumerate(feeds.items()):
 x,y=pos[point];ref='#FLG'+str(i+1);t.append(['symbol',['lib_id',Q('NotrufV03:PWR_FLAG')],['at',str(x),str(y),'0'],['unit','1'],['in_bom','no'],['on_board','no'],['dnp','no'],['uuid',v.uid(ref)],['property',Q('Reference'),Q(ref),['at',str(x),str(y),'0'],['effects',['font',['size','1','1']],['hide','yes']]],['property',Q('Value'),Q('PWR_FLAG'),['at',str(x),str(y),'0'],['effects',['font',['size','1','1']],['hide','yes']]],['pin',Q('1'),['uuid',v.uid(ref+'pin')]],['instances',['project',Q('S_Stromlauf_V02'),['path',Q('/'+root),['reference',Q(ref)],['unit','1']]]]])

for i,inst in enumerate([s for s in kids(t,'symbol') if str(prop(s,'Reference')[2]).startswith('#PWR')],1):
 ref=f'#PWR{i:04d}';prop(inst,'Reference')[2]=Q(ref)
 for project in kids(one(inst,'instances'),'project'):
  for path in kids(project,'path'):one(path,'reference')[1]=Q(ref)

trim_tails(t)
for variant in [VARIANT]:
 base='ELENA_COP_'+variant+'_V02';tree=copy.deepcopy(t);title=one(tree,'title_block');one(title,'title')[1]=Q('ELENA COP-'+variant+' /SPE /vollständiger Stromlauf');one(title,'date')[1]=Q('2026-12-13');one(title,'rev')[1]=Q('COP-V02');title.append(['company',Q('Jörg Harzmann')]);title.append(['comment','1',Q('© 2026 Jörg Harzmann / LicenseRef-ELENA-NC-1.0')]);title.append(['comment','2',Q('Hardware-Prototyp / keine Austauschfreigabe')])
 for s in kids(tree,'symbol'):
  ref=str(prop(s,'Reference')[2])
  if ref in parts and parts[ref].get('off_board'):one(s,'on_board')[1]='no'
  if VARIANT=='E' and ref=='J30':one(s,'in_bom')[1]='no'
  for project in kids(one(s,'instances') or ['instances'],'project'):project[1]=Q(base)
 folder=H/'KiCad'/variant;folder.mkdir(exist_ok=True,parents=True);text=re.sub(r'("(?:\\.|[^"\\])*")|(\()',lambda m:m.group(1) if m.group(1) else '\n(',dump(tree));text='\n'.join(x.rstrip() for x in text.splitlines()).lstrip('\n')+'\n';(folder/(base+'.kicad_sch')).write_text(text,encoding='utf-8',newline='\n')
 pro=json.loads((R/'hardware/elena_sprechstelle_v01/KiCad/Hauptplatine/S_Hauptplatine_V01.kicad_pro').read_text());pro['meta']['filename']=base+'.kicad_pro';pro['board']['design_settings']['drc_exclusions']=[];(folder/(base+'.kicad_pro')).write_text(json.dumps(pro,ensure_ascii=False,indent=2),encoding='utf-8')
 ownlib=['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor']]
 for sym in kids(one(tree,'lib_symbols'),'symbol'):
  q=copy.deepcopy(sym);q[1]=Q(str(q[1]).split(':')[-1]);ownlib.append(q)
 # Both library names are embedded and mirrored locally for native parity/ERC.
 for name in ['NotrufV02','NotrufV03']:(folder/(name+'.kicad_sym')).write_text(dump(ownlib)+'\n',encoding='utf-8')
 (folder/'sym-lib-table').write_text('(sym_lib_table (version 7)'+''.join('(lib (name "'+name+'") (type "KiCad") (uri "${KIPRJMOD}/'+name+'.kicad_sym") (options "") (descr "ELENA COP qualified symbols"))' for name in ['NotrufV02','NotrufV03'])+')\n',encoding='utf-8')
 (folder/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "COP") (type "KiCad") (uri "${KIPRJMOD}/../COP.pretty") (options "") (descr "ELENA COP physical landpatterns")))\n',encoding='utf-8')
(E/('Pintypen_'+VARIANT+'.json')).write_text(json.dumps({'pins':audit,'physical_power_feeds':feeds},ensure_ascii=False,indent=2),encoding='utf-8');(E/('Geometrie_'+VARIANT+'.json')).write_bytes((v.STAGE/'report_geometry.json').read_bytes());print('Created two complete native COP circuit projects')
