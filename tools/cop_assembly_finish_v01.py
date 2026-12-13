from pathlib import Path
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb')
import pcbnew as k
pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};f=fs['TP1'];f.SetOrientationDegrees(0);bb=f.GetBoundingBox(False,False)
# Courtyard centre, not text-dependent bounding box.
a=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==k.B_CrtYd];x=(min(v.GetX() for v in a)+max(v.GetRight() for v in a))//2;y=(min(v.GetY() for v in a)+max(v.GetBottom() for v in a))//2;f.Move(k.VECTOR2I(k.FromMM(49)-x,k.FromMM(74.6)-y))
for r in ['Q41','Q45']:
 for g in fs[r].GraphicalItems():
  if g.GetLayer()==k.B_SilkS:g.SetLayer(k.B_Fab)
name=str(fs['Q41'].GetFPID().GetLibItemName());lib=Path('/work/COP/KiCad/COP.pretty')/(name+'.kicad_mod');lib.write_text(lib.read_text().replace('"F.SilkS"','"F.Fab"'))
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);k.ExportSpecctraDSN(b,'/work/COP/COP_planes.dsn');print('TP1 vertical, LFPAK outlines moved to fabrication')
