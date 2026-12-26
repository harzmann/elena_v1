"""Copyright (c) 2026 Joerg Harzmann. Receive evidence and retained microphone sentence starts."""
import asyncio,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voice.central import Central
from voice.central_core import station_encode
from voice.station_startup87 import MicrophoneStartup
KEY=bytes(range(32));ADDR=('192.168.1.53',42000)

class Receive(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.c=Central({'link_key':KEY.hex(),'cabin_ip':ADDR[0],'station_port':ADDR[1],'mic_prefill_frames':16})
  class Transport:
   def sendto(self,*args):pass
  self.c.transport=Transport();self.c.receive(station_encode(KEY,1,1,99,0,1),ADDR)
 async def test_old_packet_has_exact_receive_evidence_and_remains_rejected(self):
  session=self.c.peer['session'];payload=struct.pack('!IBBHBBH',0,32,1,0,3,9,1)
  self.c.receive(station_encode(KEY,3,1,99,session,3,payload),ADDR,(10,100,95))
  self.c.receive(station_encode(KEY,3,1,99,session,2,payload),ADDR,(20,110,94))
  e=self.c.rx_rejections[-1];self.assertEqual((e['reason'],e['seq'],e['previous_seq']),('old',2,3))
  self.assertEqual(e['kernel_wall_ns'],94);self.assertEqual(e['preceding'][-1]['kernel_wall_ns'],95)
  self.assertEqual(self.c.metrics['station_sequence_rejected'],1)
 async def test_startup_retains_first_frames_and_reports_real_underflow(self):
  class Core:
   ptr=1
   def __init__(self):self.lib=self;self.results=[]
   def central_mic_take(self,*args):return True
   def central_mic_result(self,ptr,got):self.results.append(got)
  self.c.core=Core();m={'mic_enabled':1,'full_duplex':1,'media_epoch':7}
  for n in range(1,17):
   self.c.mic.append((0,bytes([n])*160))
   out=self.c.microphone_frame(m,(n-1)*20000)
   if n<16:self.assertIsNone(out)
  self.assertEqual(out,bytes([1])*160);self.assertEqual(len(self.c.mic),15)
  for n in range(2,17):self.assertEqual(self.c.microphone_frame(m,(n+14)*20000),bytes([n])*160)
  self.assertIsNone(self.c.microphone_frame(m,640000));self.assertEqual(self.c.metrics['mic_underflow'],1)
  self.assertEqual(self.c.core.results,[1]*16+[0])
 async def test_280ms_arrival_batch_is_absorbed_without_losing_frames(self):
  class Core:
   ptr=1
   def __init__(self):self.lib=self;self.results=[]
   def central_mic_take(self,*args):return True
   def central_mic_result(self,ptr,got):self.results.append(got)
  self.c.core=Core();m={'mic_enabled':1,'full_duplex':1,'media_epoch':7};held=[];played=[]
  for n in range(1,201):
   item=(0,bytes([n])*160)
   if 50<=n<64:held.append(item)
   else:
    if n==64:self.c.mic.extend(held)
    self.c.mic.append(item)
   out=self.c.microphone_frame(m,(n-1)*20000)
   if out:played.append(out[0])
  self.assertEqual(played,list(range(1,len(played)+1)));self.assertEqual(self.c.metrics['mic_underflow'],0)

 async def test_phase_margin_absorbs_a_288ms_pause_at_low_queue_phase(self):
  class Core:
   ptr=1
   def __init__(self):self.lib=self
   def central_mic_take(self,*args):return True
   def central_mic_result(self,*args):pass
  self.c.core=Core();self.c.mic_startup=MicrophoneStartup(18)
  m={'mic_enabled':1,'full_duplex':1,'media_epoch':7};held=[];played=[]
  # 32-ms capture batches create a two-frame phase variation against 20-ms playout.
  pending=[]
  for tick in range(1000):
   now=tick*1000
   if tick%20==0:pending.append((0,bytes([tick//20+1])*160))
   if tick%32==0:
    if 384<=tick<672:held.extend(pending)
    else:
     if held:self.c.mic.extend(held);held=[]
     self.c.mic.extend(pending)
    pending=[]
   if tick%20==0:
    out=self.c.microphone_frame(m,now)
    if out:played.append(out[0])
  self.assertEqual(self.c.metrics['mic_underflow'],0)
  self.assertEqual(played,list(range(1,len(played)+1)))
  self.assertGreaterEqual(self.c.mic_startup.min_start_queued,16)

class Startup(unittest.TestCase):
 def test_half_duplex_and_legacy_profile_add_no_host_wait(self):
  self.assertTrue(MicrophoneStartup(16).ready(True,False,1,0,0))
  self.assertTrue(MicrophoneStartup(9).ready(True,True,1,0,0))
 def test_wait_is_bounded_and_wrap_safe(self):
  q=MicrophoneStartup(16);self.assertFalse(q.ready(True,True,1,1,0xfffffff0))
  self.assertFalse(q.ready(True,True,1,3,0xfffffff0+299999))
  self.assertTrue(q.ready(True,True,1,3,(0xfffffff0+300000)&0xffffffff))
  self.assertEqual(q.max_wait_us,300000)
 def test_new_epoch_and_mute_rearm_reserve(self):
  q=MicrophoneStartup(16);self.assertTrue(q.ready(True,True,1,16,0))
  self.assertFalse(q.ready(False,True,1,0,1));self.assertFalse(q.ready(True,True,1,1,2))
  self.assertFalse(q.ready(True,True,2,1,3));self.assertTrue(q.ready(True,True,2,16,300003))

if __name__=='__main__':unittest.main()
