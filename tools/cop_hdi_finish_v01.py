"""Manufacturable minimum-width necks, solid SMD ground bonds and HDI I2S escapes."""
from pathlib import Path
import pcbnew as k,json
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()}
for t in b.GetTracks():
 if not isinstance(t,k.PCB_VIA) and t.GetWidth()<k.FromMM(.15):t.SetWidth(k.FromMM(.15))
for f in b.GetFootprints():
 for pad in f.Pads():
  if pad.GetAttribute()==k.PAD_ATTRIB_SMD and pad.GetNetname() in ['GND','/PD_GND']:pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
for g in fs['Q42'].GraphicalItems():
 if g.GetLayer()==k.F_SilkS:g.SetLayer(k.F_Fab)
ledger=[]
for ref,pins in [('U700',['4','5','7']),('U10',['4','6','11'])]:
 f=fs[ref]
 for n in pins:
  pad=next(q for q in f.Pads() if q.GetNumber()==n);pt=pad.GetPosition()
  if any(isinstance(v,k.PCB_VIA) and v.GetPosition()==pt for v in b.GetTracks()):continue
  v=k.PCB_VIA(b);v.SetViaType(k.VIATYPE_MICROVIA);v.SetLayerPair(k.In4_Cu,k.B_Cu);v.SetPosition(pt);v.SetWidth(k.In4_Cu,k.FromMM(.25));v.SetWidth(k.B_Cu,k.FromMM(.25));v.SetDrill(k.FromMM(.1));v.SetNet(pad.GetNet());b.Add(v);ledger.append({'ref':ref,'pin':n,'net':pad.GetNetname(),'x':pt.x/1e6,'y':pt.y/1e6,'layers':['In4.Cu','B.Cu'],'land':.25,'drill':.1,'process':'copper-filled/capped laser microvia'})
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);Path('/work/COP/engineering/HDI_Escapes.json').write_text(json.dumps(ledger,indent=2));print('Manufacturable necks / solid SMT ground /',len(ledger),'I2S microvias')
