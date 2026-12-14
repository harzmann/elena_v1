# Simulated provider ingress: ordinary caller, no P100 identification or device token.
import json,socket,time
from pathlib import Path
import numpy as np
from notruf_simulator import dsp
local=socket.gethostbyname(socket.gethostname());peer=socket.gethostbyname('asterisk');s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind((local,5070));s.setblocking(False);r=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);r.bind((local,40000));r.setblocking(False)
body=f'v=0\r\no=test 1 1 IN IP4 {local}\r\ns=Service call\r\nc=IN IP4 {local}\r\nt=0 0\r\nm=audio 40000 RTP/AVP 8\r\na=rtpmap:8 PCMA/8000\r\na=sendrecv\r\n'
base=f'Via: SIP/2.0/UDP {local}:5070;branch=z9hG4bKservice1;rport\r\nFrom: <sip:+491701234567@provider.test>;tag=caller\r\nTo: <sip:+49301234567@asterisk>\r\nCall-ID: service-test-1\r\n'
invite=f'INVITE sip:+49301234567@asterisk SIP/2.0\r\n{base}CSeq: 1 INVITE\r\nContact: <sip:caller@{local}:5070>\r\nContent-Type: application/sdp\r\nContent-Length: {len(body)}\r\n\r\n{body}'
result={'success':False};target=None;to=None;start=time.monotonic();due=0;seq=stamp=voice=0;answered=None;lastSend=0
try:
 while time.monotonic()-start<20:
  now=time.monotonic()
  if not answered and now-lastSend>=1:s.sendto(invite.encode(),(peer,5060));lastSend=now
  try:
   while True:
    data,_=s.recvfrom(9000);text=data.decode();headers=dict(line.split(':',1) for line in text.split('\r\n')[1:] if ':' in line)
    if text.startswith('SIP/2.0 200') and 'INVITE' in headers.get('CSeq',''):
     import re
     to=headers['To'].strip();target=int(re.search(r'm=audio (\d+)',text)[1]);answered=answered or now
     ackbase=base.replace('To: <sip:+49301234567@asterisk>', 'To: '+to)
     s.sendto(f'ACK sip:+49301234567@asterisk SIP/2.0\r\n{ackbase}CSeq: 1 ACK\r\nContent-Length: 0\r\n\r\n'.encode(),(peer,5060))
  except BlockingIOError:pass
  if answered and now>=due:
   due=now+.02;pcm=np.rint(5000*np.sin((np.arange(160)+stamp)*2*np.pi*440/8000)).astype(np.int16);r.sendto(dsp.rtp(pcm,seq,stamp,1234),(peer,target));seq=(seq+1)&65535;stamp+=160
  try:
   while True:
    data,_=r.recvfrom(2048);pt,_,_,_,payload=dsp.parse_rtp(data)
    if pt==8 and np.sqrt(np.mean(dsp.decode_alaw(payload).astype(float)**2))>1000:voice+=1
  except BlockingIOError:pass
  if answered and now-answered>2:
   ackbase=base.replace('To: <sip:+49301234567@asterisk>','To: '+to);s.sendto(f'BYE sip:+49301234567@asterisk SIP/2.0\r\n{ackbase}CSeq: 2 BYE\r\nContent-Length: 0\r\n\r\n'.encode(),(peer,5060));break
  time.sleep(.002)
 assert answered and voice>20,(answered,voice);result.update(success=True,voice_frames=voice)
except Exception as error:result['error']=repr(error)
finally:s.close();r.close()
Path('/results/service.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['success'] else 1)
