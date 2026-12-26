import sys,unittest,ctypes,os,socket,time,tempfile,math,random,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'pc'))
import numpy as np
from notruf_simulator import p100,dsp,sip
from notruf_simulator.server import Simulator,Settings
from notruf_simulator.usb_config import USBDevice
from unittest import mock

DLL=Path(os.environ.get('NOTRUF_NATIVE_DLL',str(ROOT/'tmp/software_v07_tests/core.dll')))

def native():
    c=ctypes.CDLL(str(DLL));ptr=ctypes.c_void_p;char=ctypes.c_char_p;i=ctypes.c_int;u=ctypes.c_uint
    signatures={
        'core_new':([],ptr),'core_delete':([ptr],None),'core_config':([ptr,char,char,u,u,u],None),'core_dial':([ptr,u],i),'core_sip_rx':([ptr,char,u],None),'core_tick':([ptr,u],None),'core_sip_state':([ptr],i),'core_remote_rtp':([ptr],i),'core_sip_pop':([ptr,char,i],i),
        'core_frame':([i,char,char,i],i),'core_parse_frame':([char],i),'core_encode_alaw':([i],u),'core_decode_alaw':([u],i),'core_parse_sip':([char],i),'core_parse_sip_n':([char,i],i),'core_station':([ptr,i],None),
        'core_p100_begin':([ptr,i,char,u,i,i],i),'core_p100_state':([ptr],i),'core_p100_attempts':([ptr],i),'core_hangup':([ptr,u],None),'core_rtp_out':([ptr,ptr,u,u],i),'core_audio_rx':([ptr,ptr,i,u],None),'core_dtmf':([ptr,i,char,i],i),'core_tones':([char,i,i,ptr,i],i),'core_down':([ptr,ptr,i],None)}
    for name,(args,result) in signatures.items():getattr(c,name).argtypes=args;getattr(c,name).restype=result
    return c

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=native()
    def test_p100_known_vectors(self):
        # 1+8+(1+...+8)=45 decimal = 0x2D. Nibble 13 is tone D.
        self.assertEqual(p100.encode(1,'12345678'),'18123456782D')
        self.assertEqual(p100.encode(3,'00000000'),'38000000000B')
        for kind,data in [(1,'12345678'),(2,'12345678200'),(3,'87654321'),(15,'#'*15),(0,'')]:
            expected=p100.encode(kind,data);out=ctypes.create_string_buffer(64);self.c.core_frame(kind,data.encode(),out,64)
            self.assertEqual(out.value.decode(),expected);self.assertEqual(self.c.core_parse_frame(expected.encode())&1,1)
            wrong=expected[:-1]+p100.DIGITS[(p100.DIGITS.index(expected[-1])+1)%16]
            self.assertFalse(p100.decode(wrong).checksum_ok);self.assertEqual(self.c.core_parse_frame(wrong.encode()),0)
    def test_parser_nibbles_not_control(self):
        t=p100.Collector();raw=p100.encode(2,'12345678200');result=None
        for i,c in enumerate(raw):result=t.digit(c,i*.2)
        self.assertTrue(result.semantic_ok)
        self.assertEqual(result.data,'12345678200')
        self.assertFalse(p100.decode(p100.encode(1,'ABCD*#01')).semantic_ok)
        with self.assertRaises(ValueError):p100.encode(16,'')
        with self.assertRaises(ValueError):p100.decode('18123')
    def test_all_alaw_values_independent_reference(self):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');import audioop
        all_values=np.arange(-32768,32768,dtype='<i2');gold=audioop.lin2alaw(all_values.tobytes(),2)
        self.assertEqual(dsp.encode_alaw(all_values),gold)
        for v in range(-32768,32768):self.assertEqual(self.c.core_encode_alaw(v),gold[v+32768])
        raw=bytes(range(256));expected=np.frombuffer(audioop.alaw2lin(raw,2),dtype='<i2')
        np.testing.assert_array_equal(dsp.decode_alaw(raw),expected)
        for v in range(256):self.assertEqual(self.c.core_decode_alaw(v),expected[v])
    def test_dtmf_all_symbols_cross_implementations(self):
        text='0123456789ABCD*#0011'
        for duration in [60,100,140]:
            tone=dsp.ToneStream();tone.queue(text,duration,duration);parts=[]
            while tone.busy:parts.append(tone.render())
            signal=np.concatenate(parts+[np.zeros(480,dtype=np.int16)])
            signal=dsp.decode_alaw(dsp.encode_alaw(signal))
            detector=dsp.Dtmf();result=[]
            for block in np.array_split(signal,math.ceil(len(signal)/160)):result.extend(detector.feed(block))
            self.assertEqual(''.join(result),text)
            out=ctypes.create_string_buffer(100);self.c.core_dtmf(signal.ctypes.data,len(signal),out,100);self.assertEqual(out.value.decode(),text)
        samples=np.empty(len(text)*1600+480,dtype=np.int16);n=self.c.core_tones(text.encode(),100,100,samples.ctypes.data,len(samples)-480);samples[n:]=0
        self.assertEqual(''.join(dsp.Dtmf().feed(samples)),text)
    def test_dtmf_rejects_noise_and_single_tone(self):
        rng=np.random.default_rng(42)
        for signal in [rng.normal(0,2000,16000).astype(np.int16),(5000*np.sin(np.arange(16000)*2*np.pi*697/8000)).astype(np.int16),np.zeros(16000,dtype=np.int16)]:
            self.assertEqual(dsp.Dtmf().feed(signal),[])
            out=ctypes.create_string_buffer(100);self.c.core_dtmf(signal.ctypes.data,len(signal),out,100);self.assertEqual(out.value,b'')
    def test_resampler_antialias(self):
        rms=[]
        for frequency in [1000,6000]:
            data=(10000*np.sin(np.arange(320*30)*2*np.pi*frequency/16000)).astype(np.int16);out=np.empty(160*30,dtype=np.int16);self.c.core_down(data.ctypes.data,out.ctypes.data,30);rms.append(float(np.sqrt(np.mean(out[160:].astype(float)**2))))
        self.assertGreater(rms[0],6500);self.assertLess(rms[1],rms[0]/100)
    def test_resampler_matches_independent_float64_fir(self):
        data=np.clip(np.random.default_rng(2026).normal(0,8000,320*50),-32768,32767).astype(np.int16)
        out=np.empty(len(data)//2,dtype=np.int16);self.c.core_down(data.ctypes.data,out.ctypes.data,50)
        j=np.arange(31)-15;coeff=.425*np.sinc(.425*j)*np.hamming(31);coeff/=coeff.sum()
        expected=np.trunc(np.clip(np.convolve(data.astype(np.float64),coeff)[:len(data):2],-32768,32767)).astype(np.int16)
        self.assertLessEqual(int(np.max(np.abs(out.astype(np.int32)-expected))),1)
    def test_rtp_extensions_padding_and_wrap(self):
        base=dsp.rtp(np.zeros(160,dtype=np.int16),65535,1234,11);pt,seq,stamp,ssrc,p=dsp.parse_rtp(base)
        self.assertEqual((pt,seq,stamp,ssrc,len(p)),(8,65535,1234,11,160))
        extra=bytes([0xB1,8])+base[2:12]+b'CSRC'+b'\x12\x34\x00\x01DATA'+base[12:]+b'\x00\x00\x00\x04'
        self.assertEqual(dsp.parse_rtp(extra)[4],base[12:])
        for bad in [b'',b'\x80'*11,extra[:-8],bytes([0xA0,8])+base[2:]+b'\x00']:
            with self.assertRaises(ValueError):dsp.parse_rtp(bad)
        j=dsp.Jitter()
        for q in [65535,1,0]:j.push(dsp.rtp(np.full(160,1000,dtype=np.int16),q,0,11))
        for _ in range(j.prefill_frames+2):j.pop()
        self.assertEqual(j.lost,0);self.assertFalse(j.push(base));self.assertGreater(j.late,0)
    def test_sip_bounds_content_lengths(self):
        m=b'OPTIONS sip:x@127.0.0.1 SIP/2.0\r\nVia: SIP/2.0/UDP 127.0.0.1;branch=z9hG4bK1\r\nFrom: <sip:a>;tag=1\r\nTo: <sip:b>\r\nCall-ID: test\r\nCSeq: 1 OPTIONS\r\nContent-Length: 0\r\n\r\n'
        self.assertEqual(sip.parse(m).method,'OPTIONS');self.assertEqual(self.c.core_parse_sip(m),1)
        for bad in [m.replace(b'Content-Length: 0',b'Content-Length: 8'),m.replace(b'Call-ID: test',b'Call-ID: test\r\nCall-ID: x'),m+b'\x00',m+b'x']:
            with self.assertRaises(ValueError):sip.parse(bad)
            self.assertEqual(self.c.core_parse_sip_n(bad,len(bad)),0)

class NetworkTests(unittest.TestCase):
    def run_call(self,kind=1,mode='normal',bad=False,sender_start=False,timeout=10,station=1):
        tmp=tempfile.TemporaryDirectory();server=Simulator(Settings(sip_port=0,rtp_port=0,mode=mode,log_dir=tmp.name));server.start();c=native();h=c.core_new()
        sip_sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sip_sock.bind(('127.0.0.1',0));sip_sock.setblocking(False)
        audio=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);audio.bind(('127.0.0.1',0));audio.setblocking(False)
        c.core_config(h,b'127.0.0.1',b'127.0.0.1',sip_sock.getsockname()[1],server.settings.sip_port,audio.getsockname()[1]);c.core_station(h,station);c.core_dial(h,0)
        start=time.monotonic();next_frame=0.;started=False;phase=0;txseq=0;txstamp=0;buf=ctypes.create_string_buffer(8193);rtpbuf=ctypes.create_string_buffer(172);j=dsp.Jitter()
        try:
            while time.monotonic()-start<timeout:
                seconds=time.monotonic()-start;now=int(seconds*1000);c.core_tick(h,now)
                while True:
                    n=c.core_sip_pop(h,buf,len(buf))
                    if n<=0:break
                    sip_sock.sendto(buf.raw[:n],('127.0.0.1',server.settings.sip_port))
                try:
                    while True:data,_=sip_sock.recvfrom(8192);c.core_sip_rx(h,data,now)
                except BlockingIOError:pass
                if c.core_sip_state(h)==2 and not started:
                    data='12345678'+('200' if kind==2 else '');c.core_p100_begin(h,kind,data.encode(),now,int(sender_start),int(bad));started=True
                try:
                    while True:data,_=audio.recvfrom(2048);j.push(data)
                except BlockingIOError:pass
                if started and seconds>=next_frame:
                    next_frame+=.02
                    if seconds-next_frame>.1:next_frame=seconds+.02
                    pcm=j.pop();c.core_audio_rx(h,pcm.ctypes.data,len(pcm),now)
                    n=c.core_rtp_out(h,rtpbuf,txseq,txstamp);audio.sendto(rtpbuf.raw[:n],('127.0.0.1',c.core_remote_rtp(h)));txseq+=1;txstamp+=160
                phase=c.core_p100_state(h)
                if phase in (4,5):break
                if mode=='busy' and c.core_sip_state(h)==4:break
                if mode=='drop_call' and started and c.core_sip_state(h)==0:break
                time.sleep(.001)
            result={'phase':phase,'attempts':c.core_p100_attempts(h),'frames':[t.as_dict() for t in server.telegrams],'errors':server.errors.copy(),'sip_state':c.core_sip_state(h),'digits':server.digits,'rtp_received':server.rtp_received,'rtp_accepted':server.rtp_accepted,'station':server.station,'events':server.events.copy()}
            if c.core_sip_state(h)==2:
                c.core_hangup(h,int((time.monotonic()-start)*1000))
                for _ in range(20):
                    n=c.core_sip_pop(h,buf,len(buf))
                    if n>0:sip_sock.sendto(buf.raw[:n],('127.0.0.1',server.settings.sip_port))
                    time.sleep(.002)
            return result
        finally:server.stop();sip_sock.close();audio.close();c.core_delete(h);tmp.cleanup()
    def test_actual_cpp_sender_to_python_rtp_receiver(self):
        for kind in (1,2,3):
            with self.subTest(kind=kind):
                r=self.run_call(kind=kind);self.assertEqual(r['phase'],4 if kind==1 else 5,r);self.assertTrue(r['frames'][0]['semantic_ok']);self.assertEqual(r['errors'],[])
    def test_retransmission_after_bad_checksum(self):
        r=self.run_call(bad=True);self.assertEqual(r['phase'],4,r);self.assertEqual(r['attempts'],2);self.assertFalse(r['frames'][0]['checksum_ok']);self.assertTrue(r['frames'][1]['checksum_ok'])
    def test_receiver_requests_one_repetition(self):
        r=self.run_call(mode='nack_once');self.assertEqual(r['phase'],4,r);self.assertEqual(r['attempts'],2)
    def test_sender_start_profile(self):self.assertEqual(self.run_call(sender_start=True)['phase'],4)
    def test_maschinenraum_selection(self):
        r=self.run_call(station=2);self.assertEqual(r['phase'],4,r);self.assertEqual(r['station'],2)
    def test_busy_rejection(self):self.assertEqual(self.run_call(mode='busy',timeout=2)['sip_state'],4)
    def test_missing_ack_does_not_enter_voice(self):
        r=self.run_call(mode='drop_ack',timeout=8);self.assertNotEqual(r['phase'],4);self.assertGreaterEqual(r['attempts'],2)
    def test_call_dropped_after_telegram(self):
        r=self.run_call(mode='drop_call',timeout=5);self.assertNotEqual(r['phase'],4);self.assertEqual(r['sip_state'],0,r)

class ConfigurationTests(unittest.TestCase):
    def test_usb_fragmented_responses_and_request_ids(self):
        class Fake:
            is_open=True
            data=b''
            def write(self,raw):
                q=json.loads(raw);self.data=b'not JSON\n'+json.dumps({'id':q['id']-1,'ok':True}).encode()+b'\n'+json.dumps({'id':q['id'],'ok':True,'status':{'role':'ZENTRALE'}}).encode()+b'\n'
            def flush(self):pass
            def read(self,n):out=self.data[:7];self.data=self.data[7:];return out
        d=USBDevice();d.serial=Fake();r=d.request('hello');self.assertEqual(r['status']['role'],'ZENTRALE')
        r2=d.request('status');self.assertEqual(r2['id'],r['id']+1)
    def test_usb_log_export_snapshot(self):
        source=b'epoch;event\r\n123;test\r\n';d=USBDevice()
        import base64
        def request(cmd,offset=0,limit=1024):
            block=source[offset:offset+7]
            return dict(total=len(source),next_offset=offset+len(block),data_b64=base64.b64encode(block).decode(),eof=offset+len(block)==len(source))
        d.request=request
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'events.csv';self.assertEqual(d.export_log(out),len(source));self.assertEqual(out.read_bytes(),source)
    def test_gui_preserves_wifi_spaces(self):
        from notruf_simulator.ui import App
        class Var:
            def __init__(self,x):self.x=x
            def get(self):return self.x
        class Fake:
            def __init__(self):self.patch=None
            def request(self,cmd,**args):
                if cmd=='config_set':self.patch=args['config']
                return {'ok':True}
            def close(self):pass
        a=App.__new__(App);a.role='ZENTRALE';a.usb=Fake();a.fields={k:Var(v) for k,v in {'ssid':' Office WLAN ','wifi_password':' secret123 ','link_key':'a'*64,'pc_ip':'127.0.0.1','central_ip':'','p100_id':'12345678','sip_port':'5070','pc_sip_port':'5080','rtp_port':'40000','station_port':'42000','lcd_addr':'0x27','mic_gain':'2','speaker_gain':'.15','mic_slot':'0','tone_ms':'100','gap_ms':'100','max_call_s':'180','test_interval_min':'0'}.items()};a.mirror=Var(True);a.sender_start=Var(False);a.background=lambda fn,done:fn()
        a.duplex=Var('half');a.aec=Var(True);a.fields['aec_ref_lead_ms']=Var('20')
        a.ip_mode=Var('dhcp');a.network_fields={k:Var(v) for k,v in dict(static_ip='192.168.77.1',netmask='255.255.255.0',gateway='0.0.0.0',dns='0.0.0.0').items()}
        a.sip_profile=Var('lab_v09');a.lift_enabled=Var(False);a.lift_autostart=Var(False);a.lift_mode=Var('0');a.elena_enabled=Var(False);a.elena_fields={k:Var(v) for k,v in dict(elena_host='elena.fleeton.info',elena_device_id='',elena_token='',elena_interval_s='10').items()}
        a.save_config();self.assertEqual(a.usb.patch['ssid'],' Office WLAN ');self.assertEqual(a.usb.patch['wifi_password'],' secret123 ');self.assertEqual(a.usb.patch['lcd_addr'],39)
    def test_gui_rejects_wrong_role_operations(self):
        from notruf_simulator.ui import App
        a=App.__new__(App);a.role='MASCHINENRAUM';messages=[];calls=[];a.notice=messages.append;a.background=lambda *args:calls.append(args)
        a.usb_cmd('time_set',epoch_utc=123);a.usb_cmd('call',type=1,station=1);self.assertEqual(len(messages),2);self.assertEqual(calls,[])
    def test_flash_offsets_preserve_nvs(self):
        from notruf_simulator import flash
        with mock.patch.object(flash,'images',return_value=[Path('boot.bin'),Path('parts.bin'),Path('app.bin')]),mock.patch('esptool.main') as run:
            flash.program('COM_TEST','zentrale',lambda s:None)
            args=run.call_args.args[0];self.assertNotIn('erase_flash',args);self.assertIn('0x10000',args);self.assertNotIn('0x9000',args);self.assertEqual(args[args.index('--chip')+1],'esp32s3')

if __name__=='__main__':unittest.main(verbosity=2)
