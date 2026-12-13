"""Remove only native-DRC identified conflicting track/via copper before rerouting."""
from pathlib import Path
import json,sys,collections
import pcbnew as k
S=Path('/work/COP2');v=sys.argv[1];p=S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));d=json.loads((S/f'DRC_{v}.json').read_text());tracks={t.m_Uuid.AsString():t for t in b.GetTracks()};ids=set();facts=[]
types={'shorting_items','clearance','hole_clearance','hole_to_hole','solder_mask_bridge'}
for issue in d['violations']:
 if issue['type'] not in types:continue
 found=[i['uuid'] for i in issue['items'] if i['uuid'] in tracks]
 nonmicro=[ident for ident in found if not isinstance(tracks[ident],k.PCB_VIA) or tracks[ident].GetViaType()!=k.VIATYPE_MICROVIA]
 if nonmicro:found=nonmicro
 if not found:print('HARD',issue['type'],[(i['description'],i['pos']) for i in issue['items']],flush=True)
 for ident in found:ids.add(ident)
for ident in ids:
 t=tracks[ident];facts.append({'uuid':ident,'net':t.GetNetname(),'type':'via' if isinstance(t,k.PCB_VIA) else 'track'});b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
log=S/f'engineering/Copper_Repair_{v}.json';old=json.loads(log.read_text()) if log.exists() else [];log.write_text(json.dumps(old+[facts],indent=2)+'\n');print('Removed',len(facts),'native-confirmed conflicting copper items',collections.Counter(f['net'] for f in facts))
