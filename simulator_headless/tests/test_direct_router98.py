"""Copyright (c) 2026 Joerg Harzmann. Management-only routing mode and emergency guards."""
import copy,time,unittest
from unittest.mock import patch
from voice.direct_router98 import Router

CONFIG={'cabin_ip':'192.168.77.53','link_key':'ab'*32,'device_id':'test'}
STATUS={'role':'FAHRKORB','version':'0.12.0-direct98','aec_ready':True,'audio_ready':True,
        'configuration':{'duplex_mode':'full','max_call_s':180},
        'direct_voice':{'architecture':'direct_cabin','cloud_connected':True,'busy':False,'pending':False,'call':{'sip_state':0}},
        'management':{'completed_job':7,'ok':True,'requires_reboot':True}}

class DirectRouterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):self.router=Router(dict(CONFIG))
    def test_unknown_and_stale_device_fail_closed(self):
        self.assertTrue(self.router.status()['busy']);self.assertFalse(self.router.status()['ready'])
        self.router.value=copy.deepcopy(STATUS);self.router.at=time.monotonic()-4
        self.assertTrue(self.router.status()['busy']);self.assertFalse(self.router.status()['cabin']['online'])
    async def test_only_direct_cabin_status_accepted(self):
        with patch.object(self.router,'http',return_value={'role':'FAHRKORB'}):
            with self.assertRaises(ValueError):await self.router.refresh()
    async def test_emergency_blocks_remote_mutations(self):
        value=copy.deepcopy(STATUS);value['direct_voice']['busy']=True
        with patch.object(self.router,'http',return_value=value) as http:
            with self.assertRaises(ValueError):await self.router.command({'action':'reboot'})
            self.assertEqual(http.call_count,1)
    async def test_network_change_checks_fresh_remote_state(self):
        value=copy.deepcopy(STATUS);value['direct_voice']['busy']=True
        with patch.object(self.router,'http',return_value=value):
            with self.assertRaises(ValueError):await self.router.action({'action':'network_permit'})
    async def test_confirmed_cabin_write_requires_reboot(self):
        with patch.object(self.router,'http',side_effect=[copy.deepcopy(STATUS),{'job':7},copy.deepcopy(STATUS)]) as http:
            result=await self.router.action({'action':'configure','settings':{'cabin_ip':CONFIG['cabin_ip'],'duplex_mode':'full','max_call_s':120}})
            self.assertTrue(result['accepted']);self.assertTrue(result['requires_reboot'])
            self.assertEqual(http.call_args_list[1].args[1],{'action':'configure','settings':{'duplex_mode':'full','max_call_s':120}})
    async def test_device_reject_is_not_reported_as_success(self):
        value=copy.deepcopy(STATUS);value['management']['ok']=False
        with patch.object(self.router,'http',side_effect=[copy.deepcopy(STATUS),{'job':7},value]):
            with self.assertRaises(ValueError):await self.router.command({'action':'configure','settings':{'p100_id':'12345678'}})
    async def test_fixed_trial_network_and_bounded_call_policy(self):
        for settings in [{'cabin_ip':'192.168.1.53','duplex_mode':'full','max_call_s':180},{'cabin_ip':CONFIG['cabin_ip'],'duplex_mode':'full','max_call_s':601}]:
            with self.assertRaises(ValueError):await self.router.action({'action':'configure','settings':settings})
        with self.assertRaises(ValueError):await self.router.action({'action':'configure_device','settings':{'wifi_password':'different'}})
    async def test_no_success_when_management_http_is_unavailable(self):
        with patch.object(self.router,'http',side_effect=OSError):
            with self.assertRaises(OSError):await self.router.action({'action':'network_permit'})
