"""Copyright (c) 2026 Joerg Harzmann. Lost-ACK recovery must remain call-scoped."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from notruf_simulator.server import Simulator,Settings
from notruf_simulator.p100 import encode

class RepeatAck(unittest.TestCase):
    def peer(self):
        s=Simulator(Settings());s.dialog={};s.phase='P100 START'
        self.feed(s,encode(1,'12345678'),1)
        s.scheduled.clear() # The first A is deliberately lost.
        s.phase='SPRACHE'
        return s
    def feed(self,s,text,at):
        for i,ch in enumerate(text):s._digit(ch,at+i*.2)
    def test_identical_repeat_reacknowledged_without_media_restart(self):
        s=self.peer();self.feed(s,encode(1,'12345678'),7)
        self.assertEqual([(k,v) for _,k,v in s.scheduled],[('tone','A')])
        self.assertEqual(s.phase,'SPRACHE');self.assertEqual(len(s.telegrams),1)
    def test_other_telegram_and_bad_checksum_do_not_ack(self):
        for raw in (encode(1,'87654321'),encode(3,'12345678'),'181234567820'):
            s=self.peer();self.feed(s,raw,7);self.assertEqual(s.scheduled,[])
    def test_expired_window_and_closed_call_do_not_ack(self):
        for phase,at in (('SPRACHE',30),('BEENDEN',7)):
            s=self.peer();s.phase=phase;self.feed(s,encode(1,'12345678'),at);self.assertEqual(s.scheduled,[])
    def test_new_dialog_does_not_inherit_repeat_permission(self):
        s=self.peer();s.dialog={}
        self.feed(s,encode(1,'12345678'),7)
        self.assertEqual(s.scheduled,[])
    def test_intentional_drop_ack_mode_still_drops(self):
        s=Simulator(Settings());s.settings.mode='drop_ack';s.dialog={};s.phase='P100 START'
        self.feed(s,encode(1,'12345678'),1)
        self.assertEqual(s.scheduled,[])
        self.assertNotIn('p100_accepted_raw',s.dialog)

if __name__=='__main__':unittest.main()
