"""Align COP-E legacy parts with the validated PROTO04 COP-XE alternatives.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Logical pin numbers and nets are retained; native ERC/DRC follow replacement.
"""
from pathlib import Path
import sys,copy,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
from qualify_erc_v03 import parse,kids,one,prop,Q
from elena_opt05_eco import write,sp,field,sync
S=Path('/work/OPT5');p=next((S/'E').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();t=parse(p.with_suffix('.kicad_sch').read_text());ss={str(prop(a,'Reference')[2]):a for a in kids(t,'symbol')};src=k.LoadBoard(str(next(Path('/work/PROTO4/XE').glob('*.kicad_pcb'))));sf={f.GetReference():f for f in src.GetFootprints()};fs={f.GetReference():f for f in b.GetFootprints()};hold=[];log=[]
assert not (p.parent/'OPT05_COP_E_Sourcing.json').exists()
subs={'LTC9111RDE#PBF','RCFR-07953RL','CRGH2010F953R','BAS21H,115','BZT52C13-7-F','BZT52C12-7-F','LT3748IMS#TRPBF'}
for ref,f in list(fs.items()):
 old=f.GetFieldText('MPN') if f.GetFieldByName('MPN') else ''
 if old not in subs:continue
 target=sf[ref];target_mpn=target.GetFieldText('MPN');assert target_mpn not in subs,(ref,target_mpn)
 nets={q.GetNumber():q.GetNet() for q in f.Pads() if q.GetNumber()};lib,name=target.GetFPIDAsString().split(':');new=k.FootprintLoad(str(Path('/work/PROTO4')/(lib+'.pretty')),name);assert new,(ref,lib,name)
 new.SetParent(b);new.SetReference(ref);new.SetValue(target.GetValue());new.SetPath(f.GetPath());new.SetDNP(f.IsDNP());new.SetFPID(target.GetFPID());new.SetPosition(f.GetPosition())
 if f.IsFlipped():new.Flip(new.GetPosition(),False)
 new.SetOrientationDegrees(f.GetOrientationDegrees())
 if ref in ['U40','R990','R991','R992']:new.SetPosition(target.GetPosition());new.SetOrientationDegrees(target.GetOrientationDegrees())
 for q in new.Pads():
  if q.GetNumber():assert q.GetNumber() in nets,(ref,q.GetNumber());q.SetNet(nets[q.GetNumber()])
 for a in f.GetFields():field(new,a.GetName(),a.GetText())
 for name in ['MPN','Manufacturer','LCSC','Datasheet']:
  value=target.GetFieldText(name) if target.GetFieldByName(name) else '';field(new,name,value);sp(ss[ref],name,value)
 new.SetReference(ref);new.SetValue(target.GetValue())
 sp(ss[ref],'Value',target.GetValue());sp(ss[ref],'Footprint',target.GetFPIDAsString());new.Reference().SetVisible(False);new.Value().SetVisible(False);hold.append(f);b.Remove(f);b.Add(new);fs[ref]=new
 log.append(dict(ref=ref,old_mpn=old,new_mpn=target_mpn,footprint=target.GetFPIDAsString(),pin_net_numbers_preserved=True))
# The validated MSOP escape requires the same adjacent primary-domain spacing.
for ref in ['Q41','Q45','Q46','C505','R507']:
 fs[ref].SetPosition(sf[ref].GetPosition())
for a in kids(t,'text'):
 a[1]=Q(str(a[1]).replace('LTC9111RDE','LTC9111RMSE').replace('LT3748IMS','LT3748HMS').replace('BAS21H','BAV21W-G').replace('BZT52C13','BZT52B13').replace('BZT52C12','BZT52B12'))
sync(t,p.parent);write(p.with_suffix('.kicad_sch'),t);b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
(p.parent/'OPT05_COP_E_Sourcing.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n');print('E',len(log),'legacy sourcing corrections; rerouting required',flush=True)
