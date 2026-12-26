"""Copyright (c) 2026 Joerg Harzmann. Verified native central bindings and station framing."""
import ctypes as C
import hashlib
import hmac
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
METRICS = ('sip_state','p100_state','speaking','media_epoch','media_ready','full_duplex',
           'fallback_reason','rtp_lost','rtp_late','rtp_overflow','rtp_resync','rtp_queued',
           'rtp_port','calls_completed','call_failed','call_success','last_options_ms',
           'operator_connected','mic_enabled','p100_attempts','mic_prefill_wait','mic_prefill_starts',
           'mic_max_prefill_us','mic_empty','mic_played','mic_capacity','mic_prefill_frames','rtp_prefill_frames',
           'rtp_capacity','rtp_wait_count','rtp_wait_avg_us','rtp_wait_max_us','rtp_wait_min_us','rtp_transit_range_us','rtp_voice_prefill_frames','rtp_rx_sequence_gaps','rtp_rx_old','rtp_rx_duplicates','local_audio_missing','local_audio_late','local_audio_duplicates','local_audio_overflow','local_audio_invalid','local_plc_frames','local_plc_muted_frames','external_plc_frames','external_plc_muted_frames','local_resyncs','local_late_resyncs','local_max_late_shift_frames','local_stale_rejected','local_late_shift_frames','local_max_total_late_shift_frames')


def station_encode(key, kind, role, boot, session, seq, payload=b'',version=3):
    if not 1 <= kind <= 5 or role not in (0,1,2) or not boot or version not in (3,4) or len(payload)>(170 if version==4 else 162):
        raise ValueError('Invalid station packet')
    body = struct.pack('!4sBBBBIIIHH',b'N9A1',version,kind,role,0,boot,session,seq,len(payload),0)+payload
    return body+hmac.digest(key,body,'sha256')[:16]


def station_decode(key, raw,expected_version=3):
    if not 40<=len(raw)<=(210 if expected_version==4 else 202):raise ValueError('Station packet size')
    magic,version,kind,role,flags,boot,session,seq,size,reserved=struct.unpack('!4sBBBBIIIHH',raw[:24])
    if magic!=b'N9A1' or version!=expected_version or kind not in range(1,6) or role not in (0,1,2) or flags or reserved or not boot or size>(170 if version==4 else 162) or len(raw)!=40+size:
        raise ValueError('Station packet format')
    if not hmac.compare_digest(raw[-16:],hmac.digest(key,raw[:-16],'sha256')[:16]):
        raise ValueError('Station packet authentication')
    return kind,role,boot,session,seq,raw[24:-16]


def newer(value,previous):
    return 0 < ((value-previous)&0xffffffff) < 0x80000000


class Core:
    def __init__(self, hello, config, development=None):
        path=Path(development) if development else HERE.parent/'build/libelena_central.so'
        if not development:
            from verify_release import verify,native_record,sha
            import json
            identity=verify(HERE.parent)['identity']
            receipt=json.loads((HERE.parent/'build/build-receipt.json').read_text())
            if receipt['identity']!=identity or receipt.get('central_sha256')!=sha(path) or native_record(path)!=identity:
                raise ValueError('Central binary differs from verified release')
        lib=C.CDLL(str(path));p=C.c_void_p;u=C.c_uint;b=C.c_char_p;i=C.c_int
        signatures={
            'playout_configure':(i,[p,u]),'new':(p,[b,b,u,u,u,b,u,u]),'delete':(None,[p]),'configure':(i,[p,u,u]),'peer':(None,[p,u,u,u,u]),
            'tick':(None,[p,u]),'request':(i,[p,u,u]),'hangup':(None,[p,u]),
            'sip_rx':(None,[p,b,u,u]),'sip_pop':(i,[p,p,u]),'info_pop':(i,[p,p,u]),
            'remote_control':(None,[p,i,i,u,u]),'operator':(i,[p,b,u,b]),
            'rtp_rx':(i,[p,b,u,u]),'media':(i,[p,p,p,p,u]),'station_media':(i,[p,p,p,p,u]),'control':(u,[p,p,u,u,u]),
            'mic_take':(i,[p,u,u]),'mic_result':(None,[p,u]),
            'timeline_rx':(i,[p,u,u,b]),'timeline_queued':(u,[p]),'timeline_take':(i,[p,p]),'timeline_reset':(None,[p]),
            'metric':(u,[p,u]),
        }
        for name,(result,args) in signatures.items():
            f=getattr(lib,'central_'+name);f.restype=result;f.argtypes=args
        self.lib=lib
        import secrets
        self.ptr=lib.central_new(hello['local_ip'].encode(),hello['peer_ip'].encode(),hello['sip_port'],hello['rtp_port'],secrets.randbits(32),config['p100_id'].encode(),int(config['duplex_mode']=='full'),config['max_call_s'])
        if not lib.central_playout_configure(self.ptr,config.get('rtp_prefill_frames',21)):raise ValueError('RTP playout profile rejected')
        self.output=C.create_string_buffer(9000);self.packet=C.create_string_buffer(172)
        self.speaker=C.create_string_buffer(160);self.microphone=C.create_string_buffer(160)

    def close(self):
        if self.ptr:self.lib.central_delete(self.ptr);self.ptr=None

    def metrics(self):return {name:self.lib.central_metric(self.ptr,k) for k,name in enumerate(METRICS)}

    def pop(self,kind):
        n=getattr(self.lib,'central_'+kind+'_pop')(self.ptr,self.output,len(self.output))
        if n<0:raise ValueError('Native signaling frame exceeds bound')
        return self.output.raw[:n]

    def control(self,request,pending,utc):
        self.lib.central_control(self.ptr,self.output,request,int(pending),utc)
        return self.output.raw[:13]

    def media(self,microphone,now):
        if microphone is not None:
            if len(microphone)!=160:raise ValueError('Expected one 20-ms PCMA microphone frame')
            C.memmove(self.microphone,microphone,160)
        flags=self.lib.central_station_media(self.ptr,self.packet,self.microphone if microphone is not None else None,self.speaker,now)
        return flags,self.packet.raw,self.speaker.raw
