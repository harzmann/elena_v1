import ctypes,json,os,tempfile,unittest
from pathlib import Path
from unittest import mock

class NetworkElenaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=ctypes.CDLL(os.environ['NOTRUF_NATIVE_DLL']);p=ctypes.c_void_p;i=ctypes.c_int;u=ctypes.c_uint;s=ctypes.c_char_p
        for name,args,result in [('ip_validate',[s]*4,i),('lift_new',[i],p),('lift_delete',[p],None),('lift_command',[p,u],i),('lift_generation',[p],u),('lift_emergency',[p,i,u],None),('lift_tick',[p,u],None),('lift_telemetry',[p,u,i,u,s,i],i),('elena_receipt',[s],i)]:getattr(cls.c,name).argtypes=args;getattr(cls.c,name).restype=result
    def ip(self,a='192.168.77.1',m='255.255.255.0',g='0.0.0.0',d='0.0.0.0'):return bool(self.c.ip_validate(*[x.encode() for x in (a,m,g,d)]))
    def sample(self,p,epoch=1797235200,sim=1,seq=1):
        out=ctypes.create_string_buffer(2048);self.assertTrue(self.c.lift_telemetry(p,epoch,sim,seq,out,len(out)));return json.loads(out.value)
    def test_isolated_static_addresses_and_routed_gateway(self):
        for ip in ('192.168.77.1','192.168.77.11','192.168.77.12'):self.assertTrue(self.ip(ip))
        self.assertTrue(self.ip('10.5.3.20','255.255.255.0','10.5.3.1','1.1.1.1'))
    def test_elevator_floor_indicator_up_down_and_between_landings(self):
        self.c.lift_indicator.argtypes=[ctypes.c_int]*3;self.c.lift_indicator.restype=ctypes.c_int
        for floor in range(5):self.assertEqual(self.c.lift_indicator(floor*3000,floor,0),floor)
        self.assertEqual(self.c.lift_indicator(7800,-1,1),2);self.assertEqual(self.c.lift_indicator(7800,-1,-1),3)
        self.assertEqual(self.c.lift_indicator(7800,-1,0),-1)
        self.assertEqual(self.c.lift_indicator(12001,-1,1),4);self.assertEqual(self.c.lift_indicator(-100,-1,-1),0)
    def test_bad_mask_broadcast_gateway_and_addresses_rejected(self):
        for address in ('192.168.77.0','192.168.77.255','0.0.0.0','127.0.0.1','224.1.1.1','169.254.1.1','192.168.77.256','192.168.77','192.168.77.1x'):
            self.assertFalse(self.ip(address),address)
        for mask in ('255.0.255.0','255.255.255.255','255.255.255.254','0.0.0.0'):self.assertFalse(self.ip(m=mask),mask)
        for gateway in ('192.168.78.1','192.168.77.1','192.168.77.0','192.168.77.255'):self.assertFalse(self.ip(g=gateway),gateway)
    def test_model_starts_stopped_drives_and_counts_completed_trips(self):
        p=self.c.lift_new(2)
        try:
            self.assertEqual(self.sample(p)['metrics']['state'],'GESTOPPT');self.c.lift_command(p,0);self.c.lift_command(p,9)
            for now in range(20,30000,20):self.c.lift_tick(p,now)
            m=self.sample(p)['metrics'];self.assertEqual(m['floor'],4);self.assertEqual(m['position_mm'],12000);self.assertEqual(m['trips'],1)
            self.assertFalse(self.c.lift_command(p,19))
        finally:self.c.lift_delete(p)
    def test_pause_resume_and_stop_do_not_report_moving_telemetry(self):
        p=self.c.lift_new(2)
        try:
            self.c.lift_command(p,0);self.c.lift_command(p,9)
            for now in range(20,7000,20):self.c.lift_tick(p,now)
            self.c.lift_command(p,2);a=self.sample(p)['metrics']
            for now in range(7000,10000,20):self.c.lift_tick(p,now)
            b=self.sample(p)['metrics'];self.assertEqual(b['position_mm'],a['position_mm']);self.assertEqual(b['state'],'PAUSE');self.assertEqual(b['speed_mm_s'],0)
            self.c.lift_command(p,3);before=self.c.lift_generation(p);self.c.lift_command(p,1);self.assertEqual(self.sample(p)['metrics']['state'],'GESTOPPT');self.assertEqual(self.c.lift_generation(p),before+1)
            self.c.lift_command(p,0);self.assertEqual(self.c.lift_generation(p),before+2)
        finally:self.c.lift_delete(p)
    def test_fault_profile_and_clearing_reuse_pico_model(self):
        for code in range(10,19):
            p=self.c.lift_new(2)
            try:
                self.c.lift_command(p,0)
                for now in range(20,3020,20):self.c.lift_tick(p,now)
                self.c.lift_command(p,code);self.assertEqual(self.sample(p)['metrics']['fault'],code-9)
                self.c.lift_command(p,4);self.assertEqual(self.sample(p)['metrics']['fault'],0)
            finally:self.c.lift_delete(p)
    def test_notruf_freezes_state_until_explicit_resume_and_blocks_commands(self):
        p=self.c.lift_new(2)
        try:
            self.c.lift_command(p,0);self.c.lift_command(p,9)
            for now in range(20,7000,20):self.c.lift_tick(p,now)
            original=self.sample(p)['metrics'];self.c.lift_emergency(p,1,7000)
            for now in range(7000,30000,20):self.c.lift_tick(p,now)
            frozen=self.sample(p)['metrics'];self.assertEqual(frozen['state'],'NOTRUFHALT');self.assertEqual(frozen['speed_mm_s'],0)
            for key in ('position_mm','door_pct','load_pct','floor','target','trips','fault'):self.assertEqual(frozen[key],original[key],key)
            for command in range(19):self.assertFalse(self.c.lift_command(p,command))
            self.c.lift_emergency(p,0,30000);self.c.lift_tick(p,32000);self.assertEqual(self.sample(p)['metrics']['position_mm'],original['position_mm']);self.assertFalse(self.c.lift_command(p,5))
            self.assertTrue(self.c.lift_command(p,3))
            for now in range(32020,35000,20):self.c.lift_tick(p,now)
            self.assertNotEqual(self.sample(p)['metrics']['position_mm'],original['position_mm'])
        finally:self.c.lift_delete(p)
    def test_normal_parallel_operations_do_not_freeze_model(self):
        p=self.c.lift_new(2)
        try:
            self.c.lift_command(p,0);self.c.lift_command(p,9)
            for now in range(20,9000,20):self.c.lift_emergency(p,0,now);self.c.lift_tick(p,now)
            self.assertGreater(self.sample(p)['metrics']['position_mm'],0);self.assertNotEqual(self.sample(p)['metrics']['state'],'NOTRUFHALT')
        finally:self.c.lift_delete(p)
    def test_telemetry_labels_and_omits_unknown_physical_fields(self):
        p=self.c.lift_new(0)
        try:
            s=self.sample(p,epoch=0);self.assertIsNone(s['measured_at']);self.assertEqual((s['source'],s['quality']),('simulator','simulated'));self.assertEqual(s['metrics']['counter_bits'],32)
            s=self.sample(p,sim=0);self.assertEqual((s['source'],s['quality']),('elena','measured'));self.assertNotIn('trips',s['metrics']);self.assertNotIn('floor',s['metrics']);self.assertNotIn('outputs',s['metrics'])
        finally:self.c.lift_delete(p)
    def test_receipt_requires_unambiguous_top_level_true(self):
        for value in (b'{"accepted":true,"duplicate":false}',b'{"quality":["simulated"],"accepted":true}') :self.assertTrue(self.c.elena_receipt(value))
        for value in (b'{"accepted":false}',b'{"accepted":"true"}',b'{"nested":{"accepted":true}}',b'{"accepted":true,"accepted":false}',b'{"accepted":true}junk',b'{}'):self.assertFalse(self.c.elena_receipt(value),value)
    def test_device_credential_import_and_duplicates(self):
        from notruf_simulator.elena_config import credentials
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'access.json';p.write_text(json.dumps({'device_id':'C2AA1012-4155-4FAD-9050-E18C5A670017','device_token':'x'*48}))
            self.assertEqual(credentials(p),('c2aa1012-4155-4fad-9050-e18c5a670017','x'*48))
            p.write_text('{"device_id":"a","device_id":"b"}')
            with self.assertRaises(ValueError):credentials(p)
    def test_pc_identity_check_uses_https_and_matches_device_type(self):
        from notruf_simulator.elena_config import check_access
        identity='c2aa1012-4155-4fad-9050-e18c5a670017'
        response=mock.MagicMock();response.__enter__.return_value.read.return_value=json.dumps({'device_id':identity,'kind':'elena'}).encode()
        opener=mock.Mock();opener.open.return_value=response
        with mock.patch('urllib.request.build_opener',return_value=opener):
            self.assertIn('bestätigt',check_access('elena.example.org',identity,'x'*48));request=opener.open.call_args.args[0];self.assertTrue(request.full_url.startswith('https://'));self.assertEqual(request.get_header('X-elena-device-id'),identity)
            response.__enter__.return_value.read.return_value=json.dumps({'device_id':identity,'kind':'pico'}).encode()
            with self.assertRaises(ValueError):check_access('elena.example.org',identity,'x'*48)
        for host in ('https://evil','elena.example.org/path','elena.example.org:80'):
            with self.assertRaises(ValueError):check_access(host,identity,'x'*48)

@unittest.skipUnless(os.environ.get('NOTRUF_CONFIG_DLL_DIR'),'run tools/run_network_elena_tests.py for configuration tests')
class DeviceConfigTests(unittest.TestCase):
    def setUp(self):
        self.roles=[]
        for role in range(3):
            d=ctypes.CDLL(str(Path(os.environ['NOTRUF_CONFIG_DLL_DIR'])/f'config-{role}.dll'));s=ctypes.c_char_p;i=ctypes.c_int;p=ctypes.c_void_p
            names={key:getattr(d,f'config_{key}_{role}') for key in ('new','delete','patch','public','migrate','migrate10','roundtrip')}
            for key,args,out in [('new',[],p),('delete',[p],None),('patch',[p,s,s,i],i),('public',[p,s,i],None),('migrate',[p,i],i),('migrate10',[p,i],i),('roundtrip',[p],i)]:names[key].argtypes=args;names[key].restype=out
            self.roles.append((names,names['new']()))
    def tearDown(self):
        for d,p in self.roles:d['delete'](p)
    def public(self,role):
        d,p=self.roles[role];out=ctypes.create_string_buffer(4096);d['public'](p,out,len(out));return json.loads(out.value)
    def patch(self,role,**fields):
        d,p=self.roles[role];out=ctypes.create_string_buffer(4096);ok=d['patch'](p,json.dumps(fields).encode(),out,len(out));return bool(ok),out.value
    def test_defaults_are_dhcp_with_role_specific_static_presets(self):
        for role,ip in enumerate(['192.168.77.1','192.168.77.11','192.168.77.12']):
            c=self.public(role);self.assertEqual(c['ip_mode'],'dhcp');self.assertEqual(c['static_ip'],ip);self.assertEqual(c['gateway'],'0.0.0.0')
    def test_static_dhcp_roundtrip_and_nvs_persistence(self):
        for role in range(3):
            self.assertTrue(self.patch(role,ip_mode='static')[0]);self.assertEqual(self.public(role)['ip_mode'],'static');d,p=self.roles[role];self.assertTrue(d['roundtrip'](p))
            self.assertTrue(self.patch(role,ip_mode='dhcp')[0]);self.assertEqual(self.public(role)['ip_mode'],'dhcp')
    def test_invalid_network_patch_is_atomic(self):
        before=self.public(1)
        for fields in [dict(ip_mode='automatic'),dict(netmask='255.0.255.0'),dict(gateway='192.168.78.1'),dict(ip_mode='static',static_ip='192.168.77.1')]:
            self.assertFalse(self.patch(1,**fields)[0]);self.assertEqual(self.public(1),before)
    def test_existing_v09_migrates_all_roles_without_losing_secrets(self):
        for role in range(3):
            d,p=self.roles[role];d['migrate'](p,0);c=self.public(role)
            self.assertEqual(c['ssid'],'old wifi');self.assertTrue(c['wifi_password_set']);self.assertTrue(c['link_key_set']);self.assertEqual(c['pc_ip'],'10.1.2.4');self.assertEqual(c['central_ip'],'10.1.2.3');self.assertEqual(c['ip_mode'],'dhcp');self.assertEqual(c['sip_profile'],'standard_vpn');self.assertTrue(d['roundtrip'](p))
    def test_corrupt_legacy_config_does_not_load(self):
        for role in range(3):d,p=self.roles[role];d['migrate'](p,1);self.assertEqual(self.public(role)['ssid'],'')
    def test_only_central_accepts_elena_and_simulator_config(self):
        identity='c2aa1012-4155-4fad-9050-e18c5a670017'
        for role in (1,2):
            self.assertFalse(self.patch(role,simulator_enabled=True)[0]);self.assertFalse(self.patch(role,elena_host='elena.example.org')[0]);self.assertNotIn('elena_token_set',self.public(role))
        self.assertFalse(self.patch(0,elena_enabled=True)[0]);self.assertTrue(self.patch(0,elena_enabled=True,elena_device_id=identity,elena_token='x'*48,simulator_enabled=True)[0])
        c=self.public(0);self.assertTrue(c['elena_token_set']);self.assertNotIn('elena_token',c);self.assertTrue(c['simulator_enabled']);self.assertTrue(self.patch(0,elena_interval_s=60)[0]);self.assertTrue(self.public(0)['elena_token_set'])

    def test_existing_v10_migrates_network_and_individual_elena_credentials(self):
        for role in range(3):
            d,p=self.roles[role];d['migrate10'](p,0);c=self.public(role)
            self.assertEqual(c['ssid'],'old wifi');self.assertTrue(c['wifi_password_set']);self.assertEqual(c['sip_profile'],'standard_vpn');self.assertTrue(d['roundtrip'](p))
            if role==0:self.assertTrue(c['elena_token_set']);self.assertEqual(c['elena_device_id'],'11111111-2222-4333-8444-555555555555');self.assertFalse(c['sip_password_set'])
    def test_cloud_requires_individual_identity_and_retains_masked_secrets(self):
        self.assertFalse(self.patch(0,sip_profile='elena_cloud')[0])
        self.assertTrue(self.patch(0,sip_profile='elena_cloud',elena_device_id='11111111-2222-4333-8444-555555555555',elena_token='z'*48,pc_ip='')[0])
        c=self.public(0);self.assertEqual(c['sip_profile'],'elena_cloud');self.assertEqual(c['duplex_mode'],'full');self.assertNotIn('elena_token',c)
        for role in (1,2):self.assertFalse(self.patch(role,sip_profile='elena_cloud')[0])
    def test_pbx_credentials_and_crlf_validation_are_atomic(self):
        self.assertFalse(self.patch(0,sip_profile='sip_account')[0])
        fields=dict(sip_profile='sip_account',sip_registrar='pbx.example.org',sip_user='30',sip_password='secret123',sip_target='40')
        self.assertTrue(self.patch(0,**fields)[0]);c=self.public(0);self.assertTrue(c['sip_password_set']);self.assertNotIn('sip_password',c)
        for bad in [dict(sip_registrar='pbx.example.org\r\nInjected: yes'),dict(sip_transport='tls'),dict(sip_user='30@evil'),dict(sip_register_s=0)]:
            self.assertFalse(self.patch(0,**bad)[0]);self.assertEqual(self.public(0),c)
