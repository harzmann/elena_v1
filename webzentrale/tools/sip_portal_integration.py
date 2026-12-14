# Disposable TLS/WSS + Asterisk integration. No production data or network changes.
import argparse,json,secrets,shutil,subprocess,sys,time
from datetime import datetime,timedelta,timezone
from pathlib import Path
from uuid import uuid4
import httpx,jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--keep',action='store_true');args=p.parse_args()
 directory=Path.home()/'.codex/tmp'/('elena-sip-test-'+uuid4().hex[:8]);directory.mkdir(parents=True)
 report={'success':False,'project':directory.name};output=REPO/'tmp/sip_portal';output.mkdir(exist_ok=True)
 log=(directory/'run.log').open('w',encoding='utf-8')
 def run(command,**kw):return subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT,**kw)
 def compose(*cmd):return run(['docker','compose','-f',str(directory/'compose.json'),*cmd])
 def capture(*cmd):return subprocess.run(['docker','compose','-f',str(directory/'compose.json'),*cmd],check=True,stdout=subprocess.PIPE,stderr=log,text=True).stdout
 try:
  run([sys.executable,str(ROOT/'deploy/setup.py'),'init','--domain','edge.test','--public-ip','172.30.88.10','--vpn-address','172.30.88.10','--directory',str(directory)])
  env=dict(line.split('=',1) for line in (directory/'.env').read_text().splitlines())
  backend=directory/'backend';shutil.copytree(ROOT/'backend',backend,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','.ruff_cache'))
  run(['docker','build','-t','elena-api:0.12.0',str(backend)])
  tls=directory/'tls';tls.mkdir();key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
  subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'ELENA disposable test CA')]);at=datetime.now(timezone.utc)
  cert=x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(at-timedelta(minutes=5)).not_valid_after(at+timedelta(days=2)).add_extension(x509.BasicConstraints(ca=True,path_length=None),critical=True).add_extension(x509.SubjectAlternativeName([x509.DNSName('edge'),x509.DNSName('asterisk'),x509.DNSName('localhost'),x509.DNSName('provider')]),critical=False).sign(key,hashes.SHA256())
  (tls/'server.crt').write_bytes(cert.public_bytes(serialization.Encoding.PEM));(tls/'server.key').write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.TraditionalOpenSSL,serialization.NoEncryption()))
  (directory/'nginx.conf').write_text('events {}\nhttp { server { listen 443 ssl; ssl_certificate /tls/server.crt; ssl_certificate_key /tls/server.key; location / { proxy_pass http://api:8000; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_read_timeout 60s; } } }\n')
  conf=directory/'runtime/asterisk'
  for endpoint,last in [('operator-a',22),('operator-b',23)]:
   (conf/'devices'/f'{endpoint}.conf').write_text(f'[{endpoint}](elena-device)\naors={endpoint}\n[{endpoint}]\ntype=aor\ncontact=sip:zentrale@172.30.88.{last}:5070\n[{endpoint}-id]\ntype=identify\nendpoint={endpoint}\nmatch=172.30.88.{last}/32\n')
  with (conf/'extensions.conf').open('a') as f:f.write('\n[cloud-echo]\nexten => 1,1,Answer()\nsame => n,Echo()\n')
  with (conf/'pjsip.conf').open('a') as f:f.write("\n[transport-test-tcp]\ntype=transport\nprotocol=tcp\nbind=0.0.0.0:5060\n[transport-test-tls]\ntype=transport\nprotocol=tls\nbind=0.0.0.0:5061\nmethod=tlsv1_2\ncert_file=/tls/server.crt\npriv_key_file=/tls/server.key\n[30]\ntype=endpoint\ncontext=from-pbx\naors=30\nauth=30-auth\ndisallow=all\nallow=alaw\ndirect_media=no\nrtp_symmetric=yes\nforce_rport=yes\nrewrite_contact=yes\nmedia_address=172.30.88.10\n[30]\ntype=aor\nmax_contacts=1\nremove_existing=yes\n[30-auth]\ntype=auth\nauth_type=userpass\nusername=auth30\npassword=secret\n[service01](elena-device)\ncontext=from-service\naors=service01\n[service01]\ntype=aor\ncontact=sip:caller@172.30.88.31:5070\n[service01-identify]\ntype=identify\nendpoint=service01\nmatch=172.30.88.31/32\n")
  with (conf/'extensions.conf').open('a') as f:f.write("\n[from-pbx]\nexten => 40,1,Answer()\nsame => n,Echo()\n[from-service]\nexten => _+X.,1,Stasis(elena,service,${EXTEN})\nsame => n,Hangup()\n")
  build=directory/'fixture';build.mkdir();shutil.copytree(REPO/'firmware/include',build/'include');shutil.copytree(REPO/'pc/notruf_simulator',build/'pc/notruf_simulator',ignore=shutil.ignore_patterns('__pycache__'))
  for name in ('native_core.cpp','native_sip11.cpp'):shutil.copy2(REPO/'tests'/name,build/name)
  shutil.copy2(ROOT/'tools/internet_voice_fixture.py',build/'fixture.py');shutil.copy2(ROOT/'tools/pbx_voice_fixture.py',build/'pbx.py');shutil.copy2(ROOT/'tools/service_voice_fixture.py',build/'service.py');shutil.copy2(tls/'server.crt',build/'ca.crt')
  (build/'Dockerfile').write_text('FROM elena-api:0.12.0 AS native\nUSER root\nRUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*\nCOPY include /src/include\nCOPY native_core.cpp native_sip11.cpp /src/\nRUN g++ -std=c++17 -shared -fPIC -O2 -I /src/include /src/native_core.cpp -o /core.so && g++ -std=c++17 -shared -fPIC -O2 -I /src/include /src/native_sip11.cpp -o /sip11.so\nFROM elena-api:0.12.0\nCOPY --from=native /core.so /sip11.so /fixture/\nCOPY pc /fixture/pc\nCOPY fixture.py pbx.py service.py ca.crt /fixture/\nENV PYTHONPATH=/fixture/pc\nCMD ["python","/fixture/fixture.py"]\n')
  run(['docker','build','-t','elena-internet-fixture:0.12.0',str(build)])
  results=directory/'results';results.mkdir();common={'ELENA_ENVIRONMENT':'test','ELENA_DATABASE_URL':'postgresql+psycopg://elena:test-only@postgres/elena','ELENA_INTERNAL_TOKEN':env['INTERNAL_TOKEN'],'ELENA_TELEMETRY_PEPPER':env['TELEMETRY_PEPPER'],'ELENA_ARI_PASSWORD':env['ARI_PASSWORD'],'ELENA_MEDIA_TOKEN':env['MEDIA_TOKEN'],'ELENA_DEV_SIGNING_KEY':env['INTERNAL_TOKEN'],'ELENA_MQTT_ENABLED':'false'}
  services={
   'postgres':{'image':'postgres:17.12-bookworm','environment':{'POSTGRES_USER':'elena','POSTGRES_PASSWORD':'test-only','POSTGRES_DB':'elena'},'tmpfs':['/var/lib/postgresql/data'],'networks':['private'],'healthcheck':{'test':['CMD-SHELL','pg_isready -U elena'],'interval':'2s','timeout':'2s','retries':30}},
   'migrate':{'image':'elena-api:0.12.0','environment':common,'command':['alembic','upgrade','head'],'networks':['private'],'depends_on':{'postgres':{'condition':'service_healthy'}}},
   'api':{'image':'elena-api:0.12.0','environment':{**common,'ELENA_VOICE_RELAY_ENABLED':'true','ELENA_SIP_MANAGEMENT_ENABLED':'true','ELENA_SIP_SECRET_KEY':env['SIP_SECRET_KEY'],'ELENA_SIP_AMI_PASSWORD':env['SIP_AMI_PASSWORD'],'ELENA_SIP_PUBLIC_ADDRESS':'172.30.88.10'},'volumes':[str(conf/'portal')+':/sip-config:rw'],'command':['uvicorn','elena.api:app','--host','0.0.0.0','--port','8000','--no-access-log','--ws-max-size','9000'],'networks':{'private':{'ipv4_address':'172.30.88.20'}},'depends_on':{'migrate':{'condition':'service_completed_successfully'}}},
   'protocol':{'image':'elena-api:0.12.0','environment':common,'command':['uvicorn','elena.protocol.server:app','--host','0.0.0.0','--port','8001','--no-access-log'],'networks':['private'],'depends_on':['api']},
   'asterisk':{'image':'elena-asterisk:22.12.0','volumes':[str(conf)+':/etc/asterisk:ro',str(tls)+':/tls:ro'],'networks':{'private':{'ipv4_address':'172.30.88.10'}}},
   'edge':{'image':'nginx:stable-alpine','volumes':[str(directory/'nginx.conf')+':/etc/nginx/nginx.conf:ro',str(tls)+':/tls:ro'],'ports':['127.0.0.1::443'],'networks':['private','outside'],'depends_on':['api']}}
  services['pbx-fixture']={'image':'elena-internet-fixture:0.12.0','user':'0:0','volumes':[str(results)+':/results'],'networks':{'private':{'ipv4_address':'172.30.88.30'}},'profiles':['fixtures']}
  services['service-fixture']={'image':'elena-internet-fixture:0.12.0','user':'0:0','volumes':[str(results)+':/results'],'networks':{'private':{'ipv4_address':'172.30.88.31'}},'profiles':['fixtures']}
  for slot in (1,2):services[f'device-{slot}']={'image':'elena-internet-fixture:0.12.0','environment':{'SLOT':str(slot)},'user':'0:0','volumes':[str(results)+':/results'],'networks':['outside'],'profiles':['fixtures']}
  for role,last in [('operator-a',22),('operator-b',23)]:services[role]={'image':'elena-voice-fixture:0.1.0','environment':{'FIXTURE_ROLE':role},'volumes':[str(results)+':/results'],'networks':{'private':{'ipv4_address':f'172.30.88.{last}'}},'profiles':['fixtures']}
  provider=directory/'provider';shutil.copytree(conf,provider)
  for folder in ('devices','operators','portal'):
   for file in (provider/folder).glob('*'):file.unlink()
   (provider/folder/'empty.conf').write_text('; empty\n')
  providerconf='[global]\ntype=global\nendpoint_identifier_order=username,ip\n[udp]\ntype=transport\nprotocol=udp\nbind=0.0.0.0:5060\n[tcp]\ntype=transport\nprotocol=tcp\nbind=0.0.0.0:5060\n[tls]\ntype=transport\nprotocol=tls\nbind=0.0.0.0:5061\nmethod=tlsv1_2\ncert_file=/tls/server.crt\npriv_key_file=/tls/server.key\n'
  for n in range(1,5):
   user=f'cloud{n:02d}';providerconf+=f'[{user}]\ntype=endpoint\ncontext=provider-echo\nauth={user}-auth\naors={user}\ndisallow=all\nallow=alaw\ndirect_media=no\nrtp_symmetric=yes\nforce_rport=yes\nrewrite_contact=yes\n[{user}-auth]\ntype=auth\nauth_type=userpass\nusername={user}\npassword=account-secret\n[{user}]\ntype=aor\nmax_contacts=1\nremove_existing=yes\n'
  (provider/'pjsip.conf').write_text(providerconf)
  (provider/'extensions.conf').write_text('[provider-echo]\nexten => 1,1,Answer()\nsame => n,Set(TIMEOUT(absolute)=3)\nsame => n,Echo()\n')
  services['provider']={'image':'elena-asterisk:22.12.0','volumes':[str(provider)+':/etc/asterisk:ro',str(tls)+':/tls:ro'],'networks':{'private':{'ipv4_address':'172.30.88.40'}}}
  (directory/'compose.json').write_text(json.dumps({'name':directory.name,'services':services,'networks':{'private':{'ipam':{'config':[{'subnet':'172.30.88.0/24'}]}},'outside':{}}}))
  compose('up','-d','edge','protocol','asterisk','provider');port=int(capture('port','edge','443').strip().rsplit(':',1)[1]);base=f'https://localhost:{port}'
  http=httpx.Client(verify=str(tls/'server.crt'),timeout=10)
  for _ in range(50):
   try:
    if http.get(base+'/health/ready').status_code==200:break
   except httpx.HTTPError:pass
   time.sleep(.5)
  else:raise RuntimeError('Test API not ready')
  seed='''import json,secrets
from datetime import timedelta
from elena.db import factory,now
from elena.models import Customer,Asset,Device,Membership,ServiceNumber
from elena.auth import digest_token
result=[]
with factory()() as db:
 c=Customer(name="Internet test");db.add(c);db.flush()
 for slot in (1,2):
  a=Asset(customer_id=c.id,name=f"Asset {slot}");db.add(a);db.flush();token=secrets.token_urlsafe(36);p100="12345678" if slot==1 else "87654321"
  d=Device(asset_id=a.id,name=f"Central {slot}",kind="elena",credential_hash=digest_token(token),check_due_at=now()+timedelta(days=1),p100_id=p100,sip_endpoint=f"internet{slot:02d}");db.add(d);db.flush();result.append({"id":d.id,"token":token,"p100":p100})
 db.add(ServiceNumber(endpoint="service01",phone_number="+49301234567",name="ELENA Service",operators=["operator-a"],enabled=True))
 db.add_all([Membership(subject="operator-a",role="operator_admin",sip_endpoint="operator-a"),Membership(subject="operator-b",role="operator_admin",sip_endpoint="operator-b")]);db.commit()
print(json.dumps(result))
'''
  raw=subprocess.run(['docker','compose','-f',str(directory/'compose.json'),'exec','-T','api','python','-'],input=seed,text=True,stdout=subprocess.PIPE,stderr=log,check=True)
  devices=json.loads(raw.stdout);(results/'devices.json').write_text(json.dumps(devices))
  def auth(subject):
   at=datetime.now(timezone.utc);token=jwt.encode({'sub':subject,'aud':'elena-dev','iss':'elena-local','iat':at,'exp':at+timedelta(minutes=20)},env['INTERNAL_TOKEN'],algorithm='HS256');return {'Authorization':'Bearer '+token}
  time.sleep(2);compose('--profile','fixtures','up','-d','operator-a','operator-b','device-1','device-2')
  connected=set();callbacks=set();deadline=time.monotonic()+80
  while time.monotonic()<deadline:
   calls=http.get(base+'/api/v1/calls',headers=auth('operator-a')).json()
   for call in calls:
    if call['state']=='waiting' and call['kind']=='alarm' and call['id'] not in connected:
     operator='operator-a' if call['endpoint']=='internet01' else 'operator-b';response=http.post(base+f"/api/v1/calls/{call['id']}/connect",headers=auth(operator),json={});response.raise_for_status();connected.add(call['id'])
   for slot in (1,2):
    if (results/f'ready-{slot}.json').exists() and slot not in callbacks:
     compose('exec','-T','asterisk','asterisk','-rx',f'channel originate PJSIP/internet{slot:02d} extension 1@cloud-echo');callbacks.add(slot)
   if all((results/f'device-{slot}.json').exists() for slot in (1,2)):break
   time.sleep(.2)
  report['devices']=[json.loads((results/f'device-{slot}.json').read_text()) for slot in (1,2)]
  assert all(x['success'] for x in report['devices']),report['devices'];assert len(connected)==2
  compose('--profile','fixtures','run','--rm','pbx-fixture','python','/fixture/pbx.py')
  report['pbx']=json.loads((results/'pbx.json').read_text());assert report['pbx']['success']
  compose('--profile','fixtures','restart','operator-a');time.sleep(.5)
  compose('--profile','fixtures','run','--rm','service-fixture','python','/fixture/service.py')
  report['service']=json.loads((results/'service.json').read_text());assert report['service']['success']
  service_calls=[c for c in http.get(base+'/api/v1/calls',headers=auth('operator-a')).json() if c['kind']=='service']
  assert len(service_calls)==1 and service_calls[0]['caller_number']=='+491701234567' and service_calls[0]['called_number']=='+49301234567' and not service_calls[0]['incident_id'],service_calls
  report['service']['classified_without_p100_incident']=True
  def request(method,path,**kw):
   response=http.request(method,base+'/api/v1'+path,headers=auth('operator-a'),**kw);response.raise_for_status();return response.json()
  prefix='/telephony/sip-connections';accounts=[]
  def waitstate(identity,expected,seconds=25):
   deadline=time.monotonic()+seconds
   while time.monotonic()<deadline:
    state=request('POST',prefix+'/'+identity+'/check')
    if state['status']['state']==expected:return state
    if state['apply_state']=='error':raise RuntimeError('SIP configuration apply failed: '+state['apply_error'])
    time.sleep(.5)
   raise RuntimeError('Registration state was '+str(state['status'])+', expected '+expected)
  for n,transport in enumerate(('udp','tcp','tls'),1):
   payload={'name':f'Portal {transport.upper()}','pbx_type':'cloud','registrar':'provider','server_port':5061 if transport=='tls' else 5060,'username':f'cloud{n:02d}','password':'wrong-password' if n==1 else 'account-secret','transport':transport,'incoming_cidrs':['172.30.88.40/32'],'number_mode':'fixed','default_number':'+49301234567'}
   if transport=='tls':payload['tls_ca']=(tls/'server.crt').read_text()
   account=request('POST',prefix,json=payload);identity=account['id'];request('POST',prefix+'/'+identity+'/activation',json={'enabled':True})
   if n==1:
    waitstate(identity,'rejected');payload['password']='account-secret';request('PUT',prefix+'/'+identity,json=payload)
   state=waitstate(identity,'registered');assert state['password_set'] and 'password' not in state
   accounts.append({'id':identity,'endpoint':state['endpoint'],'transport':transport,'registered':True})
  listing=request('GET',prefix);assert all(x not in json.dumps(listing) for x in ('account-secret','wrong-password','BEGIN CERTIFICATE'))
  # Calls to the registered cloud account carry the provider's Contact/line route.
  request('POST','/telephony/service-numbers',json={'endpoint':accounts[0]['endpoint'],'phone_number':'+49301234567','name':'Portal Cloud Service','operators':['operator-a']})
  compose('--profile','fixtures','restart','operator-a');time.sleep(.7)
  compose('exec','-T','provider','asterisk','-rx','channel originate PJSIP/cloud01 extension 1@provider-echo')
  deadline=time.monotonic()+15;managed_call=None
  while time.monotonic()<deadline:
   calls=request('GET','/calls');managed_call=next((x for x in calls if x['endpoint']==accounts[0]['endpoint'] and x['kind']=='service'),None)
   if managed_call and managed_call['ended_at']:break
   time.sleep(.25)
  assert managed_call and managed_call['called_number']=='+49301234567' and managed_call['state']=='ended',managed_call
  for account in accounts:
   state=request('POST',prefix+'/'+account['id']+'/activation',json={'enabled':False});assert state['status']['state']=='disabled',state
  # Re-enable and restart the API: encrypted secrets and generated configuration survive.
  request('POST',prefix+'/'+accounts[2]['id']+'/activation',json={'enabled':True});waitstate(accounts[2]['id'],'registered')
  compose('restart','api');time.sleep(3);waitstate(accounts[2]['id'],'registered')
  report['portal_sip']={'accounts':accounts,'wrong_password_rejected':True,'incoming_registered_call':managed_call['id'],'secrets_not_returned':True,'deactivation_verified':True,'restart_verified':True}
  report.update(success=True,transport='TLS/WSS on 443 only; devices in a separate Docker network',simultaneous_alarms=len(connected),callback_slots=sorted(callbacks))
 except Exception as error:
  report['error']=repr(error)
  if (directory/'compose.json').exists():subprocess.run(['docker','compose','-f',str(directory/'compose.json'),'--profile','fixtures','logs','--no-color'],stdout=log,stderr=subprocess.STDOUT)
 finally:
  if not args.keep and (directory/'compose.json').exists():subprocess.run(['docker','compose','-f',str(directory/'compose.json'),'--profile','fixtures','down','-v','--remove-orphans'],stdout=log,stderr=subprocess.STDOUT)
  log.close();(output/'integration.json').write_text(json.dumps(report,indent=2));shutil.copy2(directory/'run.log',output/'integration.log');print(json.dumps(report,indent=2));print('Private fixture directory:',directory)
 raise SystemExit(0 if report['success'] else 1)

if __name__=='__main__':main()
