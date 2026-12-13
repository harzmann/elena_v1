"""Release gate for native V02 PCB/schematic, exact netlist and A3 output.
©2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,sys,shutil,hashlib,collections,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP2');H=R/'hardware/elena_cop_v02';v=sys.argv[1]
d=json.loads((S/f'DRC_{v}.json').read_text());assert all(not d.get(x) for x in ['violations','unconnected_items','schematic_parity']),d
e=json.loads((S/f'ERC_{v}.json').read_text());assert all(not x.get('violations') for x in e['sheets'])
old=json.loads((R/f'hardware/elena_cop_v01/KiCad/{v}/ELENA_COP_{v}_V01.kicad_pro').read_text())
new=json.loads((S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pro').read_text())
for key in ['rules','rule_severities']:assert old['board']['design_settings'][key]==new['board']['design_settings'][key],key
assert not new['board']['design_settings']['drc_exclusions']
assert old['net_settings']==new['net_settings']
m=json.loads((S/f'engineering/Schaltungsmodell_{v}.json').read_text(encoding='utf-8'));parts={p['ref']:p for s in m['sheets'] for p in s['parts']};expected=collections.defaultdict(set);pins={}
for r,p in parts.items():
 for q in p['pins']:
  pins[r,q['num']]=q['net']
  if q['net']:expected[q['net']].add((r,q['num']))
tree=ET.parse(S/f'{v}.xml');comp={x.attrib['ref']:x for x in tree.findall('./components/comp')};assert set(parts)==set(comp)
for r,p in parts.items():assert p['value']==comp[r].findtext('value'),(r,p['value'],comp[r].findtext('value'))
actual={}
for n in tree.findall('./nets/net'):
 nodes={(x.attrib['ref'],x.attrib['pin']) for x in n.findall('node') if not x.attrib['ref'].startswith('#')}
 for pt in nodes:actual[pt]=nodes
for pt,net in pins.items():assert (actual.get(pt)==expected[net] if net else len(actual.get(pt,[]))<=1),(pt,net)
def copy(a,b):b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b)
for p in (S/f'KiCad/{v}').iterdir():
 if p.is_file() and p.suffix in ['.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_sym'] or p.is_file() and p.name in ['sym-lib-table','fp-lib-table']:copy(p,H/f'KiCad/{v}'/p.name)
shutil.copytree(S/'KiCad/COP.pretty',H/'KiCad/COP.pretty',dirs_exist_ok=True)
for name in [f'Bestueckung_{v}.json',f'Qualifiziertes_Modell_{v}.json',f'Padzuordnung_{v}.csv',f'PCB_Metriken_{v}.json']:
 copy(S/'engineering'/name,H/'engineering'/name)
for name in [f'DRC_{v}.json',f'ERC_{v}.json',f'{v}.xml']:copy(S/name,H/'Pruefberichte'/name)
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (H/f'KiCad/{v}').iterdir() if p.suffix in ['.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru']}
status={'variant':v,'revision':'V02','native_kicad':'9.0.2','drc_errors':0,'drc_warnings':0,'unconnected':0,'schematic_parity':0,'erc_errors':0,'erc_warnings':0,'parts':len(parts),'logical_pins_checked':len(pins),'exact_netlist_partition_mismatches':0,'rule_relaxations':False,'drc_exclusions':False,'hashes_sha256':hashes,'mechanical':'65x130 PCB;23.6mm nominal assembly;24mm limit; physical prototype and OEM fit not measured','validation_scope':'Electrical CAD checks and dimensional design, no functional/acoustic/EMC or elevator deployment approval'}
(H/'Pruefberichte'/f'STATUS_{v}.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(status)
