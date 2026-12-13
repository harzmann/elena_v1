"""Actual firmware service arbiter/PCM relay; no PC SIP server is involved."""
import ctypes,os,unittest
class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=ctypes.CDLL(os.environ['NOTRUF_NATIVE_DLL']);p=ctypes.c_void_p;i=ctypes.c_int;u=ctypes.c_uint
        sig={'service_new':([],p),'service_delete':([p],None),'service_start':([p,u,i,i],i),'service_stop':([p],None),'service_talk':([p,u,i],None),'service_tick':([p,u,i,i,u],i),'service_flags':([p,i,i,i],u),'service_relay':([p,i,p,u,p],i),'touch_can_request':([i]*6,i)}
        for n,(args,result) in sig.items():f=getattr(cls.c,n);f.argtypes=args;f.restype=result
    def setUp(self):self.p=self.c.service_new()
    def tearDown(self):self.c.service_delete(self.p)
    def flags(self,r):return self.c.service_flags(self.p,r,1,0)
    def relay(self,source,n=640):
        data=bytes((x*73+19)%256 for x in range(640));a=ctypes.create_string_buffer(data);b=ctypes.create_string_buffer(640)
        target=self.c.service_relay(self.p,source,a,n,b)
        if target:self.assertEqual(b.raw,data)
        return target
    def test_local_service_needs_both_stations_and_no_busy_notruf(self):
        self.assertFalse(self.c.service_start(self.p,100,0,0));self.assertFalse(self.c.service_start(self.p,100,1,1))
        self.assertTrue(self.c.service_start(self.p,100,1,0));self.assertEqual(self.flags(1),17);self.assertEqual(self.flags(2),19)
    def test_half_duplex_routes_real_pcm_both_directions_without_sip(self):
        self.c.service_start(self.p,0,1,0);self.assertEqual(self.relay(1),2);self.assertEqual(self.relay(2),0)
        self.c.service_talk(self.p,100,1);self.assertEqual(self.flags(1),51);self.assertEqual(self.flags(2),49)
        self.assertEqual(self.relay(2),1);self.assertEqual(self.relay(1),0)
        self.c.service_talk(self.p,200,0);self.assertEqual(self.relay(1),2);self.assertEqual(self.relay(2),0)
    def test_invalid_source_size_and_idle_never_forward_audio(self):
        self.assertEqual(self.relay(1),0);self.c.service_start(self.p,0,1,0)
        for source in (0,2,3,255):self.assertEqual(self.relay(source),0)
        for n in (0,639,641):self.assertEqual(self.relay(1,n),0)
    def test_emergency_preempts_service_and_blocks_subsequent_audio(self):
        self.c.service_start(self.p,0,1,0);self.c.service_talk(self.p,500,1)
        self.assertEqual(self.c.service_tick(self.p,501,1,1,180000),2);self.assertEqual(self.relay(2),0)
        self.assertFalse(self.c.service_start(self.p,600,1,1));self.assertEqual(self.c.service_flags(self.p,2,0,1),128)
    def test_lost_station_or_control_mutes_route_and_allows_restart(self):
        self.c.service_start(self.p,0,1,0);self.assertEqual(self.c.service_tick(self.p,100,0,0,180000),1)
        self.assertEqual(self.relay(1),0);self.c.service_start(self.p,200,1,0)
        self.assertEqual(self.c.service_tick(self.p,1699,1,0,180000),0)
        self.assertEqual(self.c.service_tick(self.p,1700,1,0,180000),4);self.assertEqual(self.relay(1),0)
    def test_end_duration_and_millis_wrap(self):
        self.c.service_start(self.p,0xffffff00,1,0);self.c.service_talk(self.p,0x100,1)
        self.assertEqual(self.c.service_tick(self.p,0x200,1,0,1000),0)
        self.assertEqual(self.c.service_tick(self.p,0x300,1,0,1000),3);self.assertEqual(self.relay(2),0)
        self.c.service_start(self.p,1000,1,0);self.c.service_stop(self.p);self.assertEqual(self.relay(1),0)
    def test_fahrkorb_notruf_stays_available_during_service(self):
        self.assertTrue(self.c.touch_can_request(1,1,0,1,1,0))
        self.assertFalse(self.c.touch_can_request(1,1,0,1,0,0))
        self.assertFalse(self.c.touch_can_request(2,1,0,0,0,0))
        self.assertTrue(self.c.touch_can_request(2,1,0,0,0,1))
        self.assertFalse(self.c.touch_can_request(2,1,0,1,1,1))
if __name__=='__main__':unittest.main()
