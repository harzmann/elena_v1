"""Copyright (c) 2026 Jörg Harzmann. Real C++ mailbox and service subnet decisions."""
import ctypes
import ipaddress
import os
import unittest


class WebPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=ctypes.CDLL(os.environ.get('ELENA_WEB23_DLL') or os.environ['NOTRUF_NATIVE_DLL'])
        cls.c.web_address.argtypes=[ctypes.c_uint32,ctypes.c_uint32];cls.c.web_address.restype=ctypes.c_uint32
        cls.c.web_printable.argtypes=[ctypes.c_char_p,ctypes.c_int,ctypes.c_int]

    def test_service_address_never_overlaps_static_or_dhcp_subnet(self):
        for network in ('192.168.77.1/24','192.168.88.10/24','192.168.1.1/16','172.31.0.1/16','10.0.0.1/8','192.168.0.1/1','10.0.0.1/1'):
            station=ipaddress.IPv4Interface(network)
            ap=self.c.web_address(int(station.ip),int(station.netmask))
            self.assertNotEqual(ap,0)
            self.assertNotIn(ipaddress.IPv4Address(ap),station.network)
        self.assertEqual(self.c.web_address(0,0),int(ipaddress.IPv4Address('192.168.88.1')))

    def test_timeouts_cancel_pending_work_without_late_side_effects(self):
        self.assertEqual(self.c.web_cancelled_never_runs(),1)
        self.assertEqual(self.c.web_running_cannot_cancel(),1)

    def test_claim_and_cancel_are_mutually_exclusive_between_threads(self):
        self.assertEqual(self.c.web_claim_cancel_race(),1)

    def test_voice_status_budget_handles_bursts_idle_recovery_and_millis_wrap(self):
        self.assertEqual(self.c.web_status_budget(),1)

    def test_credentials_have_exact_byte_limits_and_reject_controls(self):
        for password in (b'elena123',b'x'*63):self.assertTrue(self.c.web_printable(password,8,63))
        for password in (b'',b'1234567',b'x'*64,b'elena\n123',b'elena\x7f123',b'elena\xff123'):
            self.assertFalse(self.c.web_printable(password,8,63))


if __name__=='__main__':unittest.main()
