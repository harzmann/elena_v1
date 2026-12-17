"""Normalize submicrometre router seams on same-net copper only.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Never moves pads, footprints, rules, or endpoints more than 1 micrometre.
"""
from pathlib import Path
import sys,json,gc
import pcbnew as k
from scipy.spatial import cKDTree
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();groups={};hold=[];changed=[]
for q in b.GetTracks():
 if isinstance(q,k.PCB_VIA):continue
 for end in [0,1]:
  a=q.GetStart() if end==0 else q.GetEnd();groups.setdefault((q.GetNetCode(),q.GetLayer()),[]).append((q,end,a.x,a.y))
for key,ls in groups.items():
 if len(ls)<2:continue
 pairs=cKDTree([(a[2],a[3]) for a in ls]).query_pairs(1000)
 parent=list(range(len(ls)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for a,z in pairs:parent[find(a)]=find(z)
 cc={}
 for i in range(len(ls)):cc.setdefault(find(i),[]).append(i)
 for ids in cc.values():
  if len(ids)<2:continue
  # A single original anchor, bounded displacement; no transitive long chain.
  a0=ls[ids[0]];x,y=a0[2:]
  if any((ls[i][2]-x)**2+(ls[i][3]-y)**2>1000**2 for i in ids):continue
  for i in ids:
   q,end,ox,oy=ls[i]
   if (ox,oy)==(x,y):continue
   (q.SetStart if end==0 else q.SetEnd)(k.VECTOR2I(x,y));changed.append([q.m_Uuid.AsString(),end,[ox,oy],[x,y]])
for q in list(b.GetTracks()):
 if not isinstance(q,k.PCB_VIA) and q.GetStart()==q.GetEnd():hold.append(q);b.Remove(q)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Router_Seams.json').write_text(json.dumps(dict(max_displacement_mm=.001,endpoints_changed=changed,zero_length_tracks_removed=len(hold)),indent=2)+'\n');print(sys.argv[1],'seams joined',len(changed),'degenerate tracks removed',len(hold),flush=True)
