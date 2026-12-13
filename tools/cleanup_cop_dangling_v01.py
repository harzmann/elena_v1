"""Remove only native-confirmed dangling copper; keep every functional branch."""
from pathlib import Path
import pcbnew as k,json
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));j=json.loads((S/'DRC_routed.json').read_text());ids={i['uuid'] for d in j['violations'] if d['type'] in ['via_dangling','track_dangling'] for i in d['items']};ts=[t for t in b.GetTracks() if t.m_Uuid.AsString() in ids];facts=[{'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'type':'via' if isinstance(t,k.PCB_VIA) else 'track'} for t in ts]
for t in ts:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);out=S/'Dangling_cleanup.json';old=json.loads(out.read_text()) if out.exists() else [];out.write_text(json.dumps(old+[facts],indent=2));print('Removed',len(ts),'native-confirmed dangling items')
