"""Attach qualified landpatterns to copies of V03 schematics, preserving wiring."""
from pathlib import Path
import json,shutil,csv,hashlib
from qualify_erc_v03 import parse,dump,kids,one,prop,Q

ROOT=Path(__file__).resolve().parents[1]
S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02')
m=json.loads((S/'qualified_model.json').read_text(encoding='utf-8'));paths={}
for b in ['Z','I','M']:
    dest=S/b;dest.mkdir(exist_ok=True)
    source=ROOT/'output/schaltplaene_erc_v03/KiCad'/b/(b+'_Stromlauf_V03.kicad_sch')
    tree=parse(source.read_text(encoding='utf-8'));rootid=str(one(tree,'uuid')[1]);pd={p['ref']:p for sh in m[b]['sheets'] for p in sh['parts']}
    paths[b]={}
    for sym in kids(tree,'symbol'):
        ref=prop(sym,'Reference')[2]
        if ref not in pd:continue
        if b=='Z' and ref=='A2':
            one(sym,'on_board')[1]='no';continue
        p=pd[ref];prop(sym,'Footprint')[2]=Q(p['footprint']);paths[b][ref]=[rootid,str(one(sym,'uuid')[1])]
        libid=str(one(sym,'lib_id')[1]);libname=libid.split(':')[-1]
        for definition in kids(one(tree,'lib_symbols'),'symbol'):
            if definition[1]==libid:
                fp=prop(definition,'Footprint')
                if fp:fp[2]=Q(p['footprint'])
    title=one(tree,'title_block');one(title,'rev')[1]=Q('V02-PCB');one(title,'date')[1]=Q('2026-12-13')
    (dest/(b+'_Layout_V02.kicad_sch')).write_text(dump(tree)+'\n',encoding='utf-8')
    shutil.copy2(source.parent/'NotrufV03.kicad_sym',dest/'NotrufV03.kicad_sym')
    (dest/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "NotrufV03") (type "KiCad") (uri "${KIPRJMOD}/NotrufV03.kicad_sym") (options "") (descr "V03 source symbols")))\n',encoding='utf-8')
    (dest/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "NotrufV02") (type "KiCad") (uri "${KIPRJMOD}/../NotrufV02.pretty") (options "") (descr "Local qualified landpatterns and documented pad aliases")))\n',encoding='utf-8')
    rules={'min_clearance':.15,'min_track_width':.15,'min_copper_edge_clearance':.5,'min_hole_clearance':.25,'min_hole_to_hole':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_via_annular_width':.15,'min_courtyard_clearance':.25,'min_silk_clearance':.15,'min_text_height':.7,'min_text_thickness':.1}
    default={'name':'Default','clearance':.2,'track_width':.2,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.2,'diff_pair_gap':.2,'diff_pair_via_gap':.25,'pcb_color':'rgba(0, 0, 0, 0.000)'}
    classes=[default];patterns=[]
    canonical={}
    with (S/'Pinabgleich_V03.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f,delimiter=';'):
            if r['Board']==b and r['Sollnetz']!='NC':canonical[r['Sollnetz']]=r['KiCad-Netz']
    for name,width,clearance,logical in [
        ('PWR_DO_05A',.8,.25,[p['net'] for sh in m[b]['sheets'] for q in sh['parts'] for p in q['pins'] if p['net'] and p['net'].startswith('DO') and p['net'].endswith(('_VIN','_VF','_VS','_OUT'))]),
        ('PWR_RAIL_4A',2,.3,['RAIL5','RAIL12','RAIL24','EXT5','EXT12','EXT24']),
        ('PWR_2A',1,.25,['VBAT','MODEM_SW','VIN24','V24_F','V24_PROT','+5V']),
        ('PSE_55V',.6,.5,['+55V_PSE','PSE55_IN','PSE_P1','PSE_P2','PSE_D1','PSE_D2','SPE1_A','SPE1_B','SPE2_A','SPE2_B'])]:
        cls=dict(default,name=name,track_width=width,clearance=clearance);classes.append(cls)
        for net in sorted(set(logical)):
            if net in canonical:patterns.append({'netclass':name,'pattern':canonical[net]})
    pro={'meta':{'filename':b+'_Layout_V02.kicad_pro','version':1},'schematic':{'connection_grid_size':39.37007874015748},'board':{'design_settings':{'rules':rules,'drc_exclusions':[]}},'net_settings':{'classes':classes,'netclass_patterns':patterns,'meta':{'version':4}}}
    (dest/(b+'_Layout_V02.kicad_pro')).write_text(json.dumps(pro,ensure_ascii=False,indent=2),encoding='utf-8')
    # Independent isolation and voltage-net rules, in addition to global defaults.
    custom='(version 1)\n(rule "PSE voltage separation" (condition "A.NetClass == \'PSE_55V\'") (constraint clearance (min 0.5mm)))\n' if b=='Z' else '(version 1)\n'
    if b=='I':custom+='(rule "Host versus field" (condition "(A.NetName == \'GND\' || A.NetName == \'+3V3\') && B.NetName == \'F_GND\'") (constraint clearance (min 3mm)))\n'
    (dest/(b+'_Layout_V02.kicad_dru')).write_text(custom,encoding='utf-8')
(S/'schematic_paths.json').write_text(json.dumps(paths,indent=2),encoding='utf-8')
print('Prepared three matching KiCad projects with source schematics and local footprint table')
