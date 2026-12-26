#!/usr/bin/env python3
"""Copyright (c) 2026 Joerg Harzmann. Prioritized headless Pi central and bounded UDP audio.

The service owns call/media state. Web and network configuration use bounded Unix
datagrams; slow HTTP, flash writes and WLAN commands never run in the audio loop.
"""
import argparse
import asyncio
from collections import Counter,deque
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import ssl
import struct
import sys
import time
from urllib.parse import urlsplit

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from voice.central_core import Core,station_encode,station_decode,newer
from voice.station_ingress87 import kernel_timestamp
from voice.station_startup87 import MicrophoneStartup


def configuration(path):
    if path.stat().st_mode&0o077:raise ValueError('Central configuration must be private (0600)')
    c=json.loads(path.read_text())
    url=urlsplit(c['url'])
    if url.scheme!='wss' or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('Verified WSS URL required')
    if len(bytes.fromhex(c['link_key']))!=32:raise ValueError('Station key required')
    if not c['device_id'] or not c['token'] or len(c['p100_id'])!=8 or not c['p100_id'].isdigit():raise ValueError('Pilot identity required')
    if c['duplex_mode'] not in ('full','half') or not 30<=c['max_call_s']<=3600:raise ValueError('Invalid call policy')
    if not 1024<=c['station_port']<=65535:raise ValueError('Invalid station port')
    socket.inet_aton(c['cabin_ip'])
    socket.inet_aton(c.setdefault('bind_ip','192.168.1.49'))
    if type(c.setdefault('mic_prefill_frames',22)) is not int or not 9<=c['mic_prefill_frames']<=24:raise ValueError('Invalid microphone reserve')
    if type(c.setdefault('rtp_prefill_frames',21)) is not int or not 9<=c['rtp_prefill_frames']<=24:raise ValueError('Invalid RTP reserve')
    if type(c.setdefault('audio_timeline',True)) is not bool:raise ValueError('Invalid audio timeline profile')
    return c


class Central:
    def __init__(self,c):
        self.timeline=c.get('audio_timeline',False);self.c=c;self.key=bytes.fromhex(c['link_key']);self.boot=secrets.randbits(32) or 1;self.seq=0
        self.start=time.monotonic();self.peer=None;self.core=None;self.ws=None;self.transport=None
        self.mic=deque(maxlen=32);self.mic_started=False;self.metrics=Counter();self.pending=None;self.current=None;self.call_failed=False
        self.status={'connected':False,'phase':'Verbindung wird aufgebaut'}
        self.sendq=asyncio.PriorityQueue(maxsize=32);self.serial=0;self.epoch=0;self.deadline=0
        self.last_control=0;self.last_options=0;self.last_cloud_rx=0;self.tx_seq=0;self.audio_tx_frame=0
        self.calls=deque(maxlen=32);self.ipc=None;self.request_queue=deque(maxlen=16)
        self.stopping=asyncio.Event();self.loop=asyncio.get_running_loop()
        self.rx_history=deque(maxlen=8);self.rx_rejections=deque(maxlen=128);self.mic_startup=MicrophoneStartup(c.get('mic_prefill_frames',22))

    def now(self):return int((time.monotonic()-self.start)*1000)&0xffffffff
    def online(self):return bool(self.peer and time.monotonic()-self.peer['seen']<5)
    def busy(self):return bool(self.pending or self.core and self.core.metrics()['sip_state'] in (1,2,3))

    def send(self,kind,payload=b''):
        if not self.peer:return
        self.seq=(self.seq+1)&0xffffffff
        raw=station_encode(self.key,kind,0,self.boot,self.peer['session'],self.seq,payload,version=4 if self.timeline else 3)
        try:self.transport.sendto(raw,self.peer['address']);self.metrics['station_tx']+=1
        except (OSError,RuntimeError):self.metrics['station_tx_errors']+=1

    def queue_call(self,kind=1,request=0):
        if self.pending and self.pending['type']==1:return
        if self.current and self.current['type']==1:return
        if self.core and self.core.metrics()['sip_state'] in (1,2,3):
            if kind==1 and self.current and self.current['type']==3:self.core.lib.central_hangup(self.core.ptr,self.now())
            elif kind==1 and not self.current and not (self.core.metrics().get('speaking') and self.core.metrics().get('media_ready')):
                self.core.lib.central_hangup(self.core.ptr,self.now())
            else:return
        self.call_failed=False
        self.pending={'type':kind,'request':request,'at':time.monotonic(),'tries':0,'next':0}

    def receive(self,raw,addr,observed=None):
        self.metrics['station_rx']+=1
        if addr[0]!=self.c['cabin_ip'] or addr[1]!=self.c['station_port']:
            self.metrics['station_source_rejected']+=1;return
        try:kind,role,boot,session,seq,data=station_decode(self.key,raw,expected_version=4 if self.timeline else 3)
        except ValueError:self.metrics['station_invalid']+=1;return
        if role!=1:return
        observed=observed or (time.monotonic_ns(),time.time_ns(),None)
        observation={'kind':kind,'seq':seq,'callback_mono_ns':observed[0],'callback_wall_ns':observed[1],'kernel_wall_ns':observed[2]}
        if kind==1 and not data:
            if not self.peer or self.peer['boot']!=boot:
                self.peer={'boot':boot,'session':secrets.randbits(32) or 1,'seq':0,'seen':0,'request':0,'audio':False,'aec':False,'ack':0,'address':addr}
                self.mic.clear();self.mic_started=False;self.mic_startup.context=None;self.metrics['station_handshakes']+=1
                if self.timeline and self.core:self.core.lib.central_timeline_reset(self.core.ptr)
            self.send(2,struct.pack('!I',boot));return
        p=self.peer
        if not p or boot!=p['boot'] or session!=p['session'] or not newer(seq,p['seq']):
            reason='no_peer' if not p else 'boot' if boot!=p['boot'] else 'session' if session!=p['session'] else 'old'
            self.metrics['station_sequence_rejected']+=1
            self.metrics['station_reject_'+reason]+=1;self.metrics['station_reject_kind_'+str(kind)]+=1
            self.rx_rejections.append(dict(observation,reason=reason,previous_seq=p['seq'] if p else None,preceding=list(self.rx_history)))
            self.rx_history.append(dict(observation,accepted=False));return
        if p['seq'] and ((seq-p['seq'])&0xffffffff)>1:self.metrics['station_sequence_gaps']+=((seq-p['seq'])&0xffffffff)-1
        p['seq']=seq
        self.rx_history.append(dict(observation,accepted=True))
        if kind==3 and len(data)==12 and data[9]==9:
            p.update(seen=time.monotonic(),audio=bool(data[5]),aec=data[8]&3==3,ack=struct.unpack_from('!H',data,10)[0],rms=struct.unpack_from('!H',data,6)[0])
            request=struct.unpack_from('!I',data)[0]
            if request!=p['request']:
                outstanding=request and (not data[4]&32 or data[4]&16)
                if outstanding:self.queue_call(1,request)
                p['request']=request
            self.controls()
        elif kind==5 and len(data)==(170 if self.timeline else 162) and self.core:
            m=self.core.metrics()
            if p['ack']!=m['media_epoch'] or struct.unpack_from('!H',data)[0]!=m['media_epoch'] or not m['mic_enabled']:
                self.metrics['station_audio_gate_rejected']+=1;return
            if self.timeline:
                frame,stamp=struct.unpack_from('!II',data,2)
                if self.core.lib.central_timeline_rx(self.core.ptr,frame,stamp,data[10:]):self.metrics['mic_received']+=1
            else:
                if len(self.mic)==self.mic.maxlen:self.metrics['mic_overflow']+=1
                self.mic.append((time.monotonic(),data[2:]));self.metrics['mic_received']+=1

    def controls(self):
        if not self.peer:return
        utc=int(time.time()) if time.time()>1700000000 else 0
        emergency_pending=bool(self.pending and self.pending['type']==1)
        if self.core:payload=self.core.control(self.peer['request'],emergency_pending,utc)
        else:payload=struct.pack('!BII BHB',(4 if emergency_pending else 0)|(8 if self.call_failed else 0),self.peer['request'],utc,0,1,0)
        self.send(4,payload);self.last_control=time.monotonic()

    def enqueue(self,kind,port,raw):
        if self.sendq.full():
            self.metrics['cloud_queue_full']+=1
            if kind==1:raise ConnectionError('Signaling queue full')
            return
        self.serial+=1;self.sendq.put_nowait((0 if kind!=2 else 1,self.serial,time.monotonic(),bytes([kind])+struct.pack('!H',port)+raw))

    async def cloud_writer(self,ws):
        while True:
            _,_,at,frame=await self.sendq.get()
            if frame[0]==2 and time.monotonic()-at>.16:self.metrics['cloud_stale_tx']+=1;continue
            started=time.monotonic();await asyncio.wait_for(ws.send(frame),2)
            self.metrics['cloud_send_max_us']=max(self.metrics['cloud_send_max_us'],int((time.monotonic()-started)*1e6))

    async def cloud_reader(self,ws):
        async for frame in ws:
            self.last_cloud_rx=time.monotonic()
            if isinstance(frame,str):
                message=json.loads(frame)
                if message.get('event')!='operator_state' or len(frame)>512:raise ValueError('Unexpected cloud event')
                self.core.lib.central_operator(self.core.ptr,message.get('sip_call_id','').encode(),message.get('sequence',0),message.get('state','').encode())
            elif len(frame)>=3:
                kind=frame[0];port=struct.unpack_from('!H',frame,1)[0];data=frame[3:]
                if kind==0 and port==0 and not data:continue
                if kind==1 and port==5060 and len(data)<=8192:
                    self.core.lib.central_sip_rx(self.core.ptr,data,len(data),self.now())
                elif kind==2 and 10000<=port<=10039 and len(data)<=1500:
                    if port==self.core.metrics()['rtp_port']:
                        self.core.lib.central_rtp_rx(self.core.ptr,data,len(data),self.now());self.metrics['cloud_rtp_rx']+=1
                else:raise ValueError('Unexpected cloud frame')
            else:raise ValueError('Short cloud frame')
        raise ConnectionError('Cloud disconnected')

    async def connect_cloud(self):
        import websockets
        backoff=1
        while not self.stopping.is_set():
            try:
                tls=ssl.create_default_context(cafile=self.c.get('ca_file') or None)
                async with websockets.connect(self.c['url'],ssl=tls,subprotocols=['elena-voice-v1'],extra_headers={
                    'Authorization':'Bearer '+self.c['token'],'X-ELENA-Device-Id':self.c['device_id'],
                    'X-ELENA-Voice-Features':'operator-state-v1'},max_size=9000,max_queue=8,write_limit=16384,
                    ping_interval=20,ping_timeout=20,close_timeout=2,open_timeout=10,
                    local_addr=(self.c.get('bind_ip','192.168.1.49'),0),family=socket.AF_INET) as ws:
                    hello=json.loads(await asyncio.wait_for(ws.recv(),10))
                    if hello.get('protocol')!='elena-voice-v1' or hello.get('device_id')!=self.c['device_id'] or hello.get('p100_id')!=self.c['p100_id']:
                        raise ValueError('Cloud identity differs')
                    if hello.get('local_ip')!='172.30.88.20' or hello.get('peer_ip')!='172.30.88.10' or not 24002<=hello.get('sip_port',0)<=24050 or hello['sip_port']%2 or hello.get('rtp_port')!=hello['sip_port']+1:
                        raise ValueError('Cloud endpoint differs')
                    sock=ws.transport.get_extra_info('socket')
                    sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
                    if sock.family==socket.AF_INET:sock.setsockopt(socket.IPPROTO_IP,socket.IP_TOS,160)
                    else:sock.setsockopt(socket.IPPROTO_IPV6,socket.IPV6_TCLASS,160)
                    self.core=Core(hello,self.c);self.ws=ws;self.status.update(connected=True,phase='Pilot verbunden');self.status.pop('error',None);self.last_cloud_rx=time.monotonic();self.deadline=time.monotonic();backoff=1
                    writer=asyncio.create_task(self.cloud_writer(ws));reader=asyncio.create_task(self.cloud_reader(ws))
                    try:
                        done,_=await asyncio.wait((reader,writer),return_when=asyncio.FIRST_COMPLETED)
                        for task in done:await task
                    finally:
                        reader.cancel();writer.cancel();await asyncio.gather(reader,writer,return_exceptions=True)
            except asyncio.CancelledError:raise
            except Exception as error:
                # Only the exception class is public: URLs, headers and tokens stay private.
                self.status.update(connected=False,phase='Pilot-Verbindung unterbrochen',error=type(error).__name__)
                self.metrics['cloud_reconnects']+=1
            finally:
                self.ws=None
                if self.current:
                    job=self.current;self.current=None
                    if not self.pending and job['tries']<2 and time.monotonic()-job['at']<60:
                        job['next']=time.monotonic()+5;self.pending=job
                    else:self.call_failed=True
                if self.core:self.core.close();self.core=None
                while not self.sendq.empty():self.sendq.get_nowait()
                self.mic.clear();self.mic_started=False;self.controls()
            await asyncio.sleep(backoff);backoff=min(30,backoff*2)

    def public_status(self):
        m=self.core.metrics() if self.core else {}
        m.update(mic_capacity=self.mic.maxlen,mic_prefill_frames=self.mic_startup.target)
        online=self.online();ready=bool(self.status['connected'] and online and self.peer['audio'] and m.get('last_options_ms') and self.now()-m['last_options_ms']<15000)
        return {'version':'Pi3-Central-0.2.1-timeline107','uptime_s':round(time.monotonic()-self.start),'ready':ready,
            'busy':self.busy(),'cloud':dict(self.status),'cabin':{'online':online,'ip':self.c['cabin_ip'],'audio':bool(online and self.peer['audio']),'aec':bool(online and self.peer['aec']),'rms':self.peer.get('rms',0) if online else 0},
            'call':m,'pending':self.pending is not None,'metrics':dict(self.metrics),'calls':list(self.calls),
            'station_receive_diagnostics':{'recent_rejections':list(self.rx_rejections)[-8:]},
            'microphone_buffer':{'queued':self.core.lib.central_timeline_queued(self.core.ptr) if self.timeline and self.core else len(self.mic),'capacity_frames':32,'prefill_frames_full_duplex':self.mic_startup.target,'wait_frames':self.mic_startup.wait_frames,'starts':self.mic_startup.starts,'max_prefill_us':self.mic_startup.max_wait_us,'min_start_queued':self.mic_startup.min_start_queued,'timed_starts':self.mic_startup.timed_starts},
            'configuration':{'duplex_mode':self.c['duplex_mode'],'station_port':self.c['station_port'],'max_call_s':self.c['max_call_s'],'device_id':self.c['device_id'],'cabin_ip':self.c['cabin_ip']},'station_codec':'PCMA','station_bitrate':64000,'station_protocol_version':4 if self.timeline else 3,'station_audio_bytes':160,'reference_only':False,'physical_tested':False}

    def ipc_command(self,raw,addr):
        if len(raw)>4096:return
        try:
            value=json.loads(raw);action=value.get('action')
            if action=='status':result=self.public_status()
            elif action=='check_call':
                if self.busy():raise ValueError('Notruf oder Sprache aktiv')
                self.queue_call(3);result={'queued':True}
            elif action=='network_permit':
                if self.busy():raise ValueError('Notruf oder Sprache aktiv')
                result={'allowed':True}
            elif action=='configure':
                value=value.get('settings',{})
                if self.busy() or getattr(self,'saving',False):raise ValueError('Notruf oder Konfiguration aktiv')
                if set(value)!={'cabin_ip','duplex_mode','max_call_s'}:raise ValueError('Invalid settings')
                import ipaddress
                ip=ipaddress.IPv4Address(value['cabin_ip'])
                if ip.is_multicast or ip.is_unspecified or ip.is_loopback or value['duplex_mode'] not in ('full','half') or type(value['max_call_s']) is not int or not 30<=value['max_call_s']<=3600:raise ValueError('Invalid settings')
                if self.core and not self.core.lib.central_configure(self.core.ptr,int(value['duplex_mode']=='full'),value['max_call_s']):raise ValueError('Call active')
                changed=value['cabin_ip']!=self.c['cabin_ip'];self.c.update(value)
                if changed:self.peer=None;self.mic.clear();self.mic_started=False
                self.saving=True;asyncio.create_task(self.persist());result={'accepted':True}
            else:raise ValueError('Unknown action')
            self.ipc.sendto(json.dumps({'ok':True,'result':result}).encode(),addr)
        except (ValueError,TypeError):self.ipc.sendto(b'{"ok":false,"error":"Aktion nicht moeglich"}',addr)
        except OSError:pass

    async def persist(self):
        value=dict(self.c)
        def save():
            import tempfile
            path=self.config_path
            fd,name=tempfile.mkstemp(prefix='.central-',dir=path.parent)
            try:
                with os.fdopen(fd,'w') as stream:json.dump(value,stream);stream.flush();os.fsync(stream.fileno())
                os.replace(name,path)
            finally:
                if os.path.exists(name):os.unlink(name)
        try:await asyncio.to_thread(save);self.status['configuration_saved']=True
        except OSError:self.status['configuration_saved']=False;self.metrics['configuration_write_errors']+=1
        finally:self.saving=False

    def microphone_frame(self,m,now_us):
        if not self.timeline:
            lib=self.core.lib;ptr=self.core.ptr
            native_ready=lib.central_mic_take(ptr,len(self.mic),now_us)
            host_ready=self.mic_startup.ready(bool(m['mic_enabled']),bool(m['full_duplex']),m['media_epoch'],len(self.mic),now_us)
            if not native_ready or not host_ready:return None
            frame=None
            if self.mic:
                _,frame=self.mic.popleft()
            else:self.metrics['mic_underflow']+=1
            lib.central_mic_result(ptr,int(frame is not None))
            return frame
        lib=self.core.lib;ptr=self.core.ptr;queued=lib.central_timeline_queued(ptr)
        native_ready=lib.central_mic_take(ptr,queued,now_us)
        host_ready=self.mic_startup.ready(bool(m['mic_enabled']),bool(m['full_duplex']),m['media_epoch'],queued,now_us)
        if not native_ready or not host_ready:return None
        output=self.core.microphone
        got=lib.central_timeline_take(ptr,output)
        if not got:self.metrics['mic_underflow']+=1
        return output.raw

    async def clock(self):
        due=time.monotonic();last_epoch=None;last_completed=0;heartbeat=0;core_before=None
        while not self.stopping.is_set():
            at=time.monotonic();now=self.now()
            self.metrics['loop_max_us']=max(self.metrics['loop_max_us'],int(max(0,at-due)*1e6))
            if self.core:
                if self.core is not core_before:last_completed=0;last_epoch=None;core_before=self.core
                p=self.peer or {};lib=self.core.lib;ptr=self.core.ptr
                lib.central_peer(ptr,int(self.online()),int(p.get('audio',False)),int(p.get('aec',False)),p.get('ack',0));lib.central_tick(ptr,now)
                for _ in range(12):
                    raw=self.core.pop('sip')
                    if not raw:break
                    self.enqueue(1,5060,raw)
                info=self.core.pop('info')
                if info:
                    try:
                        value=json.loads(info);talk=value.get('talk');full=value.get('duplex_capable')
                        lib.central_remote_control(ptr,int(talk) if type(talk) is bool and value.get('station')==1 else -1,int(full) if type(full) is bool else -1,value.get('media_epoch',0) if value.get('media_ready') is True else 0,now)
                    except (ValueError,TypeError):self.metrics['cloud_control_invalid']+=1
                m=self.core.metrics()
                if last_epoch!=m['media_epoch']:
                    last_epoch=m['media_epoch'];self.mic.clear();self.mic_started=False;self.audio_tx_frame=0;lib.central_timeline_reset(ptr);self.controls()
                if m['calls_completed']!=last_completed:
                    last_completed=m['calls_completed'];self.calls.append({'utc':int(time.time()),'success':bool(m['call_success'])})
                    if self.current:
                        job=self.current;self.current=None;self.call_failed=bool(m['call_failed'])
                        if m['call_failed'] and job['tries']<2 and at-job['at']<60 and not self.pending:
                            job['next']=at+5;self.pending=job
                if self.pending:
                    if at-self.pending['at']>60 and m['sip_state']==0:self.metrics['call_unavailable']+=1;self.pending=None
                    elif at>=self.pending['next'] and m['sip_state']==0 and m['last_options_ms'] and now-m['last_options_ms']<15000:
                        if lib.central_request(ptr,self.pending['type'],now):
                            self.pending['tries']+=1;self.current=self.pending;self.pending=None
                if at>=self.deadline:
                    skipped=max(0,int((at-self.deadline)/.02)) if self.deadline else 0
                    self.metrics['media_schedule_missed']+=skipped;self.audio_tx_frame=(self.audio_tx_frame+skipped)&0xffffffff;self.deadline=at+.02 if skipped else self.deadline+.02
                    while self.mic and at-self.mic[0][0]>self.mic.maxlen*.02:self.mic.popleft();self.metrics['mic_stale']+=1
                    mic=self.microphone_frame(m,now*1000)
                    flags,packet,speaker=self.core.media(mic,now)
                    if flags&1:self.enqueue(2,m['rtp_port'],packet);self.metrics['cloud_rtp_tx']+=1
                    if flags&2:
                        payload=struct.pack('!HII',m['media_epoch'],self.audio_tx_frame,(self.audio_tx_frame*160)&0xffffffff)+speaker if self.timeline else struct.pack('!H',m['media_epoch'])+speaker
                        self.send(5,payload);self.audio_tx_frame=(self.audio_tx_frame+1)&0xffffffff;self.metrics['speaker_tx']+=1
                if at-heartbeat>=10:self.enqueue(0,0,b'');heartbeat=at
                if at-self.last_cloud_rx>25:
                    self.last_cloud_rx=at;asyncio.create_task(self.ws.close())
            else:self.deadline=at
            if self.pending and at-self.pending['at']>60:
                self.metrics['call_unavailable']+=1;self.call_failed=True;self.pending=None
            if at-self.last_control>=.1:self.controls()
            due+=.002
            if at-due>.02:due=at+.002
            await asyncio.sleep(max(0,due-time.monotonic()))

    async def run(self,ipc_path):
        owner=self
        class UDP(asyncio.DatagramProtocol):
            def connection_made(self,transport):owner.transport=transport
            def datagram_received(self,raw,addr):owner.receive(raw,addr,(time.monotonic_ns(),time.time_ns(),kernel_timestamp(owner.transport.get_extra_info('socket'))))
            def error_received(self,error):owner.metrics['station_tx_errors']+=1
        sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,131072);sock.setsockopt(socket.IPPROTO_IP,socket.IP_TOS,160);sock.bind(('0.0.0.0',self.c['station_port']));sock.setblocking(False)
        await self.loop.create_datagram_endpoint(UDP,sock=sock)
        ipc_path.unlink(missing_ok=True)
        class IPC(asyncio.DatagramProtocol):
            def connection_made(self,t):owner.ipc=t
            def datagram_received(self,raw,addr):owner.ipc_command(raw,addr)
        await self.loop.create_datagram_endpoint(IPC,local_addr=str(ipc_path),family=socket.AF_UNIX);ipc_path.chmod(0o660)
        tasks=[asyncio.create_task(self.connect_cloud()),asyncio.create_task(self.clock()),asyncio.create_task(self.stopping.wait())]
        try:
            done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
            for task in done:await task
        finally:
            for task in tasks:task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
            self.transport.close();self.ipc.close();ipc_path.unlink(missing_ok=True)


async def main_async(a):
    config=configuration(a.config)
    if config.get('architecture','relay')=='direct_cabin':
        from voice.direct_router98 import Router
        c=Router(config)
    elif config.get('architecture','relay')=='relay':c=Central(config)
    else:raise ValueError('Unknown central architecture')
    c.config_path=a.config;loop=asyncio.get_running_loop()
    for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,c.stopping.set)
    await c.run(a.socket)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,default=Path('/etc/elena-central/config.json'));p.add_argument('--socket',type=Path,default=Path('/run/elena-central/control.sock'));a=p.parse_args()
    asyncio.run(main_async(a))
