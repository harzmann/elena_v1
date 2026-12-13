"""Install qualified service lands, without changing any electrical pin assignment."""
from pathlib import Path
import pcbnew as k,json,re,uuid
p=Path('/work/COP/KiCad/E/ELENA_COP_E_V01.kicad_pcb');pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()};old=fs['TP1'];nets={q.GetNumber():q.GetNet() for q in old.Pads()};path=old.GetPath();value=old.GetValue();b.Remove(old)
m=json.load(open('/work/COP/engineering/Qualifiziertes_Modell.json'));name=next(x['footprint'].split(':')[1] for s in m['sheets'] for x in s['parts'] if x['ref']=='TP1');f=k.FootprintLoad('/work/COP/KiCad/COP.pretty',name);f.SetFPID(k.LIB_ID('COP',name));f.SetReference('TP1');f.SetValue(value);f.SetPath(path);b.Add(f);f.Flip(f.GetPosition(),False);f.SetOrientationDegrees(0);f.SetPosition(k.VECTOR2I(k.FromMM(49),k.FromMM(73.2)));f.Reference().SetVisible(False);f.Value().SetVisible(False)
for q in f.Pads():q.SetNet(nets[q.GetNumber()])
for g in fs['Q42'].GraphicalItems():
 if g.GetLayer()==k.B_SilkS:g.SetLayer(k.B_Fab)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro);k.ExportSpecctraDSN(b,'/work/COP/COP_planes.dsn');print('Qualified service lands installed')
