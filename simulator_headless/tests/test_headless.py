"""Functional acceptance tests; use Linux and build_native.py --development first."""
import base64
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from app import Fleet, Native, Transport, WebServer, atomic_config, defaults, password_hash, validate_config
from storage import Journal


class Clock:
    valid = True
    def epoch(self): return 1797346800 if self.valid else 0
    def refresh(self): pass


def wait_for(predicate, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate(): return
        time.sleep(.025)
    raise AssertionError("Timeout waiting for condition")


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password = password_hash("test-password-123456")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = defaults()
        self.config["web_password_hash"] = self.password
        for lift in self.config["lifts"]:
            lift.update(autostart=False, clock=1)
            lift['acquisition']['protocol']='direct'
        self.config_path = self.root / "config.json"
        self.fleet = None

    def create(self):
        atomic_config(self.config_path, self.config)
        self.fleet = Fleet(self.config_path, self.root / "data", HERE / "build/libelena_lifts.so", Clock())
        return self.fleet

    def tearDown(self):
        if self.fleet:
            self.fleet.close()
        self.tmp.cleanup()

    def test_sixteen_instances_and_independent_pause_stop(self):
        f = self.create()
        f.command("all", "start")
        f.native.lib.hs_step(200, 1797346800)
        f.command(0, "pause")
        before = f.native.json_call("hs_snapshot", 0)
        f.native.lib.hs_step(100, 1797346804)
        self.assertEqual(f.native.json_call("hs_snapshot", 0)["sim_ms"], before["sim_ms"])
        self.assertGreater(f.native.json_call("hs_snapshot", 1)["sim_ms"], before["sim_ms"])
        f.command(1, "stop")
        stopped = f.native.json_call("hs_snapshot", 1)
        self.assertEqual((stopped["active"], stopped["calls"], stopped["kg"]), (0, 0, 0))
        self.assertTrue(f.native.json_call("hs_snapshot", 2)["running"])

    def test_clock_gates_daily_only(self):
        self.config["lifts"][0].update(clock=0, autostart=True)
        self.config["lifts"][1].update(clock=1, autostart=True)
        f = self.create()
        f.native.lib.hs_step(180000, 0)
        daily = f.native.json_call("hs_snapshot", 0)
        continuous = f.native.json_call("hs_snapshot", 1)
        self.assertTrue(daily["clock_wait"])
        self.assertEqual(daily["trips"], 0)
        self.assertGreater(continuous["trips"], 0)

    def test_live_frames_are_current_without_generating_log_or_telemetry(self):
        f = self.create()
        f.command(0, 'start')
        before_queue, before_sequences = f.records.qsize(), list(f.sequences)
        for _ in range(50):
            f.native.lib.hs_step(1, 1797346800)
            frame = f.live(0)
        self.assertEqual(frame['state']['sim_ms'], 1000)
        self.assertEqual(f.snapshots[0]['sim_ms'], 0)
        self.assertEqual(f.records.qsize(), before_queue)
        self.assertEqual(f.sequences, before_sequences)
        f.command(0, 'pause')
        paused = f.live(0)['state']
        f.native.lib.hs_step(100, 1797346800)
        self.assertEqual(f.live(0)['state'], paused)
        with self.assertRaises(ValueError): f.live(16)
        with self.assertRaises(ValueError): f.live(-1)

    def test_live_does_not_expose_model_truth_for_physical_source(self):
        f = self.create()
        f.config['lifts'][0]['acquisition']['kind'] = 'physical'
        self.assertEqual(f.live(0), {'lift': 0, 'state': None})

    def test_paused_telemetry_and_stop_counter_epoch(self):
        self.config["lifts"][0]["mode"] = 2
        f = self.create()
        f.command(0, "start")
        old_boot = f.boots[0]
        f.command(0, "call", 4)
        f.native.lib.hs_step(400, 1797346800)
        self.assertGreater(f.native.json_call("hs_snapshot", 0)["speed_mm_s"], 0)
        f.command(0, "pause")
        records = []
        while not f.records.empty(): records.append(f.records.get_nowait())
        metrics = records[-1][3]["metrics"]
        self.assertEqual((metrics["state"], metrics["speed_mm_s"]), ("PAUSE", 0))
        f.command(0, "stop")
        self.assertNotEqual(f.boots[0], old_boot)
        self.assertEqual(f.records.get_nowait()[3]["metrics"]["state"], "GESTOPPT")

    def test_configuration_stopped_only_and_unique_device_ids(self):
        f = self.create()
        f.command(0, "start")
        with self.assertRaises(ValueError): f.configure(0, {"profile": 2})
        f.command(0, "stop")
        identity = str(uuid.uuid4())
        f.configure(0, {"profile": 2, "device_id": identity, "token": "test-token"})
        with self.assertRaises(ValueError): f.configure(1, {"device_id": identity, "token": "other-token"})
        self.assertNotIn("test-token", json.dumps(f.status()))

    def test_new_run_identity_and_old_buffer_preserved(self):
        self.config["lifts"][0].update(device_id=str(uuid.uuid4()), token="test-token")
        f = self.create()
        f.command(0, "start")
        old = f.boots[0]
        record = f.records.get_nowait()
        f.journal.store([record])
        f.command(0, "stop")
        f.command(0, "start")
        self.assertNotEqual(old, f.boots[0])
        self.assertEqual(json.loads(f.journal.heads()[0][3])["boot_id"], old)
        f.command(0, "stop")
        with self.assertRaises(ValueError): f.configure(0, {"device_id": str(uuid.uuid4())})

    def test_durable_journal_overflow_and_ack(self):
        p = self.root / "journal.sqlite3"
        j = Journal(p, max_bytes=100000, max_records=3, history_bytes=500)
        records = [("telemetry", i % 2, "device-" + str(i % 2), {"event_id": str(i), "padding": "x" * 100}) for i in range(10)]
        j.store(records)
        self.assertEqual(j.stats()["pending"], 3)
        self.assertEqual(j.stats()["dropped"], 7)
        j.close()
        j = Journal(p, max_bytes=100000, max_records=3, history_bytes=500)
        heads = j.heads()
        self.assertEqual(len(heads), 2)
        self.assertEqual({json.loads(row[3])["event_id"] for row in heads}, {"7", "8"})
        j.acknowledge(heads[0][0])
        self.assertEqual(j.stats()["pending"], 2)
        self.assertEqual(j.stats()["acknowledged"], 1)
        self.assertLessEqual(j.db.execute("select coalesce(sum(bytes),0) from history").fetchone()[0], 500)
        j.close()

    def test_power_loss_after_commit(self):
        # Abrupt process exit, without sqlite close/checkpoint, must retain committed rows.
        p = self.root / "power.sqlite3"
        code = "import sys,os;sys.path.insert(0,sys.argv[1]);from storage import Journal;j=Journal(sys.argv[2]);j.store([('telemetry',0,'device',{'event_id':'durable'})]);os._exit(0)"
        subprocess.run([sys.executable, "-c", code, str(HERE), str(p)], check=True)
        j = Journal(p)
        self.assertEqual(json.loads(j.heads()[0][3])["event_id"], "durable")
        j.close()

    def test_outbox_ids_never_reused_and_loss_counters_survive_restart(self):
        p = self.root / "ids.sqlite3"
        j = Journal(p, max_records=1)
        j.store([("telemetry", 0, "device", {"event_id": "old"})])
        old = j.heads()[0][0]
        j.acknowledge(old)
        j.store([("telemetry", 0, "device", {"event_id": "new"})])
        self.assertGreater(j.heads()[0][0], old)
        j.acknowledge(old)
        self.assertEqual(j.stats()["pending"], 1)
        j.note_ram_losses([7] + [0] * 15)
        j.close()
        j = Journal(p)
        self.assertEqual(j.stats()["ram_dropped_by_lift"][0], 7)
        j.close()

    def test_lifecycle_person_events_not_lost_before_reconfigure(self):
        f = self.create()
        f.command(0, "start")
        f.command(0, "stop")
        f.configure(0, {"profile": 2})
        events = []
        while not f.records.empty():
            kind, _, _, value = f.records.get_nowait()
            if kind == "person": events.append(value["event"])
        self.assertEqual(events, ["RUN_START", "RUN_END"])

    def test_invalid_parameters_and_https_only(self):
        c = defaults()
        c["elena_url"] = "http://example.org"
        with self.assertRaises(ValueError): validate_config(c)
        c = defaults(); c["lifts"][0]["seed"] = True
        with self.assertRaises(ValueError): validate_config(c)
        c = defaults(); c["lifts"][0]["token"] = "bad\r\nheader"
        with self.assertRaises(ValueError): validate_config(c)

    def test_authenticated_web_csrf_commands_and_export(self):
        f = self.create()
        server = WebServer(("127.0.0.1", 0), f)
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        auth = "Basic " + base64.b64encode(b"admin:test-password-123456").decode()
        def request(method, path, body=None, headers=None):
            client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            client.request(method, path, body, headers or {})
            response = client.getresponse(); result = response.status, response.read()
            client.close(); return result
        try:
            self.assertEqual(request("GET", "/api/status")[0], 401)
            self.assertEqual(request("GET", "/api/live?lift=0")[0], 401)
            self.assertEqual(request("GET", "/api/live?lift=0", headers={"Authorization": auth})[0], 200)
            self.assertEqual(request("GET", "/api/live?lift=16", headers={"Authorization": auth})[0], 400)
            self.assertEqual(request("GET", "/api/live", headers={"Authorization": auth})[0], 400)
            self.assertEqual(request("GET", "/api/status", headers={"Authorization": auth})[0], 200)
            headers = {"Authorization": auth, "Content-Type": "application/json"}
            body = json.dumps({"lift": 0, "action": "start"})
            self.assertEqual(request("POST", "/api/command", body, headers)[0], 403)
            headers["X-ELENA-UI"] = "1"
            headers["Origin"] = "http://foreign.invalid"
            self.assertEqual(request("POST", "/api/command", body, headers)[0], 403)
            del headers["Origin"]
            self.assertEqual(request("POST", "/api/command", body, headers)[0], 200)
            self.assertEqual(request("GET", "/api/export?lift=0&kind=person", headers={"Authorization": auth})[0], 200)
            self.assertEqual(request("GET", "/../config.json", headers={"Authorization": auth})[0], 404)
        finally:
            server.shutdown(); server.server_close(); worker.join()

    def test_login_change_reset_revokes_cached_credentials_and_survives_restart(self):
        f=self.create();server=WebServer(('127.0.0.1',0),f)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        def request(password,path='/api/status',value=None,csrf=True,origin=None):
            headers={'Authorization':'Basic '+base64.b64encode(('admin:'+password).encode()).decode()}
            if value is not None:
                headers['Content-Type']='application/json'
                if csrf:headers['X-ELENA-UI']='1'
            if origin:headers['Origin']=origin
            client=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            client.request('GET' if value is None else 'POST',path,None if value is None else json.dumps(value),headers)
            response=client.getresponse();code=response.status;body=response.read();client.close();return code,body
        old='test-password-123456';new='new-pass8'
        value=dict(action='set',current_password=old,password=new)
        try:
            self.assertEqual(request(old)[0],200) # Prime the authentication cache.
            self.assertEqual(request(old,'/api/account/password',value,csrf=False)[0],403)
            self.assertEqual(request(old,'/api/account/password',value,origin='http://foreign.invalid')[0],403)
            self.assertEqual(request(old,'/api/account/password',{**value,'current_password':'wrong'})[0],400)
            self.assertEqual(request(old,'/api/account/password',{**value,'password':'short'})[0],400)
            self.assertEqual(request(old,'/api/account/password',value)[0],200)
            self.assertEqual(request(old)[0],401)
            self.assertEqual(request(new)[0],200)
            stored=json.loads(self.config_path.read_text())
            self.assertEqual(stored['web_password_hash'],f.config['web_password_hash'])
            self.assertNotIn(new,self.config_path.read_text())
            reset=dict(action='reset',current_password=new,password='')
            self.assertEqual(request(old,'/api/account/password',reset)[0],401)
            self.assertEqual(request(new,'/api/account/password',reset)[0],200)
            self.assertEqual(request(new)[0],401)
            code,body=request('elena123');self.assertEqual(code,200)
            self.assertNotIn(b'web_password_hash',body)
        finally:server.shutdown();server.server_close();worker.join()
        f.close();self.fleet=Fleet(self.config_path,self.root/'data',HERE/'build/libelena_lifts.so',Clock())
        from app import password_matches
        self.assertTrue(password_matches('elena123',self.fleet.config['web_password_hash']))

    def test_password_change_disk_failure_keeps_previous_credentials(self):
        f=self.create();previous=f.config['web_password_hash']
        with patch('app.atomic_config',side_effect=OSError('disk error')):
            with self.assertRaises(OSError):f.change_web_password(dict(action='set',current_password='test-password-123456',password='new-pass8'))
        self.assertEqual(f.config['web_password_hash'],previous)
        self.assertEqual(json.loads(self.config_path.read_text())['web_password_hash'],previous)

    def test_login_cli_default_and_offline_reset(self):
        from app import password_matches
        config=self.root/'initial.json'
        subprocess.run([sys.executable,str(HERE/'app.py'),'--init-config','--config',str(config)],check=True,capture_output=True)
        self.assertTrue(password_matches('elena123',json.loads(config.read_text())['web_password_hash']))
        value=json.loads(config.read_text());value['web_password_hash']=password_hash('changed-password');atomic_config(config,value)
        subprocess.run([sys.executable,str(HERE/'app.py'),'--reset-password','--config',str(config)],check=True,capture_output=True)
        self.assertTrue(password_matches('elena123',json.loads(config.read_text())['web_password_hash']))
        for password in ['short','x'*129,'12345678\n']:
            with self.assertRaises(ValueError):password_hash(password)

    def test_live_sixteen_lifts_tls_retry_and_backend_schema(self):
        try:
            from elena.schemas import TelemetryEnvelope
            from pydantic import TypeAdapter
            TelemetryInput = TypeAdapter(TelemetryEnvelope)
        except ImportError:
            TelemetryInput = None  # Standalone Pi tests still exercise the real HTTPS path.
        cert, key = self.root / "cert.pem", self.root / "key.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key), "-out", str(cert),
                        "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        calls, accepted, dropped = [], {}, [False]
        credentials = {str(uuid.uuid4()): "test-token-%d" % i for i in range(16)}
        class Ingest(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *_): pass
            def do_GET(self):
                data=b'{"telemetry_versions":[1,2]}'
                self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                value = TelemetryInput.validate_json(raw) if TelemetryInput else None
                event_id = value.event_id if value else uuid.UUID(json.loads(raw)["event_id"])
                device = self.headers["X-ELENA-Device-Id"]
                if self.headers["Authorization"] != "Bearer " + credentials[device]:
                    self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
                self.assert_path = self.path == "/api/v1/ingest/telemetry"
                if not self.assert_path: raise ValueError("Wrong endpoint")
                calls.append((device, event_id, raw))
                accepted[(device, str(event_id))] = raw
                if not dropped[0]:
                    dropped[0] = True
                    self.close_connection = True
                    self.connection.shutdown(2)
                    return
                data = b'{"accepted":true}'
                self.send_response(200); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Ingest)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(cert, key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.config["elena_url"] = "https://localhost:%d" % server.server_port
        self.config["ca_file"] = str(cert)
        for i, (device, token) in enumerate(credentials.items()):
            self.config["lifts"][i].update(autostart=True, device_id=device, token=token)
        f = self.create()
        try:
            f.start()
            wait_for(lambda: len({device for device, _ in accepted}) == 16)
            wait_for(lambda: any(sum(1 for c in calls if str(c[1]) == key[1]) > 1 for key in accepted))
            wait_for(lambda: f.journal.stats()["acknowledged"] >= 16)
            self.assertGreater(f.journal.stats()["acknowledged"], 15)
            self.assertTrue(all(s["sim_ms"] >= 1000 for s in f.status()["lifts"] for s in [s["state"]]))
            for identity in {value[1] for value in calls}:
                self.assertEqual(len({raw for _, event, raw in calls if event == identity}), 1)
            self.assertNotIn("test-token-", json.dumps(f.status()))
            f.command("all", "stop")
            wait_for(lambda: f.records.empty() and f.journal.stats()["pending"] == 0)
        finally:
            f.close(); self.fleet = None
            server.shutdown(); server.server_close(); thread.join()

    def test_malformed_ack_retains_message(self):
        class NoAck(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"accepted":false}')
        server = ThreadingHTTPServer(("127.0.0.1", 0), NoAck)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        transport = Transport(allow_http=True)
        try:
            with self.assertRaises(ValueError): transport.send("http://127.0.0.1:%d" % server.server_port, "", "device", "token", "{}")
        finally:
            transport.close(); server.shutdown(); server.server_close(); thread.join()


if __name__ == "__main__":
    unittest.main(verbosity=2)
