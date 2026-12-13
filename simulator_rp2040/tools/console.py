"""USB CDC helper. Install pyserial; no disk/MSC access is used."""
import argparse,time,datetime
import serial
from serial.tools import list_ports
p=argparse.ArgumentParser(description='Aufzugssimulator USB-Konsole')
p.add_argument('--port',help='z.B. COM8');p.add_argument('--list',action='store_true');p.add_argument('--set-time',action='store_true');p.add_argument('--command',action='append',default=[])
a=p.parse_args()
if a.list:
 for x in list_ports.comports(): print(x.device,x.description)
 raise SystemExit(0)
if not a.port:p.error('--port COMx oder --list angeben')
commands=[]
if a.set_time: commands.append('TIME '+str(int(datetime.datetime.now(datetime.timezone.utc).timestamp())))
commands+=a.command
if not commands:commands=['STATUS']
with serial.Serial(a.port,115200,timeout=.15,write_timeout=2) as s:
 time.sleep(.5);s.reset_input_buffer()
 for c in commands:
  if '\n' in c or '\r' in c or len(c)>94:raise ValueError('Ein einzelner Befehl pro --command')
  print('>',c);s.write((c+'\n').encode('ascii'));s.flush();end=time.monotonic()+1.5
  while time.monotonic()<end:
   line=s.readline()
   if line:print(line.decode('utf-8',errors='replace').rstrip())
