"""Attach qualified padmaps and genuine board fabrication constraints."""
from pathlib import Path
import json
from qualify_erc_v03 import parse,dump,kids,one,prop,Q
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\S_BoTouch')
m=json.loads((S/'engineering/Qualifiziertes_Modell.json').read_text(encoding='utf-8'));pd={p['ref']:p for sh in m['sheets'] for p in sh['parts']}
for board,base in [('Hauptplatine','S_Hauptplatine_V01'),('Mikrofon','S_Mikrofon_V01')]:
 folder=S/'KiCad'/board;p=folder/(base+'.kicad_sch');t=parse(p.read_text(encoding='utf-8'))
 for s in kids(t,'symbol'):
  r=str(prop(s,'Reference')[2])
  if r in pd:prop(s,'Footprint')[2]=Q(pd[r].get('footprint',''))
 p.write_text(dump(t)+'\n',encoding='utf-8')
 pro=json.loads((folder/(base+'.kicad_pro')).read_text(encoding='utf-8'))
 pro.setdefault('schematic',{})['connection_grid_size']=39.37007874015748
 pro['board']['design_settings']['rules']={'min_clearance':.15,'min_track_width':.15,'min_copper_edge_clearance':.5,'min_hole_clearance':.2 if board=='Mikrofon' else .25,'min_hole_to_hole':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_via_annular_width':.15,'min_silk_clearance':.15,'min_text_height':.8,'min_text_thickness':.1}
 default={'name':'Default','clearance':.2,'track_width':.2,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.2,'diff_pair_gap':.2}
 pro['net_settings']={'meta':{'version':4},'classes':[default,dict(default,name='Power',track_width=.6,clearance=.25)],'netclass_patterns':[{'netclass':'Power','pattern':n} for n in ['+5V','/PD_OUT','/PD_RECT','/PD_FILT','/PD_VIN']]}
 (folder/(base+'.kicad_pro')).write_text(json.dumps(pro,ensure_ascii=False,indent=2),encoding='utf-8')
 # Isolation is a real board-domain clearance, not a graphics annotation.
 dru='(version 1)\n'
 if board=='Hauptplatine':dru+='(rule "Isolated PD domain" (condition "A.NetName == \'PD_GND\' && (B.NetName == \'GND\' || B.NetName == \'+5V\' || B.NetName == \'+3V3\')") (constraint clearance (min 3mm)))\n'
 (folder/(base+'.kicad_dru')).write_text(dru,encoding='utf-8')
print('Qualified S schematic footprints and separate real fabrication rules')
