"""Assign unique board-instance UUIDs, honour assembly clearance and solid QFN ground bonds."""
from pathlib import Path
import pcbnew as k,collections,re,uuid
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();p.write_text(re.sub(r'\(uuid\s+"[^"]+"\)',lambda m:'(uuid "'+str(uuid.uuid4())+'")',p.read_text()));b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()}
for f in b.GetFootprints():

 for pad in f.Pads():
  if f.GetReference().startswith('U') and pad.GetNetname() in ['GND','/PD_GND']:pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
fs['TP1'].Move(k.VECTOR2I(k.FromMM(.6),0))
for g in fs['Q45'].GraphicalItems():
 if g.GetLayer()==k.B_SilkS:g.SetLayer(k.B_Fab)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);k.ExportSpecctraDSN(b,'/work/COP/COP_planes.dsn');print('Unique instance identifiers, QFN ground bonds and TP1 clearance applied')
