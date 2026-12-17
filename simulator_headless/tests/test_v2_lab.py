"""Copyright (c) 2026 Jörg Harzmann. V2 compatibility and mixed-source acceptance."""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import socket
import sys
import tempfile
import time
import threading
import unittest
import uuid

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from app import Fleet,Transport,defaults,validate_config,atomic_config
from protocols.model import normalize,reference_mapping
from storage import Journal


class Clock:
    valid=True
    def epoch(self):return 1797346800
    def refresh(self):pass


def wait_for(predicate,timeout=8):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        if predicate():return
        time.sleep(.025)
    raise AssertionError('Condition not reached')


class V2LabTests(unittest.TestCase):
    def test_v2_requires_server_capability_but_old_v1_can_still_send(self):
        posts=[]
        class OldServer(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                self.send_response(200);self.end_headers();self.wfile.write(b'{"telemetry_versions":[1]}')
            def do_POST(self):
                posts.append(self.rfile.read(int(self.headers['Content-Length'])))
                self.send_response(200);self.end_headers();self.wfile.write(b'{"accepted":true}')
        server=ThreadingHTTPServer(('127.0.0.1',0),OldServer)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();transport=Transport(allow_http=True)
        try:
            url='http://127.0.0.1:%d'%server.server_port
            with self.assertRaisesRegex(ValueError,'V2'):transport.send(url,'','device','token','{"schema_version":2}')
            self.assertEqual(posts,[])
            transport.send(url,'','device','token','{"schema_version":1}')
            self.assertEqual(posts,[b'{"schema_version":1}'])
        finally:transport.close();server.shutdown();server.server_close();worker.join()

    def test_v1_config_migrates_without_changing_lift_identity_or_mode(self):
        c=defaults();c['schema_version']=1
        for i,v in enumerate(c['lifts']):v.pop('acquisition');v['mode']=i%4
        before=[(v['name'],v['mode'],v['seed']) for v in c['lifts']]
        validate_config(c)
        self.assertEqual(c['schema_version'],2)
        self.assertEqual(before,[(v['name'],v['mode'],v['seed']) for v in c['lifts']])
        self.assertTrue(all(v['acquisition']['protocol']=='direct' for v in c['lifts']))

    def test_quarantine_survives_restart_and_retries_original_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'queue.sqlite3';j=Journal(path)
            value={'schema_version':1,'event_id':'original','metrics':{'state':'ÜBERLAST'}}
            j.store([('telemetry',2,'device',value)])
            row=j.heads()[0];self.assertTrue(j.reject(row[0],'ELENA HTTP 422'));j.close()
            j=Journal(path)
            try:
                self.assertEqual(j.stats()['rejected'],1);self.assertEqual(j.stats()['pending'],0)
                self.assertEqual(j.pending(2),1)
                j.retry_rejected(2)
                self.assertEqual(j.heads()[0][3],row[3]);self.assertEqual(j.stats()['rejected'],0)
                self.assertEqual(j.stats()['acknowledged'],0)
            finally:j.close()

    def test_basement_mapping_and_unknown_source_floors(self):
        self.assertEqual(normalize({'floor':-2,'target':3},{'floors':{'-2':0,'3':5}}),{'floor':0,'target':5})
        self.assertNotIn('floor',normalize({'floor':8},{'floors':{'0':0}}))

    def test_sixteen_mixed_lifts_use_wire_data_and_schema_v2(self):
        try:
            from pydantic import TypeAdapter
            from elena.schemas import TelemetryEnvelope
            adapter=TypeAdapter(TelemetryEnvelope)
        except ImportError:adapter=None
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);c=defaults();holders=[]
            try:
                for i,v in enumerate(c['lifts']):
                    v.update(clock=1,device_id=str(uuid.uuid4()),token='local-test-token')
                    protocol=['direct','modbus_tcp','bacnet_ip'][i%3];v['acquisition']['protocol']=protocol
                    if protocol!='direct':
                        sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM if protocol=='bacnet_ip' else socket.SOCK_STREAM)
                        sock.bind(('127.0.0.1',0));holders.append(sock);v['acquisition']['port']=sock.getsockname()[1]
                for sock in holders:sock.close()
                atomic_config(root/'config.json',c)
                fleet=Fleet(root/'config.json',root/'data',HERE/'build/libelena_lifts.so',Clock())
                try:
                    fleet.start()
                    fleet.command(0,'pause')
                    wait_for(lambda:all(i%3==0 or fleet.observed[i] and fleet.observed[i]['connection']=='online' for i in range(16)))
                    wait_for(lambda:len(fleet.journal.heads())==16)
                    for _,i,device,payload in fleet.journal.heads():
                        if adapter:adapter.validate_json(payload)
                        item=json.loads(payload)
                        self.assertEqual(item['schema_version'],2);self.assertEqual(item['acquisition']['origin'],'simulated')
                        self.assertEqual(item['acquisition']['protocol'],c['lifts'][i]['acquisition']['protocol'])
                        self.assertEqual(item['quality'],'simulated')
                    self.assertTrue(fleet.observed[1]['frames']);self.assertTrue(fleet.observed[2]['frames'])
                    fleet.acquisition.entries[1]['config']['test_fault']='invalid'
                    wait_for(lambda:'door_pct' in fleet.observed[1]['raw'] and fleet.observed[1]['raw']['door_pct']>100)
                    self.assertNotIn('door_pct',fleet.observed[1]['metrics'])
                finally:fleet.close()
            finally:
                for sock in holders:sock.close()

    def test_physical_monitor_never_runs_plant_and_stop_invalidates_observation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);c=defaults()
            for v in c['lifts']:v.update(autostart=False);v['acquisition']['protocol']='direct'
            c['lifts'][0]['acquisition'].update(kind='physical',protocol='modbus_tcp',port=1,mapping={'floor':{'address':5,'type':'u16'}})
            atomic_config(root/'config.json',c)
            fleet=Fleet(root/'config.json',root/'data',HERE/'build/libelena_lifts.so',Clock())
            try:
                fleet.observed[0]={'metrics':{'load_pct':57,'floor':4},'connection':'online'}
                fleet.configure(0,{'acquisition':c['lifts'][0]['acquisition']})
                self.assertIsNone(fleet.observed[0])
                self.assertIsNone(fleet.status()['lifts'][0]['state']['load_pct'])
                fleet.command(0,'start');self.assertFalse(fleet.native.json_call('hs_snapshot',0)['running'])
                with self.assertRaises(ValueError):fleet.command('all','fault',1)
                self.assertFalse(fleet.native.json_call('hs_snapshot',1)['fault'])
                fleet.command(0,'stop')
                self.assertEqual(fleet.status()['lifts'][0]['observed']['connection'],'offline')
                self.assertIsNone(fleet.status()['lifts'][0]['state']['floor'])
            finally:fleet.close()
