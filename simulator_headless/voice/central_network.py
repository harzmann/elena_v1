#!/usr/bin/env python3
"""Copyright (c) 2026 Joerg Harzmann. Fixed-profile network helper, outside the voice process."""
import configparser
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voice.central_ipc import request

DATA=Path('/var/lib/elena-central-web')
PROFILES=Path('/etc/NetworkManager/system-connections')
UUIDS={'client':'84c5338c-82f2-4c87-9d8f-000000000082','ap':'84c5338c-82f2-4c87-9d8f-000000000083'}


def validate(value):
    if not isinstance(value,dict) or set(value)!={'mode','enabled','ssid','password','channel'}:raise ValueError('Invalid network settings')
    if value['mode'] not in UUIDS or type(value['enabled']) is not bool:raise ValueError('Invalid mode')
    if not isinstance(value['ssid'],str) or not 1<=len(value['ssid'].encode())<=32 or any(ord(c)<32 for c in value['ssid']):raise ValueError('Invalid SSID')
    if not isinstance(value['password'],str) or value['password'] and (not 8<=len(value['password'])<=63 or not value['password'].isascii() or any(ord(c)<32 for c in value['password'])):raise ValueError('Invalid password')
    if type(value['channel']) is not int or value['channel'] not in (1,6,11):raise ValueError('Invalid channel')
    return dict(value)


def profile(value,old=None):
    value=validate(value);kind=value['mode']
    c=configparser.ConfigParser(interpolation=None)
    if old:c.read_string(old)
    password=value['password'] or c.get('wifi-security','psk',fallback='')
    if len(password)<8:raise ValueError('WLAN password required')
    c=configparser.ConfigParser(interpolation=None)
    c['connection']={'id':'ELENA Central '+kind,'uuid':UUIDS[kind],'type':'wifi','interface-name':'wlan0' if kind=='client' else 'wlan-service','autoconnect':'true' if value['enabled'] else 'false'}
    c['wifi']={'mode':'infrastructure' if kind=='client' else 'ap','ssid':value['ssid'],'band':'bg','powersave':'2','cloned-mac-address':'permanent'}
    if kind=='ap':c['wifi']['channel']=str(value['channel'])
    c['wifi-security']={'key-mgmt':'wpa-psk','proto':'rsn','pairwise':'ccmp','group':'ccmp','psk':password}
    c['ipv4']={'method':'auto','route-metric':'100'} if kind=='client' else {'method':'shared','address1':'192.168.77.1/24','never-default':'true'}
    if kind=='client' and old:
        prior=configparser.ConfigParser(interpolation=None);prior.read_string(old)
        if prior.get('ipv4','method',fallback='')=='manual':c['ipv4']=dict(prior['ipv4'])
    c['ipv6']={'method':'disabled'}
    stream=io.StringIO();c.write(stream,space_around_delimiters=False);return stream.getvalue()


def atomic(path,text,mode=0o600):
    fd,name=tempfile.mkstemp(prefix='.central-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f:f.write(text);f.flush();os.fsync(f.fileno())
        os.chmod(name,mode);os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)


def command(*args):
    subprocess.run(['/usr/bin/nmcli','--wait','15',*args],capture_output=True,timeout=20,check=True)


def process():
    path=DATA/'network-request.json'
    if not path.exists():return
    result={'state':'failed','message':'Aenderung nicht ausgefuehrt'}
    old=None;destination=None
    try:
        import stat
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size>4096:raise ValueError('Invalid request file')
            value=validate(json.loads(f.read(4097)))
        path.unlink();request({'action':'network_permit'})
        kind=value['mode'];destination=PROFILES/('elena-central-'+kind+'.nmconnection')
        if destination.is_symlink():raise ValueError('Invalid profile destination')
        old=destination.read_text() if destination.exists() else None
        if old:
            check=configparser.ConfigParser(interpolation=None);check.read_string(old)
            if check.get('connection','uuid')!=UUIDS[kind]:raise ValueError('Foreign profile')
        text=profile(value,old)
        # Acknowledge HTTP before changing its connection; recheck call priority afterwards.
        time.sleep(2);request({'action':'network_permit'})
        atomic(destination,text);command('connection','load',str(destination))
        if value['enabled']:command('connection','up','uuid',UUIDS[kind])
        else:
            active=subprocess.check_output(['/usr/bin/nmcli','-g','UUID','connection','show','--active'],text=True,timeout=3)
            if UUIDS[kind] in active.splitlines():command('connection','down','uuid',UUIDS[kind])
        public=json.loads((DATA/'network-public.json').read_text());public[kind]={k:v for k,v in value.items() if k not in ('password','mode')}
        atomic(DATA/'network-public.json',json.dumps(public),0o644)
        result={'state':'done','message':'Netzwerkeinstellungen angewendet'}
    except Exception:
        # Restore only this helper's exact profile, never a foreign network.
        if destination and old:
            atomic(destination,old)
            try:command('connection','load',str(destination));command('connection','up','filename',str(destination))
            except Exception:pass
    finally:
        path.unlink(missing_ok=True);atomic(DATA/'network-result.json',json.dumps(result),0o644)


if __name__=='__main__':process()
