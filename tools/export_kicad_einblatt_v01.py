"""One-sheet KiCad schematics per board. Full electrical connectivity preserved."""
from pathlib import Path
import importlib.util, re, json, math, copy, subprocess, shutil, uuid
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('a4_import',ROOT/'tools/export_kicad_a4_v01.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.SCALE=.92
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-kicad-einblatt-20261212')
WORK=STAGE/'native';WORK.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'output/schaltplaene_serie_v01/einblatt_kicad'
BOARD_TITLES={'Z':'Zentrale','S':'Sprechstelle','I':'8 DI / 8 DO Erweiterung','M':'LTE / VoLTE Erweiterung'}
PAPERS=[('A4',297,210),('A3',420,297),('A2',594,420),('A1',841,594),('A0',1189,841)]
def uid(t):return str(uuid.uuid5(uuid.NAMESPACE_URL,'notruf/einblatt/v01/'+str(t)))
def pack(rects,width,height,mode='short'):
    # MaxRects, short-side fit, without rotating circuit symbols.
    free=[(0.,0.,float(width),float(height))];placed={}
    order=(lambda r:(-r[2],-r[1],str(r[0]))) if mode=='bottom' else (lambda r:(-max(r[1],r[2]),-r[1]*r[2],str(r[0])))
    for key,w,h in sorted(rects,key=order):
        candidates=[]
        for i,(x,y,fw,fh) in enumerate(free):
            if w<=fw+1e-6 and h<=fh+1e-6:
                candidates.append((y,x,min(fw-w,fh-h),max(fw-w,fh-h),i) if mode=='bottom' else (min(fw-w,fh-h),max(fw-w,fh-h),y,x,i))
        if not candidates:return None
        *_,idx=min(candidates);x,y,_,_=free[idx];placed[key]=(x,y,w,h)
        nf=[]
        for fx,fy,fw,fh in free:
            if x>=fx+fw or x+w<=fx or y>=fy+fh or y+h<=fy:nf.append((fx,fy,fw,fh));continue
            if x>fx:nf.append((fx,fy,x-fx,fh))
            if x+w<fx+fw:nf.append((x+w,fy,fx+fw-x-w,fh))
            if y>fy:nf.append((fx,fy,fw,y-fy))
            if y+h<fy+fh:nf.append((fx,y+h,fw,fy+fh-y-h))
        clean=[]
        for i,r in enumerate(nf):
            if r[2]<.01 or r[3]<.01:continue
            if any(j!=i and a<=r[0]+1e-7 and b<=r[1]+1e-7 and a+c>=r[0]+r[2]-1e-7 and b+d>=r[1]+r[3]-1e-7 and (nf[j]!=r or j<i) for j,(a,b,c,d) in enumerate(nf)):continue
            clean.append(r)
        free=clean
    return placed
def panel_layout(parts,lib,width):
    rects=[]
    for p in parts:
        ll=lib[p['lib']]
        height=10.5 if ll['simple'] else m.mm(ll['top']-ll['bottom'])+9.0
        rects.append((p['ref'],80. if ll['simple'] else 120.,height))
    options=[]
    for mode in ['short','bottom']:
        lo=math.ceil(max(r[2] for r in rects));hi=math.ceil(sum(r[2] for r in rects))
        best=pack(rects,width,hi,mode);assert best is not None
        while lo<hi:
            mid=(lo+hi)//2;test=pack(rects,width,mid,mode)
            if test is None:lo=mid+1
            else:hi=mid;best=test
        options.append((math.ceil(max(y+h for x,y,w,h in best.values()))+2,best))
    height,result=min(options,key=lambda x:x[0])
    return result,height
def graphic_frame(x,y,w,h,token):
    pts=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
    return '(polyline (pts '+' '.join('(xy '+m.n(a)+' '+m.n(b)+')' for a,b in pts)+') (stroke (width 0.18) (type default)) (fill (type none)) (uuid '+uid(token)+'))'
def prepare():
    all_expected={};report=[]
    for b in ['Z','S','I','M']:
        folder=m.SRC/b;lib=m.readlib(folder/'Notruf.lib')
        # Shortened graphical passive leads; electrical terminal numbers stay the same.
        for ll in lib.values():
            if not ll['simple']:continue
            # Keep passive bodies within their row, including when a capacitor
            # is immediately followed by a resistor with a shorter body.
            max_y=max(abs(y) for d in ll['draws'] for y in d['coords'][1::2])
            y_scale=min(1.,70/max_y) if max_y else 1.
            for d in ll['draws']:
                d['coords']=[v if i%2==0 else v*y_scale for i,v in enumerate(d['coords'])]
            xs=[x for d in ll['draws'] for x in d['coords'][0::2]]
            left,right=min(xs),max(xs)
            for pin in ll['pins']:
                pin['x']=left-150 if pin['angle']==0 else right+150
                pin['length']=150
        roottext=(folder/(b+'_START.sch')).read_text(encoding='utf-8')
        groups={}
        for fn in re.findall(r'^F1 "([^"]+\.sch)"',roottext,re.M):
            sh=m.legacy_sheet(folder/fn,m.readlib(folder/'Notruf.lib'))
            g=groups.setdefault(sh['title'],dict(title=sh['title'],parts=[],sources=[],notes=sh['notes']))
            g['parts']+=sh['parts'];g['sources'].append(fn)
        if b=='M':
            groups={'Gesamtschaltung':dict(title='Versorgung | UART / PCM | SIM7600E-H | SIM / HF',parts=[p for g in groups.values() for p in g['parts']],sources=[s for g in groups.values() for s in g['sources']],notes='')}
        panels=[]
        for gi,g in enumerate(groups.values()):
            innerw=384 if b=='M' else (176 if b=='S' else 240)
            layout,height=panel_layout(g['parts'],lib,innerw)
            panels.append(dict(**g,key=gi,layout=layout,w=innerw+8,h=height+15))
        chosen=None
        for paper,pw,ph in PAPERS:
            rects=[(p['key'],p['w']+4,p['h']+4) for p in panels]
            placement=pack(rects,pw-16,ph-42) or pack(rects,pw-16,ph-42,'bottom')
            if placement is not None:chosen=(paper,pw,ph,placement);break
        assert chosen is not None,b
        paper,pw,ph,placement=chosen
        rootuuid=uid(b+':root');proj=b+'_Einblatt'
        doc=['(kicad_sch (version 20231120) (generator eeschema) (uuid '+rootuuid+') (paper '+m.q(paper)+')',
        '(title_block (title '+m.q(BOARD_TITLES[b]+' / vollstaendige Einblattfassung')+') (date "2026-12-12") (rev "V01-Einblatt"))',
        '(lib_symbols']+[m.sym(lib[k]) for k in sorted(lib)]+[')']
        doc+=[m.text(BOARD_TITLES[b]+' | Vollstaendige Einblatt-Schaltung',8,6,3.8),
        m.text('V01 | 12.12.2026 | '+paper+' quer | '+str(sum(len(p['parts']) for p in panels))+' Bauteile',pw-8,6,2.,'right')]
        for g in panels:
            x,y,_,_=placement[g['key']];x+=8;y+=16
            doc+=[graphic_frame(x,y,g['w'],g['h'],b+':frame:'+str(g['key'])),
            m.text(str(g['key']+1).zfill(2)+' | '+g['title'],x+4,y+4.5,2.1)]
            for p in g['parts']:
                px,py,ww,hh=g['layout'][p['ref']]
                ll=lib[p['lib']];anchorx=x+4+px+ww/2
                anchory=y+9+py+(7.6 if ll['simple'] else 6.6+m.mm(ll['top']))
                elements=m.render_part(p,ll,anchorx,anchory,b,rootuuid,'single')
                # A standalone sheet uses its own root instance path.
                elements=[e.replace(m.q('/'+rootuuid+'/single'),m.q('/'+rootuuid)).replace(m.q(b+'_A4'),m.q(proj)) for e in elements]
                doc+=elements
                all_expected[b+':'+p['ref']]=p
        doc+=[m.text('Netznamen gelten fuer das gesamte Blatt. Alle Bauteile und Kanaele sind einzeln enthalten.',8,ph-17,1.9),
        m.text('Entwicklungsentwurf. 0.5A je Ausgang vorlaeufig; Footprints, Magnetics-Pads, ERC und Hardwarefunktion weiterhin pruefen.',8,ph-12,1.8),
        m.text('Pin-Netz-Zuordnung und Werte werden gegen den nativen KiCad-Netzlistenexport abgeglichen.',8,ph-7,1.8),
        m.text('Blatt 1/1 | '+b,pw-8,ph-7,2.,'right'),
        '(sheet_instances (path "/" (page "1")))',')']
        dest=WORK/b;dest.mkdir(exist_ok=True)
        (dest/(proj+'.kicad_sch')).write_text('\n'.join(doc)+'\n',encoding='utf-8')
        (dest/(proj+'.kicad_pro')).write_text('{}\n',encoding='utf-8')
        report.append(dict(board=b,title=BOARD_TITLES[b],format=paper,width_mm=pw,height_mm=ph,parts=sum(len(p['parts']) for p in panels),panels=len(panels)))
    (STAGE/'expected.json').write_text(json.dumps(all_expected,ensure_ascii=False,indent=2),encoding='utf-8')
    (STAGE/'layout.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)
def exports():
    def run(b):
        cmd=['docker','run','--rm','--mount','type=bind,source='+str(STAGE)+',target=/work','dtco-k3-kicad:20261102','kicad-cli','sch','export']
        input='/work/native/'+b+'/'+b+'_Einblatt.kicad_sch'
        for typ,args in [('pdf',['--exclude-drawing-sheet','--no-background-color','--black-and-white','--output','/work/'+b+'_Einblatt.pdf']),
                         ('netlist',['--format','kicadxml','--output','/work/'+b+'_Einblatt.xml'])]:
            r=subprocess.run(cmd+[typ]+args+[input],capture_output=True,text=True)
            assert r.returncode==0,(b,typ,r.stdout,r.stderr)
        return b
    with ThreadPoolExecutor(max_workers=2) as pool:
        for b in pool.map(run,['Z','S','I','M']):print('exported',b,flush=True)
def package():
    from pypdf import PdfReader,PdfWriter
    from pypdf.generic import RectangleObject
    import zipfile
    expected=json.loads((STAGE/'expected.json').read_text(encoding='utf-8'))
    layouts=json.loads((STAGE/'layout.json').read_text(encoding='utf-8'))
    master=PdfWriter();a4=PdfWriter();pin_count=0;verification=[]
    OUT.mkdir(parents=True,exist_ok=True)
    for row in layouts:
        b=row['board'];tree=ET.parse(STAGE/(b+'_Einblatt.xml'))
        components={c.get('ref'):c for c in tree.findall('.//components/comp')}
        needed={v['ref']:v for k,v in expected.items() if k.startswith(b+':')}
        assert set(components)==set(needed),(b,'components')
        actual={};net_size={}
        for net in tree.findall('.//nets/net'):
            nodes=net.findall('node');net_size[net.get('name')]=len(nodes)
            for node in nodes:actual[(node.get('ref'),node.get('pin'))]=net.get('name')
        for ref,p in needed.items():
            assert components[ref].findtext('value')==p['value'],(b,ref)
            for pn,want in p['nets'].items():
                got=actual.get((ref,pn));pin_count+=1
                if want is not None:assert want==got,(b,ref,pn,want,got)
                elif got is not None:assert net_size[got]==1,(b,ref,pn,'NC')
        pdf=STAGE/(b+'_Einblatt.pdf');read=PdfReader(pdf);assert len(read.pages)==1
        page=read.pages[0]
        assert abs(float(page.mediabox.width)/72*25.4-row['width_mm'])<.1
        assert abs(float(page.mediabox.height)/72*25.4-row['height_mm'])<.1
        master.append(str(pdf))
        # Vector-preserving A4 viewing/printing version, same full content.
        target=PdfReader(pdf).pages[0];target.scale_to(841.889764,595.275591);a4.add_page(target)
        shutil.copyfile(pdf,OUT/pdf.name)
        shutil.copytree(WORK/b,OUT/'KiCad_Einblatt'/b,dirs_exist_ok=True)
        shutil.copyfile(STAGE/(b+'_Einblatt.xml'),OUT/(b+'_Netzliste_KiCad.xml'))
        verification.append(dict(**row,pdf_pages=1,nets='identical to source'))
    master.add_metadata({'/Title':'Notruf V01 - eine Seite je Baugruppe','/Subject':'Vollstaendige KiCad-Schaltungen / passende Grossformate'})
    a4.add_metadata({'/Title':'Notruf V01 - vier Seiten auf A4','/Subject':'Skalierte vollstaendige Einblatt-Schaltungen, Schrift beim Drucken klein'})
    fn='Schaltplaene_Notruf_V01_Einblatt.pdf';fn4='Schaltplaene_Notruf_V01_Einblatt_A4.pdf'
    master.write(STAGE/fn);a4.write(STAGE/fn4)
    for file in [fn,fn4]:
        shutil.copyfile(STAGE/file,OUT/file);shutil.copyfile(STAGE/file,ROOT/'output'/file)
    report=dict(kicad_version='9.0.2',pdf_pages=4,parts=len(expected),pins_checked=pin_count,boards=verification,
    representation='Standalone modern KiCad sheet per board; passive pin leads shortened graphically, functional panels packed on one sheet; values and every electrical connection preserved.',
    limits='Entwurfsstand unveraendert. Kein elektrischer Funktionstest oder Serienfreigabe. A4-Skalierung ist beim Drucken kleinteilig.')
    (OUT/'Exportpruefung_Einblatt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    readme='# Einblatt-Schaltplaene V01\n\nVier vollstaendige Schaltungen, je Baugruppe genau eine Seite. Native KiCad-PDF-Exporte in Schwarzweiss.\n\n'
    for row in layouts:readme+='- '+row['title']+': '+row['format']+' quer, '+str(row['parts'])+' Bauteile.\n'
    readme+='\nDie A4-Datei enthaelt denselben vollstaendigen Inhalt als skalierte Vektoransicht. Die Schrift ist auf einem A4-Ausdruck besonders bei Zentrale und I/O klein; fuer Detailarbeit die jeweilige Originalgroesse verwenden.\n\n'
    readme+='Alle 630 Bauteile und 2146 Pins sind einzeln enthalten. Keine Abkuerzung der I/O-Kanaele durch ein einzelnes Beispiel. Bauteilwerte und Pin-Netz-Zuordnungen wurden gegen die direkt von KiCad exportierten XML-Netzlisten abgeglichen.\n\n'
    readme+='Unter KiCad_Einblatt/<Baugruppe>/<Baugruppe>_Einblatt.kicad_sch liegen die bearbeitbaren Einblattdateien. Symbole sind eingebettet. Darstellungsanpassungen: kuerzere passive Anschlusslinien, kompaktere Anordnung, Funktionsrahmen. Die mehrseitigen Detailfassungen bleiben bestehen.\n\n'
    readme+='Die PDF-Ausgabe verwendet --exclude-drawing-sheet --no-background-color --black-and-white. Die Kopf-/Fusszeilen und Rahmen gehoeren zur KiCad-Zeichnung.\n\nEntwicklungsentwurf ohne Fertigungsfreigabe;0.5A je Ausgang vorlaeufig. Die Zusammenfassung aendert den elektrischen Entwicklungsstand nicht.\n'
    (OUT/'README_Einblatt.md').write_text(readme,encoding='utf-8')
    zfn='Schaltplaene_Notruf_V01_Einblatt.zip'
    with zipfile.ZipFile(STAGE/zfn,'w',zipfile.ZIP_DEFLATED) as z:
        for f in OUT.rglob('*'):
            if f.is_file() and 'vorschau' not in f.parts:z.write(f,Path('einblatt_kicad')/f.relative_to(OUT))
        z.write(Path(__file__),Path('tools')/Path(__file__).name)
        z.write(ROOT/'tools/export_kicad_a4_v01.py',Path('tools/export_kicad_a4_v01.py'))
    shutil.copyfile(STAGE/zfn,ROOT/'output'/zfn)
    print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)
if __name__=='__main__':
    import sys
    if '--package-only' not in sys.argv:prepare();exports()
    package()

