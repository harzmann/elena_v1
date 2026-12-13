"""A3 layout PDFs from all six native KiCad copper layers; requires passing native DRC."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02');O=R/'output/elena_v02/PDF';MM=72/25.4
for b,name in [('Z','Zentrale'),('I','IO_Board')]:
 if len(sys.argv)>1 and b not in sys.argv[1:]:continue
 srcdir=S/(b+'3');report=json.loads((srcdir/'DRC_work.json').read_text());assert not report['violations'] and not report['unconnected_items'] and not report['schematic_parity'],b+' has unresolved native DRC'
 pcb=srcdir/(b+'_Layout_V02.kicad_pcb');sha=hashlib.sha256(pcb.read_bytes()).hexdigest();d=f.open();specs=[(x,None) for x in ['F_Fab','F_Cu','In1_Cu','In2_Cu','In3_Cu','In4_Cu','B_Cu']]+[('F_Fab',(col*105.1,row*43.05,(col+1)*105.1,(row+1)*43.05)) for row in [0,1] for col in [0,1]]
 for i,(layer,quad) in enumerate(specs,1):
  p=d.new_page(width=420*MM,height=297*MM);p.insert_font(fontname='ea',fontfile=r'C:\Windows\Fonts\arial.ttf');p.insert_font(fontname='eb',fontfile=r'C:\Windows\Fonts\arialbd.ttf');p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.78),width=.4)
  p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
  label='Bestückungsdetail '+str(i-7) if quad else layer.replace('_','.')
  p.insert_text((26*MM,15*MM),'ELENA | '+name.replace('_',' ')+' | '+label,fontname='eb',fontsize=15,color=(.043,.145,.27));p.insert_text((26*MM,21*MM),'Elevator Network Assistent · Routingrevision V03 · 6 Kupferlagen · A3 · 13.12.2026 · Blatt '+str(i)+'/'+str(len(specs)),fontname='ea',fontsize=8)
  src=f.open(srcdir/'native_pdf'/(b+'_Layout_V02-'+layer+'.pdf'));clip=f.Rect(*(v*MM for v in quad)) if quad else f.Rect(0,0,210.7*MM,86.6*MM);scale=3.4 if quad else 1.8;ww,hh=clip.width*scale,clip.height*scale;xx=(420*MM-ww)/2;yy=38*MM+(210*MM-hh)/2;p.show_pdf_page(f.Rect(xx,yy,xx+ww,yy+hh),src,0,clip=clip);src.close()
  p.insert_text((12*MM,258*MM),'VOLLSTÄNDIG GEROUTET · Native KiCad-DRC: 0 Regelverletzungen / 0 offene Verbindungen / 0 Schaltplanabweichungen.',fontname='eb',fontsize=8.5,color=(.043,.145,.27))
  p.insert_text((12*MM,265*MM),'PCB 210,2 × 86,1 mm · BOPLA CNC 210.0 · Draufsicht, auch B.Cu nicht gespiegelt · Maßstab '+str(scale)+':1 bei tatsächlicher A3-Druckgröße.',fontname='ea',fontsize=8)
  p.insert_text((12*MM,271*MM),'Zentrale: 6-Lagen-HDI; Laser-VIPPO L1/L2 0,25/0,10 mm; vergrabene Kernvias L2/L5 0,60/0,30 mm; gefüllt und überkupfert.' if b=='Z' else 'I/O: konventioneller 6-Lagen-Aufbau, 1,6 mm; durchkontaktierte Vias 0,60/0,30 mm.',fontname='ea',fontsize=7.8)
  p.insert_text((12*MM,275*MM),'Prototyp; EMV, Stromtragfähigkeit und Signalintegrität separat qualifizieren. Fertigungsvorgaben und Prüfstand: hardware/elena_v02/STATUS.md.',fontname='ea',fontsize=7.5)
  p.insert_text((12*MM,281*MM),'SHA-256 der nativen PCB-Datei: '+sha,fontname='ea',fontsize=6.7)
  p.insert_text((12*MM,285*MM),'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur nach vorheriger schriftlicher Zustimmung · Fremd-Footprints: eigene Lizenzbedingungen.',fontname='ea',fontsize=7.5)
 d.set_metadata({'title':'ELENA | '+name+' | Geroutetes Layout A3 | Routing V03','author':'Jörg Harzmann','subject':'Native KiCad DRC: 0 / 0 / 0; sechs Kupferlagen; Prototyp'});dest=O/('ELENA_'+name+'_Layout_A3_V02.pdf');d.save(dest,garbage=4,deflate=True);print(b,len(d),'A3 layout pages',dest,flush=True)
