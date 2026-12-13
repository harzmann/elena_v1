"""Import existing KiCad legacy sheets, reflow a separate A4 copy, export using real KiCad CLI."""
from pathlib import Path
import re,json,uuid,subprocess,csv,shutil,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'output/schaltplaene_serie_v01/kicad_legacy'
STAGE=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-kicad-a4-20261212')
WORK=STAGE/'a4'
WORK.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'output/schaltplaene_serie_v01/a4_kicad'
SCALE=.96
def q(s):return json.dumps(str(s),ensure_ascii=False)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'notruf/kicad/a4/v01/'+str(s)))
def mm(n):return float(n)*.0254*SCALE
def n(x):return f'{float(x):.5f}'.rstrip('0').rstrip('.') or '0'
def ef(size,justify='',hide=False):
    return '(effects (font (size '+n(size)+' '+n(size)+'))'+(' (justify '+justify+')' if justify else '')+(' hide' if hide else '')+')'
def text(s,x,y,size=1.6,justify='left'):
    return '(text '+q(s)+' (at '+n(x)+' '+n(y)+' 0) '+ef(size,justify)+' (uuid '+uid('text:'+str(x)+':'+str(y)+':'+s)+'))'
def readlib(path):
    t=path.read_text(encoding='utf-8-sig');out={}
    for name,block in re.findall(r'^DEF (\S+)[^\n]*\n(.*?)^ENDDEF',t,re.M|re.S):
        pp=[];draws=[]
        for ln in block.splitlines():
            tok=ln.split()
            if not tok:continue
            if tok[0]=='X':
                pp.append(dict(name=tok[1],num=tok[2],x=int(tok[3]),y=int(tok[4]),length=int(tok[5]),angle={'R':0,'L':180,'U':90,'D':270}[tok[6]]))
            elif tok[0]=='S':draws.append(dict(kind='rect',coords=list(map(int,tok[1:5])),fill=tok[-1],width=int(tok[7])))
            elif tok[0]=='P':
                count=int(tok[1]);draws.append(dict(kind='poly',coords=list(map(int,tok[5:5+count*2])),fill=tok[-1],width=int(tok[4])))
        ys=[p['y'] for p in pp]
        for d in draws:ys+=d['coords'][1::2]
        out[name]=dict(name=name,pins=pp,draws=draws,top=max(ys,default=0),bottom=min(ys,default=0),simple=all(p['name']=='~' for p in pp))
    return out
def legacy_sheet(path,lib):
    t=path.read_text(encoding='utf-8-sig')
    title=re.search(r'^Title "([^"]*)"',t,re.M).group(1)
    labels={(int(x),int(y)):v for x,y,v in re.findall(r'^Text GLabel (-?\d+) (-?\d+)[^\n]*\n([^\n]+)',t,re.M)}
    wires=[tuple(map(int,m)) for m in re.findall(r'^Wire Wire Line\n\s*(-?\d+) (-?\d+) (-?\d+) (-?\d+)',t,re.M)]
    ncs={tuple(map(int,m)) for m in re.findall(r'^NoConn ~ (-?\d+) (-?\d+)',t,re.M)}
    notes=re.findall(r'^Text Notes [^\n]*\n([^\n]*)',t,re.M)
    parts=[]
    for block in re.findall(r'^\$Comp\n(.*?)^\$EndComp',t,re.M|re.S):
        name,ref=re.search(r'^L (?:Notruf:)?(\S+) (\S+)',block,re.M).groups()
        x,y=map(int,re.search(r'^P (-?\d+) (-?\d+)',block,re.M).groups())
        val=re.search(r'^F 1 "([^"]*)"',block,re.M).group(1)
        ds=re.search(r'^F 3 "([^"]*)"',block,re.M)
        assert '\t1 0 0 -1' in block,(path,ref,'unsupported orientation')
        nets={}
        for p in lib[name]['pins']:
            pos=(x+p['x'],y-p['y'])
            if pos in ncs:nets[p['num']]=None;continue
            found=[]
            for x1,y1,x2,y2 in wires:
                if pos==(x1,y1):found.append(labels.get((x2,y2)))
                elif pos==(x2,y2):found.append(labels.get((x1,y1)))
            assert len(found)==1 and found[0] is not None,(path,ref,p['num'],found)
            nets[p['num']]=found[0]
        parts.append(dict(ref=ref,lib=name,value=val,datasheet=ds.group(1) if ds else '',nets=nets))
    return dict(title=title,source=path.name,parts=parts,notes=' '.join(notes))
def sym(lib):
    name=lib['name'];sn=name
    pp=['(symbol '+q('Notruf:'+name)]
    if lib['simple']:pp+=['(pin_numbers hide)','(pin_names hide)']
    else:pp+=['(pin_names (offset 0.508))']
    pp+=['(in_bom yes) (on_board yes)',
    '(property "Reference" "U" (at 0 0 0) '+ef(1.8)+')',
    '(property "Value" '+q(name)+' (at 0 0 0) '+ef(1.8)+')',
    '(symbol '+q(sn+'_0_1')]
    for d in lib['draws']:
        co=d['coords'];stroke='(stroke (width '+n(mm(d['width']))+') (type default))'
        fill='(fill (type '+('background' if d['fill'].lower()=='f' else 'none')+'))'
        if d['kind']=='rect':pp+=['(rectangle (start '+n(mm(co[0]))+' '+n(mm(co[1]))+') (end '+n(mm(co[2]))+' '+n(mm(co[3]))+') '+stroke+' '+fill+')']
        else:
            pts=' '.join('(xy '+n(mm(co[i]))+' '+n(mm(co[i+1]))+')' for i in range(0,len(co),2))
            pp+=['(polyline (pts '+pts+') '+stroke+' '+fill+')']
    pp+=[')','(symbol '+q(sn+'_1_1')]
    for p in lib['pins']:
        pp+=['(pin passive line (at '+n(mm(p['x']))+' '+n(mm(p['y']))+' '+str(p['angle'])+') (length '+n(mm(p['length']))+') (name '+q(p['name'])+' '+ef(1.6)+') (number '+q(p['num'])+' '+ef(1.25)+'))']
    return '\n'.join(pp+['))'])
def prop(name,value,x,y,hide=False):
    return '(property '+q(name)+' '+q(value)+' (at '+n(x)+' '+n(y)+' 0) '+ef(1.8,hide=hide)+')'
def render_part(p,lib,x,y,board,rootuuid,sheetuuid):
    token=board+':'+p['ref'];out=[]
    out+=['(symbol (lib_id '+q('Notruf:'+lib['name'])+') (at '+n(x)+' '+n(y)+' 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid '+uid(token)+')',
    prop('Reference',p['ref'],x,y-6.1),prop('Value',p['value'],x,y-3.5),
    prop('Footprint','',x,y,True),prop('Datasheet',p['datasheet'],x,y,True)]
    for pin in lib['pins']:out+=['(pin '+q(pin['num'])+' (uuid '+uid(token+':pin:'+pin['num'])+'))']
    out+=['(instances (project '+q(board+'_A4')+' (path '+q('/'+rootuuid+'/'+sheetuuid)+' (reference '+q(p['ref'])+') (unit 1))))',')']
    for pin in lib['pins']:
        pn=pin['num'];net=p['nets'][pn];px=x+mm(pin['x']);py=y-mm(pin['y'])
        if net is None:out+=['(no_connect (at '+n(px)+' '+n(py)+') (uuid '+uid(token+':nc:'+pn)+'))'];continue
        side='L' if pin['x']<0 else 'R'
        ex=px+(-3 if side=='L' else 3)
        out+=['(wire (pts (xy '+n(px)+' '+n(py)+') (xy '+n(ex)+' '+n(py)+')) (stroke (width 0) (type default)) (uuid '+uid(token+':wire:'+pn)+'))']
        # Point the label away from the pin, with its text outside the component.
        angle=180 if side=='L' else 0
        out+=['(global_label '+q(net)+' (shape bidirectional) (at '+n(ex)+' '+n(py)+' '+str(angle)+') '+ef(1.7,'right' if side=='L' else 'left')+' (uuid '+uid(token+':net:'+pn)+'))']
    return out
def prepare():
    index=[];expected={}
    for board in ['Z','S','M','I']:
        folder=SRC/board;dest=WORK/board;dest.mkdir(exist_ok=True)
        lib=readlib(folder/'Notruf.lib')
        rootfile=folder/(board+'_START.sch');roottext=rootfile.read_text(encoding='utf-8')
        children=re.findall(r'^F1 "([^"]+\.sch)"',roottext,re.M)
        rootuuid=uid(board+':root');rootname=board+'_A4'
        title=re.search(r'^Title "([^"]*)"',roottext,re.M).group(1)
        pages=[]
        for filename in children:
            sh=legacy_sheet(folder/filename,lib)
            chunks=[];items=[];col=0;top=13.0
            for part in sh['parts']:
                ll=lib[part['lib']]
                h=max(13,mm(ll['top']-ll['bottom'])+10.5)
                if top+h>192:
                    col+=1;top=13
                if col==2:
                    chunks.append(items);items=[];col=0
                assert h<=179,(part['ref'],h)
                anchor_y=top+6.6+mm(ll['top'])
                items.append((part,77+col*143,anchor_y))
                top+=h
            if items:chunks.append(items)
            for k,items in enumerate(chunks,1):
                page=len(pages)+2
                fn=filename[:-4]+'_'+str(k)+'.kicad_sch'
                shid=uid(board+':sheet:'+fn)
                header=['(kicad_sch (version 20231120) (generator eeschema) (uuid '+uid(board+':file:'+fn)+') (paper "A4")',
                '(title_block (title '+q(sh['title'])+') (date "2026-12-12") (rev "V01-A4") (company '+q(title)+') (comment 1 "Entwicklungsentwurf / keine Fertigungsfreigabe"))',
                '(lib_symbols']
                names={p['lib'] for p,x,y in items}
                header +=[sym(lib[name]) for name in sorted(names)]+[')']
                header+=[text(title+' | '+sh['title'],7,5,2.1),text('V01-A4 | 12.12.2026',289,5,1.5,'right')]
                for part,x,y in items:
                    header+=render_part(part,lib[part['lib']],x,y,board,rootuuid,shid)
                    expected[board+':'+part['ref']]=part
                # native schematic notes, no separate PDF renderer involved
                import textwrap
                lines=textwrap.wrap(sh['notes'],width=185,break_long_words=False)
                for j,ln in enumerate(lines[:3]):header+=[text(ln,7,196+j*2.7,1.25)]
                header+=[text('Quelle: '+filename+' | '+str(k)+'/'+str(len(chunks)),7,207,1.15),text('Blatt '+str(page)+' / '+board,289,207,1.25,'right'),')']
                (dest/fn).write_text('\n'.join(header)+'\n',encoding='utf-8')
                pages.append(dict(fn=fn,uuid=shid,title=sh['title'],page=page))
                index.append(dict(board=board,title=sh['title'],source=filename,a4_file=fn,page=page))
        rr=['(kicad_sch (version 20231120) (generator eeschema) (uuid '+rootuuid+') (paper "A4")',
        '(title_block (title '+q(title)+') (date "2026-12-12") (rev "V01-A4"))','(lib_symbols)',
        text(title+' | KiCad A4-Export',8,6,3),text('Entwicklungsentwurf. Gepruefte Bibliotheksauflösung; Schaltungsinhalt unveraendert.',8,12,1.8)]
        for j,p in enumerate(pages):
            x=8+(j//11)*95;y=20+(j%11)*15
            rr+=['(sheet (at '+n(x)+' '+n(y)+') (size 86 9) (stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid '+p['uuid']+')',
            prop('Sheetname',str(p['page'])+' '+p['title'],x+43,y-1),prop('Sheetfile',p['fn'],x,y+11,True),
            '(instances (project '+q(rootname)+' (path '+q('/'+rootuuid)+' (page '+q(p['page'])+')))))']
        rr+=['(sheet_instances (path "/" (page "1")))',')']
        (dest/(rootname+'.kicad_sch')).write_text('\n'.join(rr)+'\n',encoding='utf-8')
        # A project file establishes the root name without global library dependencies.
        (dest/(rootname+'.kicad_pro')).write_text('{}\n',encoding='utf-8')
    (WORK/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
    (WORK/'expected.json').write_text(json.dumps(expected,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(sheets=len(index),parts=len(expected)),indent=2))
if __name__=='__main__' and '--package-only' not in sys.argv:prepare()


def native_exports():
    from concurrent.futures import ThreadPoolExecutor
    def board_export(b):
        target='/work/a4/'+b+'/'+b+'_A4.kicad_sch'
        base=['docker','run','--rm','--mount','type=bind,source='+str(STAGE)+',target=/work','dtco-k3-kicad:20261102','kicad-cli','sch','export']
        r=subprocess.run(base+['pdf','--exclude-drawing-sheet','--no-background-color','--black-and-white','--output','/work/'+b+'_KiCad_A4.pdf',target],capture_output=True,text=True)
        assert r.returncode==0,(b,r.stdout,r.stderr)
        nres=subprocess.run(base+['netlist','--format','kicadxml','--output','/work/'+b+'_A4.xml',target],capture_output=True,text=True)
        assert nres.returncode==0,(b,nres.stdout,nres.stderr)
        return b,r.stdout.strip()
    with ThreadPoolExecutor(max_workers=2) as pool:
        for b,msg in pool.map(board_export,['Z','S','M','I']):print(b,msg)
def check_and_package():
    from pypdf import PdfReader,PdfWriter
    import zipfile
    expected=json.loads((WORK/'expected.json').read_text(encoding='utf-8'))
    index=json.loads((WORK/'index.json').read_text(encoding='utf-8'))
    per_board={b:sum(k.startswith(b+':') for k in expected) for b in ['Z','S','M','I']}
    checks=[];pins=0;totalpages=0
    OUT.mkdir(parents=True,exist_ok=True)
    master=PdfWriter()
    for b in ['Z','S','M','I']:
        tree=ET.parse(STAGE/(b+'_A4.xml'))
        components={p.get('ref'):p for p in tree.findall('.//components/comp')}
        needed={v['ref']:v for k,v in expected.items() if k.startswith(b+':')}
        assert set(components)==set(needed),(b,'reference set mismatch')
        actual={};netcounts={}
        for net in tree.findall('.//nets/net'):
            nodes=net.findall('node');netcounts[net.get('name')]=len(nodes)
            for node in nodes:actual[(node.get('ref'),node.get('pin'))]=net.get('name')
        for ref,p in needed.items():
            assert components[ref].findtext('value')==p['value'],(b,ref,'value mismatch')
            for pin,net in p['nets'].items():
                got=actual.get((ref,pin));pins+=1
                if net is not None:assert got==net,(b,ref,pin,net,got)
                elif got is not None:assert netcounts[got]==1,(b,ref,pin,'NC became connected',got)
        pdf=STAGE/(b+'_KiCad_A4.pdf')
        read=PdfReader(pdf)
        assert len(read.pages)==1+sum(x['board']==b for x in index),(b,'page count')
        for page in read.pages:
            w=float(page.mediabox.width);h=float(page.mediabox.height)
            assert abs(w-841.89)<.1 and abs(h-595.28)<.1,(b,w,h)
        totalpages+=len(read.pages);master.append(str(pdf))
        dest=OUT/(b+'_KiCad_A4.pdf');shutil.copy2(pdf,dest)
        shutil.copytree(WORK/b,OUT/'KiCad_A4'/b,dirs_exist_ok=True)
        shutil.copy2(STAGE/(b+'_A4.xml'),OUT/(b+'_Netzliste_KiCad.xml'))
        checks.append(dict(board=b,components=len(components),pdf_pages=len(read.pages),pin_nets='identical to legacy source'))
    master.add_metadata({'/Title':'Notruf V01 - direkter KiCad-Export A4','/Author':'EH-Systemhaus','/Subject':'KiCad 9.0.2, A4 quer, neu aufgeteilt aus Legacy-Quelldateien'})
    full=OUT/'Schaltplaene_Notruf_V01_KiCad_A4.pdf'
    master.write(STAGE/full.name)
    shutil.copyfile(STAGE/full.name,full)
    shutil.copy2(full,ROOT/'output'/full.name)
    report=dict(kicad_version='9.0.2',format='A4 landscape 297 x 210 mm',pdf_pages=totalpages,parts=len(expected),pins_checked=pins,boards=checks,
    source='Existing output/schaltplaene_serie_v01/kicad_legacy .sch and .lib; electrical data read from these files.',
    conversion='Inline modern KiCad symbols; label orientation repaired; A4 reflow. PDF graphics generated exclusively by kicad-cli.',
    limits='Kein elektrischer Funktionstest oder Serienfreigabe. Der Netlist-Abgleich ersetzt kein vollstaendiges ERC.')
    (OUT/'Exportpruefung_A4.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    with (OUT/'Blattverzeichnis_A4.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=index[0].keys(),delimiter=';');w.writeheader();w.writerows(index)
    readme="""# Direkter KiCad-PDF-Export V01 / A4
Stand12.12.2026. A4 quer (297x210mm), Schwarzweiss, Vektor-PDF.
Der Gesamtsatz wird mit dem unveraenderten KiCad-PDF-Exporter9.0.2 erzeugt. Nur das Zusammenfuehren der vier Baugruppen-PDFs erfolgt mit pypdf.
Es handelt sich nicht um eine Skalierung der bisherigen ReportLab-PDF.

Die vorhandenen Legacy-.sch/.lib wurden fuer die Ausgabe in eine separate moderne KiCad-Kopie ueberfuehrt.
Die Symbolgeometrien, Bauteilwerte und Pin-Netz-Zuordnungen stammen aus den Legacy-Dateien.
Bibliotheksauflösung durch eingebettete Symbole; umgedrehte Netzlabel-Ausrichtung korrigiert.
Die Zeichnung ist auf A4 mit zwei Spalten neu aufgeteilt. Die Original-V01-Quelldateien bleiben unveraendert.
Alle630 Bauteile und2146 Pins wurden gegen die tatsaechlich von KiCad exportierten XML-Netzlisten abgeglichen.
Die Quelle fuer den Abgleich sind die Legacy-Dateien, nicht die fruehere PDF.

Gesamtsatz: Schaltplaene_Notruf_V01_KiCad_A4.pdf
Einzelsaetze: Z_KiCad_A4.pdf, S_KiCad_A4.pdf, M_KiCad_A4.pdf, I_KiCad_A4.pdf.
Jeder Einzelsatz beginnt mit einem KiCad-Hierarchieblatt.
Unter KiCad_A4/<Baugruppe> liegt jeweils <Baugruppe>_A4.kicad_sch als Einstieg.
Die Symbole sind in den modernen Schemas eingebettet; keine globale Bibliotheksinstallation erforderlich.
Die Dateien enthalten die A4-Blattgroesse und Kopf-/Fusszeilen als KiCad-Zeichnungstext.
Fuer denselben Export die normale KiCad-Zeichnungsblattvorlage ausblenden:
kicad-cli sch export pdf --exclude-drawing-sheet --no-background-color --black-and-white --output <Ausgabe.pdf> <Baugruppe>_A4.kicad_sch

Entwicklungsentwurf ohne Fertigungsfreigabe. Footprints, Magnetics-Pads, elektrische Auslegung/EMV und Hardwarefunktion sind weiterhin zu pruefen.
Die bisherigen Annahmen (unter anderem0.5A je Ausgang) gelten weiter.
"""
    (OUT/'README_A4.md').write_text(readme,encoding='utf-8')
    zpath=ROOT/'output/Schaltplaene_Notruf_V01_KiCad_A4.zip'
    with zipfile.ZipFile(STAGE/zpath.name,'w',zipfile.ZIP_DEFLATED) as z:
        for f in OUT.rglob('*'):
            if f.is_file() and 'vorschau' not in f.parts:z.write(f,Path('a4_kicad')/f.relative_to(OUT))
        z.write(Path(__file__),Path('tools')/Path(__file__).name)
    shutil.copyfile(STAGE/zpath.name,zpath)
    print(json.dumps(report,ensure_ascii=True,indent=2))
if __name__=='__main__' and '--export' in sys.argv:
    native_exports();check_and_package()
elif __name__=='__main__' and '--package-only' in sys.argv:
    check_and_package()

