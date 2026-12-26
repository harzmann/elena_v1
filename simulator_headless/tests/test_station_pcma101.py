"""Copyright (c) 2026 Joerg Harzmann. Strict PCMA station interoperability and payload bounds."""
import hmac,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voice.central_core import station_encode,station_decode
class PCMAStation(unittest.TestCase):
 def test_nonuniform_audio_preserved_in_202_byte_datagram(self):
  key=bytes(range(32));payload=b'\x00\x07'+bytes(range(160))
  packet=station_encode(key,5,1,11,12,13,payload)
  self.assertEqual(len(packet),202);self.assertEqual(packet[4],3)
  self.assertEqual(station_decode(key,packet),(5,1,11,12,13,payload))
 def test_pcm_size_is_not_accepted_as_pcma(self):
  with self.assertRaises(ValueError):station_encode(bytes(32),5,1,11,12,13,bytes(642))
 def test_previous_wire_version_is_not_silently_interpreted_as_pcma(self):
  key=bytes(range(32));body=struct.pack('!4sBBBBIIIHH',b'N9A1',2,3,1,0,11,12,13,0,0)
  with self.assertRaises(ValueError):station_decode(key,body+hmac.digest(key,body,'sha256')[:16])
if __name__=='__main__':unittest.main()
