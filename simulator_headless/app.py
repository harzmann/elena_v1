#!/usr/bin/env python3
"""Copyright (c) 2026 Jörg Harzmann. ELENA headless lift simulator 1.6.5.

The 20 ms plant loop never performs disk or network I/O. Independent bounded
writer and HTTPS workers preserve acquisition identity across retries/restarts.
"""
import argparse
import base64
import csv
import ctypes
from datetime import datetime, timezone
import getpass
import hashlib
import hmac
from http import HTTPStatus
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import logging
import math
import os
from pathlib import Path
import queue
import secrets
import shutil
import signal
import socket
import sqlite3
import ssl
import subprocess
import threading
import time
from urllib.parse import parse_qs, urlsplit
import uuid

from storage import Journal, compact
from acquisition import Acquisition, default_acquisition
from sniffer import Sniffer
from service_ap import configuration_status as service_ap_status, queue_request as service_ap_queue
from protocols.model import validate_acquisition, normalize, reference_values
from sample_clock import capture, age_ms as stamp_age_ms

HERE = Path(__file__).resolve().parent
VERSION = "Headless-1.6.5"
DEFAULT_WEB_PASSWORD = "elena123"
LOG = logging.getLogger("elena-headless")
COMMANDS = {"start": 0, "pause": 1, "resume": 2, "stop": 3, "call": 4, "fault": 5, "clear": 6, "arrivals": 7}


def password_hash(password):
    if not isinstance(password,str) or not 8 <= len(password) <= 128 or any(ord(c)<32 or ord(c)==127 for c in password):
        raise ValueError("Das Webpasswort benötigt 8–128 Zeichen ohne Steuerzeichen")
    salt = secrets.token_hex(16)
    value = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000).hex()
    return salt + "$" + value


def password_matches(password, encoded):
    if not isinstance(password,str) or len(password)>65536:
        return False
    try:
        salt, expected=encoded.split('$')
        actual=hashlib.pbkdf2_hmac('sha256',password.encode(),salt.encode(),120000).hex()
        return hmac.compare_digest(actual,expected)
    except (ValueError,TypeError,UnicodeError):
        return False


def defaults():
    return {"schema_version": 2, "elena_url": "", "ca_file": "", "sample_seconds": 1,
            "buffer_max_bytes": 32 * 1024**2, "buffer_max_records": 65536,
            "history_max_bytes": 16 * 1024**2, "trust_system_clock": False,
            "web_password_hash": "",
            "lifts": [{"name": "Aufzug %02d" % (i + 1), "seed": 132101 + i * 104729,
                       "mode": 3, "profile": 0, "clock": 0, "intensity": 1,
                       "autostart": True, "device_id": "", "token": "",
                       "acquisition": default_acquisition(i, ['direct','modbus_tcp','bacnet_ip','canopen_lift'][i] if i<4 else 'direct')} for i in range(16)]}


def url_check(url, allow_http=False):
    if not url:
        return
    u = urlsplit(url)
    local_http = allow_http and u.scheme == "http" and u.hostname in {"localhost", "127.0.0.1", "::1"}
    if (u.scheme != "https" and not local_http) or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in {"", "/"}:
        raise ValueError("ELENA-Adresse muss eine HTTPS-Basisadresse ohne Pfad oder Zugangsdaten sein")
    _ = u.port


def validate_config(c):
    if c.get("schema_version") == 1:
        for i,v in enumerate(c.get('lifts',[])):v.setdefault('acquisition',default_acquisition(i))
        c['schema_version']=2
    if c.get("schema_version") != 2 or len(c.get("lifts", [])) != 16:
        raise ValueError("Konfiguration benötigt Version 2 und genau 16 Aufzüge")
    url_check(c["elena_url"])
    for key, lo, hi in [("sample_seconds", 1, 60), ("buffer_max_bytes", 1024**2, 1024**3),
                        ("buffer_max_records", 256, 1000000), ("history_max_bytes", 1024**2, 1024**3)]:
        if type(c.get(key)) is not int or not lo <= c[key] <= hi:
            raise ValueError("Ungültiger Wert: " + key)
    if type(c.get("trust_system_clock")) is not bool:
        raise ValueError("Ungültige Zeitkonfiguration")
    identities = []
    for v in c["lifts"]:
        validate_acquisition(v['acquisition'])
        if not isinstance(v.get("name"), str) or not 1 <= len(v["name"]) <= 64:
            raise ValueError("Name muss 1 bis 64 Zeichen enthalten")
        for key, hi in [("mode", 3), ("profile", 2), ("clock", 1), ("intensity", 2), ("seed", 4294967295)]:
            if type(v.get(key)) is not int or not 0 <= v[key] <= hi or (key == "seed" and v[key] == 0):
                raise ValueError("Ungültige Einstellung: " + key)
        if type(v.get("autostart")) is not bool:
            raise ValueError("Ungültiger Autostart")
        if not isinstance(v.get("token"), str) or len(v["token"]) > 1024 or any(ord(x) < 33 or ord(x) > 126 for x in v["token"]):
            raise ValueError("Ungültiges Gerätetoken")
        if bool(v.get("device_id")) != bool(v["token"]):
            raise ValueError("ELENA-Geräte-ID und Token müssen gemeinsam gesetzt sein")
        if v["device_id"]:
            if str(uuid.UUID(v["device_id"])) != v["device_id"]:
                raise ValueError("Ungültige ELENA-Geräte-ID")
            identities.append(v["device_id"])
    if len(set(identities)) != len(identities):
        raise ValueError("Jeder Aufzug benötigt eine eigene ELENA-Geräte-ID")


def atomic_config(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".new")
    fd = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        out.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(temporary, path)
    if os.name == "posix":
        os.chmod(path, 0o600)
        fd = os.open(str(path.parent), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


class Native:
    def __init__(self, path):
        self.lib = ctypes.CDLL(str(Path(path).resolve()))
        for name, args in {"hs_init": [ctypes.c_uint] * 6, "hs_step": [ctypes.c_uint] * 2,
                           "hs_command": [ctypes.c_uint] * 3,
                           "hs_snapshot": [ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint],
                           "hs_event": [ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]}.items():
            getattr(self.lib, name).argtypes = args
            getattr(self.lib, name).restype = ctypes.c_int
        self.lib.hs_identity.restype = ctypes.c_char_p
        self.identity = self.lib.hs_identity().decode()
        self.buffer = ctypes.create_string_buffer(4096)

    def init(self, i, v):
        if not self.lib.hs_init(i, v["seed"], v["mode"], v["profile"], v["clock"], v["intensity"]):
            raise ValueError("Native Konfiguration abgelehnt")

    def json_call(self, name, i):
        size = getattr(self.lib, name)(i, self.buffer, len(self.buffer))
        if size < 0 or size >= len(self.buffer):
            raise RuntimeError("Native Datensatzgröße ungültig")
        return json.loads(self.buffer.value) if size else None


class TimeAuthority:
    def __init__(self, trusted=False):
        self.valid = False
        self.trusted = trusted
        self.checked = 0

    def refresh(self):
        valid = self.trusted
        if not valid:
            try:
                value = subprocess.run(["timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                                       capture_output=True, timeout=2, text=True)
                valid = value.returncode == 0 and value.stdout.strip() == "yes"
            except (OSError, subprocess.TimeoutExpired):
                valid = Path("/run/systemd/timesync/synchronized").exists()
        # A synchronized clock remains usable across a temporary NTP outage.
        self.valid = (self.valid or valid) and 1704067200 <= time.time() <= 4102444799
        self.checked = time.monotonic()

    def epoch(self):
        return int(time.time()) if self.valid else 0


class Transport:
    def __init__(self, allow_http=False):
        self.connection = None
        self.key = None
        self.v2_ready=False
        self.batch_limit = None
        self.capabilities_at = 0
        self.allow_http = allow_http

    def close(self):
        if self.connection:
            self.connection.close()
        self.connection = self.key = None
        self.v2_ready=False
        self.batch_limit = None

    def connect(self, url, ca_file):
        url_check(url, self.allow_http)
        u = urlsplit(url)
        key = (url, ca_file)
        if self.key != key:
            self.close()
            if u.scheme == "https":
                context = ssl.create_default_context(cafile=ca_file or None)
                self.connection = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=10, context=context)
            else:
                self.connection = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=10)
            self.key = key

    def send(self, url, ca_file, device, token, payload):
        self.connect(url, ca_file)
        try:
            if json.loads(payload).get('schema_version',1)==2 and not self.v2_ready:
                self.connection.request('GET','/api/v1/ingest/capabilities',headers={'Authorization':'Bearer '+token})
                capabilities=self.connection.getresponse();data=capabilities.read(65537)
                if capabilities.status!=200 or len(data)>65536 or 2 not in json.loads(data).get('telemetry_versions',[]):
                    raise ValueError('ELENA unterstützt Telemetrie V2 nicht')
                self.v2_ready=True
            self.connection.request("POST", "/api/v1/ingest/telemetry", body=payload.encode("utf-8"), headers={
                "Authorization": "Bearer " + token, "X-ELENA-Device-Id": device,
                "Content-Type": "application/json", "Accept": "application/json"})
            response = self.connection.getresponse()
            data = response.read(65537)
            if len(data) > 65536:
                raise ValueError("ELENA-Antwort zu groß")
            if response.status not in {200, 201}:
                raise ValueError("ELENA HTTP " + str(response.status))
            result = json.loads(data)
            if not isinstance(result, dict) or result.get("accepted") is not True:
                raise ValueError("Keine ELENA-Speicherbestätigung")
        except Exception:
            self.close()
            raise

    def send_batch(self, url, ca_file, device, token, rows):
        """Return only the confirmed prefix; failed/lost ACKs retain the entire batch."""
        if json.loads(rows[0][3]).get('schema_version', 1) == 1:
            self.send(url, ca_file, device, token, rows[0][3])
            return 1
        self.connect(url, ca_file)
        headers = {"Authorization": "Bearer " + token, "X-ELENA-Device-Id": device,
                   "Content-Type": "application/json", "Accept": "application/json"}
        try:
            if self.batch_limit is None or (not self.batch_limit and time.monotonic() - self.capabilities_at > 60):
                self.connection.request("GET", "/api/v1/ingest/capabilities", headers=headers)
                response = self.connection.getresponse()
                raw = response.read(65537)
                if response.status != 200 or len(raw) > 65536:
                    raise ValueError("ELENA HTTP " + str(response.status))
                capabilities = json.loads(raw)
                if 2 not in capabilities.get("telemetry_versions", []):
                    raise ValueError("ELENA unterstützt Telemetrie V2 nicht")
                self.v2_ready = True
                batch = capabilities.get("telemetry_batch", {})
                limit = batch.get("max_records", 0)
                self.batch_limit = min(64, limit) if type(limit) is int and limit > 0 else 0
                self.capabilities_at = time.monotonic()
            if not self.batch_limit:
                self.send(url, ca_file, device, token, rows[0][3])
                return 1
            selected = rows[:self.batch_limit]
            # Keep each original JSON event, including its UUID, boot and sequence.
            payload = '{"samples":[' + ','.join(row[3] for row in selected) + ']}'
            self.connection.request("POST", "/api/v1/ingest/telemetry/batch", payload.encode("utf-8"), headers)
            response = self.connection.getresponse()
            raw = response.read(65537)
            if response.status in {400, 409, 422}:
                # Atomic rejection: isolate a bad head via the existing single API.
                # Other valid records remain queued, never quarantined as a group.
                self.send(url, ca_file, device, token, rows[0][3])
                return 1
            if response.status not in {200, 201}:
                raise ValueError("ELENA HTTP " + str(response.status))
            if len(raw) > 65536:
                raise ValueError("Keine ELENA-Speicherbestätigung")
            result = json.loads(raw)
            expected = [json.loads(row[3])["event_id"] for row in selected]
            if (not isinstance(result, dict) or result.get("accepted") is not True
                    or result.get("device_id") != device or result.get("event_ids") != expected):
                raise ValueError("Keine ELENA-Speicherbestätigung für alle Ereignisse")
            return len(selected)
        except Exception:
            self.close()
            raise


class Fleet:
    def __init__(self, config_path, data_dir, library, clock=None, transport=None):
        self.config_path = Path(config_path)
        self.config = json.loads(self.config_path.read_text(encoding="utf-8"))
        validate_config(self.config)
        self.native = Native(library)
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.journal = Journal(self.data_dir / "journal.sqlite3", self.config["buffer_max_bytes"],
                               self.config["buffer_max_records"], self.config["history_max_bytes"])
        self.clock = clock or TimeAuthority(self.config["trust_system_clock"])
        # Four independent connections, one owner per lift: a slow peer does not
        # hold up the whole fleet. No concurrent requests for the same device.
        self.transports = [transport] if transport else [Transport() for _ in range(4)]
        self.sender_diagnostics = [{} for _ in self.transports]
        self.writer_diagnostics = {}
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.producer_done = threading.Event()
        self.acquisition_done = threading.Event()
        self.network_done = threading.Event()
        self.writer_done = threading.Event()
        self.confirmations = queue.Queue(maxsize=64)
        self.assignment_lock = threading.Lock()
        self.inflight = set()
        self.last_served = {}
        self.retry_after = {}
        self.acquisition = Acquisition(lambda:self.clock.valid)
        self.acquiring = [v['autostart'] for v in self.config['lifts']]
        self.observed = [None]*16
        self.records = queue.Queue(maxsize=4096)
        self.pending_lock = threading.Lock()
        self.pending_writes = {}
        self.started = time.monotonic()
        self.snapshots = [None] * 16
        self.boots = [uuid.uuid4().hex for _ in range(16)]
        self.sequences = [0] * 16
        initial_stats = self.journal.stats()
        self.ram_dropped = [initial_stats["ram_dropped_by_lift"][i] for i in range(16)]
        self.disk_dropped = [initial_stats["dropped_by_lift"][i] for i in range(16)]
        self.network = [{"status": "nicht eingerichtet", "last_ack": None, "failures": 0} for _ in range(16)]
        self.queue_error = ""
        self.fatal_error = ""
        self.lag_ms = 0
        self.max_lag_ms = 0
        self.late_ticks = 0
        self.threads = []
        for i, v in enumerate(self.config["lifts"]):
            self.native.init(i, v)
            if v["autostart"] and v['acquisition']['kind']=='simulated':
                self.native.lib.hs_command(i, 0, 0)
            self.snapshots[i] = self.native.json_call("hs_snapshot", i)

    def start(self):
        for target in [self.engine, self.writer, self.sender, self.time_worker, self.acquisition_worker]:
            thread = threading.Thread(target=self.supervise, args=(target,), name=target.__name__, daemon=True)
            self.threads.append(thread)
            thread.start()

    def supervise(self, target):
        try:
            target()
        except Exception:
            LOG.exception("Dienstteil %s ausgefallen", target.__name__)
            self.fatal_error = "Dienstteil ausgefallen: " + target.__name__
            self.stop_event.set()
        finally:
            if target == self.engine:
                self.producer_done.set()
            if target == self.acquisition_worker:
                self.acquisition_done.set()
            if target == self.writer:
                self.writer_done.set()

    def offer(self, kind, i, device, value):
        if device:
            with self.pending_lock:
                self.pending_writes[device] = self.pending_writes.get(device, 0) + 1
        try:
            self.records.put_nowait((kind, i, device, value))
        except queue.Full:
            self.ram_dropped[i] += 1
            if device:
                with self.pending_lock:
                    self.pending_writes[device] -= 1

    def sample(self, i, state):
        v = self.config["lifts"][i]
        if v['acquisition']['protocol']!='direct': return
        metrics=normalize(reference_values(state),v['acquisition'])
        metrics['counter_epoch']=self.boots[i]
        self.emit_v2(i,metrics,'online',0)

    def emit_v2(self,i,metrics,connection,age_ms,raw=None,point_ages=None,*,snapshot_stamp=None,sample_stamp=None,point_stamps=None):
        v=self.config['lifts'][i];acq=v['acquisition']
        snapshot_stamp=snapshot_stamp or capture(self.clock.valid)
        # A direct model read is one snapshot. Wire reads supply their original
        # stamps; a missing/unknown read must never acquire a fabricated date.
        if raw is None and connection=='online':sample_stamp=sample_stamp or snapshot_stamp
        dependencies={'state':['state_id','running','paused','moving'],'doors':['door_state','door_pct'],
                      'calls_up':['up'],'calls_down':['down'],'calls_car':['car']}
        def point_time(name):
            stamps=[point_stamps[k] for k in dependencies.get(name,[name]) if point_stamps and k in point_stamps]
            return min(stamps,key=lambda at:at.monotonic_ns) if stamps else None if point_stamps is not None else sample_stamp
        def point_info(name):
            at=point_time(name)
            age=stamp_age_ms(at,snapshot_stamp.monotonic_ns) if at else age_ms
            if point_ages and at is None:
                values=[point_ages[k] for k in dependencies.get(name,[name]) if k in point_ages]
                if values:age=max(values)
            return {'status':'valid' if connection=='online' and age<=acq['stale_ms'] else 'stale',
                    'method':'model' if acq['kind']=='simulated' else 'measured',
                    'observed_at':at.utc if at and self.clock.valid else None,'age_ms':age}
        metrics=dict(metrics)
        if acq['kind']=='simulated' and metrics.get('state') in {'GESTOPPT','PAUSE'}:
            metrics.update(speed_mm_s=0,moving=False)
        if self.sequences[i] >= 4294967295:
            self.boots[i], self.sequences[i] = uuid.uuid4().hex, 0
        self.sequences[i] += 1
        value = {"schema_version": 2, "event_id": str(uuid.uuid4()), "boot_id": self.boots[i], "sequence": self.sequences[i],
                 "measured_at": snapshot_stamp.utc if self.clock.valid else None,
                 "source": {'direct':'simulator','modbus_tcp':'modbus','bacnet_ip':'bacnet','canopen_lift':'canopen_lift'}[acq['protocol']],
                 "quality": 'simulated' if acq['kind']=='simulated' else 'measured', "metrics":dict(metrics),
                 "acquisition":{'protocol':acq['protocol'],'origin':acq['kind'],'profile':acq['profile'],'revision':acq['revision'],'connection':connection},
                 "points":{key:point_info(key) for key in metrics if key not in {'counter_bits','counter_epoch','trips_resolution'}}}
        value["metrics"].update(counter_bits=acq.get('counter_bits',32), log_dropped=self.ram_dropped[i] + self.disk_dropped[i], firmware=VERSION)
        if acq['kind']=='physical':
            for name in {'state','doors','calls_up','calls_down','calls_car'} & value['points'].keys():
                value['points'][name]['method']='derived'
        if raw is not None:
            for name in ['floor','target','position_mm','speed_mm_s','door_pct','load_pct','trips','fault','direction','moving']:
                if name not in metrics:
                    value['points'][name]={**point_info(name),'status':'invalid' if name in raw and not (name=='floor' and raw[name]<0) else 'unknown'}
        self.offer("telemetry", i, v["device_id"], value)

    def collect_events(self, i):
        while True:
            event = self.native.json_call("hs_event", i)
            if not event:
                break
            event["boot_id"] = self.boots[i]
            self.offer("person", i, "", event)

    def advance(self, periodic=False):
        """Called under lock: one physical tick, then snapshot only on transition/period."""
        changed = self.native.lib.hs_step(1, self.clock.epoch())
        for i in range(16):
            if changed & (1 << i) or periodic:
                state = self.native.json_call("hs_snapshot", i)
                self.snapshots[i] = state
                self.acquisition.publish(i,state,self.boots[i])
                if state["running"] or changed & (1 << i):
                    self.sample(i, state)
            self.collect_events(i)

    def acquisition_worker(self):
        configured={};last_sent={};signatures={}
        try:
            while not self.stop_event.is_set():
                # Configuration updates replace the whole tree; these snapshots are
                # immutable. Avoid serializing 16 profiles twenty times per second.
                with self.lock:settings=[v['acquisition'] for v in self.config['lifts']]
                for i,c in enumerate(settings):
                    signature=c
                    if configured.get(i)!=signature:
                        self.acquisition.configure(i,c);configured[i]=signature;signatures.pop(i,None)
                    if c['protocol']=='direct' or not self.acquiring[i]:continue
                    observation=self.acquisition.poll(i)
                    with self.lock:
                        if self.stop_event.is_set():break
                        if self.config['lifts'][i]['acquisition']!=signature:continue
                        if not self.acquiring[i]:continue
                        self.observed[i]=observation
                        key=[observation['metrics'],observation['connection']];now=time.monotonic()
                        if key!=signatures.get(i) or now-last_sent.get(i,0)>=self.config['sample_seconds']:
                            self.emit_v2(i,observation['metrics'],observation['connection'],observation['age_ms'],observation['raw'],observation.get('point_ages'),
                                         **{key:observation[key] for key in ('snapshot_stamp','sample_stamp','point_stamps')})
                            signatures[i]=key;last_sent[i]=now
                self.stop_event.wait(.05)
        finally:self.acquisition.close()

    def engine(self):
        deadline = time.monotonic()
        next_sample = deadline
        while not self.stop_event.is_set():
            now = time.monotonic()
            self.lag_ms = max(0, (now - deadline) * 1000)
            self.max_lag_ms = max(self.max_lag_ms, self.lag_ms)
            if now - deadline > .1:
                self.late_ticks += int((now - deadline) / .02)
                # Bound catch-up; network/clock jumps never create arrival bursts.
                deadline = now
            periodic = now >= next_sample
            with self.lock:
                self.advance(periodic)
                interval = self.config["sample_seconds"]
            if periodic:
                next_sample = now + interval
            deadline += .02
            self.stop_event.wait(max(0, deadline - time.monotonic()))

    def writer(self):
        while not (self.stop_event.is_set() and self.producer_done.is_set() and self.acquisition_done.is_set() and self.network_done.is_set()) or not self.records.empty() or not self.confirmations.empty():
            records = []
            try:
                records.append(self.records.get(timeout=.25))
                until = time.monotonic() + .2
                while len(records) < 64:
                    remaining = max(0, until - time.monotonic())
                    records.append(self.records.get(timeout=0 if self.stop_event.is_set() else remaining))
                    if time.monotonic() >= until:
                        break
            except queue.Empty:
                pass
            confirmations = []
            while len(confirmations) < 64:
                try:
                    confirmations.append(self.confirmations.get_nowait())
                except queue.Empty:
                    break
            if not records and not confirmations:
                continue
            try:
                started = time.monotonic()
                self.writer_diagnostics.update(phase="Schreiben", records=len(records), since=time.time())
                self.journal.store(records, [row_id for receipt in confirmations for row_id in receipt['ids']])
                for receipt in confirmations:
                    receipt['ok'] = True
                    receipt['done'].set()
                self.writer_diagnostics.update(phase="wartet", store_ms=round((time.monotonic()-started)*1000, 1))
                self.journal.note_ram_losses(list(self.ram_dropped))
                self.journal.checkpoint()
                self.disk_dropped = self.journal.drop_counts()
                self.queue_error = ""
            except (OSError, sqlite3.Error):
                for _, i, _, _ in records:
                    self.ram_dropped[i] += 1
                self.queue_error = "Lokaler Speicherfehler; Datensaetze verloren" if records else "Lokaler Speicherfehler; Quittierung bleibt gepuffert"
                LOG.error("Journal-Schreibfehler; %s Datensätze nicht gespeichert", len(records))
                self.stop_event.wait(1)
            finally:
                for receipt in confirmations:
                    receipt['done'].set()
                with self.pending_lock:
                    for _, _, device, _ in records:
                        if device:
                            self.pending_writes[device] -= 1

    def sender(self):
        workers = [threading.Thread(target=self.send_group, args=(n, transport),
                                    name="https-%d" % n, daemon=True)
                   for n, transport in enumerate(self.transports)]
        try:
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
        finally:
            self.network_done.set()

    def send_group(self, group, transport):
        try:
            self.send_group_loop(group, transport)
        except Exception:
            LOG.exception("HTTPS-Gruppe ausgefallen")
            self.fatal_error = "HTTPS-Gruppe ausgefallen"
            self.stop_event.set()
        finally:
            transport.close()

    def send_group_loop(self, group, transport):
        diagnostic = self.sender_diagnostics[group]
        while not self.stop_event.is_set():
            with self.lock:
                config = self.config
            if not config["elena_url"]:
                self.stop_event.wait(1)
                continue
            self.yield_to_writer(diagnostic)
            if self.stop_event.is_set():
                break
            diagnostic.update(phase="Puffer lesen", since=time.time())
            heads = self.journal.heads([v['device_id'] for v in config['lifts']])
            now = time.monotonic()
            with self.assignment_lock:
                available = [row for row in heads if row[2] not in self.inflight
                             and self.retry_after.get(row[2], 0) <= now]
                if available:
                    row_id, i, device, _ = min(available, key=lambda row: (self.last_served.get(row[2], 0), row[0]))
                    self.inflight.add(device)
                    self.last_served[device] = now
                else:
                    device = None
            if device is None:
                diagnostic.update(phase="wartet", since=time.time())
                self.stop_event.wait(.1)
                continue
            try:
                v = config['lifts'][i]
                if device != v['device_id'] or not v['token']:
                    raise ValueError('Pufferzuordnung prüfen')
                diagnostic.update(phase="Paket lesen", lift=i, since=time.time())
                started = time.monotonic()
                rows = self.journal.batch(device)
                diagnostic['read_ms'] = round((time.monotonic() - started) * 1000, 1)
                if not rows:
                    continue
                diagnostic.update(phase="HTTPS", since=time.time())
                started = time.monotonic()
                confirmed = transport.send_batch(config['elena_url'], config['ca_file'], device, v['token'], rows)
                diagnostic.update(send_ms=round((time.monotonic()-started)*1000, 1), records=confirmed)
                # Only the durable writer mutates the normal outbox. Its FULL
                # transaction merges confirmations with new events; one receipt
                # releases this device after the local commit, never before.
                receipt = {'ids': [row[0] for row in rows[:confirmed]], 'done': threading.Event(), 'ok': False}
                diagnostic.update(phase="Bestätigung speichern", since=time.time())
                started = time.monotonic()
                self.confirmations.put(receipt)
                while not receipt['done'].wait(.1):
                    if self.writer_done.is_set():
                        raise RuntimeError('Journal-Schreiber beendet')
                if not receipt['ok']:
                    raise OSError('Lokale Quittierung nicht gespeichert')
                diagnostic['commit_ms'] = round((time.monotonic()-started)*1000, 1)
                self.network[i] = {'status': 'verbunden', 'last_ack': time.time(), 'failures': 0}
                with self.assignment_lock:
                    self.retry_after.pop(device, None)
            except Exception as error:
                failures = self.network[i]['failures'] + 1
                detail = str(error) if isinstance(error, ValueError) and str(error).startswith(('ELENA HTTP', 'Keine ELENA', 'ELENA unterstützt')) else 'Verbindung/TLS fehlgeschlagen'
                self.network[i].update(status=detail, failures=failures)
                if detail in {'ELENA HTTP 400', 'ELENA HTTP 409', 'ELENA HTTP 422'}:
                    if self.journal.reject(row_id, detail):
                        self.network[i]['status'] = 'Datensatz zur Prüfung zurückgestellt'
                with self.assignment_lock:
                    self.retry_after[device] = time.monotonic() + min(60, 2 ** min(failures - 1, 6))
            finally:
                with self.assignment_lock:
                    self.inflight.discard(device)

    def yield_to_writer(self, diagnostic):
        # A recovered network must not monopolize SQLite/SD while fresh events
        # accumulate in RAM. Confirmed UUIDs may safely wait before local deletion.
        if self.records.qsize() > 128:
            diagnostic.update(phase="Schreibpuffer leeren", since=time.time())
        while self.records.qsize() > 128 and not self.stop_event.is_set():
            self.stop_event.wait(.1)

    def time_worker(self):
        while not self.stop_event.is_set():
            self.clock.refresh()
            self.stop_event.wait(30)

    def status(self):
        stats = self.journal.stats()
        with self.lock:
            lifts = []
            for i, v in enumerate(self.config["lifts"]):
                public = {key: value for key, value in v.items() if key != "token"}
                public["token_set"] = bool(v["token"])
                lifts.append({"id": i, "config": public, "state": self.snapshots[i], "network": dict(self.network[i]),
                              "observed":{key:value for key,value in self.observed[i].items() if key not in {'snapshot_stamp','sample_stamp','point_stamps'}} if self.observed[i] else None, "acquiring":self.acquiring[i],
                              "pending": stats["by_lift"].get(i, 0), "ram_dropped": self.ram_dropped[i],
                              "rejected":stats['rejected_by_lift'].get(i,0),
                              "buffer_dropped": stats["dropped_by_lift"][i]})
                if v['acquisition']['kind']=='physical':
                    observed=self.observed[i] or {}; m=observed.get('metrics',{})
                    lifts[-1]['state']={'mode':v['mode'],'completed':0,'clock_wait':False,
                        **{key:None for key in ['load_pct','trips','speed_mm_s','position_mm','direction','door_pct','fault']},
                        **m,'floor':m.get('floor'),'target':m.get('target'),
                        'state':m.get('state','DATEN UNBEKANNT') if observed.get('connection')=='online' else 'DATEN VERALTET',
                        'running':self.acquiring[i],'paused':False}
            return {"version": VERSION, "uptime_s": time.monotonic() - self.started, "clock_valid": self.clock.valid,
                    "elena_url": self.config["elena_url"], "sample_seconds": self.config["sample_seconds"],
                    "buffer": stats, "writer_pending": self.records.qsize(), "ack_pending": self.confirmations.qsize(), "storage_error": self.fatal_error or self.queue_error,
                    "disk_free_bytes": shutil.disk_usage(self.data_dir).free,
                    "timing": {"lag_ms": self.lag_ms, "max_lag_ms": self.max_lag_ms, "missed_ticks": self.late_ticks}, "lifts": lifts}

    def live(self, i):
        """Read one current model frame; never sample, publish or enqueue telemetry."""
        if type(i) is not int or not 0 <= i < 16:
            raise ValueError("Ungültiger Aufzug")
        with self.lock:
            # Physical acquisition must never fall back to simulator truth.
            if self.config['lifts'][i]['acquisition']['kind'] != 'simulated':
                return {'lift': i, 'state': None}
            return {'lift': i, 'boot': self.boots[i],
                    'state': self.native.json_call('hs_snapshot', i)}

    def command(self, i, action, argument=0):
        if action not in COMMANDS or (i != "all" and (type(i) is not int or not 0 <= i < 16)) or type(argument) is not int:
            raise ValueError("Ungültiger Befehl")
        if not 0 <= argument <= 10:
            raise ValueError("Ungültiges Befehlsargument")
        with self.lock:
            targets = list(range(16)) if i == "all" else [i]
            if action not in {'start','resume','pause','stop'} and any(self.config['lifts'][n]['acquisition']['kind']=='physical' for n in targets):
                raise ValueError('Keine Steuerbefehle an reale Anlagen')
            if action == "call" and (argument > 4 or any(self.config["lifts"][n]["mode"] != 2 for n in targets)):
                raise ValueError("Kabinentasten nur im manuellen Modus")
            if action == "fault" and argument > 9:
                raise ValueError("Ungültiger Fehler")
            for n in targets:
                if self.config['lifts'][n]['acquisition']['kind']=='physical':
                    if action not in {'start','resume','pause','stop'}:raise ValueError('Keine Steuerbefehle an reale Anlagen')
                    self.acquiring[n]=action in {'start','resume'}
                    if not self.acquiring[n]:
                        observation=dict(self.observed[n] or {'metrics':{},'age_ms':4294967295,'raw':{}})
                        observation.update(connection='offline',error='Erfassung angehalten')
                        self.observed[n]=observation
                        self.emit_v2(n,observation['metrics'],'offline',observation['age_ms'],observation['raw'],observation.get('point_ages'),
                                     snapshot_stamp=capture(self.clock.valid),sample_stamp=observation.get('sample_stamp'),point_stamps=observation.get('point_stamps'))
                    continue
                if action in {'start','resume'}:self.acquiring[n]=True
                state = self.native.json_call("hs_snapshot", n)
                if action == "start" and not state["running"]:
                    # New trip counter epoch; pending old-run records retain their old identity.
                    self.boots[n], self.sequences[n] = uuid.uuid4().hex, 0
                if not self.native.lib.hs_command(n, COMMANDS[action], argument):
                    raise ValueError("Befehl in diesem Modus nicht möglich")
                if action == "stop" and state["running"]:
                    self.collect_events(n)  # RUN_END belongs to the old passenger run.
                    self.boots[n], self.sequences[n] = uuid.uuid4().hex, 0
                self.snapshots[n] = self.native.json_call("hs_snapshot", n)
                self.sample(n, self.snapshots[n])
                self.collect_events(n)

    def configure(self, i, patch):
        if type(i) is not int or not 0 <= i < 16 or not isinstance(patch, dict):
            raise ValueError("Ungültiger Aufzug")
        allowed = set(defaults()["lifts"][0])
        if set(patch) - allowed:
            raise ValueError("Unbekannte Einstellung")
        with self.lock:
            if self.native.json_call("hs_snapshot", i)["running"] or (self.config['lifts'][i]['acquisition']['kind']=='physical' and self.acquiring[i]):
                raise ValueError("Einstellungen nur bei gestoppter Simulation ändern")
            updated = json.loads(json.dumps(self.config))
            updated["lifts"][i].update(patch)
            validate_config(updated)
            old_device = self.config["lifts"][i]["device_id"]
            with self.pending_lock:
                outstanding = self.pending_writes.get(old_device, 0)
            if updated["lifts"][i]["device_id"] != old_device and (self.journal.pending(i) or outstanding):
                raise ValueError("Geräte-ID erst nach vollständiger Pufferübertragung ändern")
            atomic_config(self.config_path, updated)
            self.config = updated
            self.native.init(i, updated["lifts"][i])
            self.acquiring[i]=False
            self.observed[i]=None
            self.boots[i], self.sequences[i] = uuid.uuid4().hex, 0
            self.snapshots[i] = self.native.json_call("hs_snapshot", i)
            self.network[i] = {"status": "wartet auf Übertragung" if updated["lifts"][i]["token"] else "nicht eingerichtet", "last_ack": None, "failures": 0}

    def configure_server(self, patch):
        if not isinstance(patch, dict) or set(patch) - {"elena_url", "sample_seconds"}:
            raise ValueError("Ungültige Servereinstellung")
        with self.lock:
            updated = json.loads(json.dumps(self.config))
            updated.update(patch)
            validate_config(updated)
            with self.pending_lock:
                outstanding = sum(self.pending_writes.values())
            stats=self.journal.stats()
            if updated["elena_url"] != self.config["elena_url"] and (stats["pending"] or stats['rejected'] or outstanding):
                raise ValueError("Serveradresse erst bei leerem Puffer ändern")
            atomic_config(self.config_path, updated)
            self.config = updated

    def change_web_password(self, value):
        if set(value) != {'action','current_password','password'} or value['action'] not in {'set','reset'}:
            raise ValueError('Ungültige Passwortanfrage')
        with self.lock:
            previous=self.config['web_password_hash']
        if not password_matches(value['current_password'],previous):
            raise ValueError('Aktuelles Login-Passwort ist falsch')
        password=DEFAULT_WEB_PASSWORD if value['action']=='reset' else value['password']
        encoded=password_hash(password) # Hash outside the plant lock on the slow Pi.
        with self.lock:
            if self.config['web_password_hash']!=previous:
                raise ValueError('Login wurde inzwischen geändert; bitte neu anmelden')
            updated={**self.config,'web_password_hash':encoded}
            atomic_config(self.config_path,updated)
            self.config=updated

    def close(self):
        self.stop_event.set()
        # Engine first, then drain writer, then wait for bounded network operation.
        for thread in self.threads:
            thread.join(timeout=60)
            if thread.is_alive():
                raise RuntimeError("Dienstteil beendet sich nicht: " + thread.name)
        self.journal.close()


class WebServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, fleet):
        self.fleet = fleet
        self.sniffer = Sniffer(fleet.data_dir)
        self.clients = threading.BoundedSemaphore(12)
        self.auth_cache = set()
        super().__init__(address, Handler)

    def server_close(self):
        self.sniffer.close()
        super().server_close()

    def process_request(self, request, client_address):
        if not self.clients.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.clients.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.clients.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "ELENA-Headless/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, fmt, *args):
        # No request bodies, authorization headers or secrets in diagnostics.
        LOG.debug("Web %s", args[1] if len(args) > 1 else "request")

    def authenticated(self):
        header = self.headers.get("Authorization", "")
        encoded = self.server.fleet.config["web_password_hash"]
        fingerprint = (hashlib.sha256(header.encode()).digest(), encoded)
        if fingerprint in self.server.auth_cache:
            return True
        try:
            if not header.startswith("Basic "):
                return False
            user, password = base64.b64decode(header[6:], validate=True).decode().split(":", 1)
            accepted = user == "admin" and password_matches(password, encoded)
            if accepted:
                if len(self.server.auth_cache) > 64:
                    self.server.auth_cache.clear()
                self.server.auth_cache.add(fingerprint)
            return accepted
        except (ValueError, UnicodeError):
            return False

    def reply(self, status, value, mime="application/json; charset=utf-8", extra=None):
        data = (compact(value).encode() if mime.startswith("application/json") else value)
        self.send_response(status)
        for key, val in {"Content-Type": mime, "Content-Length": str(len(data)), "Cache-Control": "no-store",
                         "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                         "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'", **(extra or {})}.items():
            self.send_header(key, val)
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        if self.authenticated():
            return True
        self.reply(401, {"error": "Anmeldung erforderlich"}, extra={"WWW-Authenticate": 'Basic realm="ELENA Simulator", charset="UTF-8"'})
        return False

    def do_GET(self):
        if not self.authorized():
            return
        path = urlsplit(self.path)
        try:
            if path.path == '/api/sniffer/ports':
                self.reply(200, {'ports': self.server.sniffer.enumerator()})
            elif path.path == '/api/sniffer/status':
                self.reply(200, self.server.sniffer.status(max(0,int(parse_qs(path.query).get('after',['0'])[0]))))
            elif path.path == '/api/sniffer/recordings':
                self.reply(200, {'recordings':self.server.sniffer.recordings()})
            elif path.path == '/api/sniffer/frames':
                args = parse_qs(path.query)
                self.reply(200, {'frames':self.server.sniffer.recorded(args['session'][0],max(0,int(args.get('after',['0'])[0])))})
            elif path.path == '/api/sniffer/export':
                args = parse_qs(path.query)
                session = args['session'][0]
                if len(session)!=32 or any(c not in '0123456789abcdef' for c in session):
                    raise ValueError('Ungültige Aufnahme')
                tsv = args.get('format',['csv'])[0]=='tsv'
                self.send_response(200)
                self.send_header('Content-Type','text/tab-separated-values; charset=utf-8' if tsv else 'text/csv; charset=utf-8')
                self.send_header('Content-Disposition','attachment; filename="Sniffer-'+session+('.tsv' if tsv else '.csv')+'"')
                self.send_header('Cache-Control','no-store')
                self.end_headers()
                for chunk in self.server.sniffer.export(session,tsv):
                    self.wfile.write(chunk)
            elif path.path == '/api/service-ap/status':
                self.reply(200, service_ap_status(self.server.fleet.data_dir))
            elif path.path == "/api/status":
                self.reply(200, self.server.fleet.status())
            elif path.path == "/api/live":
                self.reply(200, self.server.fleet.live(int(parse_qs(path.query)['lift'][0])))
            elif path.path == "/api/transport":
                self.reply(200, {"groups": [dict(group) for group in self.server.fleet.sender_diagnostics],
                                 "writer": dict(self.server.fleet.writer_diagnostics),
                                 "checkpoint": dict(self.server.fleet.journal.checkpoint_diagnostics)})
            elif path.path == "/api/export":
                args = parse_qs(path.query)
                lift, kind = int(args["lift"][0]), args["kind"][0]
                if not 0 <= lift < 16 or kind not in {"person", "telemetry"}:
                    raise ValueError("Ungültiger Export")
                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="Aufzug-%02d-%s.csv"' % (lift + 1, kind))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                fields = ["stored_at", "boot_id", "run", "sequence", "sim_ms", "event", "person", "origin", "target", "floor", "direction", "weight_kg", "onboard", "load_kg", "wait_ms", "ride_ms"] if kind == "person" else ["stored_at", "event_id", "boot_id", "sequence", "measured_at", "state", "floor", "target", "position_mm", "speed_mm_s", "door_pct", "load_pct", "trips", "fault", "log_dropped"]
                for_header = io.StringIO()
                writer = csv.DictWriter(for_header, fields, extrasaction="ignore")
                writer.writeheader()
                self.wfile.write(for_header.getvalue().encode("utf-8-sig"))
                for created, value in self.server.fleet.journal.export(lift, kind):
                    row = dict(value)
                    row.update(value.get("metrics", {}))
                    row["stored_at"] = datetime.fromtimestamp(created, timezone.utc).isoformat()
                    stream = io.StringIO()
                    csv.DictWriter(stream, fields, extrasaction="ignore").writerow(row)
                    self.wfile.write(stream.getvalue().encode())
            elif path.path in {"/", "/app.js", "/style.css"}:
                name = "index.html" if path.path == "/" else path.path[1:]
                mime = {"index.html": "text/html; charset=utf-8", "app.js": "text/javascript; charset=utf-8", "style.css": "text/css; charset=utf-8"}[name]
                self.reply(200, (HERE / "web" / name).read_bytes(), mime)
            else:
                self.reply(404, {"error": "Nicht gefunden"})
        except (ValueError, KeyError, TypeError):
            self.reply(400, {"error": "Ungültige Anfrage"})
        except (BrokenPipeError, ConnectionResetError, socket.timeout):
            return
        except (OSError, sqlite3.Error):
            self.reply(503, {'error':'Sniffer-Speicher oder Schnittstelle nicht verfügbar'})

    def do_POST(self):
        if not self.authorized():
            return
        if self.headers.get("X-ELENA-UI") != "1":
            self.reply(403, {"error": "Anfragekennung fehlt"})
            return
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            self.reply(403, {"error": "Fremder Ursprung"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16384 or self.headers.get_content_type() != "application/json":
                raise ValueError("JSON-Anfrage mit höchstens 16 KiB erforderlich")
            value = json.loads(self.rfile.read(length))
            if not isinstance(value, dict):
                raise ValueError("JSON-Objekt erforderlich")
            fleet = self.server.fleet
            if self.path == '/api/service-ap/config':
                identifier=service_ap_queue(value,fleet.data_dir)
                self.reply(202,{'ok':True,'id':identifier});return
            elif self.path == '/api/account/password':
                fleet.change_web_password(value)
                self.server.auth_cache.clear()
            elif self.path == '/api/sniffer/start':
                self.server.sniffer.start(value)
            elif self.path == '/api/sniffer/stop':
                self.server.sniffer.stop()
            elif self.path == '/api/sniffer/delete':
                self.server.sniffer.delete(value['session'])
            elif self.path == "/api/command":
                fleet.command(value["lift"], value["action"], value.get("argument", 0))
            elif self.path == "/api/config/lift":
                fleet.configure(value["lift"], value["settings"])
            elif self.path == "/api/config/server":
                fleet.configure_server(value)
            elif self.path == '/api/retry-rejected':
                n=value.get('lift')
                if type(n) is not int or not 0<=n<16:raise ValueError('Ungültiger Aufzug')
                fleet.journal.retry_rejected(n)
            else:
                self.reply(404, {"error": "Nicht gefunden"})
                return
            self.reply(200, {"ok": True})
        except (ValueError, KeyError, TypeError) as error:
            self.reply(400, {"error": str(error)[:200]})
        except (OSError, sqlite3.Error):
            self.reply(503, {"error": "Speicher oder serielle Schnittstelle nicht verfügbar; Berechtigungen prüfen"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("/var/lib/elena-simulator/config.json"))
    parser.add_argument("--data", type=Path, default=Path("/var/lib/elena-simulator"))
    parser.add_argument("--library", type=Path, default=HERE / "build/libelena_lifts.so")
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    account=parser.add_mutually_exclusive_group()
    account.add_argument("--init-config", action="store_true")
    account.add_argument("--set-password", action="store_true")
    account.add_argument("--reset-password", action="store_true", help="Weblogin auf admin / elena123 zurücksetzen")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    os.umask(0o077)
    if args.init_config:
        if args.config.exists():
            raise SystemExit("Konfiguration existiert bereits; keine Änderung")
        config = defaults()
        password = DEFAULT_WEB_PASSWORD
        config["web_password_hash"] = password_hash(password)
        atomic_config(args.config, config)
        print("Webbenutzer: admin\nStandard-Webpasswort: " + password)
        return
    if args.set_password or args.reset_password:
        config = json.loads(args.config.read_text())
        config["web_password_hash"] = password_hash(DEFAULT_WEB_PASSWORD if args.reset_password else getpass.getpass("Neues Webpasswort: "))
        atomic_config(args.config, config)
        print("Passwort geändert; Dienst neu starten.")
        return
    # Installed release must match its complete manifest and loaded native identity.
    manifest = HERE / "release-manifest.json"
    if manifest.exists():
        from verify_release import verify, native_record, sha
        expected = verify(HERE)["identity"]
        if native_record(args.library) != expected:
            raise SystemExit("Native Bibliothek gehört nicht zum installierten Release")
        receipt = json.loads((HERE / "build/build-receipt.json").read_text())
        if receipt["identity"] != expected or receipt["native_sha256"] != sha(args.library):
            raise SystemExit("Native Bibliothek entspricht nicht der geprüften Installation")
    fleet = Fleet(args.config, args.data, args.library)
    if not fleet.config["web_password_hash"]:
        raise SystemExit("Zuerst --init-config oder --set-password ausführen")
    server = WebServer((args.bind, args.port), fleet)
    server.timeout = .5
    for sig in [signal.SIGTERM, signal.SIGINT]:
        signal.signal(sig, lambda *_: fleet.stop_event.set())
    fleet.start()
    LOG.info("16 Simulatoren gestartet; Web %s:%s", args.bind, args.port)
    try:
        while not fleet.stop_event.is_set():
            server.handle_request()
    finally:
        server.server_close()
        fleet.close()
    if fleet.fatal_error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
