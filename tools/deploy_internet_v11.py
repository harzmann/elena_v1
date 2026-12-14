# Deploy only locally built images. Preserve the existing host proxy and private configuration.
from pathlib import Path
from datetime import datetime,timezone
import subprocess,hashlib,json,time,sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).absolute().parents[1];LOCAL=Path.home()/'.codex/tmp/elena-internet-deploy';OUTPUT=ROOT/'tmp/internet_v11';CONFIG=ROOT/'webzentrale/runtime/bootstrap/ssh_config'
from provenance_gate import require_provenance, require_artifact, verify_published_web
require_provenance(ROOT, "deploy")
artifact=require_artifact(ROOT,"web-image",LOCAL/'images.tar.gz',image="elena-web:0.12.0",phase="deploy")
ssh=['ssh','-F',str(CONFIG),'-o','BatchMode=yes','-o','ConnectTimeout=10','elena-pilot']
scp=['scp','-F',str(CONFIG),'-o','BatchMode=yes']
release='internet-v11-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');remote='/opt/elena/releases/'+release
report={'release':release,'success':False,'public_trunk_enabled':False};changed=False

def run(command,**kwargs):return subprocess.run(command,check=True,**kwargs)
def command(text):return run(ssh+[text],capture_output=True,text=True).stdout
try:
    channels=command('docker exec elena-pilot-asterisk-1 asterisk -rx "core show channels count"')
    if not channels.startswith('0 active channels'):raise RuntimeError('Active calls present; no deployment performed')
    command('umask 077; mkdir -p '+remote)
    files=[(LOCAL/'images.tar.gz','images.tar.gz'),(LOCAL/'next-compose.yaml','next-compose.yaml'),(ROOT/'webzentrale/deploy/cloud_voice.py','cloud_voice.py'),(ROOT/'webzentrale/deploy/service_trunk.py','service_trunk.py')]
    for path,name in files:run(scp+[str(path),'elena-pilot:'+remote+'/'+name],capture_output=True)
    expected=json.loads((LOCAL/'transfer.json').read_text())['images_archive_sha256']
    actual=command('sha256sum '+remote+'/images.tar.gz').split()[0]
    if actual!=expected:raise RuntimeError('Image archive checksum mismatch')
    report['archive_sha256']=actual
    stagecheck='cd /opt/elena && docker compose --env-file /opt/elena/.env --project-directory /opt/elena -f '+remote+'/next-compose.yaml config -q'
    command(stagecheck)
    script=f'''set -eu
umask 077
cd /opt/elena
cp compose.yaml {remote}/previous-compose.yaml
if test -f runtime/asterisk/devices/internet.conf; then cp runtime/asterisk/devices/internet.conf {remote}/previous-internet.conf; fi
docker exec elena-pilot-postgres-1 pg_dump -U elena -d elena -Fc > {remote}/elena-before.dump
test -s {remote}/elena-before.dump
docker exec -i elena-pilot-postgres-1 pg_restore -l < {remote}/elena-before.dump > {remote}/dump-contents.txt
gzip -dc {remote}/images.tar.gz | docker load
cp {remote}/next-compose.yaml compose.yaml
python3 {remote}/cloud_voice.py --directory /opt/elena
cp {remote}/cloud_voice.py deploy/cloud_voice.py
cp {remote}/service_trunk.py deploy/service_trunk.py
docker compose up -d --no-build api worker protocol caddy
docker exec elena-pilot-asterisk-1 asterisk -rx "module reload res_pjsip.so"
docker exec elena-pilot-asterisk-1 asterisk -rx "module reload res_pjsip_endpoint_identifier_ip.so"
'''
    changed=True
    result=command(script);(OUTPUT/'deployment-commands.log').write_text(result,encoding='utf-8')
    for _ in range(30):
        try:
            state=command('curl -fsS https://elena.fleeton.info/health/ready')
            if json.loads(state).get('status')=='ready':break
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            pass
        time.sleep(1)
    else:raise RuntimeError('Public health check failed')
    code='from pathlib import Path; import hashlib,json; from elena.db import factory; from elena.models import ServiceNumber; from sqlalchemy import select,func; db=factory()(); print(json.dumps({"service_numbers":db.scalar(select(func.count()).select_from(ServiceNumber)),"source_hashes":{str(p.relative_to(Path("/app/elena"))):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("/app/elena").rglob("*.py")}}))'
    data=run(ssh+['docker exec -i elena-pilot-api-1 python -'],input=code,capture_output=True,text=True).stdout;data=json.loads(data)
    mismatch=[name for name,digest in data['source_hashes'].items() if hashlib.sha256((ROOT/'webzentrale/backend/elena'/name).read_bytes()).hexdigest()!=digest]
    if mismatch:raise RuntimeError('Deployed source mismatch: '+','.join(mismatch))
    endpoints=command('docker exec elena-pilot-asterisk-1 asterisk -rx "pjsip show endpoints"')
    slot_count=sum(1 for line in endpoints.splitlines() if line.strip().startswith('Endpoint:  internet'))
    if slot_count!=25:raise RuntimeError('Expected 25 private cloud endpoints, got '+str(slot_count))
    verify_published_web(ROOT,'https://elena.fleeton.info',artifact)
    report.update(success=True,source_files_verified=len(data['source_hashes']),private_voice_slots=slot_count,service_numbers=data['service_numbers'],public_health='ready')
except Exception as error:
    report['error']=repr(error)
    if changed:
        try:
            command(f'cd /opt/elena && cp {remote}/previous-compose.yaml compose.yaml && docker compose up -d --no-build --no-deps api worker protocol caddy')
            report['application_rollback']=True
        except Exception as rollback:report['rollback_error']=repr(rollback)
finally:
    (OUTPUT/'deployment.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if not report['success']:raise SystemExit(1)
