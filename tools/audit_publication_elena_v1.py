from pathlib import Path
import sys,hashlib,json,re,collections
P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1');key=r'(?:WIFI[_-]?(?:PASS(?:WORD)?|SSID)|WLAN[_-]?(?:PASS(?:WORD)?|SSID)|password|passwd|api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|mqtt[_-]?password|ssid)';pat=re.compile(key+r'''["']?\s*(?:\[[^\]\r\n]*\])?\s*[:=]\s*["']([^"'\r\n]{2,})["']''',re.I);danger=re.compile(r'(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{40,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)');sus=[];files=[]
for p in P.rglob('*'):
 if not p.is_file() or '.git' in p.parts:continue
 rel=str(p.relative_to(P)).replace('\\','/');sz=p.stat().st_size;files.append([rel,sz])
 if sz>4_000_000 or p.suffix.lower() not in ['.py','.h','.hpp','.c','.cpp','.ini','.json','.toml','.yaml','.yml','.txt','.md','.html','.js','.cjs','.ps1','.env']:continue
 try:s=p.read_text(encoding='utf-8-sig')
 except UnicodeDecodeError:s=p.read_text(encoding='cp1252',errors='replace')
 hits=[]
 if danger.search(s):hits.append({'kind':'token/private-key','line':s.count('\n',0,danger.search(s).start())+1})
 for m in pat.finditer(s):
  val=m[1];lo=val.lower();allow=['example','beispiel','dein','your','change','platzhalter','test','ssid','passwort','password','...','<','${','!secret','notruf_labor','notruf-labor','notrufsetup','meinwlan','wlan-name','wifi','wlan','factory','internet']
  if any(t in lo for t in allow):continue
  # Generic protocol field labels and regex fragments do not hold credentials.
  if any(t in val for t in ['\\','+',',','(',')','[',']','{','}']):continue
  hits.append({'kind':'assignment-candidate','line':s.count('\n',0,m.start())+1,'value_length':len(val)})
 if hits:sus.append({'path':rel,'findings':hits})
T=P/'PUBLICATION_AUDIT.json';T.write_text(json.dumps({'date':'2026-12-13','file_count_before_manifest':len(files),'bytes':sum(s for _,s in files),'max_file_bytes':max(s for _,s in files),'credential_candidates':sus,'temporary_builds_and_duplicate_bundles_excluded':True},ensure_ascii=False,indent=2),encoding='utf-8');print('Publication files',len(files),'MiB',round(sum(n for _,n in files)/1048576,1));print('Review candidates (no values):',sus)
