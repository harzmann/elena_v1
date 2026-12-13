from pathlib import Path
from urllib.request import urlopen, Request
from concurrent.futures import ThreadPoolExecutor
from pypdf import PdfReader

root=Path(__file__).resolve().parents[1]/'tmp'/'esp32_references'
root.mkdir(parents=True,exist_ok=True)
urls={
 'nano_schematic':'https://files.waveshare.com/wiki/ESP32-S3-Nano/ESP32-S3-Nano-Schematic.pdf',
 'pse_guide':'https://www.mouser.com/pdfDocs/demo-adin1100d2z.pdf',
 'cn0575':'https://www.farnell.com/datasheets/3961693.pdf',
 'sim7600_schematic':'https://files.waveshare.com/upload/6/63/SIM7600G-H-4G-HAT-schematic.pdf',
 'sim7600_guide':'https://files.waveshare.com/upload/6/6d/SIM7600E-H-4G-HAT-Manual-EN.pdf',
}
def get(item):
 name,url=item
 try:
  data=urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
  p=root/(name+'.pdf');p.write_bytes(data)
  r=PdfReader(p)
  (root/(name+'.txt')).write_text('\n\n'.join(f'PAGE {i+1}\n'+(s.extract_text() or '') for i,s in enumerate(r.pages)),encoding='utf-8')
  return name,len(data),len(r.pages)
 except Exception as e:return name,str(e)
for result in ThreadPoolExecutor(max_workers=4).map(get,urls.items()):print(result)
