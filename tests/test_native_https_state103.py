"""Copyright (c) 2026 Joerg Harzmann. State-authority, scope and durable sequence tests."""
import base64
import http.client
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest

ROOT = Path(__file__).absolute().parents[1]
spec = importlib.util.spec_from_file_location('native_https103', ROOT / 'firmware/scripts/voip_reference102/server/native_https_state103.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nonce = 'a' * 32
        self.phase = 'waiting'
        def lookup(nonce, identity):
            if nonce != self.nonce or identity not in (None, 'own-call'):
                raise LookupError('not owned')
            return 'own-call', self.phase
        self.lookup = lookup
        self.store = native.StateStore(Path(self.tmp.name) / 'checkpoint.json', lookup)
        self.counts = dict(probes=0, states=0, unauthorized=0, errors=0)
        self.server = native.BoundedServer(('127.0.0.1', 0), native.make_handler(self.store, 'reference102', 'b' * 32, self.counts))
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': .02}, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(1)
        self.tmp.cleanup()

    def request(self, body, auth=True, mime='application/json'):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=2)
        headers = {'Content-Type': mime, 'Connection': 'close'}
        if auth:
            headers['Authorization'] = 'Basic ' + base64.b64encode(('reference102:' + 'b' * 32).encode()).decode()
        connection.request('POST', '/native103/state', json.dumps(body), headers)
        response = connection.getresponse()
        self.last_headers = dict(response.getheaders())
        result = response.status, json.loads(response.read())
        connection.close()
        return result

    def test_authentication_required_even_with_known_nonce(self):
        self.assertEqual(self.request({'session': self.nonce}, False)[0], 401)
        self.assertEqual(self.last_headers.get('WWW-Authenticate'), 'Basic realm="ELENA-native103"')
        self.assertFalse(self.store.entries)

    def test_probe_never_grants_operator_permission(self):
        self.assertEqual(self.request({'probe': True}), (200, {'ready': True}))
        self.assertFalse(self.store.entries)

    def test_unknown_session_has_no_state(self):
        self.assertEqual(self.request({'session': 'c' * 32})[0], 404)
        self.assertFalse(self.store.entries)

    def test_authoritative_wait_connected_end_and_restart_sequence(self):
        status, first = self.request({'session': self.nonce})
        self.assertEqual((status, first['state'], first['sequence']), (200, 'waiting', 1))
        self.phase = 'connected'
        status, second = self.request({'session': self.nonce})
        self.assertEqual((status, second['state'], second['sequence']), (200, 'connected', 2))
        restored = native.StateStore(self.store.path, self.lookup)
        self.assertEqual(restored.state(self.nonce)['sequence'], 3)
        self.phase = 'interrupted'
        self.assertEqual(restored.state(self.nonce)['state'], 'interrupted')

    def test_invalid_shapes_are_rejected(self):
        for body in ({'session': []}, {'session': 'x'}, {'session': self.nonce, 'state': 'connected'}):
            self.assertEqual(self.request(body)[0], 400)
        self.assertEqual(self.request({'session': self.nonce}, mime='text/plain')[0], 400)

    def test_unknown_authoritative_phase_is_not_connected(self):
        self.phase = 'not-a-state'
        self.assertEqual(self.request({'session': self.nonce})[0], 404)

    def test_sequence_does_not_wrap(self):
        self.store.entries[self.nonce] = {'call_id': 'own-call', 'sequence': 4294967295}
        self.assertEqual(self.request({'session': self.nonce})[0], 503)


if __name__ == '__main__':
    unittest.main()
