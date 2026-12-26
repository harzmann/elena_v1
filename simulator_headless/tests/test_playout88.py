"""Copyright (c) 2026 Joerg Harzmann. Actual native burst policy, not a second media implementation."""
import pathlib,shutil,subprocess,tempfile,unittest
R=pathlib.Path(__file__).absolute().parents[1]
@unittest.skipUnless(shutil.which('g++'),'Native compiler required')
class Playout(unittest.TestCase):
 def test_rtp_and_speaker_bursts_preserve_onsets_and_bound_latency(self):
  with tempfile.TemporaryDirectory() as d:
   binary=pathlib.Path(d)/'playout88'
   subprocess.run(['g++','-std=c++17','-O2','-I'+str(R/'voice/core'),str(R/'tests/playout88.cpp'),'-o',str(binary)],check=True,capture_output=True)
   p=subprocess.run([str(binary)],check=True,capture_output=True,text=True)
   self.assertIn('lossless',p.stdout)
