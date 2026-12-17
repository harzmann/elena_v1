"""Copyright (c) 2026 Jörg Harzmann. BACnet/IP property access and lab device.

Supports unsegmented ReadProperty/ReadPropertyMultiple, Who-Is/I-Am and
unconfirmed COV for the reference AV objects. Unsupported services return Reject.
"""
import socket
import struct
import threading
import time
from .model import FIELDS, convert


def uint(value): return int(value).to_bytes(max(1,(int(value).bit_length()+7)//8),'big')
def tag(number,data=b'',context=False):
    n=len(data); prefix=(number<<4)|(8 if context else 0)
    if n<5:return bytes([prefix|n])+data
    if n<254:return bytes([prefix|5,n])+data
    return bytes([prefix|5,254])+struct.pack('>H',n)+data
def ctx(number,value):return tag(number,uint(value),True)
def app_unsigned(value):return tag(2,uint(value))
def obj(kind,instance):return struct.pack('>I',(kind<<22)|instance)


def tokens(data):
    result=[];i=0
    while i<len(data):
        value=data[i];i+=1;number=value>>4;context=bool(value&8);n=value&7
        if number==15:raise ValueError('Extended tags not supported')
        if context and n in {6,7}:result.append((number,context,n,None));continue
        if not context and number==1:result.append((number,False,n,bool(n)));continue
        if n==5:
            if i>=len(data):raise ValueError('Truncated tag')
            n=data[i];i+=1
            if n==254:
                if i+2>len(data):raise ValueError('Truncated length')
                n=int.from_bytes(data[i:i+2],'big');i+=2
            elif n==255:raise ValueError('Oversized tag')
        if i+n>len(data):raise ValueError('Truncated value')
        raw=data[i:i+n];i+=n;result.append((number,context,n,raw))
    return result


def numeric(token):
    number,context,n,raw=token
    if raw is None:raise ValueError('Numeric value required')
    if context:return int.from_bytes(raw,'big')
    if number==1:return raw
    if number in {2,9}:return int.from_bytes(raw,'big')
    if number==3:return int.from_bytes(raw,'big',signed=True)
    if number==4 and n==4:return struct.unpack('>f',raw)[0]
    if number==5 and n==8:return struct.unpack('>d',raw)[0]
    raise ValueError('Numeric value required')


def packet(apdu):
    body=bytes([1,4 if apdu and apdu[0]>>4==0 else 0])+apdu
    return b'\x81\x0a'+struct.pack('>H',len(body)+4)+body


def apdu(data):
    if len(data)<6 or data[0]!=0x81 or data[1] not in {10,11} or int.from_bytes(data[2:4],'big')!=len(data) or data[4]!=1:raise ValueError('Invalid BVLC/NPDU')
    control=data[5];i=6
    if control&0x80:raise ValueError('Network message')
    if control&0x20:
        if len(data)<i+3:raise ValueError('Short destination')
        i+=3+data[i+2]
    if control&8:
        if len(data)<i+3:raise ValueError('Short source')
        i+=3+data[i+2]
    if control&0x20:i+=1
    if i>=len(data):raise ValueError('Missing APDU')
    return data[i:]


class Client:
    def __init__(self):
        from sample_clock import capture
        self.sock=None;self.invoke=0;self.rpm=True;self.trace=[];self.sample_stamps={};self.capture=capture
    def close(self):
        if self.sock:self.sock.close()
        self.sock=None
    def read(self,c,mapping):
        if not self.sock:
            self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.sock.settimeout(.3)
        target=(socket.gethostbyname(c['host']),c['port']);out={};stamps={};self.sample_stamps={}
        if self.rpm and len(mapping)>1:
            try:
                self.invoke=(self.invoke+1)&255;body=b'';lookup={}
                for name,p in mapping.items():
                    oid=(p.get('object_type',2)<<22)|p['instance'];prop=p.get('property',85);array=p.get('array_index')
                    body+=ctx(0,oid)+b'\x1e'+ctx(0,prop)+(ctx(1,array) if array is not None else b'')+b'\x1f'
                    lookup[(oid,prop,array)]=(name,p)
                self.sock.sendto(packet(bytes([0,5,self.invoke,14])+body),target)
                until=time.monotonic()+.35
                while True:
                    if time.monotonic()>until:raise TimeoutError('BACnet timeout')
                    raw,source=self.sock.recvfrom(8192);answer=apdu(raw)
                    stamp=self.capture()
                    self.trace=(self.trace+[{'rx':raw.hex()}])[-8:]
                    if source!=target or len(answer)<3 or answer[1]!=self.invoke:continue
                    if answer[:3]!=bytes([0x30,self.invoke,14]):raise ValueError('RPM unsupported')
                    t=tokens(answer[3:]);i=0
                    while i<len(t):
                        oid=numeric(t[i]);i+=2
                        while i<len(t) and t[i][:3]!=(1,True,7):
                            prop=numeric(t[i]);i+=1;array=None
                            if t[i][:3]!=(4,True,6) and t[i][:3]!=(5,True,6):array=numeric(t[i]);i+=1
                            error=t[i][0]==5;i+=1
                            item=lookup.get((oid,prop,array))
                            if item and not error:
                                name,p=item
                                try:out[name]=convert(numeric(t[i]),p);stamps[name]=stamp
                                except ValueError:pass
                            while i<len(t) and t[i][:3] not in {(4,True,7),(5,True,7)}:i+=1
                            i+=1
                        i+=1
                    if not out:raise ValueError('No RPM values')
                    self.sample_stamps=stamps
                    return out
            except (ValueError,IndexError,socket.timeout,TimeoutError):self.rpm=False
        for name,p in mapping.items():
            self.invoke=(self.invoke+1)&255
            object_id=obj(p.get('object_type',2),p['instance']);prop=p.get('property',85)
            body=tag(0,object_id,True)+ctx(1,prop)
            if 'array_index' in p:body+=ctx(2,p['array_index'])
            self.sock.sendto(packet(bytes([0,5,self.invoke,12])+body),target)
            until=time.monotonic()+.35
            while True:
                if time.monotonic()>until:raise TimeoutError('BACnet timeout')
                raw,source=self.sock.recvfrom(8192)
                stamp=self.capture()
                self.trace=(self.trace+[{'rx':raw.hex()}])[-8:]
                if source!=target:continue
                answer=apdu(raw)
                if len(answer)<3 or answer[1]!=self.invoke:continue
                if answer[0]&0xf0 in {0x50,0x60,0x70}:break
                if answer[0]!=0x30 or answer[2]!=12:raise ValueError('Unsupported BACnet response')
                t=tokens(answer[3:])
                if len(t)<5 or t[0][3]!=object_id or numeric(t[1])!=prop:raise ValueError('Mismatched BACnet property')
                begin=next(i for i,v in enumerate(t) if v[:3]==(3,True,6))
                try:out[name]=convert(numeric(t[begin+1]),p);stamps[name]=stamp
                except ValueError:pass
                break
        if not out:raise ValueError('No readable BACnet properties')
        self.sample_stamps=stamps
        return out


class Server:
    def __init__(self,address,provider,device_instance=10001):
        self.provider=provider;self.device_instance=device_instance;self.stop=threading.Event();self.subscriptions={}
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.sock.bind(address);self.sock.settimeout(.1)
        self.server_address=self.sock.getsockname()

    def value(self,oid,prop,array=None):
        kind=oid>>22;instance=oid&0x3fffff
        values=self.provider()
        if values is None:raise ConnectionError('Offline')
        if kind==8 and instance==self.device_instance:
            if prop==75:return tag(12,obj(8,instance))
            if prop==77:return tag(7,b'\x00ELENA lab device')
            if prop==79:return tag(9,uint(8))
            if prop==120:return app_unsigned(0)
            if prop==121:return tag(7,b'\x00ELENA')
            if prop==76:
                ids=[obj(8,instance)]+[obj(2,i) for i in range(len(FIELDS))]
                if array==0:return app_unsigned(len(ids))
                if array is not None:return tag(12,ids[array-1])
                return b''.join(tag(12,v) for v in ids)
        if kind!=2 or instance>=len(FIELDS):raise KeyError('Unknown object')
        if prop==75:return tag(12,obj(kind,instance))
        if prop==77:return tag(7,b'\x00'+FIELDS[instance][0].encode())
        if prop==79:return tag(9,uint(kind))
        if prop==85:return tag(4,struct.pack('>f',float(values.get(FIELDS[instance][0],0))))
        if prop==111:return tag(8,b'\x04\x00')
        if prop==81:return b'\x10'
        raise KeyError('Unknown property')

    def notify(self):
        now=time.monotonic()
        for key,sub in list(self.subscriptions.items()):
            source,pid,oid=key
            if sub['until']<now:self.subscriptions.pop(key);continue
            try:value=self.value(oid,85)
            except (KeyError,ConnectionError):continue
            if value==sub.get('last'):continue
            sub['last']=value
            body=ctx(0,pid)+tag(1,obj(8,self.device_instance),True)+ctx(2,oid)+ctx(3,max(0,int(sub['until']-now)))
            body+=b'\x4e'+ctx(0,85)+b'\x2e'+value+b'\x2f\x4f'
            self.sock.sendto(packet(b'\x10\x02'+body),source)

    def serve_forever(self):
        while not self.stop.is_set():
            invoke=None
            try:
                data,source=self.sock.recvfrom(8192);a=apdu(data)
                if len(a)>=2 and a[:2]==b'\x10\x08':
                    body=tag(12,obj(8,self.device_instance))+app_unsigned(1476)+tag(9,uint(3))+app_unsigned(0)
                    self.sock.sendto(packet(b'\x10\x00'+body),source);continue
                if len(a)<4 or a[0]!=0:continue
                invoke,service=a[2:4];t=tokens(a[4:])
                if service==12:
                    oid=numeric(t[0]);prop=numeric(t[1]);array=numeric(t[2]) if len(t)>2 else None
                    value=self.value(oid,prop,array)
                    answer=bytes([0x30,invoke,12])+a[4:]+b'\x3e'+value+b'\x3f'
                elif service==14:
                    result=b'';i=0
                    while i<len(t):
                        oid=numeric(t[i]);i+=2;result+=ctx(0,oid)+b'\x1e'
                        while i<len(t) and t[i][:3]!=(1,True,7):
                            prop=numeric(t[i]);i+=1;array=None
                            if i<len(t) and t[i][:2]==(1,True) and t[i][2] not in {6,7}:array=numeric(t[i]);i+=1
                            result+=ctx(2,prop)+(ctx(3,array) if array is not None else b'')
                            try:result+=b'\x4e'+self.value(oid,prop,array)+b'\x4f'
                            except (KeyError,IndexError):result+=b'\x5e'+tag(9,uint(2))+tag(9,uint(32))+b'\x5f'
                        i+=1;result+=b'\x1f'
                    answer=bytes([0x30,invoke,14])+result
                elif service==5:
                    pid,oid=numeric(t[0]),numeric(t[1]);confirmed=bool(numeric(t[2])) if len(t)>2 else False
                    lifetime=numeric(t[3]) if len(t)>3 else 0
                    if confirmed:answer=bytes([0x60,invoke,9])
                    else:
                        key=(source,pid,oid)
                        if lifetime and key not in self.subscriptions and len(self.subscriptions)>=64:raise ValueError('Subscription limit')
                        if lifetime:self.subscriptions[key]={'until':time.monotonic()+min(lifetime,3600)}
                        else:self.subscriptions.pop(key,None)
                        answer=bytes([0x20,invoke,5])
                else:answer=bytes([0x60,invoke,9])
                self.sock.sendto(packet(answer),source)
            except socket.timeout:pass
            except ConnectionError:pass
            except (KeyError,IndexError,ValueError,struct.error):
                if invoke is not None:self.sock.sendto(packet(bytes([0x50,invoke,service])+tag(9,uint(2))+tag(9,uint(32))),source)
            except OSError:
                if not self.stop.is_set():raise
            self.notify()

    def shutdown(self):self.stop.set()
    def server_close(self):self.sock.close()
