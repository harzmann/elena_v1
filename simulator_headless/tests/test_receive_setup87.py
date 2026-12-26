"""Copyright (c) 2026 Joerg Harzmann. Receive CPU persistence, idle guards and protected helper replies."""
import json,os,socket,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voice.central_receive_setup import configure,cpu_mask
from voice.central_ipc import request


class ReceiveSetup(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  p=self.root/'devices/system/cpu/online';p.parent.mkdir(parents=True);p.write_text('0-3')
  self.queue=self.root/'class/net/eth0/queues/rx-0/rps_cpus';self.queue.parent.mkdir(parents=True);self.queue.write_text('0\n')
 def tearDown(self):self.tmp.cleanup()
 def test_single_receive_cpu_and_idempotent_busy_operation(self):
  r=configure(self.root,allowed=lambda:True);self.assertEqual(r['cpu_mask'],'4');self.assertEqual(self.queue.read_text(),'4\n')
  def denied():raise AssertionError('No control request needed for unchanged state')
  self.assertEqual(configure(self.root,allowed=denied)['changed'],[])
 def test_active_call_defers_every_change(self):
  r=configure(self.root,allowed=lambda:False);self.assertTrue(r['deferred']);self.assertEqual(self.queue.read_text(),'0\n')
 def test_fallback_cpu_and_interface_validation(self):
  self.assertEqual(cpu_mask('0'),'1');self.assertEqual(cpu_mask('0-1'),'1');self.assertEqual(cpu_mask('1,3'),'2')
  for name in ('..','../eth0','eth0/queues'):
   with self.assertRaises(ValueError):configure(self.root,interface=name)
 def test_unsupported_queue_is_reported_without_blocking_startup(self):
  with patch.object(Path,'write_text',side_effect=PermissionError):r=configure(self.root,allowed=lambda:True)
  self.assertEqual(r['changed'],[]);self.assertEqual(r['errors'][0]['error'],'PermissionError')


@unittest.skipUnless(hasattr(socket,'AF_UNIX') and getattr(os,'geteuid',lambda:1)()==0,'Linux root IPC ownership test')
class RootReply(unittest.TestCase):
 def test_bounded_large_diagnostic_reply_is_not_truncated(self):
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);path=root/'server.sock';server=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);server.bind(str(path));server.settimeout(3)
   reply={'diagnostics':'x'*20000}
   def serve():
    raw,addr=server.recvfrom(1024);server.sendto(json.dumps({'ok':True,'result':reply}).encode(),addr)
   worker=threading.Thread(target=serve);worker.start()
   try:self.assertEqual(request({'action':'status'},path=str(path),runtime=str(root)),reply)
   finally:server.close();worker.join(3)
 def test_root_client_socket_has_the_server_group_and_gets_a_reply(self):
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);path=root/'server.sock';server=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);server.bind(str(path));server.settimeout(3)
   os.chown(path,-1,10001);seen={}
   def serve():
    raw,addr=server.recvfrom(1024);seen['group']=Path(addr).stat().st_gid;seen['request']=json.loads(raw)
    server.sendto(b'{"ok":true,"result":{"allowed":true}}',addr)
   worker=threading.Thread(target=serve);worker.start()
   try:
    self.assertTrue(request({'action':'network_permit'},path=str(path),runtime=str(root))['allowed'])
    worker.join(3);self.assertEqual(seen['group'],10001);self.assertEqual(seen['request'],{'action':'network_permit'})
   finally:server.close();worker.join(3)


if __name__=='__main__':unittest.main()
