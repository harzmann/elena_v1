"""Strict direct-peer SIP/UDP parser for the V0.7 bench profile."""
from dataclasses import dataclass
import ipaddress

@dataclass
class Message:
    first: str
    headers: dict
    body: str
    @property
    def method(self):return self.first.split(' ',1)[0]
    @property
    def code(self):return int(self.first.split()[1]) if self.first.startswith('SIP/2.0 ') else 0
    @property
    def cseq(self):return int(self.headers['cseq'].split()[0])
    @property
    def cseq_method(self):return self.headers['cseq'].split()[1]

def parse(data: bytes):
    if len(data)>8192 or b'\x00' in data:raise ValueError('SIP size/NUL')
    header,body=data.split(b'\r\n\r\n',1)
    lines=header.decode('utf-8',errors='strict').split('\r\n')
    if len(lines)>65:raise ValueError('SIP headers')
    h={};compact={'v':'via','f':'from','t':'to','i':'call-id','l':'content-length','c':'content-type'}
    for line in lines[1:]:
        if not line or line[0].isspace() or len(line)>2048:raise ValueError('SIP header')
        k,v=line.split(':',1);k=compact.get(k.strip().lower(),k.strip().lower())
        if k in h:raise ValueError('SIP duplicate header')
        h[k]=v.strip()
    if not all(h.get(x) for x in ('via','from','to','call-id','cseq')):raise ValueError('SIP required header')
    length=h.get('content-length',str(len(body)))
    if not length.isascii() or not length.isdecimal() or int(length)!=len(body) or len(body)>4096:raise ValueError('SIP body length')
    m=Message(lines[0],h,body.decode('utf-8',errors='strict'))
    if len(h['cseq'].split())!=2 or not 0<m.cseq<2**31:raise ValueError('SIP CSeq')
    if m.code:
        if not 100<=m.code<=699:raise ValueError('SIP status')
    elif not m.first.endswith(' SIP/2.0') or m.method!=m.cseq_method:raise ValueError('SIP method')
    return m

def response(m,code,reason,tag='',body='',extra=''):
    h=m.headers;to=h['to']
    if tag and ';tag=' not in to:to+=';tag='+tag
    return (f"SIP/2.0 {code} {reason}\r\nVia: {h['via']}\r\nFrom: {h['from']}\r\nTo: {to}\r\nCall-ID: {h['call-id']}\r\nCSeq: {h['cseq']}\r\n"+extra+f"Content-Length: {len(body.encode('utf-8'))}\r\n\r\n"+body).encode('utf-8')

def sdp(ip,port,session):
    ipaddress.IPv4Address(ip)
    return f'v=0\r\no=simulator {session} 1 IN IP4 {ip}\r\ns=P100 Lab V07\r\nc=IN IP4 {ip}\r\nt=0 0\r\nm=audio {port} RTP/AVP 8\r\na=rtpmap:8 PCMA/8000\r\na=ptime:20\r\na=sendrecv\r\n'

def audio_address(body,allowed_ip):
    ip=None;port=None;pcma=False
    for line in body.splitlines():
        if line.startswith('c=IN IP4 '):ip=line[9:].strip()
        if line.startswith('m=audio '):
            parts=line[8:].split()
            if len(parts)<3 or parts[1]!='RTP/AVP':raise ValueError('Nur RTP/AVP')
            port=int(parts[0]);pcma='8' in parts[2:]
        if line in ('a=inactive','a=sendonly','a=recvonly'):raise ValueError('SDP Richtung')
    if ip!=allowed_ip or not pcma or port is None or not 1024<=port<=65534:raise ValueError('SDP PCMA/Adresse')
    return ip,port
