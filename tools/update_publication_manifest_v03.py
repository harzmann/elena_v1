"""Rebuild the publication manifest from canonical staged Git blobs."""
from pathlib import Path
import hashlib,json,subprocess
P=Path(__file__).resolve().parents[1]
entries=subprocess.check_output(['git','ls-files','-s','-z'],cwd=P).split(b'\0');files=[];cache={};proc=subprocess.Popen(['git','cat-file','--batch'],cwd=P,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
 for entry in entries:
  if not entry:continue
  meta,name=entry.split(b'\t',1);mode,oid,stage=meta.split();name=name.decode('utf-8');assert stage==b'0','Unmerged entry'
  if name=='PUBLICATION_MANIFEST.json':continue
  if oid not in cache:
   proc.stdin.write(oid+b'\n');proc.stdin.flush();head=proc.stdout.readline().split();assert len(head)==3 and head[1]==b'blob',head;size=int(head[2]);data=proc.stdout.read(size);assert len(data)==size;assert proc.stdout.read(1)==b'\n';cache[oid]=(size,hashlib.sha256(data).hexdigest())
  size,sha=cache[oid];files.append({'path':name,'bytes':size,'sha256':sha,'git_blob_sha1':oid.decode()})
finally:
 proc.stdin.close();proc.wait()
manifest={'product':'ELENA – Elevator Network Assistent','date':'2026-12-14','copyright':'© 2026 Jörg Harzmann','hash_basis':'Canonical Git index blob bytes, after text line-ending normalization. This manifest excludes itself.','file_count_excluding_manifest':len(files),'files':files};(P/'PUBLICATION_MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print('Manifest:',len(files),'files,',round(sum(x['bytes'] for x in files)/1048576,1),'MiB')
