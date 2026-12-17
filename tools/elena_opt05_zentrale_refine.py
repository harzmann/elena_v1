"""Refine OPT05 power placement and explicit SELV input-domain assignment.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
The 24-V input is now non-isolated. SPE port rules and COP isolation are retained.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
from elena_opt05_eco import write,sp,field
from qualify_erc_v03 import parse,kids,one,prop
p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pro=json.loads(p.with_suffix('.kicad_pro').read_text());t=parse(p.with_suffix('.kicad_sch').read_text());ss={str(prop(a,'Reference')[2]):a for a in kids(t,'symbol')};fs={f.GetReference():f for f in b.GetFootprints()}
positions={'U4000':(181,48,270),'L4000':(185,35,90),'C4001':(182,54.5,270),'C4002':(176,54.5,270),'C4000':(182,44,0),'C4003':(178,44,0),'C4005':(176.5,43.5,90),'C4004':(172,47,90),'C4008':(191,30,0),'C4006':(194,31,90),'C4007':(194,36,90),'R4000':(175.5,47,0),'R4001':(174,50,0)}
for ref,(x,y,a) in positions.items():fs[ref].SetPosition(k.VECTOR2I(k.FromMM(x),k.FromMM(y)));fs[ref].SetOrientationDegrees(a)
for ref in ['C4001','C4002']:
 for n,val in [('MPN','GRM32ER72A475KE14L'),('LCSC','C162515')]:field(fs[ref],n,val);sp(ss[ref],n,val)
for ref in ['C4006','C4007']:field(fs[ref],'LCSC','C2171332');sp(ss[ref],'LCSC','C2171332')
field(fs['C4000'],'LCSC','C106846');sp(ss['C4000'],'LCSC','C106846')
# The old transformer is retired; the UPS return and logic return are joined at
# R4020. The obsolete isolated-input net classes must not misdescribe this circuit.
reassigned=[]
for q in pro['net_settings']['netclass_patterns']:
 if q['netclass'] in ['IsolatedPrimary','IsolatedPrimaryPower']:
  reassigned.append(dict(pattern=q['pattern'],old=q['netclass'],new='Power'));q['netclass']='Power'
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_text(json.dumps(pro,ensure_ascii=False,indent=2)+'\n');write(p.with_suffix('.kicad_sch'),t)
cfg=json.loads((p.parent/'OPT05_Power_Contract.json').read_text())
for d in cfg['parts']:
 if d['ref'] in positions:d['xy']=list(positions[d['ref']][:2]);d['angle']=positions[d['ref']][2]
 if d['ref'] in ['C4001','C4002']:d['mpn']='GRM32ER72A475KE14L';d['lcsc']='C162515'
 if d['ref'] in ['C4006','C4007']:d['lcsc']='C2171332'
cfg['input_domain_assignment_changes']=reassigned
(p.parent/'OPT05_Power_Contract.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
print('Z: power placement refined; obsolete isolated-input domain reclassified as SELV Power; SPE constraints unchanged',flush=True)
