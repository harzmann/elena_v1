"""Copyright (c) 2026 Joerg Harzmann. Known defects in synthetic captured paths."""
import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).absolute().parents[1]/'tools'))
from acoustic_sequence26 import compare,reference,RATE
from acoustic_bench26 import FixtureAudio

class AcousticComparisonTests(unittest.TestCase):
    def test_gain_delay_and_dropouts(self):
        x=reference(5);y=np.pad(x*.4,(1016,200))
        y[1016+2*RATE:1016+2*RATE+1600]=0
        r=compare(x,y)
        self.assertTrue(r['alignment_usable']);self.assertAlmostEqual(r['delay_ms'],127,delta=.5)
        self.assertGreaterEqual(r['dropout_candidate_ms'],180);self.assertLessEqual(r['dropout_candidate_ms'],220)
        self.assertAlmostEqual(r['gain'],.4,delta=.03)
    def test_sample_clock_drift(self):
        x=reference(8);t=np.arange(int(len(x)*1.00018)+2000)
        y=np.interp((t-800)/1.00018,np.arange(len(x)),x,left=0,right=0)*.5
        r=compare(x,y)
        self.assertTrue(r['alignment_usable']);self.assertAlmostEqual(r['clock_drift_ppm'],180,delta=40)
        self.assertLessEqual(r['dropout_candidate_ms'],20)
    def test_noise_is_not_an_acoustic_pass(self):
        x=reference(4);r=compare(x,np.random.default_rng(2).normal(0,.01,len(x)+2000))
        self.assertFalse(r['alignment_usable'])
    def test_fixture_injects_only_the_selected_direction(self):
        x=reference(2);down=FixtureAudio(x,True);up=FixtureAudio(x,False)
        down.armed=True;up.armed=True
        self.assertTrue(np.any(down.microphone()));self.assertFalse(np.any(up.microphone()))
        packet=np.arange(160,dtype=np.int16);down.play(packet);packet[:]=0
        self.assertEqual(down.received[0][-1],159)
    def test_negotiation_cannot_consume_the_test_onset(self):
        x=reference(2);fixture=FixtureAudio(x,True)
        for _ in range(50):self.assertFalse(np.any(fixture.microphone()))
        self.assertEqual(fixture.sent,0)
        fixture.rx.clear();fixture.tx.clear() # Actual SIP media-config interface.
        fixture.armed=True
        np.testing.assert_array_equal(fixture.microphone(),np.rint(x[:160]*32768).astype(np.int16))
if __name__=='__main__':unittest.main()
