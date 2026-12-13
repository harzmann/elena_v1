"""Import actual Specctra sessions, refill copper and retain native DRC evidence."""
from pathlib import Path
import json,sys,collections
import pcbnew as k
from build_electrical_pcb_v02 import S,configure,V,persist_project_rules

b=sys.argv[1];p=S/b/(b+'_Layout_V02.kicad_pcb');bd=k.LoadBoard(str(p));configure(bd,b)
session=S/b/(b+'_Routed_V02.ses')
assert k.ImportSpecctraSES(bd,str(session)),session
seen=set();duplicates=0
for t in list(bd.GetTracks()):
    if isinstance(t,k.PCB_VIA):
        # Set the full through-via stack explicitly (KiCad 9 API).
        dia=max(t.GetWidth(k.F_Cu),k.FromMM(.6))
        if t.GetDrillValue()>=k.FromMM(.5):dia=max(dia,k.FromMM(1))
        for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]:t.SetWidth(layer,dia)
        sig=('via',t.GetPosition().x,t.GetPosition().y,t.GetNetCode(),t.GetDrillValue())
    else:
        a,z=t.GetStart(),t.GetEnd();ends=tuple(sorted([(a.x,a.y),(z.x,z.y)]));sig=('track',t.GetNetCode(),t.GetLayer(),t.GetWidth(),ends)
    if sig in seen:bd.Remove(t);duplicates+=1
    else:seen.add(sig)
bd.BuildConnectivity();k.ZONE_FILLER(bd).Fill(bd.Zones());k.SaveBoard(str(p),bd);persist_project_rules(b)
print(b,'routed segments',sum(not isinstance(t,k.PCB_VIA) for t in bd.GetTracks()),'vias',sum(isinstance(t,k.PCB_VIA) for t in bd.GetTracks()),'exact duplicate items removed',duplicates,flush=True)
