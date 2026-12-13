"""Inventory every real PCB via / small PTH thermal land for the fabrication process."""
from pathlib import Path
import pcbnew as k,csv,json,hashlib,collections
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';b=k.LoadBoard(str(p));rows=[]
for t in b.GetTracks():
 if not isinstance(t,k.PCB_VIA):continue
 typ='Laser microvia, copper-filled/capped' if t.GetViaType()==k.VIATYPE_MICROVIA else 'Buried core via, resin-filled/capped' if t.GetViaType()==k.VIATYPE_BLIND_BURIED else 'Through PCB via, resin-filled/capped'
 ll=[l for l in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu] if t.IsOnLayer(l)];rows.append(['PCB',t.m_Uuid.AsString(),typ,t.GetNetname(),t.GetPosition().x/1e6,t.GetPosition().y/1e6,t.GetDrill()/1e6,max(t.GetWidth(l) for l in ll)/1e6,b.GetLayerName(ll[0])+'--'+b.GetLayerName(ll[-1])])
for f in b.GetFootprints():
 for q in f.Pads():
  if q.GetAttribute()==k.PAD_ATTRIB_PTH and 0<q.GetDrillSize().x<=k.FromMM(.3):rows.append([f.GetReference(),q.GetNumber(),'Footprint VIP / thermal via, resin-filled/capped',q.GetNetname(),q.GetPosition().x/1e6,q.GetPosition().y/1e6,q.GetDrillSize().x/1e6,q.GetSize().x/1e6,'F.Cu--B.Cu'])
with (S/'engineering/VIP_HDI_Bohrplan.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Ref','Pin/UUID','Prozess IPC4761VII','Netz','X_mm','Y_mm','Bohrung_mm','Land_mm','Lagen']);w.writerows(rows)
metrics={'pcb_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'footprints':len(list(b.GetFootprints())),'tracks':sum(not isinstance(t,k.PCB_VIA) for t in b.GetTracks()),'via_process_counts':dict(collections.Counter(r[2] for r in rows)),'special_holes':len(rows),'unique_board_uuids':True}
a=[x.m_Uuid.AsString() for f in b.GetFootprints() for x in [f,*list(f.Pads()),*list(f.GraphicalItems())]]+[x.m_Uuid.AsString() for x in b.GetTracks()];assert len(a)==len(set(a))
(S/'engineering/PCB_Metriken.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2));print(metrics)

# Export only actual final HDI vias; trial escape records are not manufacturing evidence.
for typ,name in [(k.VIATYPE_MICROVIA,'HDI_Escapes.json'),(k.VIATYPE_BLIND_BURIED,'HDI_Core_Transitions.json')]:
 data=[]
 for t in b.GetTracks():
  if not isinstance(t,k.PCB_VIA) or t.GetViaType()!=typ:continue
  pt=t.GetPosition();ll=[l for l in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu] if t.IsOnLayer(l)];matched=[{'ref':f.GetReference(),'pin':p.GetNumber(),'side':b.GetLayerName(f.GetLayer())} for f in b.GetFootprints() for p in f.Pads() if p.GetNumber() and p.GetNetCode()==t.GetNetCode() and p.GetPosition()==pt]
  if typ==k.VIATYPE_MICROVIA:assert matched and any(t.IsOnLayer(k.F_Cu if m['side']=='F.Cu' else k.B_Cu) for m in matched)
  data.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'x':pt.x/1e6,'y':pt.y/1e6,'layers':[b.GetLayerName(ll[0]),b.GetLayerName(ll[-1])],'land_mm':max(t.GetWidth(l) for l in ll)/1e6,'drill_mm':t.GetDrill()/1e6,'component_pads':matched,'process':'IPC4761typeVII filled/capped'})
 (S/'engineering'/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
