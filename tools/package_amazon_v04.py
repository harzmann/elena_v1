from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, json, shutil
from PIL import Image,ImageOps,ImageDraw
from pypdf import PdfReader
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/amazon_ethernet_v04'
REVIEW=ROOT/'tmp/amazon_v04_review';REVIEW.mkdir(parents=True,exist_ok=True)
jobs=[(OUT/'Aufbauanleitung_ESP32S3_Ethernet_V04.pdf',OUT/'seiten','aufbau'),(OUT/'Einkaufsliste_Nur_Amazon.pdf',REVIEW/'einkauf','einkauf'),(OUT/'io_detail/IO_Bestueckung_Verdrahtung_A3.pdf',OUT/'io_detail/seiten','a3'),(OUT/'io_detail/IO_Loetliste_Aufbau_Pruefung.pdf',REVIEW/'loetliste','a4')]
def render(job):
    pdf,dest,prefix=job;dest.mkdir(parents=True,exist_ok=True)
    subprocess.run(['pdftoppm','-scale-to','1800','-png',str(pdf),str(dest/prefix)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    files=sorted(dest.glob(prefix+'-*.png'))
    assert len(files)==len(PdfReader(pdf).pages),(pdf,len(files))
    # Four pages per sheet; every PDF page appears once in the review sheets.
    for start in range(0,len(files),4):
        sheet=Image.new('RGB',(1800,1360),'#dbe4e9');d=ImageDraw.Draw(sheet)
        for n,f in enumerate(files[start:start+4]):
            im=Image.open(f);im.thumbnail((884,625));x=8+(n%2)*900;y=30+(n//2)*680
            sheet.paste(im,(x,y));d.text((x,y-20),f'{pdf.name} / {start+n+1}',fill='black')
        sheet.save(REVIEW/f'{prefix}_review_{start//4+1:02}.png')
    return dict(file=pdf.name,pages=len(files))
with ThreadPoolExecutor(max_workers=4) as pool:print(list(pool.map(render,jobs)))
index=json.loads((OUT/'Seitenindex.json').read_text(encoding='utf-8'))
files=sorted((OUT/'seiten').glob('aufbau-*.png'))
css='body{margin:0;background:#e5edf1;font:16px/1.5 Arial;color:#203e52}header,nav{max-width:1180px;margin:20px auto;padding:20px;background:white}a{color:#19789b}section{max-width:1500px;margin:20px auto}section img{width:100%;height:auto;display:block}section h2{padding:12px;background:white;margin:0}nav ol{columns:2}button{padding:8px}@media print{header,nav,h2{display:none}section{break-after:page;margin:0}body{background:white}}'
h='<!doctype html><html lang="de"><meta charset="utf-8"><title>ESP32-S3 Aufbauanleitung V0.4</title><style>'+css+'</style><header><h1>Bebilderte Aufbauanleitung: drei ESP32-S3</h1><p>Ethernet-Laboraufbau mit Amazon-Modulen und Tiny-DLTNG-Bestand. Warenkorb vorbereitet; Bestellung erfolgt durch den Kunden. Hardware-Konstruktionsplan, noch nicht physisch erprobt.</p><p><a href="Aufbauanleitung_ESP32S3_Ethernet_V04.pdf">Anleitung als PDF (23 Seiten)</a> · <a href="Einkaufsliste_Nur_Amazon.html">Reine Amazon-Einkaufsliste</a> · <a href="io_detail/IO_Bestueckung_Verdrahtung_A3.pdf">I/O: 8 A3-Zeichnungen</a> · <a href="io_detail/Loetverbindungen.html">159 Lötverbindungen zum Abhaken</a> · <a href="io_detail/IO_Loetliste_Aufbau_Pruefung.pdf">I/O: Positionen, Pins und Prüfung</a></p></header><nav><ol>'
for p in index:h+=f'<li><a href="#s{p["page"]}">{p["title"]}</a></li>'
h+='</ol></nav>'
for p,f in zip(index,files):h+=f'<section id="s{p["page"]}"><h2>{p["page"]}. {p["title"]}</h2><a href="seiten/{f.name}"><img loading="lazy" src="seiten/{f.name}" alt="{p["title"]}"></a></section>'
h+='</html>';(OUT/'Aufbauanleitung.html').write_text(h,encoding='utf-8')
(OUT/'START_HIER.txt').write_text('Aktueller Stand V0.4: Amazon / Standard-Ethernet\n\nAufbauanleitung.html: bebilderte Anleitung mit Inhaltsverzeichnis\nEinkaufsliste_Nur_Amazon.html: 35 Warenkorbpositionen, 41 Bestelleinheiten, 614,10 EUR zzgl. Versand\nAufbauanleitung_ESP32S3_Ethernet_V04.pdf: 23 Seiten\nio_detail/: acht A3-Zeichnungen, 159 Loetverbindungen und Netzliste\n\nEntfernte Netzteile, Kabel, Draht, Isolierung und Fassungsleisten sind laut Kunde vorhanden. Keine Bestellung abgesendet. Hardwareplan noch nicht physisch erprobt; Firmware, USB-Software, P100 und AEC noch zu entwickeln.\n\nFruehere V0.1-V0.3-Dateien beschreiben andere Module, Versorgungen oder Zweidraht-Evaluierungsboards. Fuer den aktuellen Aufbau nur die zusammengehoerigen V0.4-Dateien verwenden.\n',encoding='utf-8')
shutil.copyfile(OUT/'START_HIER.txt',ROOT/'START_HIER.txt')
shutil.make_archive(str(ROOT/'output/Amazon_ESP32S3_Versuchsaufbau_V04'),'zip',root_dir=OUT)
print('HTML, Startdatei und ZIP erstellt. Kontaktboegen:',REVIEW)
