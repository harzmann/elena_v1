"""Export native compact schematics as vector A3 landscape tiles at 1:1.
Copyright 2026 Jörg Harzmann. No schematic shrink-to-fit.
"""
import pathlib,subprocess,fitz,json,hashlib,sys
S=pathlib.Path('/work/SMT4');O=pathlib.Path('/work/SMT4_PDF');O.mkdir(exist_ok=True);names={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G-LTE','MIC-XE':'MIC-XE','LED-XE':'LED-XE'};w=420*72/25.4;h=297*72/25.4
for v in sys.argv[1:]:
 s=S/v;p=next(s.glob('*.kicad_pcb')).with_suffix('.kicad_sch');r=json.loads((s/'Updated_ERC.json').read_text());assert not any(q['violations'] for q in r['sheets'])
 raw=s/'Native_Schematic.pdf';cmd=['kicad-cli','sch','export','pdf','--black-and-white','--no-background-color','-o',str(raw),str(p)]
 if v in ['Z','E','XE','M']:cmd.insert(-1,'--exclude-drawing-sheet')
 subprocess.run(cmd,check=True);doc=fitz.open(raw);out=fitz.open();n=2 if v=='M' else 3 if v in ['Z','E','XE'] else 1
 assert len(doc)==1 and abs(doc[0].rect.width-n*w)<2 and abs(doc[0].rect.height-h)<2
 for i in range(n):page=out.new_page(width=w,height=h);page.show_pdf_page(page.rect,doc,0,clip=fitz.Rect(i*w,0,(i+1)*w,h))
 target=O/('ELENA_'+names[v]+'_Stromlaufplan_A3_SMT04.pdf');out.save(target);(O/(target.stem+'_Audit.json')).write_text(json.dumps({'schematic_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'PDF_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'A3_landscape_pages':n,'native_plot_scale':1,'ERC':0},indent=2));print(v,'schematic',n,'A3 pages',flush=True)
