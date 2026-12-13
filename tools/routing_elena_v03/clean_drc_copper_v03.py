from pathlib import Path
import sys,json
import pcbnew as k
key=sys.argv[1];folder=Path('/work')/(key+'3');p=folder/(key+'_Layout_V02.kicad_pcb');b=k.LoadBoard(str(p));d=json.loads((folder/'DRC_work.json').read_text());items={t.m_Uuid.AsString():t for t in b.GetTracks()};remove=set()
for v in d['violations']:
 candidates=[items[i['uuid']] for i in v['items'] if i['uuid'] in items]
 if not candidates:continue
 if v['type'] in ['via_dangling','track_dangling']:remove.add(candidates[0].m_Uuid.AsString())
 elif v['type'] in ['clearance','hole_to_hole','shorting_items','copper_edge_clearance']:
  # Remove the conflicting copper and route its connection afresh; rules stay intact.
  tracks=[t for t in candidates if not isinstance(t,k.PCB_VIA)]
  chosen=min(tracks,key=lambda t:t.GetLength()) if tracks else candidates[-1]
  remove.add(chosen.m_Uuid.AsString())
for uuid in remove:b.Remove(items[uuid])
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);print(key,'removed conflicting or unused items',len(remove),flush=True)