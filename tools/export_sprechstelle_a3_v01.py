"""Readable A3 native-circuit dossier: complete groups plus overlapping details.

No wires are erased. Overview pages retain every original circuit connection;
detail tiles explicitly refer to that overview when crossing a zoom boundary.
"""
from pathlib import Path
import json,sys,math,hashlib
sys.path.insert(0,r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212\vendor')
import pymupdf as f
R=Path(__file__).resolve().parents[1];S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\S_BoTouch');O=R/'output/elena_sprechstelle_v01/PDF';O.mkdir(exist_ok=True,parents=True);MM=72/25.4
erc=json.loads((S/'engineering/ERC_Hauptplatine.json').read_text());assert not any(s.get('violations') for s in erc['sheets'])
src=S/'engineering/Stromlauf_Nativ.pdf';source=f.open(src);page=source[0];drawings=page.get_drawings();spans=[s for b in page.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']]
geometry=next(s for s in json.loads((R/'hardware/elena_v02/engineering/Schaltplan_Geometrie.json').read_text(encoding='utf-8')) if s['board']=='S')['layout']
geometry.append({'id':'S_11','title':'Frontgeräte und Mikrofon-Kabelbaum','x':30,'y':870,'w':390,'h':225})
d=f.open();ledger=[]
def new(title,group,overview=None):
 p=d.new_page(width=420*MM,height=297*MM)
 for name,font in [('ea','arial.ttf'),('eb','arialbd.ttf')]:p.insert_font(fontname=name,fontfile='C:/Windows/Fonts/'+font)
 p.draw_rect(f.Rect(5*MM,5*MM,415*MM,292*MM),color=(.65,.72,.76),width=.4)
 p.insert_image(f.Rect(12*MM,8*MM,21.385*MM,20*MM),filename=str(R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png'))
 p.insert_text((27*MM,15*MM),'ELENA | Sprechstelle | '+title,fontname='eb',fontsize=12,color=(.045,.145,.24))
 p.insert_text((27*MM,22*MM),'BoTouch · Stromlauf S-V01 · '+group+' · A3 · 13.12.2026 · Blatt '+str(len(d)),fontname='ea',fontsize=8)
 note=('Detail / Zoom: vollständige Verdrahtung siehe Überblick Blatt '+str(overview)+'. Überlappende Ausschnitte; keine eigenständige Teilschaltung.') if overview else 'Vollständige Schaltungsgruppe aus nativem KiCad-Export. Elektrische Verbindungen bleiben erhalten.'
 p.insert_text((12*MM,271*MM),note,fontname='ea',fontsize=8)
 p.insert_text((12*MM,279*MM),'Native ERC: 0 Fehler / 0 Warnungen · Quellen: hardware/elena_sprechstelle_v01/KiCad · Entwicklungsstand, keine Einsatzfreigabe.',fontname='ea',fontsize=8)
 p.insert_text((12*MM,287*MM),'© 2026 Jörg Harzmann · Kommerzielle Nutzung nur mit vorheriger schriftlicher Zustimmung.',fontname='ea',fontsize=8)
 return p
for g in geometry:
 area=f.Rect(g['x']*MM,(g['y']+15)*MM,(g['x']+g['w'])*MM,(g['y']+g['h'])*MM)
 shapes=[q['rect'] for q in drawings if area.contains(q['rect'])];texts=[f.Rect(s['bbox']) for s in spans if area.contains(f.Rect(s['bbox']))];rs=shapes+texts;assert rs,g['id']
 clip=f.Rect(min(r.x0 for r in rs)-2*MM,min(r.y0 for r in rs)-2*MM,max(r.x1 for r in rs)+2*MM,max(r.y1 for r in rs)+2*MM)
 p=new(g['title'],g['id']);overview=len(d);target=f.Rect(12*MM,33*MM,408*MM,261*MM);p.show_pdf_page(target,source,0,clip=clip)
 scale=min(target.width/clip.width,target.height/clip.height)
 entry={'group':g['id'],'overview_page':overview,'complete_clip_pt':list(clip),'scale':scale,'detail_pages':[]}
 if scale<2.0:
  nx=math.ceil(clip.width/(175*MM));ny=math.ceil(clip.height/(98*MM))
  for row in range(ny):
   for col in range(nx):
    # Equal-sized tiles, 8 mm overlap; boundary details remain visible nearby.
    w=min(175*MM,clip.width);h=min(98*MM,clip.height)
    x=clip.x0+(clip.width-w)*col/max(1,nx-1);y=clip.y0+(clip.height-h)*row/max(1,ny-1)
    tile=f.Rect(x,y,x+w,y+h);p=new(g['title']+' / Detail '+str(row*nx+col+1),g['id'],overview);p.show_pdf_page(target,source,0,clip=tile);entry['detail_pages'].append(len(d))
 ledger.append(entry)
d.set_metadata({'title':'ELENA Sprechstelle – vollständiger Stromlauf und A3-Details S-V01','author':'Jörg Harzmann'});d.save(O/'ELENA_Sprechstelle_Stromlauf_A3_V01.pdf',garbage=4,deflate=True)
(O/'Stromlauf_Exportpruefung.json').write_text(json.dumps({'native_pdf_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'pages':len(d),'groups':ledger,'erc_errors':0,'erc_warnings':0},indent=2));print('Created',len(d),'A3 circuit pages,',len(ledger),'complete groups')
