"""Copyright (c) 2026 Jörg Harzmann. Read-only Modbus/TCP client and lab server."""
import socket
import socketserver
import struct
from .model import FIELDS, FORMATS, convert
from sample_clock import capture


def exact(sock,n):
    result=b''
    while len(result)<n:
        part=sock.recv(n-len(result))
        if not part: raise ConnectionError('Verbindung beendet')
        result+=part
    return result


def encode(values):
    registers=[0]*22
    for key,addr,typ,scale in FIELDS:
        raw=round(values.get(key,0)/scale)
        data=struct.pack(FORMATS[typ],raw)
        registers[addr:addr+len(data)//2]=struct.unpack('>'+'H'*(len(data)//2),data)
    return registers


class Client:
    def __init__(self): self.sock=None; self.target=None; self.transaction=0;self.trace=[];self.sample_stamps={};self.capture=capture
    def close(self):
        if self.sock: self.sock.close()
        self.sock=self.target=None
    def read(self,c,mapping):
        target=(c['host'],c['port'])
        if self.target!=target:
            self.close(); self.sock=socket.create_connection(target,timeout=.4);self.sock.settimeout(.4);self.target=target
        out={};stamps={};self.sample_stamps={}
        try:
            # Group adjacent scalar registers to obtain one coherent lab snapshot.
            groups={}
            for name,p in mapping.items(): groups.setdefault(p.get('function',4),[]).append((name,p))
            for fc,points in groups.items():
                start=min(p['address'] for _,p in points)
                end=max(p['address']+(1 if fc<3 else struct.calcsize(FORMATS[p.get('type','u16')])//2) for _,p in points)
                if end-start>(2000 if fc<3 else 125):
                    # Sparse real maps are read individually, never as an enormous register span.
                    for name,p in points:
                        out.update(self.read(c,{name:p}));stamps.update(self.sample_stamps)
                    continue
                self.transaction=(self.transaction+1)&65535
                req=struct.pack('>HHHBBHH',self.transaction,0,6,c.get('unit',1),fc,start,end-start)
                self.sock.sendall(req)
                tid,proto,length,unit=struct.unpack('>HHHB',exact(self.sock,7))
                if (tid,proto,unit)!=(self.transaction,0,c.get('unit',1)) or not 2<=length<=254: raise ValueError('Ungültiger Modbus-Header')
                data=exact(self.sock,length-1)
                stamp=self.capture()
                self.trace=(self.trace+[{'tx':req.hex(),'rx':struct.pack('>HHHB',tid,proto,length,unit).hex()+data.hex()}])[-8:]
                if data[0]==fc|0x80: raise ValueError('Modbus-Ausnahme '+str(data[1]))
                expected=(end-start+7)//8 if fc<3 else (end-start)*2
                if data[0]!=fc or len(data)!=expected+2 or data[1]!=expected: raise ValueError('Ungültige Modbus-Länge')
                for name,p in points:
                    offset=p['address']-start
                    if fc<3: value=bool(data[2+offset//8] & (1<<(offset%8)))
                    else:
                        size=struct.calcsize(FORMATS[p.get('type','u16')]); raw=data[2+offset*2:2+offset*2+size]
                        if p.get('word_swap') and size==4: raw=raw[2:]+raw[:2]
                        value=struct.unpack(FORMATS[p.get('type','u16')],raw)[0]
                    try: out[name]=convert(value,p);stamps[name]=stamp
                    except ValueError: pass
            self.sample_stamps=stamps
            return out
        except Exception:
            self.close();raise


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True
    def __init__(self,address,provider):
        self.provider=provider
        super().__init__(address,Handler)


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(1)
        try:
            while True:
                head=exact(self.request,7)
                tid,proto,length,unit=struct.unpack('>HHHB',head)
                if proto or not 2<=length<=254: return
                data=exact(self.request,length-1); fc=data[0]
                supplied=self.server.provider(unit)
                if supplied is None: return
                if fc not in {1,2,3,4}: reply=bytes([fc|128,1])
                elif len(data)!=5: reply=bytes([fc|128,3])
                else:
                    address,count=struct.unpack('>HH',data[1:]);regs=encode(supplied)
                    if not count or count>(2000 if fc<3 else 125):reply=bytes([fc|128,3])
                    elif address+count>len(regs):reply=bytes([fc|128,2])
                    elif fc>=3:
                        raw=struct.pack('>'+'H'*count,*regs[address:address+count]);reply=bytes([fc,len(raw)])+raw
                    else:
                        raw=bytearray((count+7)//8)
                        for k in range(count):raw[k//8]|=int(bool(regs[address+k]))<<(k%8)
                        reply=bytes([fc,len(raw)])+raw
                self.request.sendall(struct.pack('>HHHB',tid,0,len(reply)+1,unit)+reply)
        except (OSError,ValueError,struct.error): return
