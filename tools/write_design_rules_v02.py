"""Keep electrical rules independent of pcbnew's project-file rewriting."""
from pathlib import Path
import json,csv
S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02')
m=json.loads((S/'qualified_model.json').read_text(encoding='utf-8'));all_rules={}
for b in ['Z','I','M']:
    canonical={}
    with (S/'Pinabgleich_V03.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f,delimiter=';'):
            if r['Board']==b and r['Sollnetz']!='NC':
                n=r['KiCad-Netz'];canonical[r['Sollnetz']]=n.replace('/','{slash}') if n.startswith(('Net-(','unconnected-')) else n
    base={'name':'Default','priority':2147483647,'clearance':.2,'track_width':.2,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.3,'diff_pair_gap':.15,'diff_pair_via_gap':.25,'pcb_color':'rgba(0, 0, 0, 0.000)'}
    classes=[base];patterns=[]
    groups=[('DO_05A',.8,.25,[p['net'] for sh in m[b]['sheets'] for q in sh['parts'] for p in q['pins'] if p['net'] and p['net'].startswith('DO') and p['net'].endswith(('_VIN','_VF','_VS','_OUT'))]),('RAIL_4A',2,.3,['RAIL5','RAIL12','RAIL24','EXT5','EXT12','EXT24','VIN24','V24_F','V24_PROT','GND_IN']),('POWER_3A',1.5,.25,['+5V']),('POWER_2A',1,.25,['VBAT','MODEM_SW']),('LOGIC_1A',.6,.2,['+3V3','F_3V3','F_5V','Z3_SW']),('PSE_55V',.6,.25,['+55V_PSE','PSE55_IN','PSE_P1','PSE_P2','PSE_D1','PSE_D2','SPE1_A','SPE1_B','SPE2_A','SPE2_B','PSE_GND'])]
    for priority,(name,width,gap,logical) in enumerate(groups):
        dia,drill=(1.6,.8) if width>=1.5 else (1,.5) if width>=.8 else (.8,.4) if width>=.6 else (.6,.3)
        classes.append(dict(base,name=name,priority=priority,track_width=width,clearance=gap,via_diameter=dia,via_drill=drill))
        for net in sorted(set(logical)):
            if net in canonical:patterns.append({'netclass':name,'pattern':canonical[net]})
    all_rules[b]={'classes':classes,'netclass_patterns':patterns,'meta':{'version':4}}
    p=S/b/(b+'_Layout_V02.kicad_pro');d=json.loads(p.read_text());d['net_settings']=all_rules[b];d.setdefault('schematic',{})['connection_grid_size']=1000/25.4;p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
(S/'design_rules_v02.json').write_text(json.dumps(all_rules,ensure_ascii=False,indent=2),encoding='utf-8')
print('Immutable current/clearance/via rules recorded for all three projects')
