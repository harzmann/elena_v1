"""Selected copper-filled B/L5 microvia escapes; HDI1+4+1, no DRC exclusions."""
from pathlib import Path
import pcbnew as k,json
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};targets=[('U700','3'),('U700','21'),('U10','4'),('U20','15'),('U40','3'),('R202','1'),('U20','31'),('U700','7'),('R410','1'),('U20','37'),('R203','1')];records=json.loads((S/'engineering/HDI_Escapes.json').read_text()) if (S/'engineering/HDI_Escapes.json').exists() else []
for ref,pin in targets:
 pp=next(q for q in fs[ref].Pads() if q.GetNumber()==pin)
 if any(v.GetViaType()==k.VIATYPE_MICROVIA and v.GetPosition()==pp.GetPosition() for v in b.GetTracks() if isinstance(v,k.PCB_VIA)):continue
 a,z=(k.F_Cu,k.In1_Cu) if fs[ref].GetLayer()==k.F_Cu else (k.In4_Cu,k.B_Cu)
 v=k.PCB_VIA(b);v.SetPosition(pp.GetPosition());v.SetViaType(k.VIATYPE_MICROVIA);v.SetLayerPair(a,z);v.SetDrill(k.FromMM(.1));v.SetWidth(a,k.FromMM(.25));v.SetWidth(z,k.FromMM(.25));v.SetNet(pp.GetNet());b.Add(v);records.append({'ref':ref,'pin':pin,'net':pp.GetNetname(),'x':pp.GetPosition().x/1e6,'y':pp.GetPosition().y/1e6,'layers':[b.GetLayerName(a),b.GetLayerName(z)],'land_mm':.25,'laser_drill_mm':.1,'finish':'copper-filled and capped, IPC4761 typeVII'})
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);(S/'engineering/HDI_Escapes.json').write_text(json.dumps(records,indent=2));print('Added',len(records),'defined HDI microvia escapes')
