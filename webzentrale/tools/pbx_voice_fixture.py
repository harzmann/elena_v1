# Real firmware REGISTER/digest/dialog core against Asterisk over UDP, TCP and TLS.
import ctypes,hashlib,json,socket,ssl,time
from pathlib import Path
import numpy as np
from notruf_simulator import dsp
HASH=ctypes.CFUNCTYPE(None,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p)
c=ctypes.CDLL('/fixture/sip11.so');p=ctypes.c_void_p;u=ctypes.c_uint;s=ctypes.c_char_p;i=ctypes.c_int
for name,args,result in [('sip11_new',[HASH],p),('sip11_network',[p,s,s,s],None),('sip11_delete',[p],None),('sip11_tick',[p,u],None),('sip11_feed',[p,s,u],None),('sip11_pop',[p,s,i],i),('sip11_registered',[p],i),('sip11_dial',[p,u],i),('sip11_hangup',[p,u],None),('sip11_state',[p],i),('sip11_rtp',[p],i),('sip11_stream',[s],i)]:
 fn=getattr(c,name);fn.argtypes=args;fn.restype=result

def digest(algorithm,data,out):
 value=hashlib.new('sha256' if algorithm==b'SHA-256' else 'md5',data).hexdigest().encode()+b'\0';ctypes.memmove(out,value,len(value))
callback=HASH(digest);result={'success':False,'transports':[],'trace':[]}
try:
 for mode in ('UDP','TCP','TLS'):
  local=socket.gethostbyname(socket.gethostname());peer=socket.gethostbyname('asterisk');h=c.sip11_new(callback);c.sip11_network(h,local.encode(),peer.encode(),mode.encode())
  media=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);media.bind((local,40000));media.setblocking(False)
  if mode=='UDP':signal=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);signal.bind((local,5070));signal.connect((peer,5060))
  else:
   signal=socket.create_connection((peer,5061 if mode=='TLS' else 5060))
   if mode=='TLS':signal=ssl.create_default_context(cafile='/fixture/ca.crt').wrap_socket(signal,server_hostname='asterisk')
  signal.setblocking(False);out=ctypes.create_string_buffer(9000);buffer=b'';start=time.monotonic();now=lambda:int((time.monotonic()-start)*1000)
  def pump():
   global buffer
   c.sip11_tick(h,now())
   while True:
    n=c.sip11_pop(h,out,len(out))
    if n<=0:break
    result["trace"].append({"mode":mode,"tx":out.raw[:n].split(b"\r\n")[0].decode()});signal.sendall(out.raw[:n])
   try:
    while True:
     data=signal.recv(9000)
     if not data:break
     if mode=='UDP':
      result['trace'].append({'mode':mode,'rx':data.split(b'\r\n')[0].decode()});c.sip11_feed(h,data,now())
     else:
      buffer+=data
      while buffer.startswith(b'\r\n'):buffer=buffer[2:]
      while True:
       n=c.sip11_stream(buffer)
       if n<0:raise RuntimeError('Invalid stream framing')
       if not n:break
       result['trace'].append({'mode':mode,'rx':buffer[:n].split(b'\r\n')[0].decode()});c.sip11_feed(h,buffer[:n],now());buffer=buffer[n:]
   except (BlockingIOError,ssl.SSLWantReadError):pass
  try:
   deadline=time.monotonic()+15
   while time.monotonic()<deadline and not c.sip11_registered(h):pump();time.sleep(.002)
   assert c.sip11_registered(h),(mode,'registration')
   assert c.sip11_dial(h,now());deadline=time.monotonic()+10
   while time.monotonic()<deadline and c.sip11_state(h)!=2:pump();time.sleep(.002)
   assert c.sip11_state(h)==2,(mode,'call setup')
   received=0;voice=0;seq=stamp=0;until=time.monotonic()+2;due=0
   while time.monotonic()<until:
    pump()
    if time.monotonic()>=due:
     due=time.monotonic()+.02;pcm=np.rint(5000*np.sin((np.arange(160)+stamp)*2*np.pi*440/8000)).astype(np.int16);media.sendto(dsp.rtp(pcm,seq,stamp,1234),(peer,c.sip11_rtp(h)));seq=(seq+1)&65535;stamp+=160
    try:
     while True:
      data,_=media.recvfrom(2048);pt,_,_,_,payload=dsp.parse_rtp(data);received+=1
      if pt==8 and np.sqrt(np.mean(dsp.decode_alaw(payload).astype(float)**2))>1000:voice+=1
    except BlockingIOError:pass
    time.sleep(.002)
   assert voice>20,(mode,received,voice)
   c.sip11_hangup(h,now());deadline=time.monotonic()+5
   while time.monotonic()<deadline and c.sip11_state(h)!=0:pump();time.sleep(.002)
   assert c.sip11_state(h)==0,(mode,'hangup')
   result['transports'].append({'transport':mode,'registered':True,'voice_frames':voice,'hangup_confirmed':True})
  finally:signal.close();media.close();c.sip11_delete(h)
 result['success']=True
except Exception as error:
 import traceback
 result.update(error=repr(error),traceback=traceback.format_exc())
Path('/results/pbx.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['success'] else 1)
