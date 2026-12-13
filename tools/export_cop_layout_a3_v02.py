"""A3 layout dossier from native vector plots; no graphical routing substitution.
©2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP2');O=R/'output/elena_cop_v02/PDF';MM=72/25.4
variant=sys.argv[1];report=json.loads((S/('DRC_'+variant+'.json')).read_text(encoding='utf-8'));assert all(not report.get(n) for n in ['violations','unconnected_items','schematic_parity']), 'Native DRC not clean'
sha=hashlib.sha256((S/'KiCad'/variant/('ELENA_COP_'+variant+'_V02.kicad_pcb')).read_bytes()).hexdigest()
for v in [variant]:
 d=f.open()
 def page(title,scale):
  p=d.new_page(width=297*MM,height=420*MM)
  for n,ff in [('ea','arial.ttf'),('eb','arialbd.ttf')]:p.insert_font(fontname=n,fontfile='C:/Windows/Fonts/'+ff)
  p.draw_rect(f.Rect(5*MM,5*MM,292*MM,415*MM),color=(.65,.72,.76),width=.4);p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
  p.insert_text((27*MM,15*MM),'ELENA COP-'+v+' | '+title,fontname='eb',fontsize=12,color=(.04,.14,.24));p.insert_text((27*MM,22*MM),'A3 · COP-V02 · '+scale+' · Blatt '+str(len(d)),fontname='ea',fontsize=8)
  for y,t in [(392,'6 Lagen HDI1+4+1 / 1,2mm · native DRC: 0 Fehler / 0 Warnungen / 0 offene Verbindungen'),(398,'Via-in-Pad: gefüllt und überkupfert; Lagen-/Bohrplan und Fertigungshinweise beachten.'),(404,'©2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung.'),(410,'Entwicklungsentwurf. Originalmuster, Funktion, Thermik und EMV noch zu qualifizieren.')]:p.insert_text((12*MM,y*MM),t,fontname='ea',fontsize=7.1)
  return p
 def plot(p,layer,clip,target):
  src=f.open(S/('Layout_'+v+'.pdf')/('Layout_Plot_'+v+'-'+layer+'.pdf'));p.show_pdf_page(f.Rect(*(x*MM for x in target)),src,0,clip=f.Rect(*(x*MM for x in clip)),keep_proportion=True);src.close()
 for layer in ['F_Fab','B_Fab','F_Cu','In1_Cu','In2_Cu','In3_Cu','In4_Cu','B_Cu']:
  p=page(layer.replace('_','.')+' / vollständige Ansicht','2,5:1');plot(p,layer,[29.7,29.7,95.3,160.3],[66.5,35,230.5,361.5]);p.insert_text((12*MM,378*MM),'Alle Lagen in derselben Durchsicht von vorn; B.Fab ist hier bewusst nicht gespiegelt.',fontname='ea',fontsize=8)
 for layer in ['F_Fab','B_Fab']:
  for lo,hi in [(0,67),(63,130)]:
   p=page(layer.replace('_','.')+' / Detail y'+str(lo)+'–'+str(hi)+'mm','4:1');plot(p,layer,[29.7,29.7+lo,95.3,30.3+hi],[17.3,46,279.7,46+(hi-lo+.6)*4]);p.insert_text((12*MM,355*MM),'Überlappende Detailansicht; Beschriftung entspricht den nativen Bauteilreferenzen.',fontname='ea',fontsize=8)
 p=page('Lagenaufbau und Fertigung','Maße in mm');text=['Platine65 x130mm; vierNPTH4,5mm / Raster57 x122mm.','1,200mm inkl. Masken; sechs Kupferlagen / HDI1+4+1.','F.Cu35µm /75µm Dielektrikum / In1.Cu18µm /200µm /','In2.Cu18µm /488µm Kern / In3.Cu18µm /200µm /','In4.Cu18µm /75µm Dielektrikum / B.Cu35µm; Masken je10µm.','','Durchgangsvias mindestens0,50/0,20mm. Thermalvias0,60/0,30mm.','Diese PCB-Vias unter Komponenten: harzgefüllt und kupferverkeppt,','IPC4761TypVII; bündige planare Oberfläche auf beiden Seiten.','Laser-Microvias0,25/0,10mm: F–In1 oder B–In4; kupfergefüllt.','Vergrabene Kernvias gegebenenfalls In1–In4; Bohrdateien maßgebend.','Echte Anschlussbohrungen von Steckern/Wandler sind nicht zu füllen.','','Mindestleiter0,15mm; Regelabstand0,20mm, lokal mindestens0,15mm.','Primär–Sekundär3mm; unabhängige Feldeingänge2mm.','Schirm und SPE-Leiter am J1 gemäß eigenen2-mm-Regeln.','SELV-Entwurf; Abstände sind keine Sicherheitszertifizierung.','','COP-E: Mikrofon/LEDs THT, Lautsprecherhalter mit drei M2-NPTH.','USB-C links; COP-E zusätzlich dreiNPTH2,2mm / isolierende M2-Halter.','Fertiger muss Aufbau, Mikrovia-/VIP-Prozess und Toleranzen bestätigen.','','SHA256 Hauptplatine COP-'+v+':',sha]
 for i,t in enumerate(text):p.insert_text((16*MM,(42+i*9)*MM),t,fontname='ea',fontsize=9 if len(t)<75 else 7)
 d.set_metadata({'title':'ELENA COP-'+v+' Platinenlayout A3','author':'Jörg Harzmann'});d.save(O/('ELENA_COP_'+v+'_Layout_A3_V02.pdf'),garbage=4,deflate=True)
print('Two native A3 layout dossiers,13 pages each')
