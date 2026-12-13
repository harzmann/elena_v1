from pathlib import Path
import pcbnew as k,json
S=Path('/work/COP');p=S/'KiCad/E/ELENA_COP_E_V01.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};records=json.loads((S/'engineering/HDI_Escapes.json').read_text())
for rec in records:
 pp=next(q for q in fs[rec['ref']].Pads() if q.GetNumber()==rec['pin']);v=next(v for v in b.GetTracks() if isinstance(v,k.PCB_VIA) and v.GetViaType()==k.VIATYPE_MICROVIA and v.GetPosition()==pp.GetPosition());a,z=(k.F_Cu,k.In1_Cu) if fs[rec['ref']].GetLayer()==k.F_Cu else (k.In4_Cu,k.B_Cu);v.SetLayerPair(a,z);v.SetWidth(a,k.FromMM(.25));v.SetWidth(z,k.FromMM(.25));assert v.IsOnLayer(fs[rec['ref']].GetLayer());rec['layers']=[b.GetLayerName(a),b.GetLayerName(z)];print(rec['ref'],rec['pin'],rec['layers'])
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);(S/'engineering/HDI_Escapes.json').write_text(json.dumps(records,indent=2))
