"""Direct short signal connections from reserved ADIN fanouts.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,pcbnew as k,gc
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();fs={f.GetReference():f for f in b.GetFootprints()};layers=list(b.GetEnabledLayers().CuStack());V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y));log=[]
def trace(a,z,net,ly):
 if (V(*a)-V(*z)).EuclideanNorm()<1:return
 q=k.PCB_TRACK(b);q.SetStart(V(*a));q.SetEnd(V(*z));q.SetWidth(k.FromMM(.15));q.SetLayer(ly);q.SetNet(net);q.SetLocked(True);b.Add(q)
plan=json.loads((p.parent/'OPT05_Fanout_adi_top.json').read_text());at=next(a for a in plan['plan'] if a['pin']=='39');vx,vy=at['via_xy'];q=next(q for q in fs['U30'].Pads() if q.GetNumber()=='39');net=q.GetNet();sx,sy=q.GetPosition().x/1e6,q.GetPosition().y/1e6
trace((sx,sy),(sx,sy-.65),net,k.F_Cu);trace((sx,sy-.65),(vx,vy),net,k.F_Cu)
if not any(isinstance(q,k.PCB_VIA) and q.GetNetCode()==net.GetNetCode() and (q.GetPosition()-V(vx,vy)).EuclideanNorm()<1000 for q in b.GetTracks()):
 q=k.PCB_VIA(b);q.SetPosition(V(vx,vy));q.SetViaType(k.VIATYPE_THROUGH);q.SetLayerPair(k.F_Cu,k.B_Cu);q.SetDrill(k.FromMM(.3))
 for ly in layers:q.SetWidth(ly,k.FromMM(.45))
 q.SetNet(net);q.SetFrontTentingMode(k.TENTING_MODE_TENTED);q.SetBackTentingMode(k.TENTING_MODE_TENTED);q.SetLocked(True);b.Add(q)
pad=next(q for q in fs['R300'].Pads() if q.GetNumber()=='2');assert pad.GetNetCode()==net.GetNetCode();start=(vx,pad.GetPosition().y/1e6);assert pad.HitTest(V(*start));trace(start,(vx,vy),net,k.B_Cu);log.append(dict(net=net.GetNetname(),via=[vx,vy],pullup_start=start))
plan=json.loads((p.parent/'OPT05_Fanout_adi_right.json').read_text());at=next(a for a in plan['plan'] if a['pin']=='32');vx,vy=at['via_xy'];pad=next(q for q in fs['C332'].Pads() if q.GetNumber()=='1');net=pad.GetNet();assert net.GetNetname()=='/SPE_C6';end=(pad.GetPosition().x/1e6,vy);assert pad.HitTest(V(*end));trace((vx,vy),end,net,k.B_Cu);log.append(dict(net=net.GetNetname(),start=[vx,vy],end=end))
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_ADIN_Direct_Signals.json').write_text(json.dumps(log,indent=2)+'\n');print('Z ADIN IRQ and CEXT direct signal connections added')
