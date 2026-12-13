from pathlib import Path
import subprocess,concurrent.futures,hashlib,json,sys
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');O=R/'output/elena_v02';T=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\elena-pdf-review');T.mkdir(exist_ok=True)
pop=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\poppler\Library\bin\pdftoppm.exe')
def task(p):
 key=hashlib.sha256(str(p).encode()).hexdigest()[:10];folder=T/key;folder.mkdir(exist_ok=True);local=folder/'source.pdf';local.write_bytes(p.read_bytes());r=subprocess.run([str(pop),'-scale-to','800','-png',str(local),str(folder/'page')],capture_output=True);assert r.returncode==0,(str(p),r.stderr[:300]);return{'pdf':str(p.relative_to(O)),'folder':str(folder),'pages':len(list(folder.glob('page-*.png')))}
paths=([] if '--current' in sys.argv else list((O/'Unterlagen').rglob('*.pdf')))+list((O/'PDF').glob('*.pdf'));rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for result in pool.map(task,paths):rows.append(result);print(result['pdf'],result['pages'],flush=True)
(T/'render_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');print('Rendered',sum(r['pages'] for r in rows),'pages with Poppler',flush=True)
