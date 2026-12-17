"""Copyright (c) 2026 Jörg Harzmann. Serial capture and service AP acceptance."""
import base64
import http.client
import json
from pathlib import Path
import queue
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sniffer import Sniffer, validate
from service_ap import profile_text, PROFILE_ID, ap_capability
from app import WebServer, password_hash


def config():
    return dict(channels=[dict(device='COM91',alias='Richtung A',baud=9600,bits=8,parity='N',stop=1),
                          dict(device='COM92',alias='Richtung B',baud=19200,bits=7,parity='E',stop=2)],
                gap_ms=2,record=True,reconnect=False,retries=1,retry_seconds=1)


def wait(predicate):
    until=time.monotonic()+4
    while time.monotonic()<until:
        if predicate():return
        time.sleep(.01)
    raise AssertionError('Timeout')


class Port:
    def __init__(self):self.queue=queue.Queue();self.closed=False;self.writes=[]
    @property
    def in_waiting(self):return 1
    def read(self,count):
        try:value=self.queue.get(timeout=.01)
        except queue.Empty:return b''
        if isinstance(value,Exception):raise value
        return value
    def close(self):self.closed=True
    def write(self,data):self.writes.append(data);raise AssertionError('Passive capture wrote data')


class SnifferTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.opened=[]
        def factory(c):
            p=Port();self.opened.append(p);return p
        self.sniffer=Sniffer(self.folder.name,factory=factory,enumerator=lambda:[dict(device='COM91'),dict(device='COM92')])
    def tearDown(self):self.sniffer.close();self.folder.cleanup()

    def test_duplex_exact_bytes_export_restart_and_delete(self):
        self.sniffer.start(config());session=self.sniffer.session
        a=bytes(range(256));b=b'\x00request\xffresponse\r\n'
        self.opened[0].queue.put(a);self.opened[1].queue.put(b)
        wait(lambda:sum(r['size'] for r in self.sniffer.status()['frames'])==len(a)+len(b))
        with self.assertRaises(ValueError):self.sniffer.delete(session)
        self.sniffer.stop()
        rows=self.sniffer.recorded(session)
        self.assertEqual(bytes.fromhex(' '.join(r['hex'] for r in rows if r['channel']=='A')),a)
        self.assertEqual(bytes.fromhex(' '.join(r['hex'] for r in rows if r['channel']=='B')),b)
        self.assertTrue(all(not p.writes and p.closed for p in self.opened))
        self.assertIn(b'host_monotonic_ns',b''.join(self.sniffer.export(session)))
        self.assertIn(b'\t',b''.join(self.sniffer.export(session,True)))
        self.assertIsNotNone(self.sniffer.recordings()[0]['ended'])
        self.sniffer.delete(session);self.assertEqual(self.sniffer.recordings(),[])

    def test_unplug_records_gap_and_never_transmits(self):
        self.sniffer.start(config());self.opened[0].queue.put(OSError('device gone'))
        wait(lambda:any(r['kind']=='GAP' for r in self.sniffer.status()['frames']))
        self.sniffer.stop()
        self.assertTrue(any(r['kind']=='GAP' for r in self.sniffer.recorded(self.sniffer.recordings()[0]['id'])))

    def test_reconnect_explicit_bounded_same_port(self):
        c=config();c['reconnect']=True
        self.sniffer.start(c);self.opened[0].queue.put(OSError('unplug'))
        wait(lambda:len(self.opened)==3)
        self.opened[2].queue.put(b'after reconnect')
        wait(lambda:any(r['hex']==b'after reconnect'.hex(' ').upper() for r in self.sniffer.status()['frames']))
        self.sniffer.stop();self.assertEqual(self.sniffer.status()['channels'][0]['retries'],1)

    def test_open_failure_closes_first_port(self):
        def fail(c):
            if c['device']=='COM92':raise OSError('busy')
            p=Port();self.opened.append(p);return p
        self.sniffer.factory=fail
        with self.assertRaises(OSError):self.sniffer.start(config())
        self.assertTrue(self.opened[0].closed);self.assertFalse(self.sniffer.running)

    def test_capacity_stops_recording_visibly_but_live_continues(self):
        self.sniffer.start(config());self.sniffer.MAX_BYTES=1
        self.opened[0].queue.put(b'first')
        wait(lambda:bool(self.sniffer.status()['recording_error']))
        self.opened[0].queue.put(b'live')
        wait(lambda:any(r['hex']=='6C 69 76 65' for r in self.sniffer.status()['frames']))
        self.sniffer.stop();self.assertGreater(self.sniffer.recordings()[0]['dropped'],0)

    def test_bounded_live_cursor_reports_gap(self):
        for i in range(600):self.sniffer.emit('A',b'x')
        status=self.sniffer.status(1)
        self.assertEqual(len(self.sniffer.frames),512)
        self.assertEqual(len(status['frames']),200)
        self.assertGreater(status['display_gap'],0)

    def test_validation_no_arbitrary_path_or_identical_port(self):
        c=config();c['channels'][1]['device']='COM91'
        with self.assertRaises(ValueError):validate(c)
        c=config();c['channels'][0]['baud']=True
        with self.assertRaises(ValueError):validate(c)
        c=config();c['channels'][0]['device']='/etc/passwd'
        with self.assertRaises(ValueError):self.sniffer.start(c)

    def test_reopen_settings_does_not_autostart(self):
        self.sniffer.start(config());self.sniffer.stop()
        other=Sniffer(self.folder.name)
        try:
            self.assertFalse(other.running);self.assertIsNone(other.session)
            self.assertEqual(other.config['channels'][1]['baud'],19200)
        finally:other.close()

    def test_http_auth_csrf_and_actions(self):
        fleet=SimpleNamespace(data_dir=self.folder.name,config={'web_password_hash':password_hash('test-password-12345')})
        server=WebServer(('127.0.0.1',0),fleet)
        server.sniffer.close();server.sniffer=self.sniffer
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        auth={'Authorization':'Basic '+base64.b64encode(b'admin:test-password-12345').decode()}
        try:
            connection.request('GET','/api/sniffer/status');r=connection.getresponse();r.read();self.assertEqual(r.status,401)
            connection.request('GET','/api/sniffer/ports',headers=auth);r=connection.getresponse();self.assertEqual(len(json.loads(r.read())['ports']),2)
            body=json.dumps(config());headers={**auth,'Content-Type':'application/json'}
            connection.request('POST','/api/sniffer/start',body,headers);r=connection.getresponse();r.read();self.assertEqual(r.status,403)
            headers['X-ELENA-UI']='1';headers['Origin']='http://evil.example'
            connection.request('POST','/api/sniffer/start',body,headers);r=connection.getresponse();r.read();self.assertEqual(r.status,403)
            del headers['Origin']
            connection.request('POST','/api/sniffer/start',body,headers);r=connection.getresponse();r.read();self.assertEqual(r.status,200)
            connection.request('POST','/api/sniffer/stop','{}',headers);r=connection.getresponse();r.read();self.assertEqual(r.status,200)
            ap=dict(interface='wlan0',ssid='ELENA-Service',password='elena123',address='192.168.77.1/24',channel=6,enabled=True)
            connection.request('POST','/api/service-ap/config',json.dumps(ap),{**auth,'Content-Type':'application/json'});r=connection.getresponse();r.read();self.assertEqual(r.status,403)
            with patch('app.service_ap_queue',return_value='a'*32) as queue:
                connection.request('POST','/api/service-ap/config',json.dumps(ap),headers);r=connection.getresponse();data=json.loads(r.read());self.assertEqual(r.status,202);self.assertEqual(data['id'],'a'*32)
                queue.assert_called_once_with(ap,fleet.data_dir)

        finally:connection.close();server.shutdown();server.server_close();thread.join()


class APTests(unittest.TestCase):
    def test_ap_requires_kernel_and_networkmanager(self):
        yes='Supported interface modes:\n * managed\n * AP\nBand 1:\n'
        no='Supported interface modes:\n * managed\nBand 1:\nSupported TX frame types:\n * AP: 0x00\n'
        with patch('service_ap.command',side_effect=[yes,'yes']):self.assertTrue(ap_capability('wlan0'))
        with patch('service_ap.command',side_effect=[no,'yes']):self.assertFalse(ap_capability('wlan0'))
        with patch('service_ap.command',side_effect=[yes,'no']):self.assertFalse(ap_capability('wlan0'))

    def test_web_configuration_request_validation(self):
        from service_ap import validate_request
        value=dict(interface='wlan0',ssid='ELENA-Service',password='elena123',address='192.168.77.1/24',channel=6,enabled=True)
        self.assertEqual(validate_request(value),value)
        self.assertEqual(validate_request({**value,'password':''})['password'],'')
        for changes in [{'password':'elena'},{'interface':'../../etc'},{'enabled':'true'},{'channel':True},{'channel':13},{'address':'192.168.1.1/16'},{'command':'reboot'}]:
            with self.assertRaises(ValueError):validate_request({**value,**changes})

    def test_helper_consumes_request_and_never_echoes_secret(self):
        from service_ap import process_request,atomic_json
        value=dict(id='a'*32,interface='wlan0',ssid='ELENA-Service',password='elena123',address='192.168.77.1/24',channel=6,enabled=True)
        with tempfile.TemporaryDirectory() as folder:
            data=Path(folder)
            atomic_json(data/'ap-request.json',value)
            with patch('service_ap.apply_configuration',side_effect=RuntimeError('elena123')),patch('service_ap.time.sleep'):
                process_request(data)
            self.assertFalse((data/'ap-request.json').exists())
            result=(data/'ap-result.json').read_text()
            self.assertNotIn('elena123',result)
            self.assertEqual(json.loads(result)['state'],'error')
            self.assertEqual((data/'ap-result.json').stat().st_mode&0o777,0o644)

    def test_apply_rolls_back_existing_profile_on_activation_failure(self):
        import service_ap
        value=dict(interface='wlan0',ssid='Changed',password='',address='192.168.77.1/24',channel=6,enabled=True)
        old=profile_text('00:11:22:33:44:55','Before','old-password','192.168.77.1/24',6)
        with tempfile.TemporaryDirectory() as folder:
            destination=Path(folder)/'ap.nmconnection';destination.write_text(old)
            def run(args,*unused):
                if args[0]=='ip':return '[]'
                if 'up' in args and destination.read_text()!=old:raise ValueError('activation failed')
                return ''
            net=Path(folder)/'net';(net/'wlan0/wireless').mkdir(parents=True);(net/'wlan0/address').write_text('00:11:22:33:44:55')
            real_path=Path
            def paths(value):return net if value=='/sys/class/net' else real_path(value)
            with patch.object(service_ap,'DESTINATION',destination),patch('service_ap.Path',side_effect=paths),patch('service_ap.ap_capability',return_value=True),patch('service_ap.command',side_effect=run):
                with self.assertRaises(ValueError):service_ap.apply_configuration(value)
            self.assertEqual(destination.read_text(),old)
            self.assertEqual(destination.stat().st_mode&0o777,0o600)

    def test_wpa2_mac_bound_shared_profile_no_default_route(self):
        text=profile_text('00:11:22:33:44:55','ELENA-Service','Test-password-1234','192.168.77.1/24',6)
        for expected in [PROFILE_ID,'mode=ap','proto=rsn','pairwise=ccmp','method=shared','never-default=true','mac-address=00:11:22:33:44:55']:
            self.assertIn(expected,text)
        self.assertNotIn('interface-name=',text)

    def test_invalid_keyfile_inputs_and_networks(self):
        for ssid,key,address in [('bad\nssid','Test-password-1234','192.168.77.1/24'),('ELENA','short','192.168.77.1/24'),('ELENA','Test-password-1234','127.0.0.1/24'),('ELENA','Test-password-1234','192.168.77.0/24')]:
            with self.assertRaises(ValueError):profile_text('00:11:22:33:44:55',ssid,key,address,6)


if __name__=='__main__':unittest.main()
