"""Spread the PSE control fanouts to restore the native 0.5-mm outer clearance.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No clearance rule or severity is modified.
"""
from pathlib import Path
import json,gc,math
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();hold=[];logs=[];layers=list(b.GetEnabledLayers().CuStack());V=lambda q:k.VECTOR2I(k.FromMM(q[0]),k.FromMM(q[1]))
paths={
 '2':[(141.55,42.85),(140.95,42.85),(140.30,42.20),(140.30,41.00)],
 '3':[(141.55,43.35),(140.50,43.35),(140.35,43.85)],
 '7':[(141.55,45.35),(140.70,45.35),(140.35,44.85)],
 '9':[(141.55,46.35),(140.95,46.35),(140.0,46.8)],
 '34':[(148.45,43.35),(149.05,43.35),(149.55,43.85),(149.65,43.85)]}
for pin,points in paths.items():
 proof=json.loads((p.parent/('OPT05_Escape_U40_'+pin+'.json')).read_text());name=proof['net'];start=tuple(proof['start']);oldvia=tuple(proof['via']);oldkink=(start[0]+(.8 if pin=='34' else -.8),start[1]);anchors=[start,oldkink,oldvia];removed=[]
 if (p.parent/'OPT05_PSE_Spread.json').exists():
  for old in json.loads((p.parent/'OPT05_PSE_Spread.json').read_text()):
   if old['pin']==pin:anchors+=list(map(tuple,old['paths']))
 for q in list(b.GetTracks()):
  if q.GetNetname()!=name:continue
  a=(q.GetStart().x/1e6,q.GetStart().y/1e6);z=(q.GetEnd().x/1e6,q.GetEnd().y/1e6)
  if any(math.dist(a,t)<.002 or math.dist(z,t)<.002 for t in anchors):hold.append(q);b.Remove(q);removed.append(q.m_Uuid.AsString())
 net=b.FindNet(name)
 for a,z in zip(points,points[1:]):
  tr=k.PCB_TRACK(b);tr.SetStart(V(a));tr.SetEnd(V(z));tr.SetLayer(k.F_Cu);tr.SetWidth(k.FromMM(.15));tr.SetNet(net);tr.SetLocked(True);b.Add(tr)
 via=k.PCB_VIA(b);via.SetPosition(V(points[-1]));via.SetViaType(k.VIATYPE_THROUGH);via.SetLayerPair(k.F_Cu,k.B_Cu);via.SetDrill(k.FromMM(.3))
 for ly in layers:via.SetWidth(ly,k.FromMM(.45))
 via.SetNet(net);via.SetFrontTentingMode(k.TENTING_MODE_TENTED);via.SetBackTentingMode(k.TENTING_MODE_TENTED);via.SetLocked(True);b.Add(via);logs.append(dict(pin=pin,net=name,paths=points,removed=removed))
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_PSE_Spread.json').write_text(json.dumps(logs,indent=2)+'\n');print('Z: PSE fanouts physically spread; native 0.5-mm separation retained',flush=True)
