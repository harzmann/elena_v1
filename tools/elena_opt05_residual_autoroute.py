"""Resume routing with native rules after a local repair pass has finished.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Creates a session candidate only; importing and native validation are separate.
"""
from pathlib import Path
import subprocess,sys,fcntl,gc,time,shutil,os
import pcbnew as k
gc.disable();v=sys.argv[1];s=Path('/work/OPT5')/v;lock=(s/'repair.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX);p=next(s.glob('*.kicad_pcb'))
stamp=time.strftime('%Y%m%d_%H%M%S',time.gmtime());shutil.copy2(p,s/('Before_Residual_'+stamp+'.pcb.bak'))
b=k.LoadBoard(str(p));assert k.ExportSpecctraDSN(b,str(p.with_suffix('.dsn')))
subprocess.run(['python3','/work/tools/elena_opt05_routing_profile.py',v],check=True)
# Through-via-only process: prohibit via lands on paste areas in the DSN as
# well as auditing actual drilled holes after import. Router's via-at-SMD
# setting alone did not prevent own-net vias under several SMD lands.
guards=[]
for f in b.GetFootprints():
 for pad in f.Pads():
  if pad.GetAttribute()!=k.PAD_ATTRIB_SMD or not (pad.IsOnLayer(k.F_Paste) or pad.IsOnLayer(k.B_Paste)):continue
  ps=k.SHAPE_POLY_SET();pad.TransformShapeToPolygon(ps,k.F_Cu if pad.IsOnLayer(k.F_Cu) else k.B_Cu,0,5000,k.ERROR_OUTSIDE)
  for j in range(ps.OutlineCount()):
   o=ps.Outline(j)
   if o.PointCount()<3:continue
   xy=' '.join(f'{o.CPoint(t).x/1000:.3f} {-o.CPoint(t).y/1000:.3f}' for t in range(o.PointCount()))
   guards.append('(via_keepout "OPT05_NO_PASTE_VIA" (polygon F.Cu 0 '+xy+'))')
dsn=p.with_suffix('.dsn');text=dsn.read_text();index=text.index('    (via ',text.index('(structure'));text=text[:index]+'    '+'\n    '.join(guards)+'\n'+text[index:];dsn.write_text(text)
print(v,len(guards),'paste-area via keepouts in router input',flush=True)
cmd=['/work/freerouting-cli-2.6.0/freerouting-cli','-de','+'.join(map(str,[p.with_suffix('.dsn'),p.with_suffix('.kicad_pro'),s/'Routing.kicad_dru',p])),'-do',str(s/'OPT05_Residual.ses'),'--router.autorouter.max_passes='+os.environ.get('ELENA_ROUTER_PASSES','8'),'--router.max_threads=3','--router.optimizer.enabled=false']
subprocess.run(cmd,check=True)
print(v,'residual session available; native import/check still required',flush=True)
