"""Copyright (c) 2026 Joerg Harzmann. Station interoperability and emergency priority tests."""
import asyncio
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voice.central import Central
from voice.central_core import station_encode,station_decode,newer
from voice.central_network import profile,validate

KEY=bytes(range(32))


class Transport:
    def __init__(self):self.frames=[]
    def sendto(self,raw,addr):self.frames.append((raw,addr))


class Station(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.c=Central({'link_key':KEY.hex(),'cabin_ip':'192.168.1.53','station_port':42000,'duplex_mode':'full','max_call_s':180,'device_id':'test'})
        self.c.transport=Transport();self.address=('192.168.1.53',42000)
    def hello(self,boot=99):
        self.c.receive(station_encode(KEY,1,1,boot,0,1),self.address)
        kind,role,central_boot,session,seq,payload=station_decode(KEY,self.c.transport.frames[-1][0])
        self.assertEqual((kind,role,payload),(2,0,struct.pack('!I',boot)))
        return session
    async def test_real_wire_envelope(self):
        raw=station_encode(KEY,5,1,99,22,44,b'\0\1'+bytes(160))
        self.assertEqual(len(raw),202);self.assertEqual(raw[:8],b'N9A1\x03\x05\x01\x00')
        self.assertEqual(station_decode(KEY,raw),(5,1,99,22,44,b'\0\1'+bytes(160)))
    async def test_hello_heartbeat_pending_and_control(self):
        session=self.hello();payload=struct.pack('!IBBHBBH',7,32|16,1,300,3,9,1)
        self.c.receive(station_encode(KEY,3,1,99,session,2,payload),self.address)
        self.assertTrue(self.c.online());self.assertEqual(self.c.pending['type'],1)
        raw=self.c.transport.frames[-1][0];control=station_decode(KEY,raw)[-1]
        self.assertEqual(len(control),13);self.assertTrue(control[0]&4);self.assertEqual(struct.unpack_from('!I',control,1)[0],7)
    async def test_station_restart_changes_session(self):
        first=self.hello();second=self.hello(100);self.assertNotEqual(first,second)
        self.assertFalse(self.c.online());self.assertEqual(len(self.c.mic),0)
    async def test_old_request_baseline_is_not_redialled(self):
        session=self.hello();payload=struct.pack('!IBBHBBH',7,32,1,300,3,9,1)
        self.c.receive(station_encode(KEY,3,1,99,session,2,payload),self.address)
        self.assertIsNone(self.c.pending)
    async def test_exact_source_and_monotonic_sequence(self):
        session=self.hello();raw=station_encode(KEY,3,1,99,session,2,struct.pack('!IBBHBBH',0,32,1,0,3,9,1))
        self.c.receive(raw,('192.168.1.54',42000));self.assertFalse(self.c.online())
        self.c.receive(raw,self.address);self.c.receive(raw,self.address)
        self.assertEqual(self.c.metrics['station_sequence_rejected'],1)
        self.assertTrue(newer(0,0xffffffff));self.assertFalse(newer(8,9))
    async def test_emergency_preempts_queued_check(self):
        self.c.queue_call(3);self.c.queue_call(1,8);self.assertEqual(self.c.pending['type'],1)
        self.c.queue_call(3);self.assertEqual(self.c.pending['type'],1)
    async def test_check_does_not_block_cabin_alarm_button(self):
        self.hello();self.c.queue_call(3);self.c.controls()
        control=station_decode(KEY,self.c.transport.frames[-1][0])[-1]
        self.assertFalse(control[0]&4)
    async def test_emergency_preempts_active_check(self):
        class Fake:
            ptr=1
            def metrics(self):return {'sip_state':2}
            def central_hangup(self,*a):self.ended=True
        core=Fake();core.lib=core;core.ended=False;self.c.core=core;self.c.current={'type':3}
        self.c.queue_call(1,9);self.assertTrue(core.ended);self.assertEqual(self.c.pending['type'],1)
    async def test_mic_storage_bounded(self):
        session=self.hello()
        class Fake:
            def metrics(self):return {'media_epoch':7,'mic_enabled':True}
        self.c.core=Fake();self.c.peer['ack']=7
        for seq in range(2,36):self.c.receive(station_encode(KEY,5,1,99,session,seq,b'\0\7'+bytes(160)),self.address)
        self.assertEqual(len(self.c.mic),32);self.assertEqual(self.c.metrics['mic_overflow'],2)
    async def test_pcma_receive_prefill_dequeue_preserves_all_160_bytes(self):
        session=self.hello()
        class Fake:
            ptr=1
            def metrics(self):return {'media_epoch':7,'mic_enabled':True}
            def central_mic_take(self,*args):return True
            def central_mic_result(self,ptr,valid):self.valid=valid
        core=Fake();core.lib=core;self.c.core=core;self.c.peer['ack']=7
        class Startup:
            def ready(self,*args):return True
        self.c.mic_startup=Startup();audio=bytes(range(160))
        self.c.receive(station_encode(KEY,5,1,99,session,2,b'\0\7'+audio),self.address)
        self.assertEqual(self.c.microphone_frame({'mic_enabled':True,'full_duplex':True,'media_epoch':7},1000000),audio)
        self.assertEqual(core.valid,1);self.assertEqual(len(self.c.mic),0)
        self.assertIsNone(self.c.microphone_frame({'mic_enabled':True,'full_duplex':True,'media_epoch':7},1020000))
        self.assertEqual(core.valid,0);self.assertEqual(self.c.metrics['mic_underflow'],1)
    async def test_emergency_preempts_callback_waiting_for_operator(self):
        class Fake:
            ptr=1
            ended=False
            def metrics(self):return {'sip_state':2,'speaking':0,'media_ready':0}
            def central_hangup(self,*a):self.ended=True
        core=Fake();core.lib=core;self.c.core=core
        self.c.queue_call(1,10)
        self.assertTrue(core.ended);self.assertEqual(self.c.pending['type'],1)


class Network(unittest.TestCase):
    def test_separate_radios_and_secret_retention(self):
        value={'mode':'client','enabled':True,'ssid':'office','password':'temporary-test','channel':6}
        client=profile(value);self.assertIn('interface-name=wlan0',client)
        ap=profile({**value,'mode':'ap'});self.assertIn('interface-name=wlan-service',ap);self.assertIn('address1=192.168.77.1/24',ap)
        same=profile({**value,'password':''},client);self.assertIn('psk=temporary-test',same)
    def test_unsafe_network_input_rejected(self):
        with self.assertRaises(ValueError):validate({'mode':'ap','enabled':True,'ssid':'x\n[connection]','password':'temporary-test','channel':6})


if __name__=='__main__':unittest.main()
