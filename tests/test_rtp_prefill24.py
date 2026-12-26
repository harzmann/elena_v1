"""Exercise the actual PC decoder with the measured full-duplex jitter envelope."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).absolute().parents[1]/'pc'))
from notruf_simulator import dsp

class PlayoutReserveTests(unittest.TestCase):
    def replay(self,reserve,base):
        jitter=dsp.Jitter(reserve);arrivals=sorted((n*20+(65 if 20<=n<24 else 0),n) for n in range(100))
        at=0;played=0;pcm=np.full(160,1000,dtype=np.int16)
        for now in range(2100):
            while at<len(arrivals) and arrivals[at][0]==now:
                n=arrivals[at][1];at+=1;jitter.push(dsp.rtp(pcm,base+n,n*160,42))
            if now%20==0 and jitter.expected!=(base+100)&65535:
                played+=int(np.any(jitter.pop()))
        return jitter,played
    def test_measured_jitter_with_sequence_wrap(self):
        for base in (1000,65530):
            old,_=self.replay(3,base);new,played=self.replay(5,base)
            self.assertGreater(old.lost,0)
            self.assertEqual((new.lost,new.late,new.overflow,played),(0,0,0,100))
    def test_reserve_is_bounded_and_defaults_to_one_sixty_ms(self):
        self.assertEqual(dsp.Jitter().prefill_frames,9)
        for bad in (None,True,2,10):
            with self.assertRaises(ValueError):dsp.Jitter(bad)

if __name__=='__main__':unittest.main()
