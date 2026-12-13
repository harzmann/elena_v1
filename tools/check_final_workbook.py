from pathlib import Path
import os,runpy,sys,subprocess,zipfile,xml.etree.ElementTree as ET,json
root=Path(__file__).resolve().parents[1]
out=root/'output'/'hardwarekonzept_v01'
f=out/'Stueckliste_RP2040_Zweidraht_V01.xlsx'
skill=Path(r'C:/Users/harzmann.EH-SYSTEMHAUS/.codex/plugins/cache/openai-primary-runtime/spreadsheets/26.1207.11428/skills/spreadsheets/container_tools')
with zipfile.ZipFile(f) as z:files={n:z.read(n) for n in z.namelist()}
s=ET.fromstring(files['xl/styles.xml']);ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
for name in s.findall('s:fonts/s:font/s:name',ns):
    if name.get('val')=='Carlito':name.set('val','Helvetica Neue')
files['xl/styles.xml']=ET.tostring(s,encoding='UTF-8',xml_declaration=True)
with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
    for k,v in files.items():z.writestr(k,v)
roles=['--print-output','Uebersicht','--print-input','Stueckliste','--print-output','GPIO_Zentrale','--print-output','GPIO_Sprechstelle','--print-output','IO_Stecker','--print-output','Leistungsbudget','--print-support','Freigaben']
# Windows lacks fchmod; this permission-preservation step is irrelevant to our own newly authored file.
if not hasattr(os,'fchmod'):os.fchmod=lambda fd,mode:None
sys.argv=['set_default_font.py',str(f),'--middle',*roles]
runpy.run_path(str(skill/'set_default_font.py'),run_name='__main__')
args=[sys.executable,str(skill/'check_style.py'),str(f),'--middle','--gutter-digit-px','6',*roles]
for name,end in [('Uebersicht','F'),('Stueckliste','K'),('GPIO_Zentrale','E'),('GPIO_Sprechstelle','E'),('IO_Stecker','E'),('Leistungsbudget','E'),('Freigaben','E')]:
    args+=['--title',f'{name}!B2:{end}2','--gutter',name+'!A']
res=subprocess.run(args,capture_output=True,text=True,encoding='utf-8');(out/'workbook_style_check.json').write_text(res.stdout,encoding='utf-8');print('Style check exit:',res.returncode)
if res.returncode:print(res.stdout);raise SystemExit(res.returncode)
for tool in ['check_formulas.py','check_worksheet_order.py']:
    result=subprocess.run([sys.executable,str(skill/tool),str(f)],capture_output=True,text=True,encoding='utf-8')
    print(result.stdout.strip());assert result.returncode==0,result.stderr
with zipfile.ZipFile(f) as z:
    rels=ET.fromstring(z.read('xl/worksheets/_rels/sheet2.xml.rels'))
    assert len([r for r in rels if r.get('Type','').endswith('/hyperlink')])==56
validation=json.loads((out/'validation.json').read_text(encoding='utf-8'))
validation.update(workbook_style_check='passed',workbook_formula_check='passed',workbook_order_check='passed',pdf_visual_review='17 pages reviewed; changed pages re-rendered',spreadsheet_visual_review='all 7 sheets reviewed',native_excel_session='not performed')
(out/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
