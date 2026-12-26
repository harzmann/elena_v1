"""Copyright (c) 2026 Joerg Harzmann. Replay the measured WLAN stall against the real microphone startup policy."""
import collections
import unittest
from voice.station_startup87 import MicrophoneStartup


def replay(target, phase, offset):
    startup = MicrophoneStartup(target)
    queue = collections.deque()
    arrivals = sorted((offset + (1015 if 30 <= n < 51 else n * 20), n) for n in range(150))
    at = empty = overflow = 0
    played = []
    for now in range(4000):
        while at < len(arrivals) and arrivals[at][0] <= now:
            if len(queue) == 32:
                overflow += 1
                queue.popleft()
            queue.append(arrivals[at][1])
            at += 1
        if now % 20 == phase and len(played) < 150 and not (at == 150 and not queue):
            if startup.ready(True, True, 7, len(queue), now * 1000):
                if queue:
                    played.append(queue.popleft())
                else:
                    empty += 1
    return empty, overflow, played


class MicrophoneReserve(unittest.TestCase):
    def test_minimum_for_measured_415ms_stall_in_every_phase(self):
        failed_smaller = 0
        for phase in range(20):
            for offset in range(20):
                empty, overflow, played = replay(22, phase, offset)
                self.assertEqual((empty, overflow), (0, 0))
                self.assertEqual(played, list(range(150)))
                empty, overflow, played = replay(21, phase, offset)
                failed_smaller += bool(empty or overflow or played != list(range(150)))
        self.assertGreater(failed_smaller, 0)

    def test_bounded_configuration_and_half_duplex(self):
        self.assertEqual(MicrophoneStartup().target, 22)
        self.assertEqual(MicrophoneStartup(24).target, 24)
        for value in (8, 25, True, 22.0):
            with self.assertRaises(ValueError):
                MicrophoneStartup(value)
        self.assertTrue(MicrophoneStartup().ready(True, False, 1, 0, 0))
