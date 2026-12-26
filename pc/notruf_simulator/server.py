"""Single-call SIP UAS + RTP + automated P100 receiver and fault injection."""
import json, socket, select, threading, secrets, queue, math
from time import perf_counter as media_clock
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime,timezone
import ipaddress
import numpy as np
from . import sip
from .dsp import ToneStream,Dtmf,Jitter,rtp,AudioIO,FRAME
from .p100 import Collector
from .voice_priority26 import VoicePriority

MODES={'normal':'Normal quittieren','nack_once':'Einmal Wiederholung anfordern','drop_ack':'Keine Quittung','delay_ack':'Quittung verzögern','nack_always':'Immer Wiederholung anfordern','drop_call':'Verbindung nach Telegramm trennen','busy':'Besetzt (486)'}

@dataclass
class Settings:
    bind_ip: str='127.0.0.1'
    allowed_ip: str='127.0.0.1'
    sip_port: int=5080
    rtp_port: int=41000
    mode: str='normal'
    delay_ack: float=4.5
    audio: bool=False
    full_duplex: bool=True
    headset: bool=False
    input_device: int|None=None
    output_device: int|None=None
    log_dir: str='logs'

class Simulator:
    def __init__(self,settings= None,event_sink=None):
        self.settings=settings or Settings();self.sink=event_sink or (lambda e:None);self.commands=queue.Queue();self.events=[];self.telegrams=[];self.errors=[]
        self.running=False;self.thread=None;self.sip_socket=None;self.rtp_socket=None;self.audio=None;self.dialog=None;self.rtp_received=0;self.rtp_accepted=0
        self.phase='GESTOPPT';self.talk=False;self.station=1;self.digits='';self.tones=ToneStream();self.detector=Dtmf();self.collector=Collector();self.jitter=Jitter()
        self.scheduled=[];self.acks_sent=0;self.call_packets=0;self.tx_seq=0;self.tx_stamp=0;self.ssrc=0;self._lock=threading.Lock();self._log=None;self.transactions={}
        self.rtp_priority=None;self.sip_priority=None
    def emit(self,event,**fields):
        item=dict(time=datetime.now(timezone.utc).isoformat(timespec='milliseconds'),event=event,**fields)
        self.events.append(item)
        if len(self.events)>2000:self.events.pop(0)
        if self._log:self._log.write(json.dumps(item,ensure_ascii=False)+'\n');self._log.flush()
        self.sink(item)
    def start(self):
        if self.running:raise RuntimeError('Simulator läuft bereits')
        s=self.settings
        for ip in [s.bind_ip,s.allowed_ip]:
            if ipaddress.IPv4Address(ip).is_unspecified or ipaddress.IPv4Address(ip).is_multicast:raise ValueError('Konkrete IPv4-Adresse erforderlich')
        if s.mode not in MODES:raise ValueError('Testmodus')
        if not math.isfinite(s.delay_ack) or not 0<=s.delay_ack<=60:raise ValueError('Quittungsverzögerung: 0 bis 60 Sekunden')
        for port in [s.sip_port,s.rtp_port]:
            if not (port==0 or 1024<=port<=65534):raise ValueError('Portbereich')
        if s.sip_port and s.sip_port==s.rtp_port:raise ValueError('SIP und RTP benötigen verschiedene Ports')
        try:
            self.sip_socket=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.sip_socket.bind((s.bind_ip,s.sip_port));self.sip_socket.setblocking(False)
            self.rtp_socket=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.rtp_socket.bind((s.bind_ip,s.rtp_port));self.rtp_socket.setblocking(False)
            s.sip_port=self.sip_socket.getsockname()[1];s.rtp_port=self.rtp_socket.getsockname()[1]
            self.rtp_priority=VoicePriority();self.sip_priority=VoicePriority()
            if s.audio:self.audio=AudioIO(s.input_device,s.output_device);self.audio.start()
            dest=Path(s.log_dir);dest.mkdir(parents=True,exist_ok=True)
            self._log=(dest/('simulator_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+secrets.token_hex(2)+'.jsonl')).open('a',encoding='utf-8')
        except Exception:
            self._cleanup();raise
        self.running=True;self.phase='WARTET AUF ANRUF';self.thread=threading.Thread(target=self._run,name='P100-SIP',daemon=True);self.thread.start()
        self.emit('started',bind=s.bind_ip,sip=s.sip_port,rtp=s.rtp_port,allowed=s.allowed_ip,audio=s.audio)
    def command(self,name,**fields):self.commands.put((name,fields))
    def stop(self):
        if not self.running:return
        self.command('stop')
        if self.thread:self.thread.join(3)
        if self.thread and self.thread.is_alive():raise RuntimeError('Simulator beendet sich noch')
    def _cleanup(self):
        for priority in (self.rtp_priority,self.sip_priority):
            if priority:priority.close()
        if self.audio:
            try:self.audio.stop()
            finally:self.audio=None
        for s in [self.sip_socket,self.rtp_socket]:
            if s:s.close()
        self.sip_socket=self.rtp_socket=None
        if self._log:self._log.close();self._log=None
    def _send(self,data,addr):
        if self.sip_priority:self.sip_priority.ensure(self.sip_socket,addr)
        self.sip_socket.sendto(data,addr)
    def _reply(self,m,addr,code,reason,body='',extra=''):
        tag=self.dialog['tag'] if self.dialog and self.dialog['id']==m.headers['call-id'] else 'lab'
        data=sip.response(m,code,reason,tag,body,extra);self._send(data,addr)
        if code>=200:
            key=(addr,m.headers['call-id'],m.headers['via'],m.cseq,m.method)
            if len(self.transactions)>=128:self.transactions.pop(next(iter(self.transactions)))
            self.transactions[key]=(media_clock(),data)
        return data
    def _closed(self,reason):
        self.emit('call_closed',reason=reason);self.dialog=None;self.phase='WARTET AUF ANRUF';self.talk=False;self.scheduled=[];self.tones.clear();self.collector.reset()
    def _request(self,method,body='',content_type=''):
        d=self.dialog
        if not d:return
        d['cseq']+=1
        uri=f"sip:zentrale@{d['addr'][0]}:{d['addr'][1]}"
        h=d['invite'].headers
        to=h['to']
        if ';tag=' not in to:to+=';tag='+d['tag']
        msg=(f"{method} {uri} SIP/2.0\r\nVia: SIP/2.0/UDP {self.settings.bind_ip}:{self.settings.sip_port};branch=z9hG4bK{secrets.token_hex(6)};rport\r\nMax-Forwards: 1\r\nFrom: {to}\r\nTo: {h['from']}\r\nCall-ID: {d['id']}\r\nCSeq: {d['cseq']} {method}\r\n"+(f'Content-Type: {content_type}\r\n' if content_type else '')+f"Content-Length: {len(body.encode('utf-8'))}\r\n\r\n"+body).encode('utf-8')
        self._send(msg,d['addr']);d['pending'][(d['cseq'],method)]=dict(data=msg,next=media_clock()+.5,tries=0)
    def _control(self):
        if self.dialog and self.phase=='SPRACHE':
            d=self.dialog
            self._request('INFO',json.dumps(dict(talk=self.talk,station=self.station,duplex_capable=self.full_capable(),media_epoch=d.get('media_epoch',0),media_ready=bool(d.get('media_epoch')),conference_request=d.pop('conference_request',''))),'application/x-notruf-control')
    def full_capable(self):
        # A headless test transports silence; real full-duplex PC audio requires
        # a headset. PortAudio does not provide acoustic echo cancellation.
        return self.settings.full_duplex and (not self.settings.audio or self.settings.headset)
    def _media_config(self,m,addr):
        d=self.dialog
        try:
            v=json.loads(m.body)
            if not isinstance(v,dict) or type(v.get('media_epoch')) is not int or not 1<=v['media_epoch']<=65535 or v.get('duplex_mode') not in ('half','full') or type(v.get('conference')) is not bool:raise ValueError()
        except (ValueError,TypeError):self._reply(m,addr,400,'Bad Media Configuration');return
        if m.cseq<=d.get('media_cseq',0):self._reply(m,addr,500,'Stale CSeq');return
        if v['duplex_mode']=='full' and not self.full_capable():self._reply(m,addr,488,'Headset / Full Duplex Required');return
        d.update(media_cseq=m.cseq,media_epoch=v['media_epoch'],duplex_mode=v['duplex_mode'],conference=v['conference'])
        self.jitter=Jitter()
        if self.audio:self.audio.rx.clear();self.audio.tx.clear()
        self._reply(m,addr,200,'OK',extra='X-Notruf-Media-Ready: '+('1' if self.phase=='SPRACHE' else '0')+'\r\n')
        self.emit('media_config',**v,ready=self.phase=='SPRACHE')
    def _hangup(self):
        if self.dialog:
            self._request('BYE');self.phase='BEENDEN';self.dialog['close_at']=media_clock()+5
    def _sip(self,data,addr,now):
        if addr[0]!=self.settings.allowed_ip:return
        try:m=sip.parse(data)
        except (ValueError,UnicodeError,IndexError):return
        d=self.dialog;cid=m.headers['call-id']
        if m.code:
            if d and cid==d['id'] and addr==d['addr']:
                d['pending'].pop((m.cseq,m.cseq_method),None)
                if m.cseq_method=='BYE' and m.code>=200:self._closed('BYE quittiert')
            return
        key=(addr,cid,m.headers['via'],m.cseq,m.method)
        if m.method!='ACK' and key in self.transactions:
            at,response=self.transactions[key]
            if now-at<32:self._send(response,addr);return
            self.transactions.pop(key,None)
        if m.method=='OPTIONS':self._reply(m,addr,200,'OK',extra='Allow: INVITE, ACK, CANCEL, BYE, OPTIONS, INFO\r\n');return
        if m.method=='INVITE':
            if d:
                if cid==d['id'] and addr==d['addr'] and m.cseq==d['invite'].cseq:self._send(d['answer'],addr)
                else:self._reply(m,addr,486,'Busy Here')
                return
            if self.settings.mode=='busy':self._reply(m,addr,486,'Busy Here');self.emit('busy_rejected');return
            try:
                if m.headers.get('content-type','').lower()!='application/sdp' or 'record-route' in m.headers:raise ValueError('SDP/Route')
                rtp_addr=sip.audio_address(m.body,self.settings.allowed_ip)
            except ValueError:self._reply(m,addr,488,'Not Acceptable Here');return
            if self.rtp_priority:self.rtp_priority.ensure(self.rtp_socket,rtp_addr)
            self.dialog=d=dict(id=cid,tag=secrets.token_hex(8),addr=addr,rtp=rtp_addr,invite=m,ack=False,answer=b'',answer_at=now+.5,answer_delay=.5,expires=now+32,cseq=9000,pending={},control_at=now+1,last_media=now)
            self._reply(m,addr,100,'Trying')
            body=sip.sdp(self.settings.bind_ip,self.settings.rtp_port,secrets.randbits(31))
            d['answer']=self._reply(m,addr,200,'OK',body,extra=f'Contact: <sip:leitstelle@{self.settings.bind_ip}:{self.settings.sip_port}>\r\nContent-Type: application/sdp\r\nX-Notruf-Features: duplex-v09\r\nX-Notruf-Full-Duplex: {int(self.full_capable())}\r\n')
            self.phase='WARTET AUF ACK';self.detector=Dtmf();self.collector.reset();self.jitter=Jitter();self.tones.clear();self.scheduled=[];self.digits='';self.acks_sent=0;self.call_packets=0
            source_station=m.headers.get('x-notruf-station','1');self.station=2 if source_station=='2' else 1
            self.tx_seq=secrets.randbits(16);self.tx_stamp=secrets.randbits(32);self.ssrc=secrets.randbits(32);self.emit('invite',source=addr[0],rtp=rtp_addr[1],station=self.station);return
        if not d or cid!=d['id'] or addr!=d['addr']:
            if m.method!='ACK':self._reply(m,addr,481,'Call Does Not Exist')
            return
        if m.method=='ACK' and m.cseq==d['invite'].cseq:
            if not d['ack']:
                d['ack']=True;d['expires']=now+600;d['ready_at']=now+.2;self.phase='P100 START';self.emit('sip_connected')
                if d.get('cancel_requested'):self._hangup()
            return
        if m.method=='BYE':self._reply(m,addr,200,'OK');self._closed('Gegenstelle legt auf');return
        if m.method=='INFO' and m.headers.get('content-type','').lower()=='application/x-notruf-media':self._media_config(m,addr);return
        if m.method=='CANCEL':
            if m.cseq!=d['invite'].cseq:self._reply(m,addr,481,'Call Does Not Exist');return
            self._reply(m,addr,200,'OK')
            # A 2xx was already sent: it cannot be replaced with 487. Await ACK,
            # then clear the dialog with BYE (also handles CANCEL/200 races).
            if not d['ack']:d['cancel_requested']=True
            return
        if m.method!='ACK':self._reply(m,addr,501,'Not Implemented')
    def _digit(self,ch,now):
        self.digits=(self.digits+ch)[-120:];self.emit('dtmf',digit=ch)
        if self.phase=='BEENDEN':return
        if self.phase=='SPRACHE':
            # Copyright (c) 2026 Joerg Harzmann. A lost A must not strand the sender
            # while this peer already considers the same call ready for speech.
            d=self.dialog
            if not d or now>d.get('p100_repeat_until',0):return
            try:repeat=self.collector.digit(ch,now)
            except ValueError:self.collector.reset();return
            if repeat is not None and repeat.semantic_ok and repeat.raw==d.get('p100_accepted_raw'):
                self._schedule_tone('A',now+.25);self.emit('p100_repeat_ack',raw=repeat.raw)
            return
        was_empty=not self.collector.raw
        try:t=self.collector.digit(ch,now)
        except ValueError:self.collector.reset();self._schedule_tone('C',now+.25);return
        if self.collector.raw and was_empty:self.phase='P100 EMPFANG'
        if t is None:return
        self.call_packets+=1;self.telegrams.append(t);self.emit('telegram',**t.as_dict())
        mode=self.settings.mode
        if mode=='drop_call':self._hangup();return
        if not t.semantic_ok or mode=='nack_always' or (mode=='nack_once' and self.call_packets==1):
            self.phase='P100 WIEDERHOLUNG';self._schedule_tone('C',now+.25);return
        if mode=='drop_ack':self.phase='P100 OHNE QUITTUNG';return
        delay=self.settings.delay_ack if mode=='delay_ack' else .25
        self._schedule_tone('A',now+delay)
        if t.kind==1:
            self.dialog['p100_accepted_raw']=t.raw;self.dialog['p100_repeat_until']=now+20
            self.scheduled.append((now+delay+.45,'voice',None))
        self.phase='P100 QUITTIERUNG'
    def _schedule_tone(self,ch,at):self.scheduled.append((at,'tone',ch))
    def _tick(self,now):
        d=self.dialog
        if not d:return
        if now>=d['expires']:self._closed('SIP ACK-/Sitzungstimeout');return
        if not d['ack'] and now>=d['answer_at']:
            self._send(d['answer'],d['addr']);d['answer_delay']=min(4,d['answer_delay']*2);d['answer_at']=now+d['answer_delay']
        if 'close_at' in d and now>=d['close_at']:self._closed('BYE timeout');return
        for key,p in list(d['pending'].items()):
            if now>=p['next']:
                if p['tries']>=5:d['pending'].pop(key);self.emit('sip_request_timeout',method=key[1]);continue
                self._send(p['data'],d['addr']);p['tries']+=1;p['next']=now+min(2,.5*2**p['tries'])
        if d['ack'] and self.phase=='P100 START' and now>=d.get('ready_at',float('inf')):
            self.tones.queue('D');d['ready_at']=now+2.5;self.emit('p100_ready_tone')
        if self.phase=='SPRACHE' and now>=d['control_at']:self._control();d['control_at']=now+1
        if d['ack'] and now-d['last_media']>8:self._hangup();d['last_media']=now
        for event in list(self.scheduled):
            at,kind,value=event
            if now<at:continue
            self.scheduled.remove(event)
            if kind=='tone':
                self.tones.queue(value);self.emit('control_tone',digit=value)
                if value=='A':self.acks_sent+=1
            elif kind=='voice':self.phase='SPRACHE';self.emit('voice_ready');self._control()
    def _media(self,now):
        d=self.dialog
        if not d or not d['ack'] or self.phase=='BEENDEN':return
        pcm=self.jitter.pop()
        for ch in self.detector.feed(pcm):self._digit(ch,now)
        if not self.dialog:return
        full=d.get('duplex_mode')=='full' and self.full_capable()
        if self.audio and self.phase=='SPRACHE':self.audio.play(pcm if full or not self.talk else np.zeros(FRAME,dtype=np.int16))
        tone_busy=self.tones.busy
        out=self.tones.render() if tone_busy else self.audio.microphone() if self.audio and self.phase=='SPRACHE' and (full or self.talk) else np.zeros(FRAME,dtype=np.int16)
        # Drain stale microphone frames while not transmitting.
        if self.audio and ((not full and not self.talk) or self.phase!='SPRACHE'):self.audio.rx.clear()
        self.rtp_socket.sendto(rtp(out,self.tx_seq,self.tx_stamp,self.ssrc),d['rtp']);self.tx_seq=(self.tx_seq+1)&65535;self.tx_stamp=(self.tx_stamp+FRAME)&0xffffffff
    def snapshot(self):
        d=self.dialog or {}
        return dict(running=self.running,phase=self.phase,talk=self.talk,station=self.station,digits=self.digits,telegrams=len(self.telegrams),acks=self.acks_sent,rtp_lost=self.jitter.lost,rtp_late=self.jitter.late,rtp_overflow=self.jitter.overflow,rtp_resyncs=self.jitter.resyncs,rtp_discarded_backlog=self.jitter.discarded_backlog,rtp_prefill_ms=(self.jitter.prefill_frames-1)*20,audio_xruns=self.audio.xruns if self.audio else 0,duplex_mode=d.get('duplex_mode','half'),conference=d.get('conference',False),media_epoch=d.get('media_epoch',0),full_capable=self.full_capable(),rtp_priority=dict(self.rtp_priority.status) if self.rtp_priority else {},sip_priority=dict(self.sip_priority.status) if self.sip_priority else {})
    def _run(self):
        # Windows Python 3.11 monotonic() can have a 15.625-ms tick. QPC keeps
        # the 20-ms media cadence and SIP deadlines on one precise elapsed clock.
        next_audio=media_clock()
        try:
            while self.running:
                now=media_clock()
                while True:
                    try:name,args=self.commands.get_nowait()
                    except queue.Empty:break
                    if name=='stop':self.running=False;break
                    if name=='hangup':self._hangup()
                    if name=='talk':self.talk=bool(args['enabled']);self._control()
                    if name=='station' and args.get('station') in (1,2):self.station=args['station'];self._control()
                    if name=='conference' and self.dialog and self.phase=='SPRACHE':self.dialog['conference_request']='join' if args.get('enabled') else 'leave';self._control()
                if not self.running:break
                ready,_,_=select.select([self.sip_socket,self.rtp_socket],[],[],max(0,min(.01,next_audio-now)))
                for sock in ready:
                    for _ in range(32):
                        try:data,addr=sock.recvfrom(8193)
                        except BlockingIOError:break
                        if sock is self.sip_socket:self._sip(data,addr,now)
                        elif self.dialog and addr==self.dialog['rtp']:
                            self.rtp_received+=1
                            try:
                                if self.jitter.push(data):self.dialog['last_media']=now;self.rtp_accepted+=1
                            except (ValueError,IndexError):pass
                now=media_clock();self._tick(now)
                if now>=next_audio:
                    self._media(now);next_audio+=.02
                    if now-next_audio>.1:next_audio=now+.02;self.emit('scheduler_slip')
        except Exception as e:self.errors.append(str(e));self.emit('server_error',error=str(e))
        finally:
            self.running=False;self.phase='GESTOPPT';self._cleanup()
