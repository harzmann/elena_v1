import ctypes,unittest,os,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
class TouchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=ctypes.CDLL(os.environ['NOTRUF_NATIVE_DLL']);p=ctypes.c_void_p;i=ctypes.c_int;u=ctypes.c_uint
        for n,args,result in [('touch_new',[],p),('touch_delete',[p],None),('touch_update',[p,u,i,i,i,i],i),('touch_progress',[p],i),('touch_inputs',[u],u),('touch_outputs',[u],u),('touch_valid_mask',[i],i),('touch_berlin_offset',[i,i,i,i],i),('touch_clock',[u,u,u],u),('touch_fresh',[u,u,u],i)]:
            f=getattr(cls.c,n);f.argtypes=args;f.restype=result
    def setUp(self):self.h=self.c.touch_new()
    def tearDown(self):self.c.touch_delete(self.h)
    def update(self,t,down=1,x=200,y=200,ready=1):return self.c.touch_update(self.h,t,down,x,y,ready)
    def test_hold_exactly_two_seconds_once_per_press(self):
        self.assertFalse(self.update(100));self.assertFalse(self.update(2099));self.assertTrue(self.update(2100));self.assertFalse(self.update(5000));self.update(5010,down=0);self.assertFalse(self.update(5100));self.assertTrue(self.update(7100))
    def test_early_release_and_slide_cancel_hold(self):
        self.update(0);self.update(1900,down=0);self.assertFalse(self.update(2000));self.assertFalse(self.update(3900));self.assertTrue(self.update(4000));self.update(4100,down=0);self.update(4200);self.update(4300,x=0);self.assertFalse(self.update(9000));self.update(9010,down=0);self.update(9100);self.assertTrue(self.update(11100))
    def test_unavailable_station_and_timer_wrap(self):
        self.update(0,ready=0);self.assertFalse(self.update(5000));self.update(5100,down=0);self.update(0xffffff00);self.assertFalse(self.update(0x600));self.assertTrue(self.update(0x700))
    def test_real_io_channels_and_active_low_outputs(self):
        for raw in range(256):
            value=self.c.touch_inputs(raw);self.assertEqual(value&1,raw&1);self.assertEqual((value>>1)&1,(raw>>5)&1);self.assertEqual(value&0xfc,0xfc)
        self.assertEqual([self.c.touch_outputs(x) for x in range(4)],[15,14,13,12]);self.assertEqual([bool(self.c.touch_valid_mask(x)) for x in [-1,0,1,2,3,4,255]],[False,True,True,True,True,False,False])
    def test_clock_startup_invalid_holdover_and_wrap(self):
        self.assertEqual(self.c.touch_clock(0,100,5000),0);self.assertEqual(self.c.touch_clock(1,100,5000),0)
        epoch=1797050000;self.assertEqual(self.c.touch_clock(epoch,100,5100),epoch+5);self.assertTrue(self.c.touch_fresh(epoch,100,10099));self.assertFalse(self.c.touch_fresh(epoch,100,10100));self.assertEqual(self.c.touch_clock(epoch,0xffffff00,0x6d0),epoch+2)
    def test_central_european_summer_time_boundaries(self):
        for date,expected in [('2026-03-29T00:00:00',3600),('2026-03-29T01:00:00',7200),('2026-10-25T00:00:00',7200),('2026-10-25T01:00:00',3600),('2026-12-12T12:00:00',3600),('2026-07-12T12:00:00',7200)]:
            d=datetime.fromisoformat(date);self.assertEqual(self.c.touch_berlin_offset(d.month,d.day,(d.weekday()+1)%7,d.hour),expected,date)
    def test_flash_sizes_match_actual_boards(self):
        from notruf_simulator import flash
        from unittest import mock
        for role,size in [('zentrale','16MB'),('fahrkorb','8MB'),('maschinenraum','8MB')]:
            with mock.patch.object(flash,'images',return_value=[Path('boot'),Path('parts'),Path('app')]),mock.patch('esptool.main') as run:
                flash.program('COM_TEST',role,lambda x:None);a=run.call_args.args[0];self.assertEqual(a[a.index('--flash_size')+1],size);self.assertNotIn('erase_flash',a)
