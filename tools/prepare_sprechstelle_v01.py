"""Derive BoTouch assembly and board-specific KiCad schematics from qualified S.

Original circuits and UUIDs are retained. The microphone is connected by a
six-wire harness; off-board components remain in the electrical assembly.
"""
from pathlib import Path
import json,copy,shutil,uuid
from qualify_erc_v03 import parse,dump,kids,one,prop,Q
R=Path(__file__).resolve().parents[1]
O=R/'hardware/elena_sprechstelle_v01'; K=O/'KiCad'; E=O/'engineering'
E.mkdir(parents=True,exist_ok=True)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'elena/sprechstelle/v01/'+s))
def effects(n=1.2):return ['effects',['font',['size',str(n),str(n)]]]
def at(x,y,a=0):return ['at',str(x),str(y),str(a)]
t=parse((R/'hardware/elena_v02/KiCad/S/S_Layout_V02.kicad_sch').read_text(encoding='utf-8'))
rootid=str(one(t,'uuid')[1]);lib=one(t,'lib_symbols')
one(t,'paper')[:]=['paper',Q('User'),'1189','1150']
title=one(t,'title_block');one(title,'title')[1]=Q('ELENA Sprechstelle / BoTouch / vollständiger Stromlauf')
one(title,'rev')[1]=Q('S-V01');one(title,'date')[1]=Q('2026-12-13')
one(title,'comment')[:]=['comment','1',Q('© 2026 Jörg Harzmann')]
model=json.loads((R/'hardware/elena_v02/engineering/source_model.json').read_text(encoding='utf-8'))['S']
parts={p['ref']:p for sh in model['sheets'] for p in sh['parts']}
updates={'U40':'LTC9111RDE#PBF','D300':'PESD3V3S1BA','D310':'L-53LYD / Ruf gelb','D311':'L-53LGD / Verbindung grün','J10':'JST-GH 4 / OLED Status'}
updates['U10']=parts['U10']['value'].replace('WROOM-1','WROOM-1U')
for s in kids(t,'symbol'):
 ref=str(prop(s,'Reference')[2])
 if ref in updates:prop(s,'Value')[2]=Q(updates[ref]);parts[ref]['value']=updates[ref]

new=[]
def add_symbol(ref,value,pins,x,y,right=False,kind='J'):
 name='S_'+ref;lid='NotrufS:'+name;h=len(pins)*2+4
 definition=['symbol',Q(lid),['pin_names',['offset','0.5']],['in_bom','yes'],['on_board','yes'],
  ['property',Q('Reference'),Q(ref[0]),at(0,h/2+3),effects()],
  ['property',Q('Value'),Q(value),at(0,-h/2-3),effects()]]
 body=['symbol',Q(name+'_0_1'),['rectangle',['start','-8',str(h/2)],['end','8',str(-h/2)],['stroke',['width','0.2'],['type','default']],['fill',['type','none']]]]
 if kind in ['LS','SW']:
  body=['symbol',Q(name+'_0_1')]
  def path(points):body.append(['polyline',['pts',*[['xy',str(a),str(b)] for a,b in points]],['stroke',['width','0.2'],['type','default']],['fill',['type','none']]])
  if kind=='LS':
   for yy in [-1,1]:path([(-8,yy),(-5,yy)])
   body.append(['rectangle',['start','-5','2'],['end','-3','-2'],['stroke',['width','0.2'],['type','default']],['fill',['type','none']]])
   path([(-3,2),(3,4),(3,-4),(-3,-2)])
  else:
   path([(-8,1),(-4,1),(-4,0)]);path([(-8,-1),(-6,-1),(-6,-5),(4,-5),(4,0)])
   for xx in [-4,4]:body.append(['circle',['center',str(xx),'0'],['radius','0.45'],['stroke',['width','0.2'],['type','default']],['fill',['type','none']]])
   path([(-4,0),(3,3)]);path([(-1,3),(-1,5)]);path([(-3,5),(1,5)])
 pp=['symbol',Q(name+'_1_1')];dx=11 if right else -11
 for i,(net,pn,typ) in enumerate(pins):
  yy=(len(pins)-1)-2*i
  pp.append(['pin',typ,'line',at(dx,yy,180 if right else 0),['length','3'],['name',Q(pn),effects(.9)],['number',Q(str(i+1)),effects(.9)]])
 definition.extend([body,pp]);lib.append(definition)
 sym=['symbol',['lib_id',Q(lid)],at(x,y),['unit','1'],['in_bom','yes'],['on_board','yes'],['dnp','no'],['uuid',uid(ref)],
  ['property',Q('Reference'),Q(ref),at(x,y-h/2-5),effects()],['property',Q('Value'),Q(value),at(x,y-h/2-2),effects(1)],
  ['property',Q('Footprint'),Q(''),at(x,y),['effects',['font',['size','1','1']],['hide','yes']]],
  ['instances',['project',Q('S_Hauptplatine_V01'),['path',Q('/'+rootid),['reference',Q(ref)],['unit','1']]]]]
 for i in range(len(pins)):sym.append(['pin',Q(str(i+1)),['uuid',uid(ref+'/pin/'+str(i+1))]])
 t.append(sym)
 p={'ref':ref,'value':value,'kind':kind,'source':'BoTouch assembly V01','status':'Entwicklungsstand','footprint':'',
  'pins':[{'num':str(i+1),'name':pn,'net':net} for i,(net,pn,typ) in enumerate(pins)]}
 new.append(p);parts[ref]=p
 return [(x+dx,y-((len(pins)-1)-2*i)) for i in range(len(pins))]
def wire(a,b,tag):t.append(['wire',['pts',['xy',str(a[0]),str(a[1])],['xy',str(b[0]),str(b[1])]],['stroke',['width','0'],['type','default']],['uuid',uid(tag)]])
def label(net,x,y,tag):
 typ='global_label' if net in ['GND','+3V3'] else 'label'
 q=[typ,Q(net),at(x,y),effects(1)]
 if typ=='global_label':q.insert(2,['shape','input'])
 q.append(['uuid',uid('label/'+tag)]);t.append(q)
def text(s,x,y,size=2):t.append(['text',Q(s),at(x,y),effects(size),['uuid',uid('text/'+s)]])
# The old drawing uses direct wires rather than labels at these connectors.
# Label their existing electrical endpoints; do not create isolated new nets.
for ref,nets in [('J10',['+3V3','GND','I2C_SDA','I2C_SCL']),('J30',['SPK_P','SPK_N']),('J31',['BTN_EXT','GND'])]:
 s=next(s for s in kids(t,'symbol') if prop(s,'Reference')[2]==ref)
 definition=next(x for x in kids(lib,'symbol') if x[1]==one(s,'lib_id')[1])
 pp=[p for section in kids(definition,'symbol') for p in kids(section,'pin')]
 pos=one(s,'at');assert pos[3]=='0'
 for pin,net in zip(pp,nets):
  if net in ['GND','+3V3']:continue
  a=one(pin,'at');label(net,float(pos[1])+float(a[1]),float(pos[2])-float(a[2]),'existing/'+ref+str(one(pin,'number')[1]))
text('S07 | Frontplatte, Kabelbaum und Mikrofon-Tochterplatine',220,875,3)
pins=[('+3V3','3V3','passive'),('GND','GND','passive'),('I2S_BCLK','BCLK','passive'),('GND','GND','passive'),('I2S_WS','WS','passive'),('I2S_RX','SD','passive')]
a=add_symbol('J40','JST-GH 6 / Hauptplatine',pins,90,925,True)
z=add_symbol('J41','JST-GH 6 / Mikrofonplatine',pins,190,925)
for i,((net,_,_),p,q) in enumerate(zip(pins,a,z)):
 wire(p,q,'harness'+str(i));label(net,140,p[1],'harness'+str(i))
text('W1: 50 mm / 6 × AWG28 / 1:1, JST-GH 1,25 mm, verriegelt',155,950,1.5)
text('U30, C300 und R300 sitzen auf der Mikrofonplatine; Mikrofon-Schallloch Ø0,5 mm.',210,958,1.5)
for ref,val,pp,x,y,kind,notes in [
 ('A1','Adafruit 326 / 128×32 OLED',[('GND','GND','power_in'),('+3V3','VIN','power_in'),('I2C_SDA','SDA','bidirectional'),('I2C_SCL','SCL','input')],310,925,'IC','J10→A1: 1→2, 2→1, 3→3, 4→4. GH4 auf STEMMA-QT SH4.'),
 ('LS1','VISATON K 50 WP / 8 Ω',[('SPK_P','+','passive'),('SPK_N','−','passive')],90,1010,'LS','J30: 1 SPK_P / 2 SPK_N. BTL-Ausgang: kein Anschluss an Masse!'),
 ('SW1','APEM AV09C703D240K / Notruf NO',[('BTN_EXT','NO','passive'),('GND','COM','passive')],310,1010,'SW','J31: 1 BTN_EXT / 2 GND. Potentialfreier Schließer, 3,3-V-Logik.')]:
 anchors=add_symbol(ref,val,pp,x,y,False,kind)
 for i,((net,_,_),p) in enumerate(zip(pp,anchors)):
  end=(p[0]-15,p[1]);wire(end,p,ref+'wire'+str(i));label(net,*end,ref+str(i))
 text(notes,x, y+20,1.3)
text('D310: Ruf gelb | D311: Sprechverbindung grün | Gehäuse / Schirm: CHASSIS, getrennt von Sekundär-GND.',240,1060,1.5)
text('BOPLA BTK 5.0-9005 FP Set 78010505.S2 | Notruftaster und kleines Statusdisplay gemäß Schema.',240,1070,1.5)
text('© 2026 Jörg Harzmann | kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung.',240,1080,1.5)
model['sheets'].append({'id':'S07','title':'Frontplatte und Mikrofon-Kabelbaum','parts':new})
paths={str(prop(s,'Reference')[2]):[rootid,str(one(s,'uuid')[1])] for s in kids(t,'symbol') if str(prop(s,'Reference')[2]) in parts}
for board,base in [('Hauptplatine','S_Hauptplatine_V01'),('Mikrofon','S_Mikrofon_V01')]:
 folder=K/board;folder.mkdir(parents=True,exist_ok=True);tree=copy.deepcopy(t)
 for sym in kids(tree,'symbol'):
  ref=str(prop(sym,'Reference')[2]);on=(ref not in ['U30','C300','R300','J41','A1','LS1','SW1']) if board=='Hauptplatine' else ref in ['U30','C300','R300','J41']
  one(sym,'on_board')[1]='yes' if on else 'no'
  for project in kids(one(sym,'instances') or ['instances'],'project'):project[1]=Q(base)
 (folder/(base+'.kicad_sch')).write_text(dump(tree)+'\n',encoding='utf-8')
 pro=json.loads((R/'hardware/elena_v02/KiCad/S/S_Layout_V02.kicad_pro').read_text(encoding='utf-8'))
 pro['meta']['filename']=base+'.kicad_pro'
 pro.setdefault('board',{}).setdefault('design_settings',{})['drc_exclusions']=[]
 (folder/(base+'.kicad_pro')).write_text(json.dumps(pro,ensure_ascii=False,indent=2),encoding='utf-8')
 shutil.copyfile(R/'hardware/elena_v02/KiCad/S/NotrufV03.kicad_sym',folder/'NotrufV03.kicad_sym')
 ownlib=['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor']]
 for definition in kids(lib,'symbol'):
  if str(definition[1]).startswith('NotrufS:'):
   d=copy.deepcopy(definition);d[1]=Q(str(d[1]).split(':')[-1]);ownlib.append(d)
 (folder/'NotrufS.kicad_sym').write_text(dump(ownlib)+'\n',encoding='utf-8')
 (folder/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "NotrufV03") (type "KiCad") (uri "${KIPRJMOD}/NotrufV03.kicad_sym") (options "") (descr "Original ELENA symbols")) (lib (name "NotrufS") (type "KiCad") (uri "${KIPRJMOD}/NotrufS.kicad_sym") (options "") (descr "BoTouch assembly symbols")))\n',encoding='utf-8')
 (folder/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "NotrufS") (type "KiCad") (uri "${KIPRJMOD}/../NotrufS.pretty") (options "") (descr "ELENA BoTouch landpatterns")))\n',encoding='utf-8')
(E/'Schaltungsmodell.json').write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf-8')
(E/'Symbolpfade.json').write_text(json.dumps(paths,indent=2),encoding='utf-8')
print('Created complete 119-part BoTouch assembly and two board-specific schematics')
