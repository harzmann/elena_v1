from pathlib import Path
import sys,json
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor');import pymupdf as f
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');O=R/'output/elena_v02/PDF';S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02');MM=72/25.4
for b,name,w in [('Z','Zentrale',210.2),('I','IO_Board',210.2),('M','4G_LTE_Board',103.1)]:
 d=f.open();specs=[(x,None) for x in ['F_Fab','F_Cu','In1_Cu','In2_Cu','B_Cu']]
 if b!='M':specs += [('F_Fab',(col*w/2,row*43.05,(col+1)*w/2,(row+1)*43.05)) for row in [0,1] for col in [0,1]]
 for i,(layer,quad) in enumerate(specs,1):
  p=d.new_page(width=420*MM,height=297*MM);p.insert_font(fontname='ea',fontfile=r'C:\Windows\Fonts\arial.ttf');p.insert_font(fontname='eb',fontfile=r'C:\Windows\Fonts\arialbd.ttf');p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.78),width=.4)
  p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
  suffix=' · Bestückungsdetail '+str(i-5) if quad else ''
  p.insert_text((26*MM,15*MM),'ELENA | '+name.replace('_',' ')+' | '+layer.replace('_','.')+suffix,fontname='eb',fontsize=15,color=(.043,.145,.27));p.insert_text((26*MM,21*MM),'Elevator Network Assistent · KiCad 9 · A3 · 13.12.2026 · Blatt '+str(i)+'/'+str(len(specs)),fontname='ea',fontsize=8)
  src=f.open(S/b/(b+'_Layout_native_A3_V02.pdf')/(b+'_Layout_V02-'+layer+'.pdf'));clip=f.Rect(*(v*MM for v in quad)) if quad else f.Rect(0,0,(w+.5)*MM,86.6*MM);scale=3.4 if quad else 2.45 if b=='M' else 1.8;ww,hh=clip.width*scale,clip.height*scale;xx=(420*MM-ww)/2;yy=40*MM+(210*MM-hh)/2;p.show_pdf_page(f.Rect(xx,yy,xx+ww,yy+hh),src,0,clip=clip);src.close()
  status='Gerouteter Prototyp: native DRC 0 Regelverletzungen / 0 offene Verbindungen / 0 Schaltplanabweichungen.' if b=='M' else 'PLATZIERUNGSSTAND · VERDRAHTUNG UNVOLLSTÄNDIG · KEINE FERTIGUNGSFREIGABE'
  p.insert_text((12*MM,265*MM),status,fontname='eb',fontsize=9,color=(.043,.145,.27) if b=='M' else (.65,.25,.05));p.insert_text((12*MM,272*MM),'Vektorexport aus der nativen KiCad-Datei; Maßstab '+str(scale)+':1 bei tatsächlicher A3-Druckgröße. Details und Grenzen: hardware/elena_v02/STATUS.md.',fontname='ea',fontsize=8);p.insert_text((12*MM,285*MM),'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur nach vorheriger schriftlicher Zustimmung · Fremd-Footprints: eigene Lizenzbedingungen.',fontname='ea',fontsize=7.5)
 d.set_metadata({'title':'ELENA | '+name+' | Layout A3 V02','author':'Jörg Harzmann','subject':'Gerouteter Prototyp' if b=='M' else 'Unvollständig gerouteter Entwicklungsstand'});d.save(O/('ELENA_'+name+'_Layout_A3_V02.pdf'),garbage=4,deflate=True);print(b,len(d),'A3 layout pages',flush=True)
