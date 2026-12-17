"""Copyright (c) 2026 Jörg Harzmann. Independent wire endpoints and acquisition.

Adapters only receive wire values. Simulator truth is available to endpoint
providers and diagnostics, never as a fallback for a failed acquisition.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json
import threading
import time
import zlib
from protocols import modbus,bacnet,canopen
from protocols.model import reference_values,reference_mapping,normalize,validate_acquisition
from sample_clock import capture, age_ms


def default_acquisition(i=0,protocol='direct'):
    return {'kind':'simulated','protocol':protocol,'host':'127.0.0.1','port':15020+i if protocol=='modbus_tcp' else 47820+i,
            'unit':1,'device_instance':10001+i,'can_interface':'vcan'+str(i),'node':1,'can_mode':'sdo',
            'profile':'elena-reference-1','revision':'1','mapping':{},'floors':{},'poll_ms':500,'stale_ms':3000,
            'counter_bits':32,'trips_resolution':1,'test_fault':'none'}


class Acquisition:
    def __init__(self,clock_valid=lambda:True):
        self.lock=threading.RLock();self.truth={};self.frozen={};self.entries={};self.pool=ThreadPoolExecutor(max_workers=4,thread_name_prefix='lift-acquire')
        self.capture=lambda:capture(clock_valid())
    def publish(self,i,state,epoch):
        with self.lock:self.truth[i]=reference_values(state,zlib.crc32(epoch.encode())&65535)
    def provider(self,i):
        with self.lock:
            e=self.entries.get(i)
            if not e:return None
            fault=e['config'].get('test_fault','none')
            if fault=='offline':return None
            value=dict(self.truth.get(i,{}))
            if fault=='frozen':
                self.frozen.setdefault(i,value);value=dict(self.frozen[i])
            else:self.frozen.pop(i,None)
            if fault=='invalid':value['door_pct']=6553.5
            return value
    def configure(self,i,c):
        validate_acquisition(c)
        self.remove(i)
        e={'config':json.loads(json.dumps(c)),'server':None,'thread':None,'client':None,'future':None,'at':0,'result':None,'error':'','last_good':0,'invalid':False}
        with self.lock:self.entries[i]=e
        p=c['protocol']
        if p=='direct':return
        e['client']={'modbus_tcp':modbus.Client,'bacnet_ip':bacnet.Client,'canopen_lift':canopen.Client}[p]()
        e['client'].capture=self.capture
        if c['kind']=='physical':return
        try:
            provider=lambda *_:self.provider(i)
            if p=='modbus_tcp':server=modbus.Server(('127.0.0.1',c['port']),provider)
            elif p=='bacnet_ip':server=bacnet.Server(('127.0.0.1',c['port']),provider,c['device_instance'])
            else:server=canopen.Server(c['can_interface'],provider,c['node'])
            e['server']=server
            e['thread']=threading.Thread(target=server.serve_forever,name='emulator-%d'%i,daemon=True);e['thread'].start()
        except OSError:e['error']='Emulator-Schnittstelle nicht verfügbar'
    def poll(self,i):
        e=self.entries[i];c=e['config'];now=time.monotonic()
        if c['protocol']=='direct':return None
        if e['future'] and e['future'].done():
            try:
                values,stamps,completed=e['future'].result();e['result']=normalize(values,c);e['raw']=values;e['last_good']=completed.monotonic_ns/1e9;e['error']=''
                e['point_stamps']=stamps;e['last_good_stamp']=completed
            except Exception:e['error']='Erfassung fehlgeschlagen'
            e['future']=None
        if e['future'] is None and now-e['at']>=c['poll_ms']/1000:
            mapping=c.get('mapping') or reference_mapping(c['protocol'])
            connection=dict(c)
            if c['kind']=='simulated':connection['host']='127.0.0.1'
            e['future']=self.pool.submit(self.read,e['client'],connection,mapping);e['at']=now
        return self.observation(i)
    def read(self,client,connection,mapping):
        values=client.read(connection,mapping)
        return values,dict(client.sample_stamps),self.capture()
    def observation(self,i):
        e=self.entries[i];c=e['config'];snapshot=self.capture();age=age_ms(e.get('last_good_stamp'),snapshot.monotonic_ns)
        status='online' if e['last_good'] and age<=c['stale_ms'] else 'stale' if e['last_good'] else 'offline'
        return {'metrics':dict(e['result'] or {}),'connection':status,'age_ms':age,
                'raw':dict(e.get('raw',{})),
                'point_ages':{name:age_ms(at,snapshot.monotonic_ns) for name,at in e.get('point_stamps',{}).items()},
                'snapshot_stamp':snapshot,'sample_stamp':e.get('last_good_stamp'),'point_stamps':dict(e.get('point_stamps',{})),
                'frames':list(getattr(e['client'],'trace',[])),
                'error':e['error'],'profile':c['profile'],'revision':c['revision'],'protocol':c['protocol'],'origin':c['kind']}
    def remove(self,i):
        with self.lock:e=self.entries.get(i)
        if not e:return
        if e['future']:
            try:e['future'].result(timeout=12)
            except Exception:pass
        if e['server']:
            e['server'].shutdown()
            if e['thread']:e['thread'].join(timeout=2)
            e['server'].server_close()
        if e['client']:e['client'].close()
        with self.lock:self.entries.pop(i,None)
    def close(self):
        for i in list(self.entries):self.remove(i)
        self.pool.shutdown(wait=True,cancel_futures=True)
