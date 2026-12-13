"""One explicitly selected serial device; JSON request IDs, no secret echo/export."""
import base64,json,threading,time,secrets
from pathlib import Path
import serial
from serial.tools import list_ports

def ports():return [(p.device,p.description) for p in list_ports.comports()]

class USBDevice:
    def __init__(self):self.serial=None;self.lock=threading.Lock();self.counter=secrets.randbelow(100000)+1
    def connect(self,port):
        self.close();s=serial.Serial(port=None,baudrate=115200,timeout=.1,write_timeout=2);s.dtr=False;s.rts=False;s.port=port;s.open();self.serial=s
        return self.request('hello')
    def close(self):
        with self.lock:
            if self.serial:self.serial.close();self.serial=None
    def request(self,command,timeout=8,**args):
        with self.lock:
            if not self.serial or not self.serial.is_open:raise RuntimeError('Kein USB-Gerät verbunden')
            self.counter+=1;req=dict(id=self.counter,cmd=command,**args)
            raw=(json.dumps(req,separators=(',',':'),ensure_ascii=False)+'\n').encode('utf-8')
            if len(raw)>4096:raise ValueError('USB-Anfrage zu lang')
            self.serial.write(raw);self.serial.flush();deadline=time.monotonic()+timeout;buffer=bytearray()
            while time.monotonic()<deadline:
                ch=self.serial.read(1024)
                if not ch:continue
                buffer.extend(ch)
                if len(buffer)>32768:raise ValueError('USB-Antwort zu lang')
                while b'\n' in buffer:
                    line,_,remaining=buffer.partition(b'\n');buffer=bytearray(remaining)
                    try:res=json.loads(line.decode('utf-8'))
                    except (ValueError,UnicodeError):continue
                    if res.get('id')!=req['id']:continue
                    if not res.get('ok'):raise RuntimeError(res.get('error','USB-Befehl fehlgeschlagen'))
                    return res
            raise TimeoutError('Keine vollständige USB-Antwort; COM-Port und native USB-Buchse prüfen')
    def export_log(self,path):
        first=self.request('log_read',offset=0,limit=1024);total=first['total'];offset=0;response=first
        tmp=Path(str(path)+'.part')
        try:
            with tmp.open('wb') as f:
                while offset<total:
                    block=base64.b64decode(response['data_b64'],validate=True)
                    next_offset=response['next_offset']
                    if next_offset<=offset or next_offset>offset+1024:raise RuntimeError('Ungültiger Log-Export-Fortschritt')
                    f.write(block[:total-offset]);offset=next_offset
                    if offset<total:response=self.request('log_read',offset=offset,limit=min(1024,total-offset))
            tmp.replace(path)
        except Exception:
            if tmp.exists():tmp.unlink()
            raise
        return total
