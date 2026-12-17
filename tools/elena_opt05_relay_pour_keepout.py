"""Keep copper pours away from isolated relay terminal lands on both COP boards.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Adds physical copper-free area; does not weaken any clearance or DRC severity.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();f=next(q for q in b.GetFootprints() if q.GetReference()=='J940');bb=[q.GetBoundingBox() for q in f.Pads() if q.GetNumber()];margin=1.5;x0=min(q.GetX() for q in bb)/1e6-margin;y0=min(q.GetY() for q in bb)/1e6-margin;x1=max(q.GetRight() for q in bb)/1e6+margin;y1=max(q.GetBottom() for q in bb)/1e6+margin;hold=[]
for old in list(b.Zones()):
 if old.GetIsRuleArea() and hasattr(old,'GetZoneName') and old.GetZoneName()=='OPT05 relay terminal copper-free area':hold.append(old);b.Remove(old)
zone=k.ZONE(b);zone.SetIsRuleArea(True);ls=k.LSET()
ls.AddLayer(k.B_Cu if f.IsFlipped() else k.F_Cu)
zone.SetLayerSet(ls);zone.SetDoNotAllowTracks(False);zone.SetDoNotAllowVias(False);zone.SetDoNotAllowPads(False);zone.SetDoNotAllowCopperPour(True)
if hasattr(zone,'SetZoneName'):zone.SetZoneName('OPT05 relay terminal copper-free area')
poly=zone.Outline();poly.NewOutline()
for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:poly.Append(k.FromMM(x),k.FromMM(y))
b.Add(zone);refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Relay_Pour_Keepout.json').write_text(json.dumps(dict(connector='J940',area_mm=[x0,y0,x1,y1],copper_layers=1,board_copper_layers=4,side='Bottom' if f.IsFlipped() else 'Top',tracks_and_vias_allowed=True,pours_allowed=False,reason='No ground/power pour on exposed relay contact side; opposite-side microphone return plane retained',native_checks_pending=True),indent=2)+'\n');print(v,'relay contact-side plane exclusion',x0,y0,x1,y1,flush=True)
