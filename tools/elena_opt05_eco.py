"""ELENA OPT-05 cost ECO, applied only to the isolated /work/OPT5 candidate.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No orders, supplier changes, DRC exclusions or relaxed rules.
"""
from pathlib import Path
import sys, copy, json, re, gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable()
sys.path.insert(0, '/work/tools')
from qualify_erc_v03 import parse, dump, kids, one, prop, Q
S=Path('/work/OPT5')

def write(p,t):
 p.write_text(re.sub(r'("(?:\\.|[^"\\])*")|(\()',lambda m:m.group(1) if m.group(1) else '\n(',dump(t)).lstrip('\n')+'\n',encoding='utf-8')

def field(f,n,v):
 a=f.GetFieldByName(n)
 if a:a.SetText(v)
 else:
  a=k.PCB_FIELD(f,f.GetNextFieldId(),n);a.SetText(v);a.SetVisible(False);f.AddField(a)

def sp(s,n,v):
 a=prop(s,n)
 if a is None:
  a=copy.deepcopy(prop(s,'Value'));a[1]=Q(n);s.append(a)
 a[2]=Q(v)

def sync(t,folder):
 for ns in {str(q[1]).split(':')[0] for q in kids(one(t,'lib_symbols'),'symbol')}:
  lib=['kicad_symbol_lib',['version','20231120'],['generator','kicad_symbol_editor']]
  for q in kids(one(t,'lib_symbols'),'symbol'):
   if str(q[1]).startswith(ns+':'):
    q=copy.deepcopy(q);q[1]=Q(str(q[1]).split(':',1)[1]);lib.append(q)
  write(folder/(ns+'.kicad_sym'),lib)

def run(v):
 folder=S/v;p=next(folder.glob('*.kicad_pcb'));pr=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));t=parse(p.with_suffix('.kicad_sch').read_text());ss={str(prop(a,'Reference')[2]):a for a in kids(t,'symbol')};log=[];retired=[]
 replacements={
  'C0805C104K5RACTU':('CL21B104KBCNNNC','Samsung Electro-Mechanics','C1711'),
  'RC0603FR-0710KL':('0603WAF1002T5E','Uniroyal','C25804'),
  'RC0805FR-0710KL':('0805W8F1002T5E','Uniroyal','C17414'),
 }
 for f in list(b.GetFootprints()):
  ref=f.GetReference();old=f.GetFieldText('MPN') if f.GetFieldByName('MPN') else ''
  if old in replacements:
   mpn,mfr,lcsc=replacements[old]
   for n,val in [('MPN',mpn),('Manufacturer',mfr),('LCSC',lcsc)]:field(f,n,val);sp(ss[ref],n,val)
   log.append(dict(ref=ref,old=old,new=mpn,change='Same nominal, footprint and pin mapping; catalog consolidation'))
  if v in ['E','XE'] and ref=='C601':
   assert all(a.GetNetname() in ['+12V_ISO','GND'] for a in f.Pads())
   new=k.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty','C_1206_3216Metric');new.SetFPID(k.LIB_ID('SMT','C_1206_3216Metric'));k.FootprintSave(str(S/'SMT.pretty'),new)
   nets={a.GetNumber():a.GetNet() for a in f.Pads()};new.SetParent(b);new.SetReference(ref);new.SetPath(f.GetPath());new.SetValue('10u /25V X7R');new.SetPosition(f.GetPosition())
   if f.IsFlipped():new.Flip(new.GetPosition(),False)
   new.SetOrientationDegrees(f.GetOrientationDegrees())
   for a in f.GetFields():field(new,a.GetName(),a.GetText())
   for a in new.Pads():a.SetNet(nets[a.GetNumber()])
   new.Reference().SetVisible(False);new.Value().SetVisible(False);retired.append(f);b.Remove(f);b.Add(new)
   for n,val in [('MPN','GRM31CR71E106KA12L'),('Manufacturer','Murata'),('LCSC','C77093'),('Footprint','SMT:C_1206_3216Metric'),('Value','10u /25V X7R')]:
    sp(ss[ref],n,val)
    if n=='Value':new.SetValue(val)
    elif n!='Footprint':field(new,n,val)
   log.append(dict(ref=ref,old=old,new='GRM31CR71E106KA12L',change='Correct 10-V part on 12-V rail to 25-V X7R; 0805 to 1206'))
 for a in kids(t,'text'):
  a[1]=Q(str(a[1]).replace('PROTO-04','OPT-05').replace('SMT-04','OPT-05'))
 for f in b.GetDrawings():
  if isinstance(f,k.PCB_TEXT):f.SetText(f.GetText().replace('PROTO-04','OPT-05').replace('SMT-04','OPT-05').replace('PROTO04','OPT05').replace('SMT04','OPT05'))
 one(one(t,'title_block'),'rev')[1]=Q('OPT-05');b.GetTitleBlock().SetRevision('OPT-05')
 sync(t,folder);write(p.with_suffix('.kicad_sch'),t);b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
 (folder/'OPT05_ECO.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
 print(v,len(log),'cost/rating ECOs',flush=True)

if __name__=='__main__':run(sys.argv[1])
