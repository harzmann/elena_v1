"""Documentation-only native plot copy with one upright, legible reference per part."""
from pathlib import Path
import pcbnew as k,sys
v=sys.argv[1];s=Path('/work/COP2/KiCad')/v/('ELENA_COP_'+v+'_V02.kicad_pcb');p=Path('/work/COP2')/('Layout_Plot_'+v+'.kicad_pcb');p.write_text(s.read_text().replace('(paper "A4")','(paper "A3")'));b=k.LoadBoard(str(p));b.Move(k.VECTOR2I(k.FromMM(30),k.FromMM(30)))
for f in b.GetFootprints():
 layer=k.F_Fab if f.GetLayer()==k.F_Cu else k.B_Fab
 a=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 # Stock footprints can contain a separate ${REFERENCE} fabrication text.
 # Hide fields and remove these texts only in this documentation copy.
 for g in list(f.GraphicalItems()):
  if hasattr(g,'GetText'):f.Remove(g)
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
 if f.GetReference().startswith('H'):
  pp=next(iter(f.Pads()));center=pp.GetPosition()
  for l in [k.F_Fab,k.B_Fab]:
   q=k.PCB_SHAPE(b);q.SetShape(k.SHAPE_T_CIRCLE);q.SetCenter(center);q.SetEnd(k.VECTOR2I(center.x+pp.GetDrillSize().x//2,center.y));q.SetWidth(k.FromMM(.1));q.SetLayer(l);b.Add(q)
  continue
 if not a:continue
 x=(min(z.GetX() for z in a)+max(z.GetRight() for z in a))//2;y=(min(z.GetY() for z in a)+max(z.GetBottom() for z in a))//2
 if f.GetReference() in ['U10','U20','U700']:
  fab=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  if fab:y=min(q.GetY() for q in fab)+k.FromMM(.8)
 text=k.PCB_TEXT(b);text.SetText(f.GetReference());text.SetLayer(layer);text.SetPosition(k.VECTOR2I(x,y));text.SetTextSize(k.VECTOR2I(k.FromMM(.6),k.FromMM(.6)));text.SetTextThickness(k.FromMM(.09));text.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T));text.SetMirrored(False);b.Add(text)
k.SaveBoard(str(p),b);print('Native documentation copy: one upright reference; original PCB untouched')
