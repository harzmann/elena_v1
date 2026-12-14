# Deploy tested portal images while preserving the existing host proxy.
from pathlib import Path
from datetime import datetime, timezone
import argparse, gzip, hashlib, json, shutil, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8")
ROOT=Path(__file__).absolute().parents[1]
from provenance_gate import require_provenance, require_artifact, verify_published_web
LOCAL=Path.home()/".codex/tmp/elena-sip-deploy"
OUTPUT=ROOT/"tmp/sip_portal"
CONFIG=ROOT/"webzentrale/runtime/bootstrap/ssh_config"
ssh=["ssh","-F",str(CONFIG),"-o","BatchMode=yes","-o","ConnectTimeout=10","elena-pilot"]
scp=["scp","-F",str(CONFIG),"-o","BatchMode=yes"]

def command(value,input=None):
 p=subprocess.run(ssh+[value],input=input,capture_output=True,text=True)
 if p.returncode:
  (OUTPUT/"deployment-error.log").write_text(p.stderr,encoding="utf-8")
  raise RuntimeError("Server command failed; see private deployment-error.log")
 return p.stdout

def prepare():
 require_provenance(ROOT, "deploy")
 code='from pathlib import Path; import hashlib,json; print(json.dumps({str(p.relative_to(Path("/app/elena"))):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("/app/elena").rglob("*.py")}))'
 data=subprocess.run(["docker","run","--rm","--network","none","elena-api:0.12.0","python","-c",code],check=True,capture_output=True,text=True)
 hashes=json.loads(data.stdout)
 for name,value in hashes.items():
  assert hashlib.sha256((ROOT/"webzentrale/backend/elena"/name).read_bytes()).hexdigest()==value,name
 archive=LOCAL/"images.tar.gz"
 with gzip.open(archive,"wb",compresslevel=5) as out:
  p=subprocess.Popen(["docker","image","save","elena-api:0.12.0","elena-web:0.12.0"],stdout=subprocess.PIPE)
  shutil.copyfileobj(p.stdout,out,1024*1024);p.stdout.close()
  if p.wait():raise RuntimeError("Image export failed")
 require_artifact(ROOT,"web-image",archive,image="elena-web:0.12.0",phase="deploy")
 report={"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"bytes":archive.stat().st_size,"source_files":len(hashes)}
 (LOCAL/"transfer.json").write_text(json.dumps(report,indent=2));print(json.dumps(report))

def deploy():
 require_provenance(ROOT, "deploy")
 artifact=require_artifact(ROOT,"web-image",LOCAL/"images.tar.gz",image="elena-web:0.12.0",phase="deploy")
 assert json.loads((OUTPUT/"integration.json").read_text())["success"]
 assert "1 passed" in (OUTPUT/"browser-tests.log").read_text(encoding="utf-8")
 release="sip-portal-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ");remote="/opt/elena/releases/"+release
 report={"release":release,"success":False,"provider_accounts_created":0};changed=False
 try:
  assert command('docker exec elena-pilot-asterisk-1 asterisk -rx "core show channels count"').startswith("0 active channels"),"Active calls present; no deployment performed"
  command("umask 077; mkdir -p "+remote)
  for path,name in [(LOCAL/"images.tar.gz","images.tar.gz"),(LOCAL/"next-compose.yaml","next-compose.yaml"),(ROOT/"webzentrale/deploy/sip_management.py","sip_management.py")]:
   subprocess.run(scp+[str(path),"elena-pilot:"+remote+"/"+name],check=True,capture_output=True)
  expected=json.loads((LOCAL/"transfer.json").read_text())["sha256"]
  assert command("sha256sum "+remote+"/images.tar.gz").split()[0]==expected
  public_ip=command("python3 -c \"from pathlib import Path; import ipaddress; e=dict(x.split('=',1) for x in Path('/opt/elena/.env').read_text().splitlines() if '=' in x and not x.startswith('#')); print(ipaddress.IPv4Address(e['PUBLIC_IP']))\"").strip()
  command(f'''set -eu
umask 077
cd /opt/elena
cp compose.yaml {remote}/previous-compose.yaml
docker run --rm --network none --user 0:0 -v /opt/elena:/deployment -w /deployment elena-api:0.12.0 tar -czf /deployment/releases/{release}/before-configuration.tar.gz .env runtime/asterisk
if ! docker exec elena-pilot-asterisk-1 asterisk -rx "core show channels count" | head -1 | grep -q '^0 active channels'; then exit 31; fi
docker exec elena-pilot-postgres-1 pg_dump -U elena -d elena -Fc > {remote}/elena-before.dump
test -s {remote}/elena-before.dump
docker exec -i elena-pilot-postgres-1 pg_restore -l < {remote}/elena-before.dump > {remote}/dump-contents.txt
gzip -dc {remote}/images.tar.gz | docker load
''')
  command(f'docker run --rm --network none --user 0:0 -v /opt/elena:/deployment elena-api:0.12.0 python /deployment/releases/{release}/sip_management.py --directory /deployment --public-ip {public_ip}')
  command(f'cd /opt/elena && docker compose --env-file .env --project-directory /opt/elena -f {remote}/next-compose.yaml config -q')
  command(f'cp {remote}/next-compose.yaml /opt/elena/compose.yaml');changed=True
  result=command('cd /opt/elena && docker compose run --rm --no-deps migrate && docker compose up -d --no-build --no-deps asterisk api worker protocol caddy')
  (OUTPUT/"deployment-commands.log").write_text(result,encoding="utf-8")
  for _ in range(40):
   try:
    if json.loads(command('curl -fsS https://elena.fleeton.info/health/ready')).get("status")=="ready":break
   except (RuntimeError,json.JSONDecodeError):pass
   time.sleep(1)
  else:raise RuntimeError("Public health check failed")
  code='''from pathlib import Path
import asyncio,hashlib,json
from sqlalchemy import select,func,text
from elena.db import factory
from elena.models import SipConnection
from elena.sip_connections import Ami
from elena.settings import settings
with factory()() as db:
 result={"connections":db.scalar(select(func.count()).select_from(SipConnection)),"migration":db.execute(text("select version_num from alembic_version")).scalar()}
result["status_records"]=len(asyncio.run(Ami().registrations()))
result["management_ready"]=settings().sip_management_enabled
result["sources"]={str(p.relative_to(Path("/app/elena"))):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("/app/elena").rglob("*.py")}
p=Path(settings().sip_config_directory)/".write-check";p.write_text("write-check");p.unlink()
print(json.dumps(result))
'''
  for attempt in range(10):
   try:data=json.loads(command('docker exec -i elena-pilot-api-1 python -',code));break
   except (RuntimeError,json.JSONDecodeError):
    if attempt==9:raise
    time.sleep(1)
  hashes=data.pop("sources")
  for name,value in hashes.items():assert hashlib.sha256((ROOT/"webzentrale/backend/elena"/name).read_bytes()).hexdigest()==value,name
  assert data["migration"]=="ea4f0d220004" and data["management_ready"]
  command(f'cp {remote}/sip_management.py /opt/elena/deploy/sip_management.py; cp /opt/elena/.env {remote}/after-private.env; chmod 600 {remote}/after-private.env')
  verify_published_web(ROOT,'https://elena.fleeton.info',artifact)
  report.update(success=True,public_health="ready",source_files_verified=len(hashes),image_archive_sha256=expected,**data)
 except Exception as error:
  report["error"]=repr(error)
  if changed:
   try:
    command(f'cd /opt/elena && cp {remote}/previous-compose.yaml compose.yaml && docker compose up -d --no-build --no-deps asterisk api worker protocol caddy')
    report["application_rollback"]=True
   except Exception as rollback:report["rollback_error"]=repr(rollback)
 finally:
  (OUTPUT/"deployment.json").write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps(report,indent=2))
 if not report["success"]:raise SystemExit(1)

if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("action",choices=["prepare","deploy"]);args=p.parse_args()
 prepare() if args.action=="prepare" else deploy()
