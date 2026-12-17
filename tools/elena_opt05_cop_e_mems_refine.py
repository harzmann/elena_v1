"""Refine actual MEMS courtyards, library identity and readable annotations.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import sys,gc,json
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
import reflow_elena_schematics_smt04 as r
from elena_opt05_eco import write,sp,sync
p=next(Path('/work/OPT5/E').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();t=r.parse(p.with_suffix('.kicad_sch').read_text());fs={f.GetReference():f for f in b.GetFootprints()};ss={str(r.prop(q,'Reference')[2]):q for q in r.kids(t,'symbol')};V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
f=fs['C714'];f.SetPosition(V(30.2,124.5));f.SetFPID(k.LIB_ID('SMT','C_0805_2012Metric'));sp(ss['C714'],'Footprint','SMT:C_0805_2012Metric')
f=fs['FB700'];f.SetPosition(V(33,121.5))
if f.IsFlipped():f.Flip(f.GetPosition(),False)
f.SetOrientationDegrees(180)
fs['R701'].SetValue(str(r.prop(ss['R701'],'Value')[2]))
for q in fs['MIC1'].Pads():
 if q.GetNumber() in ['2','4']:q.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
r.one(r.prop(ss['MIC1'],'Reference'),'at')[:]=r.at((800,123.5))
t[:]=[q for q in t if not(isinstance(q,list) and q[0]=='text' and r.one(q,'at') and 799<float(r.one(q,'at')[1])<815 and 129<float(r.one(q,'at')[2])<136)]
t.extend([r.text('MEMS analog / 1.8 V',780,138.5,1.6),r.text('R701 nicht bestuecken',780,141.2,1.6)])
sync(t,p.parent);write(p.with_suffix('.kicad_sch'),t);b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_MEMS_Refine.json').write_text(json.dumps(dict(C714={'xy':[30.2,124.5],'side':'Bottom'},FB700={'xy':[33,121.5],'side':'Top'},microphone_ground_lands='Direct copper connection, no single-spoke thermal',native_checks_pending=True),indent=2)+'\n')
