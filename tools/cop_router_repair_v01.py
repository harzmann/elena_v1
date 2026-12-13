from pathlib import Path
import pcbnew as k,json
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));remove=[t for t in b.GetTracks() if t.GetNetname()=='CHASSIS'];widen=0
for t in b.GetTracks():
 if not isinstance(t,k.PCB_VIA) and t.GetWidth()<k.FromMM(.15):t.SetWidth(k.FromMM(.15));widen+=1
for f in b.GetFootprints():
 if f.GetReference() in ['U850','U860','U870','U880']:
  for pad in f.Pads():
   if pad.GetNumber()=='9':pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
for t in remove:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);print('Removed shield paths for separated reroute',len(remove),'widened',widen)
