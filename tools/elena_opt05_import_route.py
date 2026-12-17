"""Import OPT05 routing and preserve the original native DRC project settings.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No ERC/DRC exemptions. A session file alone is never a manufacturing release.
"""
from pathlib import Path
import sys,json,hashlib,collections,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();v=sys.argv[1];p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));pr=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));ses=p.parent/(sys.argv[2] if len(sys.argv)>2 else 'OPT05.ses');assert ses.exists();before=hashlib.sha256(p.read_bytes()).hexdigest()
assert k.ImportSpecctraSES(b,str(ses)), 'SES import failed'
b.BuildConnectivity();refill(b);b.GetTitleBlock().SetComment(1,'4L / mechanische Vias >=0.30mm / OPT-05 Entwicklungsrevision');k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
vias=list(q for q in b.GetTracks() if isinstance(q,k.PCB_VIA));ds=collections.Counter((round(q.GetDrillValue()/1e6,4),round(q.GetWidth(k.F_Cu)/1e6,4)) for q in vias)
proof=dict(board_input_sha256=before,session_sha256=hashlib.sha256(ses.read_bytes()).hexdigest(),board_output_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),copper_layers=b.GetCopperLayerCount(),via_drill_diameter_counts=[dict(drill_mm=d,diameter_mm=w,count=n) for (d,w),n in sorted(ds.items())],all_vias_mechanical_through=all(q.GetViaType()==k.VIATYPE_THROUGH for q in vias),native_checks_pending=True)
(p.parent/'OPT05_Route_Import.json').write_text(json.dumps(proof,indent=2)+'\n');print(v,'SES imported;',len(vias),'vias;',ds,flush=True)
