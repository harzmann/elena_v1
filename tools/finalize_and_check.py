from pathlib import Path
import json,zipfile,xml.etree.ElementTree as ET,math,csv,subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'hardwarekonzept_v01'
spec=json.loads((OUT/'hardwarekonzept_daten.json').read_text(encoding='utf-8'))
checks={}
allowed=set(range(23))|{26,27,28}
for key in ('pins_c','pins_s'):
    pins=spec[key]
    assert len({r[0] for r in pins})==len(pins)
    assert all(r[0] in allowed for r in pins)
    for gp,func,*_ in pins:
        if func.startswith('SPI'):
            bus=int(func[3]);role=func.split()[1]
            validbus=0 if gp in set(range(8))|set(range(16,24)) else 1
            offset={'RX':0,'SCK':2,'TX':3}[role]
            assert bus==validbus and gp%4==offset,(key,gp,func)
        if func.startswith('I2C'):
            bus=int(func[3]);role=func.split()[1]
            assert bus==(gp//2)%2 and gp%2==(0 if role=='SDA' else 1),(key,gp,func)
    checks[key]='26 exposed Pico GPIO assignments unique; SPI/I2C mux checked'
assert len(spec['connector'])==20 and len(set(x[0] for x in spec['connector']))==20
assert len(set(x['id'] for x in spec['bom']))==len(spec['bom'])
assert sum(x['total'] for x in spec['bom'] if x['mpn']=='Raspberry Pi Pico (RP2040)')==3
checks['bom_positions']=len(spec['bom']);checks['rp2040_modules']=3
with (OUT/'stueckliste.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f,delimiter=';'))
assert len(rows)-1==len(spec['bom'])
for row,item in zip(rows[1:],spec['bom']):assert int(row[5])==item['per_module']*item['modules']==item['total']

# Add fixed native hyperlink relationships without changing any cell values.
xlsx=OUT/'Stueckliste_RP2040_Zweidraht_V01.xlsx'
with zipfile.ZipFile(xlsx) as z:files={n:z.read(n) for n in z.namelist()}
ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
rns='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
pns='http://schemas.openxmlformats.org/package/2006/relationships'
ET.register_namespace('',ns);ET.register_namespace('r',rns)
sheetfile='xl/worksheets/sheet2.xml';relfile='xl/worksheets/_rels/sheet2.xml.rels'
sheet=ET.fromstring(files[sheetfile]);rels=ET.fromstring(files[relfile]) if relfile in files else ET.Element('{'+pns+'}Relationships')
old=sheet.find('{'+ns+'}hyperlinks')
if old is not None:sheet.remove(old)
links=ET.Element('{'+ns+'}hyperlinks');ids={x.get('Id') for x in rels}
count=0
for i,row in enumerate(spec['bom'],7):
    if not row['url']:continue
    rid='rIdSource'+str(i)
    for rel in list(rels):
        if rel.get('Id')==rid:rels.remove(rel)
    ET.SubElement(rels,'{'+pns+'}Relationship',Id=rid,Type=rns+'/hyperlink',Target=row['url'],TargetMode='External')
    ET.SubElement(links,'{'+ns+'}hyperlink',{'ref':'K'+str(i),'{'+rns+'}id':rid});count+=1
before={'printOptions','pageMargins','pageSetup','headerFooter','rowBreaks','colBreaks','customProperties','cellWatches','ignoredErrors','smartTags','drawing','legacyDrawing','legacyDrawingHF','picture','oleObjects','controls','webPublishItems','tableParts','extLst'}
index=next((i for i,e in enumerate(sheet) if e.tag.split('}')[-1] in before),len(sheet))
sheet.insert(index,links);files[sheetfile]=ET.tostring(sheet,encoding='utf-8',xml_declaration=True);files[relfile]=ET.tostring(rels,encoding='utf-8',xml_declaration=True)
with zipfile.ZipFile(xlsx,'w',zipfile.ZIP_DEFLATED) as z:
    for name,value in files.items():z.writestr(name,value)
checks['native_source_hyperlinks']=count

from pypdf import PdfReader
reader=PdfReader(OUT/'Hardwarekonzept_RP2040_Zweidraht_V01.pdf')
checks['pdf_pages']=len(reader.pages)
checks['pdf_page_text_lengths']=[len(p.extract_text()) for p in reader.pages]
assert all(n>250 for n in checks['pdf_page_text_lengths'])
checks['physical_hardware_tests']='not performed'
checks['manufacturing_release']=False
(OUT/'validation.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False))
