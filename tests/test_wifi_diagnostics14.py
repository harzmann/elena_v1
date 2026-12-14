import ctypes,json,os,unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get('NOTRUF_NATIVE_DLL'),'native firmware test runner required')
class WiFiDiagnosisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dll=ctypes.CDLL(os.environ['NOTRUF_NATIVE_DLL'])
        cls.dll.wifi_phase14.argtypes=[ctypes.POINTER(ctypes.c_int)]
        cls.dll.wifi_phase14.restype=ctypes.c_char_p
    def phase(self,**changes):
        a=dict(ssid=1,password=1,applied=1,associated=0,ip=0,running=0,scanned=0,found=0,enterprise=0,reason=0,timeout=0,scan_failed=0)
        a.update(changes)
        return self.dll.wifi_phase14((ctypes.c_int*12)(*a.values())).decode()
    def test_missing_credentials_and_unapplied_network(self):
        self.assertEqual(self.phase(ssid=0),'KONFIGURATION')
        self.assertEqual(self.phase(password=0),'KONFIGURATION')
        self.assertEqual(self.phase(applied=0),'INITIALISIERUNG')
    def test_connection_overrides_old_failure_and_scan(self):
        self.assertEqual(self.phase(ip=1,associated=1,reason=202,scan_failed=1),'WLAN VERBUNDEN')
    def test_ap_association_is_distinct_from_ip(self):
        self.assertEqual(self.phase(associated=1),'IP WIRD BEZOGEN')
        self.assertEqual(self.phase(associated=1,timeout=1),'IP FEHLT')
    def test_security_and_handshake_failures(self):
        for reason in [15,202,204]:self.assertEqual(self.phase(reason=reason),'ANMELDUNG FEHLER')
        for reason in [210,211]:self.assertEqual(self.phase(reason=reason),'WLAN-SICHERHEIT')
        self.assertEqual(self.phase(scanned=1,found=1,enterprise=1),'WLAN-SICHERHEIT')
    def test_no_ap_reception_busy_scan_and_pending(self):
        self.assertEqual(self.phase(scanned=1),'SSID NICHT GEFUNDEN')
        for reason in [200,212]:self.assertEqual(self.phase(reason=reason),'EMPFANG / ABRISS')
        self.assertEqual(self.phase(scan_failed=1),'SCAN NICHT VERFUEGBAR')
        self.assertEqual(self.phase(running=1),'PRUEFUNG LAEUFT')
        self.assertEqual(self.phase(timeout=1),'NICHT VERBUNDEN')

@unittest.skipUnless(os.environ.get('NOTRUF_CONFIG_DLL_DIR'),'native configuration runner required')
class WiFiReadinessTests(unittest.TestCase):
    def test_wifi_without_key_does_not_enable_intercom_all_roles(self):
        for role in range(3):
            d=ctypes.CDLL(str(Path(os.environ['NOTRUF_CONFIG_DLL_DIR'])/f'config-{role}.dll'))
            new=getattr(d,f'config_new_{role}');new.restype=ctypes.c_void_p
            delete=getattr(d,f'config_delete_{role}');delete.argtypes=[ctypes.c_void_p]
            ready=getattr(d,f'config_readiness_{role}');ready.argtypes=[ctypes.c_void_p];ready.restype=ctypes.c_int
            patch=getattr(d,f'config_patch_{role}');patch.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int]
            p=new();out=ctypes.create_string_buffer(1024)
            try:
                self.assertEqual(ready(p),0)
                self.assertTrue(patch(p,json.dumps(dict(ssid='TEST-SSID',wifi_password='testpass123')).encode(),out,len(out)))
                self.assertEqual(ready(p),1)
                self.assertTrue(patch(p,json.dumps(dict(link_key='ab'*32)).encode(),out,len(out)))
                self.assertEqual(ready(p),3)
                self.assertFalse(patch(p,b'{"wifi_password":""}',out,len(out)))
                self.assertEqual(ready(p),3) # rejected patch preserves the saved configuration
            finally:delete(p)
