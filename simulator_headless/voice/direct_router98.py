"""Copyright (c) 2026 Joerg Harzmann. Management-only Pi service; voice stays cabin-to-pilot end to end."""
import asyncio,base64,json,socket,time,urllib.request

class Router:
    def __init__(self,c):
        self.c=c;self.stopping=asyncio.Event();self.ipc=None;self.value=None;self.at=0;self.started=time.monotonic();self.lock=asyncio.Lock()
    def http(self,path,value=None):
        raw=None if value is None else json.dumps(value).encode()
        request=urllib.request.Request('http://'+self.c['cabin_ip']+'/api/direct/'+path,data=raw,headers={
            'Authorization':'Basic '+base64.b64encode(('elena:'+self.c['link_key']).encode()).decode(),'Content-Type':'application/json','Connection':'close'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=2) as reply:
            data=reply.read(16385)
            if len(data)>16384:raise ValueError('Cabin response exceeds bound')
            return json.loads(data)
    async def refresh(self):
        value=await asyncio.to_thread(self.http,'status')
        if value.get('role')!='FAHRKORB' or value.get('direct_voice',{}).get('architecture')!='direct_cabin':raise ValueError('Direct cabin identity required')
        self.value=value;self.at=time.monotonic();return value
    def status(self):
        fresh=self.value is not None and time.monotonic()-self.at<3
        v=self.value or {};d=v.get('direct_voice',{});m=d.get('call',{});c=v.get('configuration',{})
        call={k:0 for k in ('speaking','sip_state','media_ready','operator_connected','full_duplex')};call.update(m)
        call['mic_empty']=d.get('mic_empty',0)
        return {'architecture':'direct_cabin','version':'Pi3-Router-0.1.0','uptime_s':int(time.monotonic()-self.started),
            'ready':bool(fresh and d.get('cloud_connected') and v.get('aec_ready')),'busy':not fresh or bool(d.get('busy')),'pending':bool(d.get('pending')),
            'cloud':{'connected':bool(fresh and d.get('cloud_connected')),'phase':'Fahrkorb direkt zur Pilotzentrale' if fresh else 'Fahrkorbstatus nicht aktuell'},
            'cabin':{'online':fresh,'ip':self.c['cabin_ip'],'audio':v.get('audio_ready',False),'aec':v.get('aec_ready',False),'version':v.get('version'),'rms':v.get('mic_rms',0)},
            'call':call,'metrics':{k:d.get(k,0) for k in ('cloud_rtp_rx','cloud_rtp_tx','cloud_queue_drops','media_schedule_missed')},
            'configuration':{'cabin_ip':self.c['cabin_ip'],'duplex_mode':c.get('duplex_mode','full'),'max_call_s':c.get('max_call_s',180),'device_id':d.get('device_id',self.c['device_id']),'station_port':None},
            'device_configuration':c,'device_management':v.get('management',{}),'calls':[],'direct_diagnostics':d,
            'cabin_playback':v.get('playback_timing',{}),'status_fresh':fresh,'reference_only':False,'physical_tested':False}
    async def command(self,value):
        async with self.lock:
            await self.refresh()
            if self.status()['busy']:raise ValueError('Notruf or voice active')
            result=await asyncio.to_thread(self.http,'command',value)
            if value['action']=='reboot':return {'queued':True}
            deadline=time.monotonic()+3
            while time.monotonic()<deadline:
                await asyncio.sleep(.2);v=await self.refresh();job=v.get('management',{})
                if job.get('completed_job')==result['job']:
                    if not job.get('ok'):raise ValueError('Cabin rejected command')
                    return {'accepted':True,'requires_reboot':job.get('requires_reboot',False)}
            raise ValueError('No confirmed cabin acknowledgement')
    async def action(self,value):
        action=value.get('action')
        if action=='status':return self.status()
        if action=='network_permit':
            async with self.lock:
                await self.refresh()
                if self.status()['busy']:raise ValueError('Notruf or voice active')
                return {'allowed':True,'architecture':'direct_cabin'}
        if action=='check_call':return await self.command({'action':'check_call'})
        if action=='device_reboot':return await self.command({'action':'reboot'})
        if action=='configure':
            s=value.get('settings',{})
            if set(s)!={'cabin_ip','duplex_mode','max_call_s'} or s['cabin_ip']!=self.c['cabin_ip'] or s['duplex_mode'] not in ('full','half') or type(s['max_call_s']) is not int or not 30<=s['max_call_s']<=600:raise ValueError('Invalid direct settings')
            return await self.command({'action':'configure','settings':{k:v for k,v in s.items() if k!='cabin_ip'}})
        if action=='configure_device':
            s=value.get('settings',{})
            if not isinstance(s,dict) or not s or not set(s)<={'elena_host','elena_device_id','elena_token','p100_id','mic_gain','speaker_gain'}:raise ValueError('Invalid device settings')
            return await self.command({'action':'configure','settings':s})
        raise ValueError('Unknown action')
    async def reply(self,raw,addr):
        if len(raw)>4096:return
        try:result={'ok':True,'result':await self.action(json.loads(raw))}
        except (ValueError,TypeError,OSError,TimeoutError):result={'ok':False,'error':'Fahrkorb nicht bereit oder Notruf/Sprache aktiv'}
        try:self.ipc.sendto(json.dumps(result).encode(),addr)
        except OSError:pass
    async def poll(self):
        while not self.stopping.is_set():
            try:
                async with self.lock:await self.refresh()
            except (ValueError,OSError,TimeoutError):pass
            await asyncio.sleep(.5)
    async def run(self,path):
        owner=self;path.unlink(missing_ok=True)
        class IPC(asyncio.DatagramProtocol):
            def connection_made(self,t):owner.ipc=t
            def datagram_received(self,raw,addr):asyncio.create_task(owner.reply(raw,addr))
        await asyncio.get_running_loop().create_datagram_endpoint(IPC,local_addr=str(path),family=socket.AF_UNIX);path.chmod(0o660)
        task=asyncio.create_task(self.poll())
        try:await self.stopping.wait()
        finally:task.cancel();await asyncio.gather(task,return_exceptions=True);self.ipc.close();path.unlink(missing_ok=True)
