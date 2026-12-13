"""Release foreign routing that conflicts with the qualified microvia lands."""
from pathlib import Path
import pcbnew as k,json
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));j=json.loads((S/'DRC_routed.json').read_text());ids={i['uuid'] for d in j['violations'] if d['type'] in ['clearance','tracks_crossing','shorting_items'] and any('Micro Via' in i['description'] for i in d['items']) for i in d['items'] if i['description'].startswith('Track ')};ts=[t for t in b.GetTracks() if t.m_Uuid.AsString() in ids];facts=[{'uuid':t.m_Uuid.AsString(),'net':t.GetNetname()} for t in ts]
for t in ts:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);(S/'Microvia_release.json').write_text(json.dumps(facts,indent=2));print('Released',len(ts),'segments around microvia capture lands')
