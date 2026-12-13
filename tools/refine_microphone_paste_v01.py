"""TDK-style split annular paste aperture; keep paste away from acoustic hole."""
from pathlib import Path
import math,re,uuid
from qualify_erc_v03 import parse,dump,kids,prop,one,Q
S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\S_BoTouch')
lib=S/'KiCad/NotrufS.pretty/NotrufV02_INMP441_BottomPort.kicad_mod';pcb=S/'KiCad/Mikrofon/S_Mikrofon_V01.kicad_pcb'
for path in [lib,pcb]:
 t=parse(path.read_text(encoding='utf-8'));fp=t if path==lib else next(x for x in kids(t,'footprint') if prop(x,'Reference')[2]=='U30')
 for x in list(kids(fp,'fp_arc')):
  if one(x,'layer')[1]=='F.Paste':fp.remove(x)
 for start,mid,end in [(10,90,170),(190,270,350)]:
  points=[(-1.575+.6375*math.cos(math.radians(a)),.6375*math.sin(math.radians(a))) for a in [start,mid,end]]
  fp.append(['fp_arc',*[[label,f'{xy[0]:.6f}',f'{xy[1]:.6f}'] for label,xy in zip(['start','mid','end'],points)],['stroke',['width','0.225'],['type','default']],['layer',Q('F.Paste')],['uuid',str(uuid.uuid4())]])
 text=re.sub(r'("(?:\\.|[^"\\])*")|(\()',lambda m:m.group(1) if m.group(1) else '\n(',dump(t));path.write_text(text+'\n',encoding='utf-8')
 print('Added two 0.225mm stencil arcs',path.name)
