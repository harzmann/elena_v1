"""Exact native netlist comparison for the COP electrical model."""
from pathlib import Path
import xml.etree.ElementTree as ET,json,collections
R=Path(__file__).resolve().parents[1];T=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP');m=json.loads((R/'hardware/elena_cop_v01/engineering/Schaltungsmodell.json').read_text(encoding='utf-8'));ex=collections.defaultdict(set);pins={};pp={p['ref']:p for s in m['sheets'] for p in s['parts']}
for r,p in pp.items():
 for q in p['pins']:
  pins[r,q['num']]=q['net']
  if q['net']:ex[q['net']].add((r,q['num']))
a={};tree=ET.parse(T/'E.xml');comp={x.attrib['ref']:x for x in tree.findall('./components/comp')};assert set(pp)==set(comp)
for r,p in pp.items():assert p['value']==comp[r].findtext('value'),(r,p['value'],comp[r].findtext('value'))
for n in tree.findall('./nets/net'):
 nodes={(x.attrib['ref'],x.attrib['pin']) for x in n.findall('node') if not x.attrib['ref'].startswith('#')}
 for pt in nodes:a[pt]=nodes
bad=[]
for pt,want in pins.items():
 if want:
  if a.get(pt)!=ex[want]:bad.append((pt,want,a.get(pt),ex[want]))
 elif len(a.get(pt,[]))>1:bad.append((pt,'NC',a[pt]))
print('Parts',len(pp),'pins',len(pins),'net-pin mismatches',len(bad));assert not bad,str(bad[:5])
(R/'hardware/elena_cop_v01/engineering/Netzabgleich.json').write_text(json.dumps({'parts':len(pp),'pins_checked':len(pins),'mismatches':0,'basis':'Native KiCad XML exact connected-pin sets versus own electrical model'},indent=2),encoding='utf-8')
