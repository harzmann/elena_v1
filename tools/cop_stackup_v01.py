"""Native copper/dielectric stack, symmetric1+4+1 HDI six-layer1.2mm."""
from pathlib import Path
import re,sys
p=Path(sys.argv[1]);s=p.read_text();i=s.index('(setup');start=s.find('(stackup',i)
if start>=0:
 depth=0;end=None
 for j in range(start,len(s)):
  if s[j]=='(':depth+=1
  if s[j]==')':
   depth-=1
   if depth==0:end=j+1;break
 s=s[:start]+s[end:]
stack='''(stackup
(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
(layer "F.Cu" (type "copper") (thickness 0.035))
(layer "dielectric 1" (type "core") (thickness 0.075) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
(layer "In1.Cu" (type "copper") (thickness 0.018))
(layer "dielectric 2" (type "prepreg") (thickness 0.200) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
(layer "In2.Cu" (type "copper") (thickness 0.018))
(layer "dielectric 3" (type "core") (thickness 0.488) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
(layer "In3.Cu" (type "copper") (thickness 0.018))
(layer "dielectric 4" (type "prepreg") (thickness 0.200) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
(layer "In4.Cu" (type "copper") (thickness 0.018))
(layer "dielectric 5" (type "core") (thickness 0.075) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
(layer "B.Cu" (type "copper") (thickness 0.035))
(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
(copper_finish "ENIG") (dielectric_constraints no))'''
s=s.replace('(setup','(setup\n'+stack,1);p.write_text(s)
print('Stack1.200mm applied')
