#!/usr/bin/env python3
"""Copyright (c) 2026 Joerg Harzmann. Low-priority central UI with bounded HTTP workers."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import socket
import sys
import threading
from urllib.parse import urlsplit

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from app import password_matches
from voice.central_ipc import request

DATA=Path('/var/lib/elena-central-web')


class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,credentials):
        super().__init__(address,Handler);self.credentials=credentials;self.auth_cache=set();self.slots=threading.BoundedSemaphore(4)
    def process_request(self,connection,address):
        if not self.slots.acquire(False):connection.close();return
        try:super().process_request(connection,address)
        except Exception:self.slots.release();raise
    def process_request_thread(self,connection,address):
        try:super().process_request_thread(connection,address)
        finally:self.slots.release()


class Handler(BaseHTTPRequestHandler):
    server_version='ELENA-Central/0.1'
    def setup(self):super().setup();self.connection.settimeout(3)
    def log_message(self,*args):pass
    def reply(self,code,value,mime='application/json; charset=utf-8'):
        raw=json.dumps(value,ensure_ascii=False).encode() if mime.startswith('application/json') else value
        self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        if code==401:self.send_header('WWW-Authenticate','Basic realm="ELENA Zentrale", charset="UTF-8"')
        self.end_headers();self.wfile.write(raw)
    def auth(self):
        header=self.headers.get('Authorization','');fingerprint=hashlib.sha256(header.encode()).digest()
        if fingerprint in self.server.auth_cache:return True
        try:
            if not header.startswith('Basic ') or len(header)>1024:raise ValueError()
            user,password=base64.b64decode(header[6:],validate=True).decode().split(':',1)
            c=self.server.credentials
            if user!=c['web_user'] or not password_matches(password,c['web_password_hash']):raise ValueError()
            if len(self.server.auth_cache)>=32:self.server.auth_cache.clear()
            self.server.auth_cache.add(fingerprint);return True
        except (ValueError,UnicodeError):self.reply(401,{'error':'Anmeldung erforderlich'});return False
    def do_GET(self):
        if not self.auth():return
        path=urlsplit(self.path).path
        try:
            if path=='/api/central/status':self.reply(200,request({'action':'status'}));return
            if path=='/api/central/network':
                import subprocess
                result={'configured':json.loads((DATA/'network-public.json').read_text()),'interfaces':[]}
                value=subprocess.run(['/usr/sbin/ip','-j','address'],capture_output=True,timeout=2,check=True)
                for v in json.loads(value.stdout):
                    result['interfaces'].append({'name':v['ifname'],'state':v['operstate'],'addresses':[a['local'] for a in v['addr_info'] if a['family']=='inet']})
                if (DATA/'network-result.json').exists():result['operation']=json.loads((DATA/'network-result.json').read_text())
                self.reply(200,result);return
            name='index.html' if path in ('/','/central','/central/') else path.lstrip('/')
            if name not in ('index.html','app.js','style.css','elena-logo.png'):
                self.reply(404,{'error':'Nicht gefunden'});return
            if path=='/':
                self.send_response(302);self.send_header('Location','/central/');self.send_header('Content-Length','0');self.end_headers();return
            mime={'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8','png':'image/png'}[name.rsplit('.',1)[1]]
            self.reply(200,(HERE.parent/'web'/name).read_bytes(),mime)
        except (OSError,ValueError,socket.timeout):self.reply(503,{'error':'Zentralendienst oder Netzwerkstatus nicht erreichbar'})
    def do_POST(self):
        if not self.auth():return
        if self.headers.get('X-ELENA-UI')!='1':self.reply(403,{'error':'UI-Kennung fehlt'});return
        origin=self.headers.get('Origin')
        if origin and urlsplit(origin).netloc!=self.headers.get('Host'):self.reply(403,{'error':'Fremder Ursprung'});return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=4096:raise ValueError('Ungueltige Anfrage')
            value=json.loads(self.rfile.read(length));path=urlsplit(self.path).path
            if path=='/api/central/check-call':result=request({'action':'check_call'},timeout=3.5)
            elif path=='/api/central/config':result=request({'action':'configure','settings':value},timeout=3.5)
            elif path=='/api/central/device/config':result=request({'action':'configure_device','settings':value},timeout=3.5)
            elif path=='/api/central/device/reboot':result=request({'action':'device_reboot'},timeout=3.5)
            elif path=='/api/central/network':
                if request({'action':'status'}).get('architecture')=='direct_cabin':raise ValueError('Direct trial network profile is fixed')
                from voice.central_network import validate
                value=validate(value);request({'action':'network_permit'})
                import os,tempfile
                target=DATA/'network-request.json'
                if target.exists():raise ValueError('Netzwerkaenderung laeuft bereits')
                fd,name=tempfile.mkstemp(prefix='.network-',dir=DATA)
                try:
                    with os.fdopen(fd,'w') as f:json.dump(value,f)
                    os.replace(name,target)
                finally:
                    if os.path.exists(name):os.unlink(name)
                result={'queued':True}
            else:self.reply(404,{'error':'Nicht gefunden'});return
            self.reply(200,result)
        except (OSError,ValueError,TypeError,socket.timeout):self.reply(409,{'error':'Aenderung nicht moeglich. Rufstatus und Eingaben pruefen.'})


if __name__=='__main__':
    from verify_release import verify
    verify(HERE.parent)
    credentials=json.loads(Path('/etc/elena-central/web.json').read_text())
    Server(('0.0.0.0',8080),credentials).serve_forever()
