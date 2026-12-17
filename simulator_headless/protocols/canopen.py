"""Copyright (c) 2026 Jörg Harzmann. SocketCAN observations and reference device.

No NMT control, SDO download, remapping or motion commands exist in the adapter.
SDO uploads are explicit active reads; passive acquisition only receives PDOs.
"""
import socket
import struct
import threading
import time
from .model import FIELDS, FORMATS, convert, reference_mapping
from sample_clock import capture

FRAME=struct.Struct('=IB3x8s')


def pack_frame(cob,data):
    if not 0<=cob<=2047 or len(data)>8:raise ValueError('Invalid CAN frame')
    return FRAME.pack(cob,len(data),data.ljust(8,b'\0'))


def unpack_frame(raw):
    if len(raw)!=16:raise ValueError('CAN frame must contain 16 bytes')
    cob,n,data=FRAME.unpack(raw)
    if cob>2047 or n>8:raise ValueError('Unsupported CAN frame')
    return cob,data[:n]


def open_bus(interface):
    if not hasattr(socket,'AF_CAN'):raise OSError('SocketCAN unavailable')
    sock=socket.socket(socket.AF_CAN,socket.SOCK_RAW,socket.CAN_RAW)
    try:sock.bind((interface,));sock.settimeout(.25)
    except Exception:sock.close();raise
    return sock


class Client:
    def __init__(self):self.sock=None;self.interface=None;self.cache={};self.trace=[];self.sample_times={};self.sample_stamps={};self.capture=capture
    def close(self):
        if self.sock:self.sock.close()
        self.sock=self.interface=None
        self.cache={};self.sample_times={};self.sample_stamps={}
    def read(self,c,mapping):
        interface=c['can_interface'];node=c.get('node',1)
        if self.interface!=interface:self.close();self.sock=open_bus(interface);self.interface=interface
        if c.get('can_mode')=='passive':
            until=time.monotonic()+.2
            while time.monotonic()<until:
                try:cob,data=unpack_frame(self.sock.recv(16))
                except socket.timeout:break
                stamp=self.capture()
                self.trace=(self.trace+[{'id':cob,'rx':data.hex()}])[-8:]
                for name,p in mapping.items():
                    if p.get('pdo_id')!=cob:continue
                    fmt=FORMATS[p.get('type','u16')];n=struct.calcsize(fmt);offset=p.get('byte',0)
                    if offset+n>len(data):continue
                    try:
                        value=struct.unpack(('<' if p.get('little_endian',True) else '>')+fmt[1:],data[offset:offset+n])[0]
                        self.cache[name]=(convert(value,p),stamp)
                    except (ValueError,struct.error):pass
            now=time.monotonic_ns()
            values={name:v for name,(v,at) in self.cache.items() if now-at.monotonic_ns<c.get('stale_ms',3000)*1_000_000}
            self.sample_stamps={name:self.cache[name][1] for name in values}
            self.sample_times={name:at.monotonic_ns/1e9 for name,at in self.sample_stamps.items()}
            if not values:raise TimeoutError('No fresh PDO values')
            return values
        result={}
        self.sample_times={};self.sample_stamps={}
        for name,p in mapping.items():
            request=bytes([0x40])+struct.pack('<HB',p['index'],p.get('subindex',0))+b'\0'*4
            self.sock.send(pack_frame(0x600+node,request));until=time.monotonic()+.35
            while True:
                if time.monotonic()>until:raise TimeoutError('SDO timeout')
                cob,data=unpack_frame(self.sock.recv(16))
                stamp=self.capture()
                self.trace=(self.trace+[{'id':cob,'rx':data.hex()}])[-8:]
                if cob!=0x580+node or len(data)!=8 or data[1:4]!=request[1:4]:continue
                if data[0]==0x80:break
                if data[0]&0xe0!=0x40 or data[0]&3!=3:raise ValueError('Segmented SDO unsupported')
                n=4-((data[0]>>2)&3);raw=data[4:4+n];typ=p.get('type','u16')
                if n!=struct.calcsize(FORMATS[typ]):raise ValueError('SDO data width mismatch')
                value=struct.unpack('<'+FORMATS[typ][1:],raw)[0]
                try:
                    result[name]=convert(value,p);self.sample_stamps[name]=stamp;self.sample_times[name]=stamp.monotonic_ns/1e9
                except ValueError:pass
                break
        if not result:raise ValueError('No supported CANopen objects')
        return result


class Server:
    def __init__(self,interface,provider,node=1):
        self.provider=provider;self.node=node;self.stop=threading.Event();self.sock=open_bus(interface)
        self.sock.settimeout(.05)
        self.mapping=reference_mapping('canopen_lift');self.heartbeat=0;self.pdo_at=0;self.last_fault=None
        self.sock.send(pack_frame(0x700+node,b'\x00'))
    def upload(self,request,values):
        if len(request)!=8:return None
        index,sub=struct.unpack('<HB',request[1:4])
        abort=lambda code:bytes([0x80])+request[1:4]+struct.pack('<I',code)
        if request[0]!=0x40:return abort(0x06010002)
        if (index,sub)==(0x1000,0):raw=struct.pack('<I',0x1a1)
        elif (index,sub)==(0x1001,0):raw=bytes([int(bool(values.get('fault')))])
        elif (index,sub)==(0x6001,0):raw=b'\x01'
        else:
            found=next(((name,p) for name,p in self.mapping.items() if (p['index'],p['subindex'])==(index,sub)),None)
            if not found:return abort(0x06020000)
            name,p=found;typ=p['type'];raw=struct.pack('<'+FORMATS[typ][1:],round(values.get(name,0)/p.get('scale',1)))
        return bytes([0x43|((4-len(raw))<<2)])+request[1:4]+raw.ljust(4,b'\0')
    def serve_forever(self):
        while not self.stop.is_set():
            values=self.provider();now=time.monotonic()
            if values is not None:
                if now-self.heartbeat>=1:self.sock.send(pack_frame(0x700+self.node,b'\x05'));self.heartbeat=now
                if now-self.pdo_at>=.1:
                    data=struct.pack('<IH',max(0,int(values.get('position_mm',0))),min(65535,abs(int(values.get('speed_mm_s',0)))))+b'\0'
                    self.sock.send(pack_frame(0x18c,data));self.pdo_at=now
                fault=int(values.get('fault',0))
                if fault!=self.last_fault:
                    self.sock.send(pack_frame(0x80+self.node,struct.pack('<HB',0x1000 if fault else 0,int(bool(fault)))+struct.pack('<I',fault)+b'\0'));self.last_fault=fault
            try:
                cob,raw=unpack_frame(self.sock.recv(16))
                if values is not None and cob==0x600+self.node:
                    answer=self.upload(raw,values)
                    if answer:self.sock.send(pack_frame(0x580+self.node,answer))
            except socket.timeout:pass
            except (ValueError,struct.error):pass
            except OSError:
                if not self.stop.is_set():raise
    def shutdown(self):self.stop.set()
    def server_close(self):self.sock.close()
