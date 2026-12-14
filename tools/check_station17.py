"""Selected station only: preserve configuration, flash, observe Wi-Fi/display."""
from pathlib import Path
import argparse,sys,time,json,hashlib
from unittest.mock import patch
ROOT=Path(__file__).absolute().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.usb_config import USBDevice
from notruf_simulator import flash
p=argparse.ArgumentParser();p.add_argument('--port',required=True);p.add_argument('--role',required=True,choices=['fahrkorb','maschinenraum']);p.add_argument('--flash',action='store_true');p.add_argument('--duration',type=int,default=125);a=p.parse_args()
OUT=ROOT/'output/software_v11_sprechstellen';PROOF=OUT/'Pruefungen';PROOF.mkdir(exist_ok=True)
u=USBDevice()
def sample(s):return {k:s.get(k) for k in ['role','version','uptime_ms','reset_reason','configured','wifi_connected','ip','rssi','network','wifi_diagnostics','display','touch','audio_ready','aec_ready','aec_frames','aec_fault','rx_errors','tx_errors','central_link','free_heap']}
try:
    before=u.connect(a.port)['status'];assert before['role']==a.role.upper(),before['role'];assert not(before.get('flags',0)&7) and not before.get('service_active',False),'Station busy'
    config=u.request('config_get')['config']
finally:u.close()
proof={'port':a.port,'role':a.role,'flashed':a.flash,'before':sample(before),'config':{k:config.get(k) for k in ['ssid','wifi_password_set','link_key_set','central_ip','ip_mode','touch_transform']},'samples':[],'usb_status_retries':0,'success':False,'visual_confirmation':False}
files=[OUT/'firmware'/a.role/name for name in ['bootloader.bin','partitions.bin','firmware.bin']]
proof['flashed_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
if a.flash:
    with (PROOF/(a.role+'_Flash.log')).open('w',encoding='utf-8') as log:
        with patch.object(flash,'images',return_value=files):flash.program(a.port,a.role,output=lambda s:log.write(s+'\n'))
    time.sleep(3)
try:
    status=None
    for attempt in range(15):
        try:status=u.connect(a.port)['status'];break
        except Exception:u.close();time.sleep(1)
    assert status and status['version']=='0.11.7',status
    proof['public_configuration_unchanged']=config==u.request('config_get')['config'];assert proof['public_configuration_unchanged']
    start=time.monotonic()
    while True:
        try:status=u.request('status')['status']
        except TimeoutError:
            proof['usb_status_retries']+=1
            if proof['usb_status_retries']>2:raise
            u.close();status=u.connect(a.port)['status']
        proof['samples'].append(sample(status))
        (PROOF/(a.role+'_Hardware.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
        if time.monotonic()-start>=a.duration:break
        time.sleep(3)
    times=[s['uptime_ms'] for s in proof['samples']]
    proof['no_restart_observed']=all(y>x for x,y in zip(times,times[1:]))
    proof['buffered']=all(s['display']['buffered'] and s['display']['buffer_bytes']==466*466*2 for s in proof['samples'])
    proof['frames_advanced']=status['display']['frames']>proof['samples'][0]['display']['frames']
    proof['wifi_connected']=status['wifi_connected']
    proof['wifi_started_without_pairing_key']=not config['link_key_set'] and status['wifi_connected']
    proof['audio_and_touch_ok']=status['audio_ready'] and status['touch']['communication_ok']
    proof['success']=proof['no_restart_observed'] and proof['buffered'] and proof['frames_advanced'] and proof['wifi_connected'] and proof['audio_and_touch_ok']
    (PROOF/(a.role+'_Hardware.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in proof.items() if k not in ['before','samples','config','flashed_sha256']},ensure_ascii=False));print(json.dumps(sample(status),ensure_ascii=False))
finally:u.close()
