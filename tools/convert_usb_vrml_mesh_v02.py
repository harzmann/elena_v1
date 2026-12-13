from pathlib import Path
import re,json
O=Path(r'Z:\Entwicklung\pico_notruf_datenlogger\output\elena_v02\Interaktiv');s=(O/'assets/USB_C_HRO_TYPE-C-31-M-12.wrl').read_text();mats={}
for name,body in re.findall(r'material\s+DEF\s+([^\s]+)\s+Material\s*\{([^}]+)\}',s):
 c=re.search(r'diffuseColor\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)',body);mats[name]=list(map(float,c.groups())) if c else [.4,.4,.4]
shapes=[];allpoints=[]
for m in re.finditer(r'Shape\s*\{',s):
 start=m.end();depth=1;i=start
 while depth and i<len(s):
  if s[i]=='{':depth+=1
  if s[i]=='}':depth-=1
  i+=1
 block=s[start:i-1]
 if 'IndexedFaceSet' not in block:continue
 pts=list(map(float,re.search(r'point\s*\[([^]]+)\]',block,re.S)[1].replace(',',' ').split()));ids=list(map(int,re.search(r'coordIndex\s*\[([^]]+)\]',block,re.S)[1].replace(',',' ').split()));name=re.search(r'material\s+USE\s+(\S+)',block)[1];idx=[];face=[]
 for n in ids:
  if n<0:
   for j in range(1,len(face)-1):idx.extend([face[0],face[j],face[j+1]])
   face=[]
  else:face.append(n)
 pts=[round(v*2.54,6) for v in pts];allpoints.extend([pts[j:j+3] for j in range(0,len(pts),3)]);shapes.append({'positions':pts,'indices':idx,'material':name,'color':mats[name]})
D={'source':'https://github.com/NabuCasa/yellow-3dshapes/blob/main/USB_C_Receptacle_HRO_TYPE-C-31-M-12.wrl','unit':'mm; VRML units scaled 2.54 per KiCad','bounds':[[min(p[j] for p in allpoints) for j in range(3)],[max(p[j] for p in allpoints) for j in range(3)]],'meshes':shapes};(O/'assets/USB_C_HRO_mesh.json').write_text(json.dumps(D,separators=(',',':')));print('Meshes',len(shapes),'bounds',D['bounds'])
