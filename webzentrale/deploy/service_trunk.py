# Generate a provider-specific inbound-only SIP trunk from a private JSON file.
import argparse,ipaddress,json,os,re
from pathlib import Path

def render(data):
 endpoint=data['endpoint']
 if not re.fullmatch(r'service[0-9]{2}',endpoint):raise ValueError('Endpoint must be serviceNN')
 transport=data.get('transport','tls').lower()
 if transport not in ('udp','tcp','tls'):raise ValueError('Invalid transport')
 def host(key):
  value=data[key]
  if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,94}',value):raise ValueError('Invalid '+key)
  return value
 registrar=host('registrar');domain=host('domain');public=str(ipaddress.IPv4Address(data['public_ip']))
 sources=[str(ipaddress.ip_network(x,strict=False)) for x in data['incoming_cidrs']]
 if not sources:raise ValueError('Explicit provider IP networks required')
 username=data['username'];auth=data.get('auth_username',username)
 for value in (username,auth):
  if not re.fullmatch(r'[A-Za-z0-9_.+@-]{1,128}',value):raise ValueError('Invalid SIP user')
 password=data['password']
 if not isinstance(password,str) or not password or len(password)>256 or any(ord(c)<32 for c in password):raise ValueError('Invalid SIP password')
 password=password.replace('\\','\\\\').replace(';',r'\;')
 port=int(data.get('server_port',5061 if transport=='tls' else 5060))
 if not 1<=port<=65535:raise ValueError('Invalid server port')
 name=endpoint+'-transport';local=5063 if transport=='tls' else 5062
 tls='verify_server=yes\nca_list_file=/etc/ssl/certs/ca-certificates.crt\nmethod=tlsv1_2\n' if transport=='tls' else ''
 media='sdes' if data.get('srtp',False) else 'no'
 return f'''[{name}]
type=transport
protocol={transport}
bind=0.0.0.0:{local}
external_signaling_address={public}
external_media_address={public}
{tls}[{endpoint}-registration]
type=registration
transport={name}
outbound_auth={endpoint}-auth
server_uri=sip:{registrar}:{port}\\;transport={transport}
client_uri=sip:{username}@{domain}\\;transport={transport}
contact_user={username}
retry_interval=60
forbidden_retry_interval=300
line=yes
endpoint={endpoint}
[{endpoint}-auth]
type=auth
auth_type=userpass
username={auth}
password={password}
[{endpoint}-aor]
type=aor
contact=sip:{registrar}:{port}
[{endpoint}]
type=endpoint
transport={name}
context=from-service
identify_by=ip
outbound_auth={endpoint}-auth
aors={endpoint}-aor
disallow=all
allow=alaw,ulaw
direct_media=no
media_address={public}
media_encryption={media}
rtp_symmetric=yes
force_rport=yes
rewrite_contact=yes
dtmf_mode=rfc4733
[{endpoint}-identify]
type=identify
endpoint={endpoint}
match={','.join(sources)}
'''


def install(data,directory):
 conf=Path(directory)/'runtime/asterisk';folder=conf/'providers';content=render(data)
 folder.mkdir(mode=0o750,parents=True,exist_ok=True)
 if os.name=='posix':
  # Match the existing configuration group (GID 0 in the unprivileged Asterisk image).
  os.chown(folder,-1,conf.stat().st_gid)
 os.chmod(folder,0o750)
 target=folder/(data['endpoint']+'.conf')
 target.touch(mode=0o600);os.chmod(target,0o600)
 target.write_text(content,encoding='utf-8')
 if os.name=='posix':os.chown(target,-1,conf.stat().st_gid)
 os.chmod(target,0o640)
 pjsip=conf/'pjsip.conf';text=pjsip.read_text()
 if '#tryinclude providers/*.conf' not in text:pjsip.write_text(text+'\n#tryinclude providers/*.conf\n')
 dialplan=conf/'service-routes.conf';dialplan.write_text('[from-service]\nexten => _X.,1,Stasis(elena,service,${EXTEN})\nsame => n,Hangup()\nexten => _+X.,1,Stasis(elena,service,${EXTEN})\nsame => n,Hangup()\n',encoding='utf-8')
 os.chmod(dialplan,0o644)
 extensions=conf/'extensions.conf';text=extensions.read_text()
 if '#tryinclude service-routes.conf' not in text:extensions.write_text(text+'\n#tryinclude service-routes.conf\n')
 return target

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--directory',default=str(Path(__file__).resolve().parents[1]));args=p.parse_args()
 raw=Path(args.config).read_bytes()
 if len(raw)>16384:raise SystemExit('Configuration too large')
 data=json.loads(raw);render(data);print(install(data,args.directory));print('Configuration generated. Verify provider requirements, firewall and reload/restart Asterisk deliberately.')
