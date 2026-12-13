"""Provide filled B/In4 laser escapes for native-reported fine-pitch opens."""
from pathlib import Path
import json
import pcbnew as k
S=Path('/work/COP2');p=S/'KiCad/E/ELENA_COP_E_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};records=[]
for ref,numbers in [('U700',['1','29','6','19','21','22','23','24','25','26','27','28']),('U10',['20']),('R700',['1']),('R900',['2']),('R105',['2']),('C854',['2']),('C110',['2'])]:
 for number in numbers:
  pad=next(p for p in fs[ref].Pads() if p.GetNumber()==number);pos=pad.GetPosition()
  if any(isinstance(v,k.PCB_VIA) and v.GetPosition()==pos for v in b.GetTracks()):continue
  front=fs[ref].GetLayer()==k.F_Cu;lo,hi=(k.F_Cu,k.In1_Cu) if front else (k.In4_Cu,k.B_Cu);via=k.PCB_VIA(b);via.SetPosition(pos);via.SetViaType(k.VIATYPE_MICROVIA);via.SetLayerPair(lo,hi);via.SetDrill(k.FromMM(.1));via.SetWidth(lo,k.FromMM(.25));via.SetWidth(hi,k.FromMM(.25));via.SetNet(pad.GetNet());b.Add(via);records.append({'ref':ref,'pin':number,'net':pad.GetNetname(),'position':[pos.x/1e6,pos.y/1e6],'layers':[lo,hi]})
for pad in fs['J850'].Pads():
 if pad.GetNetname()=='GND':pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);(S/'engineering/Codec_Escapes_V02.json').write_text(json.dumps(records,indent=2)+'\n');print(records)
