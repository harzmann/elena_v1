"""Verify native hashes, viewer/native placement equality and final A3 layout hashes.
©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import json,hashlib,sys
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];H=R/'hardware/elena_cop_v02';O=R/'output/elena_cop_v02';results=[]
for v in ['E','XE']:
 status=json.loads((H/f'Pruefberichte/STATUS_{v}.json').read_text(encoding='utf-8'))
 for name,sha in status['hashes_sha256'].items():assert hashlib.sha256((H/f'KiCad/{v}'/name).read_bytes()).hexdigest()==sha,name
 native=json.loads((H/f'engineering/Bestueckung_{v}.json').read_text(encoding='utf-8'))
 html=(O/f'ELENA_COP_{v}_Interaktiv.html').read_text(encoding='utf-8');embedded=json.loads(html.split('const PARTS=',1)[1].split(';const LOGO=',1)[0])
 assert {p['ref']:p for p in native}=={p['ref']:p for p in embedded},'Viewer placement differs from native PCB'
 parts={p['ref']:p for p in native};assert parts['J100']['side']=='B' and parts['J100']['angle']==90
 assert parts['C706']['footprint'].endswith('6.3x5.8_VIP1')
 if v=='E':
  for ref,pos in [('MIC1',[32.5,123]),('D980',[22.5,113]),('D981',[42.5,113])]:assert parts[ref]['origin']==pos and parts[ref]['side']=='F',ref
  assert not {'J700','J900','J910'} & parts.keys()
 metrics=json.loads((H/f'engineering/PCB_Metriken_{v}.json').read_text(encoding='utf-8'));assert metrics['board_mm']==[65,130,1.2] and metrics['cover_nominal_depth_mm']==23.6
 sha=status['hashes_sha256'][f'ELENA_COP_{v}_V02.kicad_pcb'];doc=f.open(O/f'PDF/ELENA_COP_{v}_Layout_A3_V02.pdf');assert len(doc)==13 and sha in ''.join(doc[-1].get_text().split())
 results.append({'variant':v,'native_hashes':True,'native_viewer_placement_equal':True,'a3_layout_native_hash_equal':True,'pcb_mm':metrics['board_mm'],'assembly_nominal_mm':[65,130,23.6],'maximum_target_mm':[65,130,24]})
(O/'Freigabe_CAD_V02.json').write_text(json.dumps({'scope':'CAD consistency only; no physical deployment approval','results':results},indent=2)+'\n',encoding='utf-8');print(results)
