"""A3 layout volume for both routed S boards, gated on native ERC/DRC."""
from pathlib import Path
import json,sys,hashlib
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\S_BoTouch');O=R/'output/elena_sprechstelle_v01/PDF';MM=72/25.4;d=f.open();proof=[]
for board,base,folder,w,h,layers,scale in [('Hauptplatine','S_Hauptplatine_V01','PDF_Main',122,83,['F_Fab','B_Fab','F_Cu','In1_Cu','In2_Cu','In3_Cu','In4_Cu','B_Cu'],2.5),('Mikrofon','S_Mikrofon_V01','PDF_MIC',22,14,['F_Fab','F_Cu','B_Cu','F_Paste'],10)]:
 drc=json.loads((S/'engineering'/('DRC_'+board+'.json')).read_text());erc=json.loads((S/'engineering'/('ERC_'+board+'.json')).read_text());assert not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'],board
 assert not any(sh.get('violations') for sh in erc['sheets']),board
 path=S/'KiCad'/board/(base+'.kicad_pcb');sha=hashlib.sha256(path.read_bytes()).hexdigest()
 specs=[(l,(420-w-.1,0,420,h+.1) if l=='B_Fab' else (0,0,w+.1,h+.1),scale) for l in layers]
 if board=='Hauptplatine':specs += [('F_Fab',(col*61,row*41.5,(col+1)*61,(row+1)*41.5),4.5) for row in [0,1] for col in [0,1]]
 for layer,area,z in specs:
  p=d.new_page(width=420*MM,height=297*MM)
  for name,font in [('ea','arial.ttf'),('eb','arialbd.ttf')]:p.insert_font(fontname=name,fontfile='C:/Windows/Fonts/'+font)
  p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.76),width=.4)
  p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
  detail=' / Bestückungsdetail' if z==4.5 else ''
  p.insert_text((27*MM,15*MM),'ELENA | Sprechstelle | '+board+' | '+layer.replace('_','.')+detail,fontname='eb',fontsize=13,color=(.045,.145,.24))
  p.insert_text((27*MM,22*MM),'BoTouch · Layout S-V01 · '+str(6 if board=='Hauptplatine' else 2)+' Kupferlagen · A3 · 13.12.2026 · Blatt '+str(len(d)),fontname='ea',fontsize=8)
  src=f.open(S/'engineering'/folder/(base+'-'+layer+'.pdf'));clip=f.Rect(*(v*MM for v in area));ww,hh=clip.width*z,clip.height*z;x=(420*MM-ww)/2;y=35*MM+(220*MM-hh)/2;p.show_pdf_page(f.Rect(x,y,x+ww,y+hh),src,0,clip=clip);src.close()
  p.insert_text((12*MM,264*MM),'Vollständig geroutet · Native KiCad-DRC: 0 Regelverletzungen / 0 offene Verbindungen / 0 Schaltplanabweichungen · ERC: 0 / 0.',fontname='eb',fontsize=8)
  view='Ansicht der B-Seite, gespiegelt' if layer=='B_Fab' else 'Draufsicht, auch B.Cu nicht gespiegelt'
  p.insert_text((12*MM,271*MM),f'Maßstab {z}:1 bei tatsächlicher A3-Größe · {view} · Maße, Fertigung und Musterprüfung siehe Mechanikdossier.',fontname='ea',fontsize=8)
  p.insert_text((12*MM,279*MM),'SHA-256 native PCB: '+sha,fontname='ea',fontsize=7)
  p.insert_text((12*MM,287*MM),'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung · Prototyp, keine Einsatzfreigabe.',fontname='ea',fontsize=8)
 proof.append({'board':board,'pcb':path.name,'sha256':sha,'drc_violations':0,'unconnected':0,'parity':0,'erc_errors':0,'erc_warnings':0})
d.set_metadata({'title':'ELENA Sprechstelle – vollständig geroutete Layouts A3 S-V01','author':'Jörg Harzmann'});d.save(O/'ELENA_Sprechstelle_Layout_A3_V01.pdf',garbage=4,deflate=True);(O/'Layout_Exportpruefung.json').write_text(json.dumps({'pages':len(d),'boards':proof},indent=2));print('Created',len(d),'verified A3 layout pages')
