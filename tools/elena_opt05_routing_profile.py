"""Explicit four-layer fabrication and native-rule router input for OPT05.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
0.30/0.45-mm via target is the user's JLCPCB process selection, not an ERC waiver.
Isolation, electrical clearance and hole-to-copper limits are retained.
"""
from pathlib import Path
import json,sys,copy,re
sys.path.insert(0,'/work/tools')
from qualify_erc_v03 import parse,kids,one,Q
from elena_opt05_eco import write
S=Path('/work/OPT5');v=sys.argv[1];p=next((S/v).glob('*.kicad_pcb'));t=parse(p.read_text());pr=json.loads(p.with_suffix('.kicad_pro').read_text())
for q in pr['net_settings']['classes']:
 q['via_drill']=.3;q['via_diameter']=.45 if q['name']=='Default' else .6
pr['board']['design_settings']['rules']['min_via_diameter']=.45
# A through-via-specific annular rule implements the specified 0.075-mm ring.
dru=p.with_suffix('.kicad_dru');s=dru.read_text()
if 'OPT05 JLC 0.30 0.45 through via' not in s:s+='\n(rule "OPT05 JLC 0.30 0.45 through via" (condition "A.Via_Type == \'Through\'") (constraint annular_width (min 0.075mm)) (constraint via_diameter (min 0.45mm)) (constraint hole_size (min 0.3mm)))\n'
dru.write_text(s)
one(t,'paper')[:]=['paper',Q('A3')]
tb=one(t,'title_block')
for q in kids(tb,'comment'):
 if q[1]=='2':q[2]=Q('4L / mechanische Vias >=0.30mm / OPT-05 Entwicklungsrevision')
setup=one(t,'setup');old=one(setup,'stackup');thickness=float(one(one(t,'general'),'thickness')[1]);skin=.18 if v in ['E','XE'] else .20;core=thickness-.126-2*skin
def layer(name,typ,thick,material=None):
 a=['layer',Q(name),['type',Q(typ)],['thickness',str(round(thick,4))]]
 if material:a += [['material',Q(material)],['epsilon_r','4.5'],['loss_tangent','0.02']]
 return a
new=['stackup',layer('F.Mask','Top Solder Mask',.01),layer('F.Cu','copper',.035),layer('dielectric 1','prepreg',skin,'FR4'),layer('In1.Cu','copper',.018),layer('dielectric 2','core',core,'FR4'),layer('In2.Cu','copper',.018),layer('dielectric 3','prepreg',skin,'FR4'),layer('B.Cu','copper',.035),layer('B.Mask','Bottom Solder Mask',.01),['copper_finish',Q('ENIG')],['dielectric_constraints','no']]
if old is None:setup.append(new)
else:setup[setup.index(old)]=new
write(p,t);p.with_suffix('.kicad_pro').write_text(json.dumps(pr,ensure_ascii=False,indent=2)+'\n')
dsn=p.with_suffix('.dsn');d=dsn.read_text()
# Preserve every exported via padstack and retained via instance unchanged.
# Native classes above already select 450/300 for new Default signal vias.
# Rewriting all 600/300 references would shrink existing thermal-via obstacles.
assert '450:300_um' in d, 'Native Default signal-via definition missing'
dsn.write_text(d)
# The DSN exporter maps mechanical holes to no-net obstacles. Preserve their
# mechanical hole clearance rather than imposing electrical domain separation.
router=s.replace('.intersectsCourtyard(','.memberOfFootprint(')
router=router.replace('(condition "','(condition "A.NetName != \'\' && B.NetName != \'\' && (').replace('") (constraint',')") (constraint')
if v=='Z':
 # The external translator does not implement courtyard membership for tracks.
 # Additional low-voltage pad margin prevents smaller router clearances at U40.
 # HV nets retain their larger limits; native rules are unchanged.
 router+='\n(rule "OPT05 U40 low-voltage pad margin" (condition "A.NetClass != \'PSE_55V\' && B.NetClass != \'PSE_55V\' && B.memberOfFootprint(\'U40\')") (constraint clearance (min 0.25mm)))\n'
(p.parent/'Routing.kicad_dru').write_text(router)
(p.parent/'OPT05_Routing_Profile.json').write_text(json.dumps(dict(layers=4,signal_via=[.3,.45],power_via=[.3,.6],annular_ring_signal_mm=.075,through_via_rule_reason='Explicit user-selected JLCPCB process; preferred 0.075-mm annulus',native_cop_isolation_clearance_mm=3,native_rules_excluded=False,stackup=dict(thickness_mm=thickness,outer_copper_mm=.035,inner_copper_mm=.018,outer_dielectric_mm=skin,core_mm=round(core,4),status='Nominal engineering reference; order standard FR-4 at nominal overall thickness, no bespoke laminate or individual process approval'),router_input='DSN + project + translated native DRU + native PCB, all explicitly passed'),ensure_ascii=False,indent=2)+'\n')
print(v,'explicit native-rule four-layer routing profile, 0.30/0.45-mm signal vias',flush=True)
