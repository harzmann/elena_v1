"""Copyright (c) 2026 Jörg Harzmann. Independent observer acceptance checks."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'tools/headless_soak/observer.py'
spec = importlib.util.spec_from_file_location('soak_observer', SOURCE)
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)


class Tests(unittest.TestCase):
    def test_linux_process_name_with_spaces_and_parentheses(self):
        fields = ['S'] + ['0'] * 25
        for i, value in [(11, '1234'), (12, '567'), (19, '9999')]:
            fields[i] = value
        self.assertEqual(observer.process_stat('123 (python (worker) task) ' + ' '.join(fields)),
                         {'user_ticks': 1234, 'system_ticks': 567, 'start_ticks': 9999})

    def test_projection_excludes_passwords_tokens_and_trace_data(self):
        status = {key: 0 for key in ['version', 'uptime_s', 'clock_valid', 'sample_seconds',
            'buffer', 'writer_pending', 'ack_pending', 'storage_error', 'disk_free_bytes', 'timing']}
        status.update(elena_url='https://example.test', password='private-password', lifts=[{
            'id': 0, 'config': {'token': 'private-token'}, 'state': {'running': True, 'paused': False},
            'observed': {'connection': 'online', 'age_ms': 1, 'frames': ['private-frame']},
            **{key: 0 for key in ['ram_dropped', 'buffer_dropped', 'rejected', 'pending', 'network']}}])
        result = observer.public_sample(status, {})
        self.assertEqual(result['active_lifts'], 1)
        data = json.dumps(result)
        self.assertNotIn('private-password', data)
        self.assertNotIn('private-token', data)
        self.assertNotIn('private-frame', data)

    def test_deadline_is_original_and_tail_survives_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); now = [86500.0]
            config = {'web_user': 'admin', 'web_password': 'secret', 'baseline': {'original': True},
                'metadata': {'start_epoch': 0, 'window_end_epoch': 86400, 'collection_end_epoch': 86621}}
            instance = observer.Observer(config, root/'state', root/'runtime', clock=lambda: now[0],
                sleep=lambda delay: now.__setitem__(0, now[0]+delay))
            instance.state.mkdir(); path = instance.state/'samples-pi.jsonl'
            path.write_text('{"crash_tail":', encoding='utf-8')
            def sample():
                return {'at': now[0], 'sample_duration_ms': 0, 'error_type': 'OSError'}
            instance.sample = sample
            instance.run()
            lines = path.read_text(encoding='utf-8').splitlines()
            self.assertEqual(lines[0], '{"crash_tail":')
            self.assertEqual(len([json.loads(line) for line in lines[1:]]), 3)
            self.assertEqual(json.loads((instance.state/'metadata.json').read_text())['start_epoch'], 0)
            self.assertEqual(json.loads((instance.state/'completion.json').read_text())['state'], 'complete')
            # A second launch after the deadline never starts another 24-hour test.
            before = path.read_bytes()
            completion = (instance.state/'completion.json').read_bytes()
            instance.run(); self.assertEqual(path.read_bytes(), before)
            self.assertEqual((instance.state/'completion.json').read_bytes(), completion)

    def test_shortened_window_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = {'web_user': 'admin', 'web_password': 'secret', 'baseline': {},
                'metadata': {'start_epoch': 0, 'window_end_epoch': 10, 'collection_end_epoch': 20}}
            instance = observer.Observer(config, Path(tmp)/'state', Path(tmp)/'runtime')
            with self.assertRaises(ValueError):
                instance.run()
            self.assertFalse(instance.state.exists())

    def test_api_control_routes_are_rejected_before_connection(self):
        for route in ['/api/command', '/api/config/server', 'https://other.invalid']:
            with self.assertRaises(ValueError):
                observer.api_get(route, 'unused')


if __name__ == '__main__':
    unittest.main()
