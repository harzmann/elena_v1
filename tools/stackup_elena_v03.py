"""Insert explicit nominal manufacturing stacks in native KiCad files.

Stack must be confirmed by the PCB fabricator; no impedance qualification is
claimed. Z HDI: L1-L2 laser VIPPO and buried through-core L2-L5 vias.
"""
from pathlib import Path
import sys,re
from qualify_erc_v03 import parse,dump,one,Q
def stack(path,count,total,hdi=False):
 t=parse(path.read_text(encoding='utf-8'));setup=one(t,'setup');old=one(setup,'stackup')
 if old:setup.remove(old)
 s=['stackup',['layer',Q('F.SilkS'),['type',Q('Top Silk Screen')]],['layer',Q('F.Paste'),['type',Q('Top Solder Paste')]],['layer',Q('F.Mask'),['type',Q('Top Solder Mask')],['thickness','0.01']]]
 names=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'] if count==6 else ['F.Cu','B.Cu']
 die=[.1,.3,.638,.3,.1] if hdi else [.18,.28,.518,.28,.18] if count==6 else [.71]
 for i,name in enumerate(names):
  s.append(['layer',Q(name),['type',Q('copper')],['thickness',str(.035 if i in [0,len(names)-1] else .018)]])
  if i<len(die):s.append(['layer',Q('dielectric '+str(i+1)),['type',Q('core' if (i==2 and count==6) or count==2 else 'prepreg')],['thickness',str(die[i])],['material',Q('FR4 Tg >=150C')],['epsilon_r','4.3'],['loss_tangent','0.02']])
 s.extend([['layer',Q('B.Mask'),['type',Q('Bottom Solder Mask')],['thickness','0.01']],['layer',Q('B.Paste'),['type',Q('Bottom Solder Paste')]],['layer',Q('B.SilkS'),['type',Q('Bottom Silk Screen')]],['copper_finish',Q('ENIG')],['dielectric_constraints','no']]);setup.append(s)
 one(one(t,'general'),'thickness')[1]=str(total)
 # KiCad's line reader has a length limit. Routed zone polygons must never
 # be emitted as one multi-megabyte line; quoted strings remain untouched.
 text=re.sub(r'("(?:\\.|[^"\\])*")|(\()',lambda m:m.group(1) if m.group(1) else '\n(',dump(t))
 text='\n'.join(line.rstrip() for line in text.splitlines()).lstrip('\n')
 path.write_text(text+'\n',encoding='utf-8',newline='\n');print('Set explicit stack',path.name,'HDI' if hdi else 'standard')
if __name__=='__main__':
 for p in sys.argv[1:]:
  path=Path(p);micro='Mikrofon' in path.name;stack(path,2 if micro else 6,.8 if micro else 1.6,path.name.startswith('Z_'))
