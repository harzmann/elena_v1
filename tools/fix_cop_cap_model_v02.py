from pathlib import Path
import pcbnew as k,sys
p=Path('/work/COP2/KiCad')/sys.argv[1]/('ELENA_COP_'+sys.argv[1]+'_V02.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));f=next(f for f in b.GetFootprints() if f.GetReference()=='C706')
mm=list(f.Models());f.Models().clear()
for m in mm:m.m_Filename=m.m_Filename.replace('6.3x7.7','6.3x5.8');f.Add3DModel(m)
for g in b.GetDrawings():
 if hasattr(g,'GetText'):g.SetText(g.GetText().replace('V01','V02').replace('ELENA COP E/XE','ELENA COP-'+sys.argv[1]))
k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
