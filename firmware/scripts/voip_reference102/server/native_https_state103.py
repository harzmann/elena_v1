# Copyright (c) 2026 Joerg Harzmann. Scoped HTTPS control fixture; SIP/SRTP media stays independent.
import base64
import hashlib
import hmac
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PHASES = {'identifying', 'waiting', 'connecting', 'connected', 'ended', 'interrupted'}


class StateStore:
    def __init__(self, path, lookup):
        self.path, self.lookup = Path(path), lookup
        self.entries = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.lock = threading.Lock()

    def state(self, nonce):
        if not isinstance(nonce, str) or not re.fullmatch('[0-9a-f]{32}', nonce):
            raise ValueError('Invalid session')
        with self.lock:
            previous = self.entries.get(nonce, {})
            identity, phase = self.lookup(nonce, previous.get('call_id'))
            if phase not in PHASES:
                raise LookupError('No authoritative phase')
            sequence = previous.get('sequence', 0) + 1
            if sequence > 4294967295:
                raise RuntimeError('Sequence exhausted')
            self.entries[nonce] = {'call_id': identity, 'sequence': sequence}
            tmp = self.path.with_suffix('.tmp')
            with tmp.open('w') as stream:
                os.chmod(tmp, 0o600)
                json.dump(self.entries, stream)
                stream.flush()
                os.fsync(stream.fileno())
            tmp.replace(self.path)
            return {'session': nonce, 'sequence': sequence, 'state': phase}


def pilot_lookup():
    import datetime
    import httpx
    from sqlalchemy import select
    from elena.db import factory
    from elena.models import Call
    from elena.settings import settings
    cfg = settings()
    ari = httpx.Client(base_url=cfg.ari_url + '/', auth=(cfg.ari_user, cfg.ari_password), timeout=1)

    def lookup(nonce, identity):
        with factory()() as db:
            if identity:
                rows = [db.get(Call, identity)]
            else:
                since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)
                rows = list(db.scalars(select(Call).where(Call.endpoint == 'reference102',
                            Call.kind == 'alarm', Call.ended_at.is_(None), Call.created_at >= since)))
            for call in rows:
                if call is None or call.endpoint != 'reference102' or call.kind != 'alarm':
                    continue
                if not identity:
                    response = ari.get('channels/' + call.id + '/variable',
                                       params={'variable': 'ELENA_REFERENCE_NONCE'})
                    if response.status_code != 200 or not hmac.compare_digest(response.json().get('value', ''), nonce):
                        continue
                phase = call.state if call.state in {'ended', 'interrupted'} else ('ended' if call.ended_at else call.state)
                return call.id, phase
        raise LookupError('Unknown session')
    return lookup


class BoundedServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 4

    def __init__(self, address, handler):
        self.slots = threading.BoundedSemaphore(2)
        super().__init__(address, handler)

    def process_request(self, request, address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        super().process_request(request, address)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


def make_handler(store, username, password, counters):
    expected = 'Basic ' + base64.b64encode((username + ':' + password).encode()).decode()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def setup(self):
            super().setup()
            self.connection.settimeout(2)

        def log_message(self, *args):
            pass  # Never log Authorization or session nonces.

        def reply(self, status, value):
            data = json.dumps(value, separators=(',', ':')).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            if status == 401:
                self.send_header('WWW-Authenticate', 'Basic realm="ELENA-native103"')
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            if self.path != '/native103/state':
                self.close_connection = True
                self.reply(404, {'error': 'not_found'})
                return
            authorization = self.headers.get('Authorization', '')
            if len(authorization) > 160 or not authorization.isascii() or not hmac.compare_digest(authorization, expected):
                self.close_connection = True
                counters['unauthorized'] += 1
                self.reply(401, {'error': 'unauthorized'})
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 256 or self.headers.get('Content-Type') != 'application/json':
                    raise ValueError('Request shape')
                body = json.loads(self.rfile.read(length))
                self.connection.settimeout(20)
                if body == {'probe': True}:
                    counters['probes'] += 1
                    self.reply(200, {'ready': True})
                elif isinstance(body, dict) and set(body) == {'session'}:
                    value = store.state(body['session'])
                    counters['states'] += 1
                    self.reply(200, value)
                else:
                    raise ValueError('Request schema')
            except ValueError:
                self.close_connection = True
                self.reply(400, {'error': 'invalid_request'})
            except LookupError:
                self.reply(404, {'error': 'unknown_session'})
            except Exception:
                counters['errors'] += 1
                self.close_connection = True
                self.reply(503, {'error': 'temporarily_unavailable'})
    return Handler


def main():
    base = Path(__file__).parent
    private = json.loads((base / 'http-auth.private.json').read_text())
    assert private['user'] == 'reference102' and len(private['password']) == 32
    counters = dict(probes=0, states=0, unauthorized=0, errors=0)
    store = StateStore(base / 'http-state-checkpoint.private.json', pilot_lookup())
    server = BoundedServer(('0.0.0.0', 18083), make_handler(store, private['user'], private['password'], counters))
    server.timeout = .5
    started = time.monotonic()
    while time.monotonic() - started < 21600 and not (base / 'http-state.stop').exists():
        server.handle_request()
        (base / 'http-state-report.json').write_text(json.dumps({
            'pid': os.getpid(), 'uptime_s': time.monotonic() - started, **counters}))
    server.server_close()


if __name__ == '__main__':
    main()
