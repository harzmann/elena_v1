"""Copyright (c) 2026 Jörg Harzmann. Replay, fairness and exact ACK acceptance."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import ssl
import subprocess
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import Transport, Fleet, defaults, atomic_config
from storage import Journal


class BatchTests(unittest.TestCase):
    def test_compressed_replay_preserves_exact_utf8_json_and_legacy_rows(self):
        from storage import compact, stored_payload, wire_payload
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'journal.db'; j = Journal(path)
            value = {'event_id':'new','name':'Türöffnung – Großstraße','points':{'detail':'x'*4000}}
            original = compact(value)
            j.store([('telemetry',0,'device',value)])
            encoded = j.db.execute('SELECT payload FROM outbox').fetchone()[0]
            self.assertIsInstance(encoded, bytes)
            self.assertLess(len(encoded), len(original.encode('utf-8'))/4)
            self.assertEqual(wire_payload(encoded).encode('utf-8'), original.encode('utf-8'))
            legacy = compact({'event_id':'legacy','name':'Älterer Eintrag'})
            with j.db:
                j.db.execute('INSERT INTO outbox(lift,device,created,payload,bytes) VALUES(0,?,0,?,?)',('device',legacy,len(legacy.encode('utf-8'))))
            ids = [r[0] for r in j.batch('device')]
            self.assertEqual(j.stats()['bytes'],len(original.encode('utf-8'))+len(legacy.encode('utf-8')))
            j.close(); j = Journal(path)
            self.assertEqual([r[3] for r in j.batch('device')],[original,legacy])
            self.assertEqual(list(j.export(0,'telemetry'))[0][1],value)
            j.acknowledge_many(ids); self.assertEqual(j.stats()['pending'],0);j.close()

    def test_compressed_rejection_and_retry_keep_identity_and_logical_capacity(self):
        with tempfile.TemporaryDirectory() as tmp:
            j=Journal(Path(tmp)/'journal.db')
            value={'event_id':'replay','padding':'x'*5000}
            j.store([('telemetry',0,'device',value)])
            self.assertTrue(j.reject(j.heads()[0][0],'test'))
            self.assertEqual(j.stats()['rejected'],1)
            j.retry_rejected(0)
            self.assertEqual(json.loads(j.batch('device')[0][3]),value)
            self.assertEqual(j.stats()['rejected'],0);j.close()

    def test_checkpoint_reuses_wal_after_reader_without_losing_committed_rows(self):
        import sqlite3, os
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'journal.db';j=Journal(path)
            j.store([('telemetry',0,'device',{'event_id':'before'})])
            reader=sqlite3.connect(path);reader.execute('BEGIN')
            reader.execute('SELECT count(*) FROM outbox').fetchone()
            records=[('telemetry',i%16,str(i%16),{'event_id':str(i),'random':os.urandom(12000).hex()}) for i in range(200)]
            j.store(records)
            until=time.monotonic()+8
            while time.monotonic()<until and not j.checkpoint_diagnostics.get('busy'):time.sleep(.02)
            self.assertEqual(j.checkpoint_diagnostics.get('busy'),1)
            self.assertEqual(j.stats()['pending'],201)
            reader.rollback();reader.close()
            until=time.monotonic()+8
            while time.monotonic()<until and Path(str(path)+'-wal').stat().st_size:time.sleep(.02)
            self.assertEqual(Path(str(path)+'-wal').stat().st_size,0)
            self.assertEqual(j.stats()['pending'],201)
            self.assertEqual({json.loads(r[3])['event_id'] for d in ['device']+list(map(str,range(16))) for r in j.batch(d, max_bytes=16*1024**2)}, {'before'}|set(map(str,range(200))))
            self.assertEqual(j.db.execute('PRAGMA synchronous').fetchone()[0],2)
            j.close();j=Journal(path);self.assertEqual(j.stats()['pending'],201);j.close()

    def test_confirmation_and_new_event_share_capacity_and_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'journal.db'
            journal = Journal(path, max_records=1)
            journal.store([('telemetry',0,'device',{'event_id':'old'})])
            old = journal.heads()[0][0]
            journal.store([('telemetry',0,'device',{'event_id':'new'})], [old])
            self.assertEqual((journal.stats()['pending'], journal.stats()['acknowledged'], journal.stats()['dropped']), (1,1,0))
            journal.close(); journal = Journal(path)
            self.assertEqual(json.loads(journal.heads()[0][3])['event_id'],'new')
            self.assertEqual(journal.stats()['acknowledged'],1)
            journal.close()

    def test_shutdown_keeps_writer_for_late_server_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            fleet = object.__new__(Fleet)
            fleet.journal = Journal(Path(tmp)/'journal.db')
            fleet.journal.store([('telemetry',0,'device',{'event_id':'committed-on-server'})])
            row_id = fleet.journal.heads()[0][0]
            import queue
            fleet.records, fleet.confirmations = queue.Queue(), queue.Queue()
            fleet.stop_event, fleet.producer_done, fleet.acquisition_done = threading.Event(), threading.Event(), threading.Event()
            for event in [fleet.stop_event,fleet.producer_done,fleet.acquisition_done]:event.set()
            fleet.network_done = threading.Event()
            fleet.writer_diagnostics, fleet.pending_writes = {}, {}
            fleet.pending_lock = threading.Lock()
            fleet.ram_dropped, fleet.disk_dropped = [0]*16,[0]*16
            worker = threading.Thread(target=fleet.writer);worker.start()
            try:
                # The producer has stopped, but an HTTP request can still finish.
                receipt={'ids':[row_id],'done':threading.Event(),'ok':False}
                fleet.confirmations.put(receipt)
                self.assertTrue(receipt['done'].wait(3))
                self.assertTrue(receipt['ok'])
                self.assertEqual(fleet.journal.stats()['pending'],0)
                self.assertTrue(worker.is_alive())
            finally:
                fleet.network_done.set();worker.join(3)
                self.assertFalse(worker.is_alive());fleet.journal.close()

    @unittest.skipUnless(sys.platform == 'linux', 'native Linux burst acceptance')
    def test_sixteen_device_burst_prioritizes_durable_writer(self):
        class Clock:
            valid = True
            def epoch(self): return 1797346800
            def refresh(self): pass
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); cert, key = root/'cert.pem', root/'key.pem'
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),
                '-out',str(cert),'-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost'],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            received, queue_depths, device_order = set(), [], []
            class Ingest(BaseHTTPRequestHandler):
                protocol_version = 'HTTP/1.1'
                def log_message(self, *_): pass
                def reply(self, value):
                    raw = json.dumps(value).encode()
                    self.send_response(200);self.send_header('Content-Length',str(len(raw)))
                    self.end_headers();self.wfile.write(raw)
                def do_GET(self):
                    self.reply({'telemetry_versions':[1,2],'telemetry_batch':{'max_records':64}})
                def do_POST(self):
                    samples = json.loads(self.rfile.read(int(self.headers['Content-Length'])))['samples']
                    queue_depths.append(fleet.records.qsize())
                    device_order.append(self.headers['X-ELENA-Device-Id'])
                    received.update(row['event_id'] for row in samples)
                    self.reply({'accepted':True,'device_id':self.headers['X-ELENA-Device-Id'],
                                'event_ids':[row['event_id'] for row in samples]})
            server = ThreadingHTTPServer(('127.0.0.1',0),Ingest)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            config=defaults();config.update(elena_url='https://localhost:%d'%server.server_port,ca_file=str(cert))
            for lift in config['lifts']:
                lift.update(autostart=False,clock=1,device_id=str(uuid.uuid4()),token='local-burst-test-token')
                lift['acquisition']['protocol']='direct'
            atomic_config(root/'config.json',config)
            fleet=Fleet(root/'config.json',root/'data',Path(__file__).resolve().parents[1]/'build/libelena_lifts.so',Clock())
            try:
                for i, count in enumerate([256] + [52]*3 + [51]*12):
                    for _ in range(count):fleet.sample(i,fleet.snapshots[i])
                expected={row[3]['event_id'] for row in fleet.records.queue}
                original=fleet.journal.store
                def slow_store(records, acknowledged=()):
                    time.sleep(.05);original(records, acknowledged)
                fleet.journal.store=slow_store
                fleet.start();until=time.monotonic()+15
                while time.monotonic()<until and fleet.journal.stats()['acknowledged']<1024:time.sleep(.02)
                self.assertEqual(len(set(device_order[:16])),16)
                self.assertEqual(received,expected)
                self.assertEqual(fleet.journal.stats()['acknowledged'],1024)
                self.assertEqual(fleet.journal.stats()['dropped'],0)
                self.assertEqual(sum(fleet.ram_dropped),0)
                self.assertTrue(queue_depths and max(queue_depths)<=128)
            finally:
                fleet.close();server.shutdown();server.server_close();thread.join()

    def test_status_reads_only_committed_rows_without_waiting_for_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = Journal(Path(tmp) / 'journal.db')
            held, release = threading.Event(), threading.Event()
            def writer():
                with journal.lock, journal.db:
                    journal.db.execute("INSERT INTO outbox(lift,device,created,payload,bytes) VALUES(0,'device',0,'{}',2)")
                    held.set()
                    release.wait(5)
            worker = threading.Thread(target=writer); worker.start()
            try:
                self.assertTrue(held.wait(2))
                # UI must see a consistent committed snapshot, not wait for this
                # writer's mutex or expose its uncommitted counter changes.
                self.assertEqual(journal.stats()['pending'], 0)
                self.assertEqual(journal.heads(['device']), [])
                self.assertEqual(journal.batch('device'), [])
            finally:
                release.set(); worker.join()
            self.assertEqual(journal.stats()['pending'], 1)
            self.assertEqual(len(journal.batch('device')), 1)
            journal.close()

    def test_fair_bounded_prefix_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'journal.db'
            j = Journal(path)
            records = [('telemetry', lift, str(lift), {'event_id': str(lift) + '-' + str(n)})
                       for n in range(70) for lift in range(16)]
            j.store(records)
            for _, _, device, _ in j.heads():
                rows = j.batch(device)
                self.assertEqual(len(rows), 64)
                self.assertTrue(all(row[2] == device for row in rows))
                j.acknowledge_many([row[0] for row in rows])
            self.assertEqual(j.stats()['pending'], 96)
            self.assertEqual(j.stats()['dropped'], 0)
            j.close()
            j = Journal(path)
            self.assertEqual(len(j.batch('0', max_bytes=1)), 1)
            self.assertEqual(json.loads(j.batch('0')[0][3])['event_id'], '0-64')
            j.close()

    def test_exact_ack_lost_reply_and_poison_isolation(self):
        mode, received = ['valid'], []
        class Ingest(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def log_message(self, *_): pass
            def reply(self, value, status=200):
                raw = json.dumps(value).encode()
                self.send_response(status)
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers(); self.wfile.write(raw)
            def do_GET(self):
                self.reply({'telemetry_versions': [1, 2], 'telemetry_batch': {'max_records': 64}})
            def do_POST(self):
                value = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                received.append(value)
                if self.path.endswith('/batch'):
                    ids = [row['event_id'] for row in value['samples']]
                    if mode[0] == 'lost':
                        self.close_connection = True
                        self.connection.shutdown(2)
                        return
                    if mode[0] == 'poison':
                        return self.reply({}, 422)
                    if mode[0] == 'partial': ids.pop()
                    if mode[0] == 'reordered': ids.reverse()
                    self.reply({'accepted': True, 'device_id': 'device', 'event_ids': ids})
                else:
                    self.reply({'accepted': True})
        server = ThreadingHTTPServer(('127.0.0.1', 0), Ingest)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        transport = Transport(allow_http=True)
        rows = [(i, 0, 'device', json.dumps({'schema_version': 2, 'event_id': str(i)})) for i in range(64)]
        url = 'http://127.0.0.1:%s' % server.server_port
        try:
            for value in ['partial', 'reordered', 'lost']:
                mode[0] = value
                with self.assertRaises((ValueError, OSError, __import__("http.client", fromlist=["RemoteDisconnected"]).RemoteDisconnected)):
                    transport.send_batch(url, '', 'device', 'token', rows)
            mode[0] = 'valid'
            self.assertEqual(transport.send_batch(url, '', 'device', 'token', rows), 64)
            # Lost ACK retry preserves every original event byte/value.
            self.assertEqual(received[-1], received[-2])
            mode[0] = 'poison'
            self.assertEqual(transport.send_batch(url, '', 'device', 'token', rows), 1)
            self.assertEqual(received[-1], json.loads(rows[0][3]))
        finally:
            transport.close(); server.shutdown(); server.server_close(); thread.join()
