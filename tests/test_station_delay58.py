"""Copyright (c) 2026 Joerg Harzmann. Delay fixture integrity and independence."""
import socket, sys, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).absolute().parents[1]/'tools'))
from station_delay58 import StationDelay


class StationDelayTests(unittest.TestCase):
    def test_order_and_unmodified_bytes_while_reverse_direction_runs(self):
        central=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        cabin=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        relay=None
        try:
            central.bind(('127.0.0.2',0));port=central.getsockname()[1]
            cabin.bind(('127.0.0.3',port));cabin.settimeout(2);central.settimeout(2)
            relay=StationDelay('127.0.0.1','127.0.0.2','127.0.0.3',port)
            relay.hold('down',140);started=time.perf_counter()
            packets=[bytes([n])+bytes(range(256))*2 for n in range(8)]
            for packet in packets:central.sendto(packet,('127.0.0.1',port))
            cabin.sendto(b'reverse unchanged',('127.0.0.1',port))
            self.assertEqual(central.recvfrom(2048)[0],b'reverse unchanged')
            received=[cabin.recvfrom(2048)[0] for _ in packets]
            self.assertGreaterEqual(time.perf_counter()-started,.13)
            self.assertEqual(received,packets)
            self.assertEqual(relay.counts['rejected'],0)
            for direction,delay in [('down',1001),('unknown',100)]:
                with self.assertRaises(ValueError):relay.hold(direction,delay)
        finally:
            if relay:relay.close()
            central.close();cabin.close()

if __name__=='__main__':unittest.main()
