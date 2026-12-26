"""Copyright (c) 2026 Joerg Harzmann. RTP delay, observer stall and stream isolation."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from notruf_simulator import dsp
class JitterRecovery58(unittest.TestCase):
 def packet(self,n,base=0,ssrc=42):return dsp.rtp(np.full(160,1000,dtype=np.int16),base+n,n*160,ssrc)
 def replay(self,reserve,base):
  j=dsp.Jitter(reserve);arrivals=sorted((n*20+(140 if 20<=n<27 else 0),n) for n in range(100));k=played=0
  for now in range(2400):
   while k<len(arrivals) and arrivals[k][0]==now:j.push(self.packet(arrivals[k][1],base));k+=1
   if now%20==0 and j.expected!=(base+100)&65535:played+=bool(np.any(j.pop()))
  return j,played
 def test_measured_140ms_delay_and_wrap(self):
  for base in (1000,65520):
   old,_=self.replay(5,base);new,played=self.replay(9,base)
   self.assertGreater(old.lost,0);self.assertEqual((new.lost,new.late,new.overflow,new.resyncs,played),(0,0,0,0,100))
 def test_observer_stall_cannot_create_permanent_loss(self):
  for base in (0,65500):
   j=dsp.Jitter()
   for n in range(600):
    j.push(self.packet(n,base))
    if not 100<=n<120:j.pop()
    if n==300:before=(j.lost,j.late,j.overflow,j.resyncs)
   self.assertEqual((j.lost,j.late,j.overflow,j.resyncs),before)
   self.assertGreater(j.resyncs,0);self.assertGreater(j.discarded_backlog,0)
 def test_duplicate_and_foreign_stream_cannot_reset(self):
  j=dsp.Jitter()
  for n in range(25):j.push(self.packet(n));j.pop()
  for _ in range(20):j.pop()
  before=j.resyncs;self.assertFalse(j.push(self.packet(24)));self.assertFalse(j.push(self.packet(100,ssrc=99)));self.assertEqual(j.resyncs,before)
  self.assertTrue(j.push(self.packet(100)));self.assertGreater(j.resyncs,before)
  self.assertFalse(j.push(self.packet(24)))
if __name__=='__main__':unittest.main()
