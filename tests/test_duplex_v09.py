"""Actual shared C++ routing/mixer/wire code, plus the real Python SIP endpoint."""
import ctypes as C, hashlib,hmac,json,os,socket,struct,tempfile,time,unittest
import numpy as np
from test_software import native
from notruf_simulator import sip,dsp
from notruf_simulator.server import Simulator,Settings

SIGN=C.CFUNCTYPE(C.c_bool,C.c_void_p,C.c_size_t,C.c_void_p)
def library():
    c=native();p=C.c_void_p;u=C.c_uint;i=C.c_int
    signatures={'duplex_new':([],p),'duplex_delete':([p],None),'duplex_update':([p,p],i),'duplex_get':([p,u,u],u),'duplex_tx':([p,u],i),'duplex_rx':([p,u],i),'duplex_mix':([p,u,p,p,p,p,u],None),
        'wire_encode':([u,u,u,u,u,p,u,p,u,SIGN],i),'wire_decode':([p,u,p,SIGN],i),'wire_accept':([u,u,u,u,u,p],i),
        'core_extended':([p,i],None),'core_features':([p],i),'core_media':([p,u,u,i,i],i),'core_media_ack':([p],u),
        'reference_new':([],p),'reference_delete':([p],None),'reference_append':([p,p,u,i],None),'reference_read':([p,u,p,u],i),'reference_count':([p,u],None)}
    for k,(a,r) in signatures.items():getattr(c,k).argtypes=a;getattr(c,k).restype=r
    return c

class MediaPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=library()
    def setUp(self):
        self.h=self.c.duplex_new();self.a=[0,0,0,0,0,0,0,1,1,0,1,1,1,0,1,1,1,0]
    def tearDown(self):self.c.duplex_delete(self.h)
    def update(self,**v):
        indexes={'now':0,'full':1,'service':2,'voice':3,'conference':4,'tech':5,'pc':6,'pc_capable':7,'managed':8,'pc_ack':9,'f_online':10,'f_audio':11,'f_aec':12,'f_ack':13,'m_online':14,'m_audio':15,'m_aec':16,'m_ack':17}
        for k,x in v.items():self.a[indexes[k]]=x
        return self.c.duplex_update(self.h,(C.c_uint*18)(*self.a))
    def get(self,f):return self.c.duplex_get(self.h,f,self.a[0])
    def ready(self):
        epoch=self.get(0);self.update(f_ack=epoch,m_ack=epoch,pc_ack=epoch);self.assertEqual(self.get(4),1)
    def mix(self,dest,f,m,pc):
        arrays=[np.array(x,dtype=np.int16) for x in (f,m,pc)];out=np.zeros(len(f),dtype=np.int16)
        self.c.duplex_mix(self.h,dest,*(x.ctypes.data for x in arrays),out.ctypes.data,len(f));return out
    def test_idle_cannot_transmit(self):
        self.update(full=1)
        for party in (1,2,4):self.assertFalse(self.c.duplex_tx(self.h,party));self.assertFalse(self.c.duplex_rx(self.h,party))
    def test_half_service_ptt_and_default_cabin(self):
        self.update(service=1);self.ready();self.assertEqual(self.get(2),1)
        self.assertTrue(self.c.duplex_tx(self.h,1));self.assertFalse(self.c.duplex_tx(self.h,2));self.assertTrue(self.c.duplex_rx(self.h,2))
        self.update(tech=1);self.assertFalse(self.get(4));self.ready();self.assertEqual(self.get(2),2)
        self.assertEqual(self.mix(1,[900],[1600],[100]).tolist(),[1600])
    def test_full_service_simultaneous_and_no_self_audio(self):
        self.update(service=1,full=1);self.ready();self.assertTrue(self.get(3))
        for party in (1,2):self.assertTrue(self.c.duplex_tx(self.h,party));self.assertTrue(self.c.duplex_rx(self.h,party))
        self.assertEqual(self.mix(1,[1000],[2000],[3000]).tolist(),[2000]);self.assertEqual(self.mix(2,[1000],[2000],[3000]).tolist(),[1000])
    def test_full_three_party_mix_minus_and_headroom(self):
        self.update(voice=1,full=1,conference=1);self.ready()
        for party,value in ((1,2500),(2,2000),(4,1500)):
            self.assertEqual(self.mix(party,[1000],[2000],[3000]).tolist(),[value])
        self.assertEqual(self.mix(1,[32767],[32767],[32767]).tolist(),[32767])
        self.assertEqual(self.mix(1,[-32768],[-32768],[-32768]).tolist(),[-32768])
    def test_conference_is_explicit_and_leave_keeps_emergency(self):
        self.update(voice=1,full=1);self.ready();self.assertEqual(self.get(1),5);self.assertFalse(self.c.duplex_tx(self.h,2))
        self.update(conference=1);self.assertEqual(self.get(1),7);self.ready()
        self.update(conference=0);self.ready();self.assertEqual(self.get(1),5)
    def test_half_conference_ptt_priority_pc_then_technician(self):
        self.update(voice=1,conference=1,tech=1,pc=1);self.ready();self.assertEqual(self.get(2),4)
        self.assertEqual(self.mix(1,[1000],[2000],[3000]).tolist(),[3000])
        self.update(pc=0);self.ready();self.assertEqual(self.get(2),2)
    def test_missing_aec_falls_back_and_reason_visible(self):
        self.update(full=1,service=1,m_aec=0);self.ready();self.assertFalse(self.get(3));self.assertEqual(self.get(5),2);self.assertTrue(self.get(7)&16)
    def test_pc_headset_missing_falls_back(self):
        self.update(full=1,voice=1,pc_capable=0);self.ready();self.assertFalse(self.get(3));self.assertEqual(self.get(5),4)
    def test_no_audio_before_all_epoch_acks(self):
        self.update(full=1,voice=1,conference=1);epoch=self.get(0)
        self.update(f_ack=epoch,pc_ack=epoch);self.assertFalse(self.get(4));self.assertEqual(self.mix(1,[1000],[2000],[3000]).tolist(),[0])
        self.update(m_ack=epoch);self.assertTrue(self.get(4))
    def test_full_negotiation_timeout_latches_half_until_next_call(self):
        self.update(full=1,service=1,now=100);self.update(now=1600);self.assertFalse(self.get(3));self.assertEqual(self.get(5),8);self.ready()
        self.update(now=2000);self.assertFalse(self.get(3));self.update(service=0);self.update(service=1);self.assertTrue(self.get(3))
    def test_missing_any_ack_eventually_ends_transition(self):
        self.update(service=1,now=0);self.update(now=4000);self.assertEqual(self.get(6),1)
    def test_aec_loss_during_full_changes_epoch_and_mutes(self):
        self.update(full=1,voice=1);self.ready();old=self.get(0)
        self.update(f_aec=0);self.assertNotEqual(self.get(0),old);self.assertFalse(self.get(3));self.assertFalse(self.get(4));self.ready()
    def test_missing_source_is_silence_with_fixed_conference_gain(self):
        self.update(full=1,voice=1,conference=1);self.ready();self.assertEqual(self.mix(1,[1000],[0],[3000]).tolist(),[1500])
    def test_timer_wrap_negotiation(self):
        self.update(full=1,service=1,now=0xffffff00);self.update(now=1244);self.assertFalse(self.get(3));self.assertTrue(self.get(5)&8)

class WireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=library()
    def setUp(self):
        self.key=bytes(range(32))
        @SIGN
        def sign(p,n,out):C.memmove(out,hmac.digest(self.key,C.string_at(p,n),'sha256'),32);return True
        self.sign=sign
    def packet(self,payload=b'abcd'):
        out=C.create_string_buffer(682);n=self.c.wire_encode(5,1,123,456,789,payload,len(payload),out,len(out),self.sign);return out.raw[:n]
    def test_independent_wire_vector_and_hmac(self):
        raw=self.packet();head=b'N9A1'+bytes([2,5,1,0])+struct.pack('!IIIHH',123,456,789,4,0)+b'abcd'
        self.assertEqual(raw,head+hmac.digest(self.key,head,'sha256')[:16]);out=C.create_string_buffer(642);self.assertEqual(self.c.wire_decode(raw,len(raw),out,self.sign),4);self.assertEqual(out.raw[:4],b'abcd')
    def test_every_single_byte_tamper_rejected(self):
        raw=self.packet(bytes(range(256))*2)
        for index in range(len(raw)):
            bad=bytearray(raw);bad[index]^=1;out=C.create_string_buffer(642);self.assertLess(self.c.wire_decode(bytes(bad),len(bad),out,self.sign),0,index)
    def test_bounds_and_epoch_payload(self):
        pcm=struct.pack('!H',42)+np.full(320,1234,dtype='<i2').tobytes();raw=self.packet(pcm);self.assertEqual(len(raw),682)
        for n in (0,10,39,681):self.assertLess(self.c.wire_decode(raw,n,C.create_string_buffer(642),self.sign),0)
        out=C.create_string_buffer(700);self.assertEqual(self.c.wire_encode(5,1,1,2,3,b'x'*643,643,out,700,self.sign),0)
    def test_replay_session_boot_and_sequence_wrap(self):
        prev=C.c_uint(10)
        for b,s,q in ((1,2,10),(1,2,9),(9,2,11),(1,9,11)):self.assertFalse(self.c.wire_accept(b,s,q,1,2,C.byref(prev)))
        self.assertTrue(self.c.wire_accept(1,2,11,1,2,C.byref(prev)));prev.value=0xffffffff
        self.assertTrue(self.c.wire_accept(1,2,0,1,2,C.byref(prev)))

class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=library()
    def setUp(self):self.h=self.c.reference_new()
    def tearDown(self):self.c.reference_delete(self.h)
    def append(self,value=1234,audible=True,n=320):
        data=np.full(n*2,value*65536,dtype=np.int32);self.c.reference_append(self.h,data.ctypes.data,n,int(audible))
    def read(self,first,n=320):
        out=np.zeros(n,dtype=np.int16);result=self.c.reference_read(self.h,first,out.ctypes.data,n);return result,out
    def test_completed_dac_reference_and_muted_silence(self):
        self.append(1234);self.append(9999,False)
        self.assertEqual(self.read(0)[1].tolist(),[1234]*320);self.assertEqual(self.read(320)[1].tolist(),[0]*320)
    def test_reference_lead_waits_for_real_dac_completion(self):
        self.append(111);self.assertEqual(self.read(320)[0],0);self.append(222);self.assertEqual(self.read(320)[0],1);self.assertEqual(self.read(320)[1].tolist(),[222]*320)
    def test_overwritten_reference_is_a_fault(self):
        for _ in range(27):self.append()
        self.assertEqual(self.read(0)[0],-1);self.assertEqual(self.read(8000)[0],1)
    def test_sample_counter_wrap(self):
        self.c.reference_count(self.h,0xffffff00);self.append(-1234)
        self.assertEqual(self.read(0xffffff00)[1].tolist(),[-1234]*320);self.assertEqual(self.read(64)[0],0)

class PCAudioPathTests(unittest.TestCase):
    def setUp(self):
        class Audio:
            def __init__(self):self.rx=[];self.tx=[]
            def play(self,x):self.tx.append(x.copy())
            def microphone(self):return np.full(160,1500,dtype=np.int16)
        class Socket:
            def __init__(self):self.data=[]
            def sendto(self,x,addr):self.data.append(x)
        self.s=Simulator(Settings(audio=True,headset=True));self.s.audio=Audio();self.s.rtp_socket=Socket();self.s.dialog=dict(ack=True,rtp=('127.0.0.1',9999),duplex_mode='full');self.s.phase='SPRACHE'
        self.s.jitter.pop=lambda:np.full(160,3000,dtype=np.int16)
    def test_full_simultaneously_plays_and_sends_without_ptt(self):
        self.s._media(0);self.assertEqual(self.s.audio.tx[0].tolist(),[3000]*160)
        packet=dsp.parse_rtp(self.s.rtp_socket.data[0]);self.assertGreater(float(dsp.decode_alaw(packet[4]).mean()),1400)
    def test_half_ptt_mutes_pc_playback_and_release_mutes_mic(self):
        self.s.dialog['duplex_mode']='half';self.s.talk=True;self.s._media(0);self.assertFalse(self.s.audio.tx[0].any())
        self.s.talk=False;self.s._media(.02);self.assertEqual(self.s.audio.tx[1].tolist(),[3000]*160);self.assertLess(abs(float(dsp.decode_alaw(dsp.parse_rtp(self.s.rtp_socket.data[1])[4]).mean())),10)
    def test_p100_phase_never_opens_headset_speech_path(self):
        self.s.phase='P100 START';self.s._media(0);self.assertEqual(self.s.audio.tx,[]);self.assertLess(abs(float(dsp.decode_alaw(dsp.parse_rtp(self.s.rtp_socket.data[0])[4]).mean())),10)

class SIPMediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=library()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.server=Simulator(Settings(sip_port=0,rtp_port=0,log_dir=self.temp.name));self.server.start()
        self.h=self.c.core_new();self.c.core_extended(self.h,1)
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.sock.bind(('127.0.0.1',0));self.sock.setblocking(False)
        self.audio_sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.audio_sock.bind(('127.0.0.1',0))
        self.c.core_config(self.h,b'127.0.0.1',b'127.0.0.1',self.sock.getsockname()[1],self.server.settings.sip_port,self.audio_sock.getsockname()[1]);self.start=time.monotonic();self.c.core_dial(self.h,0);self.pump(.15)
        self.assertEqual(self.c.core_sip_state(self.h),2)
    def tearDown(self):self.c.core_delete(self.h);self.server.stop();self.sock.close();self.audio_sock.close();self.temp.cleanup()
    def pump(self,seconds=.1):
        end=time.monotonic()+seconds;buf=C.create_string_buffer(8193)
        while time.monotonic()<end:
            now=int((time.monotonic()-self.start)*1000);self.c.core_tick(self.h,now)
            while True:
                n=self.c.core_sip_pop(self.h,buf,len(buf))
                if n<=0:break
                self.sock.sendto(buf.raw[:n],('127.0.0.1',self.server.settings.sip_port))
            try:
                while True:data,_=self.sock.recvfrom(8192);self.c.core_sip_rx(self.h,data,now)
            except BlockingIOError:pass
            time.sleep(.002)
    def test_feature_negotiation_and_media_before_p100_is_not_ready(self):
        self.assertEqual(self.c.core_features(self.h)&3,3);self.c.core_media(self.h,200,7,1,0);self.pump()
        self.assertEqual(self.c.core_media_ack(self.h),0);self.assertNotEqual(self.server.phase,'SPRACHE');self.assertEqual(self.server.snapshot()['media_epoch'],7)
    def test_confirmed_voice_mode_changes_conference_and_real_info_ack(self):
        # This test isolates SIP media control; P100 transition is covered by the
        # independent actual-tone tests. No claim of P100 confirmation here.
        self.server.phase='SPRACHE';self.c.core_media(self.h,200,11,1,1);self.pump()
        self.assertEqual(self.c.core_media_ack(self.h),11);self.assertTrue(self.server.snapshot()['conference'])
        self.c.core_media(self.h,400,12,0,0);self.pump();self.assertEqual(self.c.core_media_ack(self.h),12);self.assertEqual(self.server.snapshot()['duplex_mode'],'half')
    def test_pc_with_loudspeaker_does_not_advertise_full(self):
        self.server.settings.audio=True;self.server.settings.headset=False;self.assertFalse(self.server.full_capable())
        self.server.settings.headset=True;self.assertTrue(self.server.full_capable());self.server.settings.audio=False
    def test_malformed_and_stale_media_info_rejected(self):
        self.c.core_media(self.h,200,7,1,0);self.pump();d=self.server.dialog
        def message(seq,body):
            h=d['invite'].headers
            return (f"INFO sip:leitstelle@127.0.0.1 SIP/2.0\r\nVia: SIP/2.0/UDP 127.0.0.1;branch=z9hG4bK{seq}\r\nFrom: {h['from']}\r\nTo: {h['to']}\r\nCall-ID: {d['id']}\r\nCSeq: {seq} INFO\r\nContent-Type: application/x-notruf-media\r\nContent-Length: {len(body)}\r\n\r\n"+body).encode()
        for seq,body in ((d['media_cseq']-1,json.dumps(dict(media_epoch=6,duplex_mode='half',conference=False))),(100,'{}')):
            self.sock.sendto(message(seq,body),('127.0.0.1',self.server.settings.sip_port));time.sleep(.03)
            reply=sip.parse(self.sock.recvfrom(8192)[0]);self.assertGreaterEqual(reply.code,400)
        self.assertEqual(d['media_epoch'],7)
    def test_invite_retransmission_still_acked_after_info_incremented_cseq(self):
        self.c.core_media(self.h,200,7,1,0);self.pump();d=self.server.dialog
        self.c.core_sip_rx(self.h,d['answer'],400);buf=C.create_string_buffer(8193);n=self.c.core_sip_pop(self.h,buf,len(buf));self.assertGreater(n,0);m=sip.parse(buf.raw[:n]);self.assertEqual(m.method,'ACK');self.assertEqual(m.cseq,d['invite'].cseq)
