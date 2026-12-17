"""Copyright (c) 2026 Jörg Harzmann. Independent request vectors and adapter tests."""
import json
from pathlib import Path
import socket
import struct
import sys
import threading
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from protocols import modbus,bacnet,canopen
from protocols.model import reference_values,reference_mapping,normalize,validate_acquisition
from acquisition import Acquisition,default_acquisition


STATE={'state_id':5,'floor':3,'target':4,'position_mm':9000,'speed_mm_s':1000,'door_pct':0,'load_pct':47.2,'trips':12345,'fault':0,'direction':1,'running':True,'paused':False,'up':8,'down':0,'car':16}


class ProtocolTests(unittest.TestCase):
    def test_modbus_wire_vector_read_and_no_writes(self):
        server=modbus.Server(('127.0.0.1',0),lambda unit:reference_values(STATE,17))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        client=modbus.Client()
        try:
            with socket.create_connection(server.server_address) as sock:
                sock.sendall(bytes.fromhex('000100000006010400010001'))
                self.assertEqual(modbus.exact(sock,11),bytes.fromhex('0001000000050104020003'))
                sock.sendall(bytes.fromhex('000200000006010600010000'))
                self.assertEqual(modbus.exact(sock,9),bytes.fromhex('000200000003018601'))
            values=client.read({'host':'127.0.0.1','port':server.server_address[1],'unit':1},reference_mapping('modbus_tcp'))
            result=normalize(values,{})
            self.assertEqual(result['position_mm'],9000);self.assertEqual(result['trips'],12345)
            self.assertAlmostEqual(result['load_pct'],47.2)
            self.assertEqual(result['calls_up'],[3])
            self.assertEqual(len({s.utc for s in client.sample_stamps.values()}),1)
            self.assertEqual(set(client.sample_stamps),set(values))
        finally:client.close();server.shutdown();server.server_close();thread.join()

    def test_bacnet_read_property_independent_vector_and_device_discovery(self):
        server=bacnet.Server(('127.0.0.1',0),lambda:reference_values(STATE),10001)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();client=bacnet.Client()
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.settimeout(1)
                request=bytes.fromhex('810a001101040005210c0c008000011955')
                # BVLC length includes 4 header bytes + NPDU + APDU.
                request=request[:2]+struct.pack('>H',len(request))+request[4:]
                sock.sendto(request,server.server_address)
                answer=bacnet.apdu(sock.recv(8192))
                self.assertEqual(answer,bytes.fromhex('30210c0c0080000119553e44404000003f'))
                sock.sendto(bytes.fromhex('810b000c0120ffff00ff1008'),server.server_address)
                self.assertEqual(bacnet.apdu(sock.recv(8192))[:2],b'\x10\x00')
            values=client.read({'host':'127.0.0.1','port':server.server_address[1]},reference_mapping('bacnet_ip'))
            self.assertEqual(normalize(values,{})['trips'],12345)
            self.assertEqual(len({s.utc for s in client.sample_stamps.values()}),1)
        finally:client.close();server.shutdown();thread.join();server.server_close()

    def test_bacnet_cov_subscription_and_change(self):
        state=reference_values(STATE);server=bacnet.Server(('127.0.0.1',0),lambda:state,10001)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.settimeout(1)
                body=bacnet.ctx(0,7)+bacnet.tag(1,bacnet.obj(2,1),True)+bacnet.ctx(2,0)+bacnet.ctx(3,60)
                sock.sendto(bacnet.packet(bytes([0,5,9,5])+body),server.server_address)
                self.assertEqual(bacnet.apdu(sock.recv(8192)),bytes([0x20,9,5]))
                self.assertEqual(bacnet.apdu(sock.recv(8192))[:2],b'\x10\x02')
                state['floor']=4
                self.assertEqual(bacnet.apdu(sock.recv(8192))[:2],b'\x10\x02')
        finally:server.shutdown();thread.join();server.server_close()

    def test_canopen_sdo_upload_and_rejected_download(self):
        server=canopen.Server.__new__(canopen.Server);server.mapping=reference_mapping('canopen_lift')
        request=bytes.fromhex('4033640000000000')
        self.assertEqual(server.upload(request,reference_values(STATE)),bytes.fromhex('43336400e8030000'))
        download=bytes.fromhex('2333640000000000')
        self.assertEqual(server.upload(download,reference_values(STATE)),bytes.fromhex('8033640002000106'))
        self.assertEqual(canopen.unpack_frame(canopen.pack_frame(0x581,b'\x01\x02')),(0x581,b'\x01\x02'))
        with self.assertRaises(ValueError):canopen.unpack_frame(b'bad')

    def test_canopen_client_and_server_exchange_sdo_frames(self):
        # A datagram pair exercises both wire endpoints without claiming a CAN controller test.
        server_socket,client_socket=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
        server_socket.settimeout(.05);client_socket.settimeout(.25)
        with patch.object(canopen,'open_bus',side_effect=[server_socket,client_socket]):
            server=canopen.Server('test',lambda:reference_values(STATE,19),1)
            client=canopen.Client();worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            try:
                values=client.read({'can_interface':'test','node':1,'can_mode':'sdo'},reference_mapping('canopen_lift'))
                result=normalize(values,{})
                self.assertEqual(result['position_mm'],9000);self.assertEqual(result['speed_mm_s'],1000)
                self.assertAlmostEqual(result['load_pct'],47.2);self.assertEqual(result['counter_epoch'],'19')
                self.assertTrue(client.trace);self.assertTrue(client.sample_times)
                self.assertEqual(set(client.sample_stamps),set(values))
                self.assertGreater(len({s.monotonic_ns for s in client.sample_stamps.values()}),1)
            finally:client.close();server.shutdown();worker.join(2);server.server_close()

    def test_mapping_is_declarative_and_bounds_checked(self):
        c=default_acquisition(0,'modbus_tcp');c['mapping']={'floor':{'address':0,'function':6}}
        with self.assertRaises(ValueError):validate_acquisition(c)
        c=default_acquisition(0,'canopen_lift');c['can_interface']='can0;bad'
        with self.assertRaises(ValueError):validate_acquisition(c)
        c=default_acquisition(0,'modbus_tcp');c['kind']='physical';c['test_fault']='offline'
        with self.assertRaises(ValueError):validate_acquisition(c)

    def test_acquisition_does_not_fall_back_to_truth_on_disconnect(self):
        manager=Acquisition();c=default_acquisition(0,'modbus_tcp')
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));c['port']=sock.getsockname()[1]
        c['stale_ms']=100;c['poll_ms']=100
        try:
            manager.publish(0,STATE,'test');manager.configure(0,c)
            end=time.monotonic()+3
            while time.monotonic()<end:
                observation=manager.poll(0)
                if observation['connection']=='online':break
                time.sleep(.02)
            self.assertEqual(observation['connection'],'online')
            manager.entries[0]['config']['test_fault']='offline'
            end=time.monotonic()+1
            while time.monotonic()<end:observation=manager.poll(0);time.sleep(.02)
            self.assertEqual(observation['connection'],'stale')
            self.assertEqual(observation['metrics']['position_mm'],9000)
            self.assertGreater(observation['age_ms'],100)
        finally:manager.close()
