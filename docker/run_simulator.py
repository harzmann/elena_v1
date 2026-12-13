"""The actual headless P100 receiver in its own, unpublished container."""
import socket,time,json,signal
from pathlib import Path
from notruf_simulator.server import Simulator,Settings
dest=Path('/lab/reports');dest.mkdir(exist_ok=True)
deadline=time.monotonic()+60
while True:
    try:peer=socket.gethostbyname('tests');break
    except socket.gaierror:
        if time.monotonic()>deadline:raise
        time.sleep(.2)
local=socket.gethostbyname(socket.gethostname())
server=Simulator(Settings(bind_ip=local,allowed_ip=peer,sip_port=5080,rtp_port=41000,log_dir=str(dest)))
running=True
def stop(*args):
    global running
    running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
server.start();(dest/'ready.json').write_text(json.dumps({'local':local,'allowed':peer}))
try:
    while running:time.sleep(.1)
finally:
    server.stop();(dest/'simulator.json').write_text(json.dumps({'status':server.snapshot(),'events':server.events,'errors':server.errors},indent=2))
