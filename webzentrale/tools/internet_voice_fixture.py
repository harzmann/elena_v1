"""Disposable outbound-only device fixture running the real firmware C++ core."""
import asyncio, ctypes, json, os, ssl, struct, time
from pathlib import Path
import numpy as np
import websockets
from notruf_simulator import dsp


def native():
    c=ctypes.CDLL('/fixture/core.so');p=ctypes.c_void_p;u=ctypes.c_uint;s=ctypes.c_char_p;i=ctypes.c_int
    for name,args,result in [('core_new',[],p),('core_delete',[p],None),('core_config',[p,s,s,u,u,u],None),('core_config_seed',[p,s,s,u,u,u,u],None),('core_standard',[p,i],None),('core_callback_ready',[p],i),('core_station',[p,i],None),('core_dial',[p,u],i),('core_tick',[p,u],None),('core_sip_pop',[p,s,i],i),('core_sip_rx',[p,s,u],None),('core_sip_state',[p],i),('core_remote_rtp',[p],i),('core_p100_begin',[p,i,s,u,i,i],i),('core_p100_state',[p],i),('core_audio_rx',[p,p,i,u],None),('core_rtp_out',[p,p,u,u],i),('core_hangup',[p,u],None)]:
        fn=getattr(c,name);fn.argtypes=args;fn.restype=result
    return c


async def main():
    slot=int(os.environ['SLOT']);result={'slot':slot,'success':False,'calls':[]}
    cfg=json.loads(Path('/results/devices.json').read_text())[slot-1]
    tls=ssl.create_default_context(cafile='/fixture/ca.crt')
    c=native();h=c.core_new();out=ctypes.create_string_buffer(8193);packet=ctypes.create_string_buffer(172)
    started=time.monotonic();now=lambda:int((time.monotonic()-started)*1000)
    try:
        async with websockets.connect('wss://edge/api/v1/ingest/voice',ssl=tls,subprotocols=['elena-voice-v1'],additional_headers={'Authorization':'Bearer '+cfg['token'],'X-ELENA-Device-Id':cfg['id']},max_size=9000,max_queue=8) as ws:
            hello=json.loads(await ws.recv());assert hello['device_id']==cfg['id']
            c.core_config_seed(h,hello['local_ip'].encode(),hello['peer_ip'].encode(),hello['sip_port'],5060,hello['rtp_port'],int.from_bytes(os.urandom(4),'little') or 1);c.core_standard(h,1);c.core_station(h,1)
            queue=asyncio.Queue()
            async def reader():
                async for frame in ws:await queue.put(frame)
            task=asyncio.create_task(reader())
            async def flush():
                c.core_tick(h,now())
                while True:
                    n=c.core_sip_pop(h,out,len(out))
                    if n<=0:break
                    await ws.send(b'\1'+struct.pack('!H',5060)+out.raw[:n])
            async def receive():
                packets=0;voice=0
                while not queue.empty():
                    frame=queue.get_nowait()
                    if frame[0]==1:c.core_sip_rx(h,frame[3:],now())
                    elif frame[0]==2:
                        pt,seq,stamp,ssrc,payload=dsp.parse_rtp(frame[3:])
                        if pt==8 and len(payload)==160:
                            pcm=dsp.decode_alaw(payload);packets+=1
                            if np.sqrt(np.mean(pcm.astype(float)**2))>1000:voice+=1
                            c.core_audio_rx(h,pcm.ctypes.data,len(pcm),now())
                return packets,voice
            for kind in (1,2,3):
                assert c.core_dial(h,now());begun=False;due=time.monotonic();seq=stamp=rx=voice=0;ack=False;voice_at=None;deadline=time.monotonic()+25
                while time.monotonic()<deadline:
                    await flush();n,v=await receive();rx+=n
                    if voice_at is not None:voice+=v
                    state=c.core_sip_state(h)
                    if state==2 and not begun:
                        assert c.core_p100_begin(h,kind,(cfg['p100']+('200' if kind==2 else '')).encode(),now(),0,0);begun=True
                    if begun and time.monotonic()>=due:
                        due=time.monotonic()+.02;phase=c.core_p100_state(h)
                        if phase in (4,5):ack=True
                        if kind==1 and phase==4:
                            if voice_at is None:voice_at=time.monotonic()
                            samples=np.rint(5000*np.sin((np.arange(160)+stamp)*2*np.pi*440/8000)).astype(np.int16);raw=dsp.rtp(samples,seq,stamp,12345)
                        else:
                            n=c.core_rtp_out(h,packet,seq,stamp);raw=packet.raw[:n]
                        await ws.send(b'\2'+struct.pack('!H',c.core_remote_rtp(h))+raw);seq=(seq+1)&65535;stamp+=160
                        if phase==6:raise RuntimeError('P100 failed')
                        if (kind!=1 and ack) or (voice_at and time.monotonic()-voice_at>4):
                            c.core_hangup(h,now());await flush();break
                    await asyncio.sleep(.002)
                assert ack,(kind,c.core_p100_state(h),rx)
                if kind==1:assert voice>20,voice
                until=time.monotonic()+4
                while time.monotonic()<until and c.core_sip_state(h)!=0:await flush();await receive();await asyncio.sleep(.01)
                assert c.core_sip_state(h)==0
                result['calls'].append({'type':kind,'acknowledged':ack,'rtp_received':rx,'voice_frames':voice})
                await ws.send(bytes(3));await asyncio.sleep(.5)
            Path(f'/results/ready-{slot}.json').write_text(json.dumps({'ready_for_callback':True}))
            callback=False;rx=0;deadline=time.monotonic()+30;due=0;seq=stamp=0;connected_at=None
            while time.monotonic()<deadline:
                await flush();n,v=await receive();rx+=n
                if c.core_callback_ready(h):callback=True;connected_at=time.monotonic()
                if callback and c.core_sip_state(h)==2 and time.monotonic()>=due:
                    due=time.monotonic()+.02;samples=np.rint(5000*np.sin((np.arange(160)+stamp)*2*np.pi*440/8000)).astype(np.int16)
                    await ws.send(b'\2'+struct.pack('!H',c.core_remote_rtp(h))+dsp.rtp(samples,seq,stamp,12345));seq=(seq+1)&65535;stamp+=160
                    if time.monotonic()-connected_at>2:c.core_hangup(h,now());await flush();break
                await asyncio.sleep(.002)
            result['callback']={'answered':callback,'rtp_received':rx};assert callback and rx>20,result
            task.cancel();await asyncio.gather(task,return_exceptions=True)
            result['success']=True
    except Exception as error:
        import traceback
        result['error']=repr(error);result['traceback']=traceback.format_exc()
    finally:
        c.core_delete(h);Path(f'/results/device-{slot}.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
    if not result['success']:raise SystemExit(1)


asyncio.run(main())
