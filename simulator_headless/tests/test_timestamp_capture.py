"""Copyright (c) 2026 Jörg Harzmann. Acquisition identity across caching and clock corrections."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import Fleet, defaults
from acquisition import Acquisition
from sample_clock import Stamp, age_ms


class TimestampTests(unittest.TestCase):
    def fleet(self, protocol='direct'):
        fleet=Fleet.__new__(Fleet);fleet.config=defaults()
        fleet.config['lifts'][0]['acquisition']['protocol']=protocol
        fleet.clock=SimpleNamespace(valid=True)
        fleet.boots=['boot']*16;fleet.sequences=[0]*16
        fleet.ram_dropped=[0]*16;fleet.disk_dropped=[0]*16
        fleet.sent=[];fleet.offer=lambda *args:fleet.sent.append(args[-1])
        return fleet

    def test_direct_snapshot_has_one_time_for_all_points(self):
        fleet=self.fleet();stamp=Stamp(10_000_000_000,'2026-12-17T12:00:00.123456+00:00')
        with patch('app.capture',return_value=stamp) as clock, patch('app.time.time',side_effect=AssertionError('per-field clock')):
            fleet.emit_v2(0,{'floor':3,'target':4,'load_pct':47.2,'state':'FAHRT'},'online',0)
        self.assertEqual(clock.call_count,1)
        item=fleet.sent[0]
        self.assertEqual(item['measured_at'],stamp.utc)
        self.assertEqual({p['observed_at'] for p in item['points'].values()},{stamp.utc})
        self.assertEqual({p['age_ms'] for p in item['points'].values()},{0})
        self.assertEqual(item['metrics']['load_pct'],47.2)

    def test_cached_reads_keep_original_times_and_distinct_responses(self):
        fleet=self.fleet('canopen_lift')
        a=Stamp(10_000_000_000,'2026-12-17T12:00:00.000007+00:00')
        b=Stamp(10_125_000_000,'2026-12-17T12:00:00.125019+00:00')
        for now,utc in [(10_500_000_000,'2026-12-17T12:00:00.500000+00:00'),
                        (14_500_000_000,'2026-12-17T11:59:00.000000+00:00')]:
            fleet.emit_v2(0,{'floor':3,'target':4,'state':'FAHRT'},'online',0,raw={'floor':3,'target':4},
                          snapshot_stamp=Stamp(now,utc),sample_stamp=b,point_stamps={'floor':a,'target':b,'moving':a})
        first,last=fleet.sent
        self.assertEqual(first['points']['floor']['observed_at'],last['points']['floor']['observed_at'])
        self.assertNotEqual(first['points']['floor']['observed_at'],first['points']['target']['observed_at'])
        self.assertEqual(first['points']['floor']['age_ms'],500)
        self.assertEqual(first['points']['target']['age_ms'],375)
        self.assertEqual(last['points']['floor']['age_ms'],4500)
        self.assertEqual(last['points']['floor']['status'],'stale')
        self.assertEqual(first['points']['state']['observed_at'],a.utc)
        self.assertIsNone(first['points']['speed_mm_s']['observed_at'])

    def test_untrusted_read_is_not_redated_after_clock_sync(self):
        fleet=self.fleet('modbus_tcp');untrusted=Stamp(100,None)
        fleet.emit_v2(0,{'floor':2},'online',0,raw={'floor':2},point_stamps={'floor':untrusted},
                      sample_stamp=untrusted,snapshot_stamp=Stamp(1_000_100,'2026-12-17T12:00:00+00:00'))
        self.assertIsNone(fleet.sent[0]['points']['floor']['observed_at'])
        self.assertEqual(fleet.sent[0]['points']['floor']['age_ms'],1)

    def test_stop_snapshot_recomputes_age_but_keeps_original_capture(self):
        fleet=self.fleet('modbus_tcp')
        captured=Stamp(10_000_000_000,'2026-12-17T12:00:00+00:00')
        fleet.emit_v2(0,{'floor':3},'offline',100,raw={'floor':3},point_ages={'floor':100},
                      point_stamps={'floor':captured},sample_stamp=captured,
                      snapshot_stamp=Stamp(15_000_000_000,'2026-12-17T12:00:05+00:00'))
        point=fleet.sent[0]['points']['floor']
        self.assertEqual(point['observed_at'],captured.utc)
        self.assertEqual(point['age_ms'],5000)
        self.assertEqual(point['status'],'stale')

    def test_observation_ages_use_monotonic_time_not_completion_consumption(self):
        manager=Acquisition()
        try:
            stamp=Stamp(10_000_000_000,'2026-12-17T12:00:00+00:00')
            manager.entries[0]={'config':{'stale_ms':3000,'profile':'p','revision':'1','protocol':'modbus_tcp','kind':'simulated'},
                'last_good':10,'last_good_stamp':stamp,'point_stamps':{'floor':stamp},'result':{'floor':3},'raw':{'floor':3},'client':None,'error':''}
            manager.capture=lambda:Stamp(14_000_000_000,'2026-12-17T11:00:00+00:00')
            value=manager.observation(0)
            self.assertEqual(value['connection'],'stale');self.assertEqual(value['point_ages']['floor'],4000)
            self.assertEqual(value['point_stamps']['floor'].utc,stamp.utc)
        finally:manager.entries.clear();manager.close()

    def test_age_rounding_saturation_and_unknown(self):
        s=Stamp(0,None)
        self.assertEqual([age_ms(s,n) for n in [-1,500_000,1_500_000,2_500_000]],[0,0,2,2])
        self.assertEqual(age_ms(s,10**30),4294967295)
        self.assertEqual(age_ms(None,0),4294967295)


if __name__=='__main__':unittest.main()
