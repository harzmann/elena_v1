from pathlib import Path
import collections,re,json,zipfile,subprocess
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');rows=[];sus=[];ziprows=[]
pat=re.compile(r'''(?im)(?:wifi_password|wlan_password|password|passwd|api_key|access_token|auth_token|client_secret|mqtt_password|ssid)\s*[:=]\s*["']([^"'\r\n]{2,})["']''')
for name in subprocess.run(['rg','--files','--hidden','-g','!tmp/**','-g','!**/__pycache__/**','-g','!**/.pio/**','-g','!**/node_modules/**'],cwd=R,capture_output=True,text=True,check=True).stdout.splitlines():
 p=R/name
 if not p.is_file():continue
 rel=p.relative_to(R)
 if any(x in rel.parts for x in ['tmp','__pycache__','.git','.pio','node_modules']):continue
 st=p.stat();rows.append((str(rel),st.st_size))
 if p.suffix.lower()=='.zip':
  with zipfile.ZipFile(p) as z:ziprows.append({'file':str(rel),'bytes':st.st_size,'members':len(z.infolist()),'uncompressed':sum(x.file_size for x in z.infolist())})
 if p.suffix.lower() not in ['.py','.h','.hpp','.c','.cpp','.ini','.json','.toml','.yaml','.yml','.txt','.md','.html','.js','.cjs','.ps1','.env']:continue
 if st.st_size>3000000:continue
 try:s=p.read_text(encoding='utf-8-sig')
 except UnicodeDecodeError:s=p.read_text(encoding='cp1252',errors='replace')
 found=[]
 for m in pat.finditer(s):
  value=m[1];lo=value.lower()
  if any(t in lo for t in ['example','beispiel','dein','your','change','changeme','platzhalter','test','ssid','passwort','password','...','<','${','!secret','notruf_labor','notruf-labor','meinwlan','wlan-name']):continue
  found.append({'line':s.count('\n',0,m.start())+1,'key':m[0].split('=')[0].split(':')[0].strip(),'value_length':len(value)})
 if found:sus.append({'path':str(rel),'candidates':found})
T=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\elena-public-audit');T.mkdir(exist_ok=True);(T/'inventory.json').write_text(json.dumps({'files':rows,'zip':ziprows,'sensitive_candidates':sus},ensure_ascii=False,indent=2),encoding='utf-8')
print('Files',len(rows),'total MiB',round(sum(n for _,n in rows)/1048576,1),'zips',len(ziprows),'zip MiB',round(sum(x['bytes'] for x in ziprows)/1048576,1));print('Largest',sorted(rows,key=lambda x:-x[1])[:12]);print('Credential candidate paths and line numbers only:',sus)
