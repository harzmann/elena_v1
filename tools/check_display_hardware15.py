"""Explicitly selected central: normal flash and 125 s active-load observation."""
from pathlib import Path
import argparse,hashlib,json,sys,time
from unittest.mock import patch
ROOT=Path(__file__).absolute().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.usb_config import USBDevice
from notruf_simulator import flash
p=argparse.ArgumentParser();p.add_argument('--port',required=True);p.add_argument('--flash',action='store_true');p.add_argument('--duration',type=int,default=125);p.add_argument('--version',default='0.11.5');p.add_argument('--out',type=Path,default=ROOT/'output/software_v11_speichern');args=p.parse_args()
OUT=args.out;PROOF=OUT/'Pruefungen';PROOF.mkdir(exist_ok=True)
u=USBDevice()
def sample(s):
    return {k:s.get(k) for k in ['version','uptime_ms','reset_reason','last_task_watchdog','display','touch','wifi_connected','ip','free_heap','elena','lift_simulator','status_icons','p100_state','service']}
try:
    before=u.connect(args.port)['status'];assert before['role']=='ZENTRALE'
    assert before['p100_state']=='IDLE' and not before['service']['active']
    assert before['active_station']<0 and not before['fahrkorb']['pending'] and not before['maschinenraum']['pending'],'Pending/active station call: stop'
    config_before=u.request('config_get')['config']
finally:u.close()
proof={'port':args.port,'before':sample(before),'flashed':args.flash,'samples':[],'visual_confirmation':False,'success':False,'usb_status_retries':0}
files=[OUT/'firmware/zentrale'/name for name in ['bootloader.bin','partitions.bin','firmware.bin']]
proof['flashed_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
if args.flash:
    with (PROOF/'Flash.log').open('w',encoding='utf-8') as log:
        with patch.object(flash,'images',return_value=files):flash.program(args.port,'zentrale',output=lambda s:log.write(s+'\n'))
    time.sleep(3)
try:
    status=None
    for attempt in range(15):
        try:status=u.connect(args.port)['status'];break
        except Exception:u.close();time.sleep(1)
    assert status is not None,'No USB status after restart'
    assert status['version']==args.version,status['version']
    proof['public_configuration_unchanged']=config_before==u.request('config_get')['config']
    assert proof['public_configuration_unchanged']
    started=time.monotonic()
    while True:
        try:status=u.request('status')['status']
        except TimeoutError:
            # Only retry this read-only diagnostic; never replay a write/call.
            proof['usb_status_retries']+=1
            if proof['usb_status_retries']>2:raise
            u.close();status=u.connect(args.port)['status']
        proof['samples'].append(sample(status))
        (PROOF/'Hardware_Display.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
        if time.monotonic()-started>=args.duration:break
        time.sleep(3)
    for s in proof['samples']:
        assert all(s['display'][k] for k in ['buffered','psram_xip','rgb_isr_iram_safe','tls_external_alloc'])
        assert not s['display']['frozen'] and s['display']['input_polling']
    times=[s['uptime_ms'] for s in proof['samples']]
    proof['no_restart_observed']=all(b>a for a,b in zip(times,times[1:])) and proof['samples'][0]['reset_reason']!=6
    proof['frames_advanced']=status['display']['frames']>proof['samples'][0]['display']['frames']
    proof['active_simulator']=status['lift_simulator']['enabled'] and status['lift_simulator']['running']
    proof['active_telemetry']=status['elena']['enabled'] and status['elena']['storage_ready']
    proof['success']=proof['no_restart_observed'] and proof['frames_advanced'] and proof['active_simulator'] and proof['active_telemetry']
    proof['telemetry_delivered']=status['elena']['accepted']>0
    (PROOF/'Hardware_Display.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in proof.items() if k not in ['before','samples','flashed_sha256']},ensure_ascii=False))
    print(json.dumps(sample(status),ensure_ascii=False))
finally:u.close()
