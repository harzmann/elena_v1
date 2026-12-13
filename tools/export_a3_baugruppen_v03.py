"""Recompose intact V03 circuit groups as readable, vector A3 PDF volumes.

Electrical KiCad sources remain unchanged. Geometry comes from the matching
V03 native export; every functional group occurs exactly once per board.
"""
from pathlib import Path
import json,sys,shutil,itertools,hashlib,subprocess,collections,zipfile
ROOT=Path(__file__).resolve().parents[1]
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-a3-v03-20261212')
STAGE.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(STAGE/'vendor'))
import pymupdf as pdf
MM=72/25.4
OUT=ROOT/'output/schaltplaene_a3_v03'
SRC=ROOT/'output/schaltplaene_erc_v03'
TITLES={'Z':'Zentrale','S':'Sprechstelle','I':'IO Board','M':'4G VoLTE Board'}
NAMES={'Z':'Zentrale_A3_V03.pdf','S':'Sprechstelle_A3_V03.pdf','I':'IO_Board_A3_V03.pdf','M':'4G_VoLTE_Board_A3_V03.pdf'}
PLAN={
 'Z':[
  ('Versorgung und Schutz',[0,1,2],'L'),
  ('ESP32, Ethernet, microSD und RTC',[6,7,8,9],'P'),
  ('Erweiterungen, USB-C und Reset',[3,4,5],'L'),
  ('SPI-Steuerung und SPE-Anschluesse',[10,11,13],'L'),
  ('SPE-Versorgung und PSE-Leistungsteil',[12,14],'P'),
  ('SPE-Port 1 und 2: Datenuebertrager',[15,17],'L'),
  ('SPE-Port 1: Snubber und SCCP',[16],'L'),
  ('SPE-Port 2: Snubber und SCCP',[18],'L')],
 'S':[
  ('Gleichrichter, PoDL und isolierte Versorgung',[10],'L'),
  ('ESP32, USB-C und Reset',[1,2,3],'L'),
  ('ADIN1110 und analoge Versorgung',[4,5],'L'),
  ('Mikrofon, Lautsprecher und Notruftaster',[6,7,8],'L'),
  ('SPE-Anschluss und MDI-Hybridnetz',[0,9],'L')],
 'I':[
  ('Feldversorgung, Host und Power-on-Reset',[0,1,2],'L'),
  ('Portexpander, Watchdog und Ausgangsfreigabe',[3,4,5,6,7],'L'),
  *[(f'Digitale Eingaenge DI{i+1} und DI{i+2}',[8+i,9+i],'L') for i in range(0,8,2)],
  *[(f'Digitale Ausgaenge DO{i+1} und DO{i+2}',[16+i,17+i],'L') for i in range(0,8,2)]],
 'M':[
  ('Host-Anschluss und Modemversorgung',[0,1,2],'L'),
  ('SIM7600 und SIM-Karte',[8,6],'L'),
  ('UART, PCM-Audio, Status und Service',[3,4,5,7],'L')]
}

def clipped_rect(g):
    # Exclude only the old group heading and underline. They are redrawn in
    # the A3 page layout; all electrical content is below this heading band.
    return pdf.Rect(g['x']*MM,(g['y']+15)*MM,(g['x']+g['w'])*MM,(g['y']+g['h'])*MM)

def analyze():
    (STAGE/'source').mkdir(exist_ok=True)
    geometry=json.loads((STAGE/'report_geometry.json').read_text(encoding='utf-8'))
    allinfo={}
    model=json.loads((SRC/'Schaltungsmodell_V03.json').read_text(encoding='utf-8'))
    for row in geometry:
        b=row['board'];source=SRC/'PDF'/f'{b}_Stromlauf_V03.pdf';local=STAGE/'source'/source.name
        shutil.copyfile(source,local)
        # Local reads avoid thousands of random PDF seeks over SMB.
        doc=pdf.open(local);page=doc[0];drawings=page.get_drawings()
        spans=[s for block in page.get_text('dict')['blocks'] if block['type']==0 for line in block['lines'] for s in line['spans']]
        info={}
        for g in row['layout']:
            area=clipped_rect(g)
            shapes=[d['rect'] for d in drawings if area.contains(d['rect'])]
            texts=[pdf.Rect(s['bbox']) for s in spans if area.contains(pdf.Rect(s['bbox']))]
            rs=shapes+texts;assert rs,(b,g['id'])
            # Explicit coordinate extrema also include horizontal / vertical
            # zero-area paths, which Rect union would otherwise discard.
            bounds=pdf.Rect(min(r.x0 for r in rs),min(r.y0 for r in rs),max(r.x1 for r in rs),max(r.y1 for r in rs))
            clip=bounds+(-2*MM,-2*MM,2*MM,2*MM)
            assert area.contains(bounds),(b,g['id'],'content outside group')
            # No path or text touching the circuit area may be clipped. The
            # oversized page frame is deliberately outside these group areas.
            for d in drawings:
                r=d['rect']
                if area.contains(r):assert clip.contains(r)
            info[g['id']]=dict(title=g['title'],clip=list(clip),w=clip.width/MM,h=clip.height/MM,paths=len(shapes),text_spans=len(texts))
        allinfo[b]=info
        print('Analyzed',b,len(info),'complete groups',flush=True)
    (STAGE/'group_crops.json').write_text(json.dumps(allinfo,indent=2),encoding='utf-8')
    return allinfo

def pack(order,groups,w,h,scale):
    free=[(0.,0.,w,h)];pos={};gap=4.;heading=9.
    for key in order:
        g=groups[key];cw=g['w']*scale+gap;ch=g['h']*scale+heading+gap
        choices=[(min(fw-cw,fh-ch),max(fw-cw,fh-ch),y,x,i) for i,(x,y,fw,fh) in enumerate(free) if cw<=fw+1e-6 and ch<=fh+1e-6]
        if not choices:return None
        *_,i=min(choices);x,y,fw,fh=free[i];pos[key]=(x,y,cw-gap,ch-gap)
        nf=[]
        for a,b,ww,hh in free:
            if x>=a+ww or x+cw<=a or y>=b+hh or y+ch<=b:nf.append((a,b,ww,hh));continue
            if x>a:nf.append((a,b,x-a,hh))
            if x+cw<a+ww:nf.append((x+cw,b,a+ww-x-cw,hh))
            if y>b:nf.append((a,b,ww,y-b))
            if y+ch<b+hh:nf.append((a,y+ch,ww,b+hh-y-ch))
        free=[r for i,r in enumerate(nf) if not any(j!=i and a<=r[0] and b<=r[1] and a+ww>=r[0]+r[2] and b+hh>=r[1]+r[3] and (nf[j]!=r or j<i) for j,(a,b,ww,hh) in enumerate(nf))]
    return pos

def layout(keys,groups,pw,ph):
    # Search all group orders (at most five groups), never rotate the circuit
    # or shrink text below 90% of the checked original drawing.
    orders=list(itertools.permutations(keys));lo=.90;hi=1.35;best=None
    for _ in range(13):
        scale=(lo+hi)/2
        found=next((p for order in orders if (p:=pack(order,groups,pw-16,ph-37,scale))),None)
        if found:lo=scale;best=(scale,found)
        else:hi=scale
    if best is None:
        for order in orders:
            if p:=pack(order,groups,pw-16,ph-37,.9):return .9,p
        raise ValueError(('A3 page too dense',keys))
    return best

def fitted_text(page,rect,text,size,color=(.10,.18,.28),font='helv',align=0):
    n=page.insert_textbox(rect,text,fontsize=size,fontname=font,color=color,align=align)
    assert n>=0,(text,size,rect,n)

def build():
    info=json.loads((STAGE/'group_crops.json').read_text()) if (STAGE/'group_crops.json').exists() else analyze()
    source_audit=json.loads((SRC/'Pruefbericht_ERC_V03.json').read_text(encoding='utf-8'))
    assert source_audit['erc_errors']==0 and source_audit['erc_warnings']==0
    report={'version':'V03 A3','date':'2026-12-13','copyright':'© 2026 Jörg Harzmann','electrical_change':False,'source_erc_errors':0,'source_erc_warnings':0,'boards':[]}
    for b in ['Z','S','I','M']:
        source=STAGE/'source'/f'{b}_Stromlauf_V03.pdf';orig=pdf.open(source);doc=pdf.open();bookmarks=[];pages=[];done=[]
        matched=next(r for r in source_audit['boards'] if r['board']==b)
        assert hashlib.sha256(source.read_bytes()).hexdigest()==matched['pdf_sha256'],(b,'source hash')
        for i,(title,nums,orientation) in enumerate(PLAN[b],1):
            keys=[f'{b}_{j:02}' for j in nums];pw,ph=(420,297) if orientation=='L' else (297,420)
            scale,pos=layout(keys,info[b],pw,ph);assert scale>=.90
            page=doc.new_page(width=pw*MM,height=ph*MM)
            page.draw_rect(pdf.Rect(5*MM,5*MM,(pw-5)*MM,(ph-5)*MM),color=(.58,.64,.70),width=.35)
            fitted_text(page,pdf.Rect(9*MM,7.5*MM,(pw-42)*MM,16*MM),'NOTRUF | '+TITLES[b],13,font='hebo')
            fitted_text(page,pdf.Rect((pw-42)*MM,9*MM,(pw-9)*MM,15*MM),f'A3 | V03 | {i}/{len(PLAN[b])}',8,align=2)
            fitted_text(page,pdf.Rect(9*MM,15.8*MM,(pw-9)*MM,22.8*MM),title,10)
            page.draw_line((9*MM,23*MM),((pw-9)*MM,23*MM),color=(.10,.25,.40),width=.5)
            for key in keys:
                g=info[b][key];x,y,w,h=pos[key];x+=9;y+=26
                block=pdf.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM)
                assert block.x0>=8*MM and block.y0>=25*MM and block.x1<=(pw-7)*MM and block.y1<=(ph-9)*MM
                label=f'{int(key.split("_")[1])+1:02}  '+g['title']
                # Wrap long captions in the reserved nine-mm heading band.
                fitted_text(page,pdf.Rect(x*MM,y*MM,(x+w)*MM,(y+8.5)*MM),label,7.4,font='hebo')
                page.draw_line((x*MM,(y+8)*MM),((x+w)*MM,(y+8)*MM),color=(.67,.73,.79),width=.3)
                dest=pdf.Rect(x*MM,(y+9)*MM,(x+w)*MM,(y+h)*MM)
                page.show_pdf_page(dest,orig,0,clip=pdf.Rect(g['clip']),keep_proportion=True)
                # The exact aspect ratio preserves scale; no circuit clipping.
                assert abs(dest.width/dest.height-g['w']/g['h'])<1e-6
                done.append(key)
            for a,z in itertools.combinations(pos.values(),2):
                ax,ay,aw,ah=a;zx,zy,zw,zh=z
                assert ax+aw<=zx+1e-5 or zx+zw<=ax+1e-5 or ay+ah<=zy+1e-5 or zy+zh<=ay+1e-5
            fitted_text(page,pdf.Rect(9*MM,(ph-10)*MM,(pw-72)*MM,(ph-6)*MM),'Gleichnamige Netzlabels verbinden die Schaltungsteile dieser Baugruppe.  Quelle: KiCad V03, ERC 0 Fehler / 0 Warnungen.',6.7)
            fitted_text(page,pdf.Rect((pw-70)*MM,(ph-10)*MM,(pw-9)*MM,(ph-6)*MM),'© 2026 Jörg Harzmann',6.7,align=2)
            bookmarks.append([1,f'{i:02}  {title}',i]);pages.append({'page':i,'title':title,'orientation':orientation,'width_mm':pw,'height_mm':ph,'scale':round(scale,4),'groups':keys,'placement_mm':pos})
        assert sorted(done)==sorted(info[b]) and len(done)==len(set(done)),(b,'all groups exactly once')
        doc.set_toc(bookmarks);doc.set_metadata({'title':f'Notruf - {TITLES[b]} - A3 V03','author':'Jörg Harzmann','subject':'A3-Druckfassung aus den ERC-geprueften KiCad-V03-Schaltplaenen; unveraenderte Schaltung.','keywords':'© 2026 Jörg Harzmann'})
        path=STAGE/NAMES[b];doc.save(path,garbage=4,deflate=True);doc.close()
        checked=pdf.open(path);assert len(checked)==len(pages)
        for p,r in zip(checked,pages):
            assert abs(p.rect.width/MM-r['width_mm'])<.01 and abs(p.rect.height/MM-r['height_mm'])<.01
            assert '© 2026 Jörg Harzmann' in p.get_text()
        checked.close()
        report['boards'].append(dict(board=b,title=TITLES[b],pdf=NAMES[b],pages=len(pages),parts=matched['parts'],pins=matched['pins'],source_sha256=matched['pdf_sha256'],pdf_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),all_groups_once=True,page_details=pages))
        print('Exported',b,len(pages),'A3 pages; scales',[(p['page'],p['scale']) for p in pages],flush=True)
    (STAGE/'Pruefbericht_A3_V03.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

def publish():
    report=json.loads((STAGE/'Pruefbericht_A3_V03.json').read_text(encoding='utf-8'));assert report.get('visual_review_complete') is True
    OUT.mkdir(parents=True,exist_ok=True)
    for b in ['Z','S','I','M']:shutil.copyfile(STAGE/NAMES[b],OUT/NAMES[b])
    shutil.copyfile(STAGE/'Pruefbericht_A3_V03.json',OUT/'Pruefbericht_A3_V03.json')
    text='# Notruf V03 - A3-Druckfassung\n\n© 2026 Jörg Harzmann\n\nVier getrennte PDF-Dateien, je Baugruppe. Alle Seiten sind A3 (420 x 297 mm oder 297 x 420 mm). Funktionsgruppen bleiben vollstaendig und werden nie an einer Blattkante geteilt. Netzlabels verbinden die Gruppen innerhalb einer Baugruppe. PDF-Lesezeichen fuehren zu den Funktionsblaettern.\n\n'
    text+=''.join(f'- {r["title"]}: {r["pages"]} A3-Blaetter, {r["pdf"]}\n' for r in report['boards'])
    text+='\nDie Vektorgrafik stammt aus den nativen, elektrisch geprueften KiCad-V03-PDFs. Die KiCad-Quellen und die Schaltung wurden fuer diese Druckfassung nicht veraendert. Jede der 63 Funktionsgruppen ist genau einmal enthalten. Der V03-Stand umfasst 633 Bauteile und 2155 physische Pins. ERC des Quellstands: je Baugruppe 0 Fehler / 0 Warnungen; kein neuer elektrischer Entwurf.\n\nFuer den Ausdruck "Tatsaechliche Groesse / 100 %" waehlen; A3-Hoch-/Querformat entsprechend den PDF-Seiten automatisch ausrichten. Die grossen Zentrale-Seiten fuer ESP32 und SPE-Versorgung verwenden Hochformat, die uebrigen Seiten Querformat.\n\nDiese PDFs sind Druckfassungen. Die bearbeitbaren, elektrisch unveraenderten KiCad-Quellen liegen in output/schaltplaene_erc_v03/KiCad und im Paket Schaltplaene_Notruf_V03_KiCad_ERC.zip.\n'
    (OUT/'README_A3_V03.md').write_text(text,encoding='utf-8')
    archive='Schaltplaene_Notruf_A3_V03.zip'
    with zipfile.ZipFile(STAGE/archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in OUT.iterdir():
            if f.is_file():z.write(f,Path('schaltplaene_a3_v03')/f.name)
        z.write(Path(__file__),'tools/export_a3_baugruppen_v03.py')
    with zipfile.ZipFile(STAGE/archive) as z:assert z.testzip() is None
    shutil.copyfile(STAGE/archive,ROOT/'output'/archive)
    for r in report['boards']:
        p=OUT/r['pdf'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['pdf_sha256'];print(p,p.stat().st_size,flush=True)
    print(ROOT/'output'/archive,flush=True)

if __name__=='__main__':
    if '--publish' in sys.argv:publish()
    elif '--analyze' in sys.argv:analyze()
    else:build()
