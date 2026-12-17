"""A3 landscape, vector PCB layers at physical 1:1; no detail enlargements.
Copyright 2026 Jörg Harzmann. Exported check state is attached without implied qualification.
"""
from pathlib import Path
import subprocess,json,hashlib,sys,fitz,pcbnew as k
S=Path('/work/SMT4');O=Path('/work/SMT4_PDF');O.mkdir(exist_ok=True);MM=72/25.4
for v in sys.argv[1:]:
 p=next((S/v).glob('*.kicad_pcb'));proof=json.loads((p.parent/'Updated_DRC.json').read_text());counts={a:len(proof[a]) for a in ['violations','unconnected_items','schematic_parity']};sha=hashlib.sha256(p.read_bytes()).hexdigest();b=k.LoadBoard(str(p));layers=['F.Fab','B.Fab']+[b.GetLayerName(ly) for ly in b.GetEnabledLayers().CuStack()];d=fitz.open();raw_docs=[];name={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G-LTE'}.get(v,v)
 for layer in layers:
  target=p.parent/('Plot_'+layer.replace('.','_')+'.pdf');cmd=['kicad-cli','pcb','export','pdf','--mode-single','--black-and-white','--layers',layer+',Edge.Cuts','--sketch-pads-on-fab-layers','--crossout-DNP-footprints-on-fab-layers','-o',str(target)]
  if layer=='B.Fab':cmd+=['--mirror']
  subprocess.run(cmd+[str(p)],check=True,stdout=subprocess.DEVNULL)
  raw=fitz.open(target);raw_docs.append(raw);page=raw[0];bounds=[a['rect'] for a in page.get_drawings()]+[fitz.Rect(s['bbox']) for b in page.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']];assert bounds
  bb=fitz.Rect(min(a.x0 for a in bounds),min(a.y0 for a in bounds),max(a.x1 for a in bounds),max(a.y1 for a in bounds));bb=(bb+(-2,-2,2,2))&page.rect;assert bb.width<390*MM and bb.height<225*MM
  q=d.new_page(width=420*MM,height=297*MM);q.insert_font(fontname='arial',fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');q.insert_font(fontname='bold',fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf');q.insert_text((12*MM,12*MM),'ELENA | '+name+' | SMT-04 | '+layer,fontname='bold',fontsize=13)
  state='KiCad DRC / Verbindungen / Parität: '+str(counts['violations'])+' / '+str(counts['unconnected_items'])+' / '+str(counts['schematic_parity'])
  q.insert_text((12*MM,20*MM),'A3 quer | Maßstab 1:1 | '+state+' | Prototypenqualifikation separat',fontname='arial',fontsize=9)
  x=(q.rect.width-bb.width)/2;y=32*MM+(225*MM-bb.height)/2;q.show_pdf_page(fitz.Rect(x,y,x+bb.width,y+bb.height),raw,0,clip=bb)
  q.draw_line((12*MM,267*MM),(62*MM,267*MM),color=(0,0,0),width=.7);q.insert_text((65*MM,268*MM),'Kontrollmaß 50 mm | Druck 100 % / Tatsächliche Größe'+(' | Rückansicht, gespiegelt' if layer=='B.Fab' else ' | Draufsicht'),fontname='arial',fontsize=8)
  q.insert_text((12*MM,279*MM),'© 2026 Jörg Harzmann | Kommerzielle Nutzung nur mit vorheriger Zustimmung.',fontname='arial',fontsize=8);q.insert_text((12*MM,286*MM),'PCB SHA-256: '+sha,fontname='arial',fontsize=6)
 out=O/('ELENA_'+name+'_Layout_A3_SMT04.pdf');d.set_metadata({'title':'ELENA '+name+' SMT04 Layout A3 1:1','author':'Jörg Harzmann'});d.save(out,garbage=4,deflate=True)
 for page in fitz.open(out):
  assert abs(page.rect.width/MM-420)<.01 and abs(page.rect.height/MM-297)<.01
  assert any(len(q['items'])==1 and q['items'][0][0]=='l' and abs(abs(q['items'][0][2].x-q['items'][0][1].x)/MM-50)<.01 for q in page.get_drawings())
 print(v,'A3 layout layers',len(d),'physical 1:1 verified',flush=True)


