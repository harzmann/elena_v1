"""Exercise the clock and CONTROL decoder used by the actual station firmware."""
import ctypes,os,struct,unittest
from datetime import datetime,timezone

class TimeSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=ctypes.CDLL(os.environ['NOTRUF_NATIVE_DLL']);p=ctypes.c_void_p;u=ctypes.c_uint;i=ctypes.c_int
        signatures={'clock_new':([],p),'clock_delete':([p],None),'clock_control':([p,u,ctypes.c_char_p,u],i),'clock_now':([p,u],u),'clock_age':([p,u],u),'clock_state':([p,u,i],i),'clock_epoch':([i]*6,u),'clock_calendar':([u,i],i)}
        for name,(args,result) in signatures.items():f=getattr(cls.c,name);f.argtypes=args;f.restype=result
    def setUp(self):self.clocks=[self.c.clock_new(),self.c.clock_new()]
    def tearDown(self):
        for p in self.clocks:self.c.clock_delete(p)
    def control(self,p,ms,utc):
        payload=struct.pack('!BII',0,17,utc)
        return self.c.clock_control(p,ms,payload,len(payload))
    def test_both_stations_receive_same_utc_and_periodic_corrections(self):
        utc=1797073200
        for p in self.clocks:
            self.assertEqual(self.c.clock_state(p,0,1),0)
            self.assertTrue(self.control(p,100,utc))
            self.assertEqual(self.c.clock_now(p,1099),utc)
            self.assertEqual(self.c.clock_state(p,1100,1),2)
            self.control(p,1100,utc+1)
            self.assertEqual(self.c.clock_now(p,2100),utc+2)
            self.assertEqual(self.c.clock_age(p,2100),1000)
    def test_outage_restart_reconnection_and_invalid_central_clock(self):
        a,b=self.clocks;utc=1797073200;self.control(a,0,utc)
        self.assertEqual(self.c.clock_state(a,2000,0),1)
        self.assertEqual(self.c.clock_now(a,5000),utc+5)
        self.assertEqual(self.c.clock_state(a,10000,1),1)
        self.assertEqual(self.c.clock_state(b,10000,0),0)  # restarted station
        for p in self.clocks:
            self.control(p,11000,utc+11);self.assertEqual(self.c.clock_state(p,11000,1),2)
            self.control(p,12000,0);self.assertEqual(self.c.clock_state(p,12000,1),1)
            self.assertEqual(self.c.clock_now(p,13000),utc+13)
    def test_legacy_and_malformed_controls_do_not_claim_synchronization(self):
        p=self.clocks[0];utc=1797073200;self.control(p,0,utc)
        for n in (0,1,4,6,8,10):
            self.assertFalse(self.c.clock_control(p,100,b'\0'*10,n))
            self.assertEqual(self.c.clock_state(p,100,1),2)
        self.assertTrue(self.c.clock_control(p,200,struct.pack('!BI',0,17),5))
        self.assertEqual(self.c.clock_state(p,200,1),1)
        self.assertEqual(self.c.clock_now(p,1200),utc+1)
    def test_holdover_across_multiple_millis_wraps_never_becomes_fresh(self):
        p=self.clocks[0];utc=1797073200;ms=0xfffff000;self.control(p,ms,utc)
        elapsed=0
        for _ in range(120):
            elapsed+=86400000;ms=(ms+86400000)&0xffffffff
            self.assertEqual(self.c.clock_now(p,ms),utc+elapsed//1000)
            self.assertEqual(self.c.clock_state(p,ms,1),1)
        self.assertEqual(self.c.clock_age(p,ms),0xffffffff)
    def test_calendar_roundtrip_leap_days_and_post_2038(self):
        for text in ('2020-02-29T23:59:59','2026-12-31T23:59:59','2038-01-19T03:14:08','2040-02-29T00:00:00','2099-12-31T23:59:59'):
            d=datetime.fromisoformat(text).replace(tzinfo=timezone.utc);expected=int(d.timestamp())
            args=(d.year,d.month,d.day,d.hour,d.minute,d.second)
            self.assertEqual(self.c.clock_epoch(*args),expected)
            self.assertEqual([self.c.clock_calendar(expected,k) for k in range(7)],[*args,(d.weekday()+1)%7])
        for args in ((2026,2,29,0,0,0),(2026,4,31,0,0,0),(2100,1,1,0,0,0),(2019,12,31,0,0,0),(2026,0,1,0,0,0),(2026,1,1,24,0,0)):
            self.assertEqual(self.c.clock_epoch(*args),0)

if __name__=='__main__':unittest.main()
