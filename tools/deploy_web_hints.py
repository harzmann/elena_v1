# Deploy only the web image; retain backend, Asterisk, ports, and host proxy settings.
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,json,re,shutil,subprocess,sys,time,urllib.request,os
import yaml
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).absolute().parents[1]
LOCAL=Path.home()/'.codex/tmp/elena-hosting-modes'
OUT=ROOT/'tmp/hosting_modes'
STAGE=Path(os.environ.get('ELENA_WEB_DIST',str(ROOT/'webzentrale/frontend/dist')))
IMAGE='elena-web:0.12.1'
SSH=['ssh','-F',str(ROOT/'webzentrale/runtime/bootstrap/ssh_config'),'-o','BatchMode=yes','-o','ConnectTimeout=10','elena-pilot']
SCP=['scp','-F',str(ROOT/'webzentrale/runtime/bootstrap/ssh_config'),'-o','BatchMode=yes']

def command(value):
 p=subprocess.run(SSH+[value],capture_output=True,text=True)
 if p.returncode:
  (OUT/'deployment-error.log').write_text(p.stderr,encoding='utf-8')
  raise RuntimeError('Remote command failed; see deployment-error.log')
 return p.stdout

def main():
 from provenance_gate import require_provenance, require_artifact, verify_published_web
 require_provenance(ROOT, "deploy")
 LOCAL.mkdir(exist_ok=True);OUT.mkdir(exist_ok=True)
 context=LOCAL/'web';(context/'frontend').mkdir(parents=True,exist_ok=True);(context/'deploy').mkdir(exist_ok=True)
 require_artifact(ROOT,"web",STAGE,phase="deploy")
 shutil.copytree(STAGE,context/'frontend/dist',dirs_exist_ok=True)
 for name in ['Caddyfile','web.Dockerfile']:shutil.copy2(ROOT/'webzentrale/deploy'/name,context/'deploy'/name)
 with (OUT/'image-build.log').open('w',encoding='utf-8') as log:
  subprocess.run(['docker','build','-t',IMAGE,'-f',str(context/'deploy/web.Dockerfile'),str(context)],stdout=log,stderr=subprocess.STDOUT,check=True)
 archive=LOCAL/'web-image.tar.gz'
 with gzip.open(archive,'wb',compresslevel=5) as stream:
  p=subprocess.Popen(['docker','image','save',IMAGE],stdout=subprocess.PIPE)
  shutil.copyfileobj(p.stdout,stream,1024*1024);p.stdout.close()
  if p.wait():raise RuntimeError('Web image export failed')
 digest=hashlib.sha256(archive.read_bytes()).hexdigest()
 artifact=require_artifact(ROOT,"web-image",archive,image=IMAGE,phase="deploy")
 original=command('cat /opt/elena/compose.yaml')
 (LOCAL/'previous-compose.yaml').write_text(original,encoding='utf-8')
 compose=yaml.safe_load(original);previous=compose['services']['caddy']['image'];compose['services']['caddy']['image']=IMAGE
 nextcompose=LOCAL/'next-compose.yaml';nextcompose.write_text(yaml.safe_dump(compose,sort_keys=False),encoding='utf-8')
 release='hosting-modes-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');remote='/opt/elena/releases/'+release
 report={'release':release,'success':False,'previous_web_image':previous,'web_image':IMAGE,'archive_sha256':digest,'backend_changed':False,'asterisk_changed':False};changed=False
 try:
  assert command('docker exec elena-pilot-asterisk-1 asterisk -rx "core show channels count"').startswith('0 active channels'),'Active calls present; no deployment performed'
  command('umask 077; mkdir -p '+remote)
  for file,name in [(archive,'web-image.tar.gz'),(nextcompose,'next-compose.yaml')]:subprocess.run(SCP+[str(file),'elena-pilot:'+remote+'/'+name],capture_output=True,check=True)
  assert command('sha256sum '+remote+'/web-image.tar.gz').split()[0]==digest
  command(f'cd /opt/elena && cp compose.yaml {remote}/previous-compose.yaml && docker compose --env-file .env --project-directory /opt/elena -f {remote}/next-compose.yaml config -q')
  command(f'gzip -dc {remote}/web-image.tar.gz | docker load')
  assert command('docker exec elena-pilot-asterisk-1 asterisk -rx "core show channels count"').startswith('0 active channels'),'Active calls started; no web restart performed'
  command(f'cp {remote}/next-compose.yaml /opt/elena/compose.yaml');changed=True
  command('cd /opt/elena && docker compose up -d --no-build --no-deps caddy')
  expected=(STAGE/'index.html').read_bytes()
  for _ in range(30):
   try:
    page=urllib.request.urlopen('https://elena.fleeton.info/',timeout=5).read()
    if page==expected:break
   except OSError:pass
   time.sleep(1)
  else:raise RuntimeError('Public frontend does not match the built index')
  assets=re.findall(r'(?:src|href)="(/assets/[^\"]+)"',page.decode())
  for name in assets:assert urllib.request.urlopen('https://elena.fleeton.info'+name,timeout=10).read()==(STAGE/name.lstrip('/')).read_bytes(),name
  assert json.loads(urllib.request.urlopen('https://elena.fleeton.info/health/ready',timeout=10).read())['status']=='ready'
  verify_published_web(ROOT,'https://elena.fleeton.info',artifact)
  report.update(success=True,public_health='ready',public_assets_verified=assets)
 except Exception as error:
  report['error']=repr(error)
  if changed:
   try:
    command(f'cd /opt/elena && cp {remote}/previous-compose.yaml compose.yaml && docker compose up -d --no-build --no-deps caddy');report['web_rollback']=True
   except Exception as rollback:report['rollback_error']=repr(rollback)
 finally:
  (OUT/'deployment.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
 if not report['success']:raise SystemExit(1)

if __name__=='__main__':main()
