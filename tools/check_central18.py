"""Selected central: preserve settings, verify real SNTP/RTC and SD diagnostic readback."""
from pathlib import Path
import argparse,sys,time,json,hashlib,base64
from unittest.mock import patch
ROOT=Path(__file__).absolute().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.usb_config import USBDevice
from notruf_simulator import flash
p=argparse.ArgumentParser();p.add_argument('--port',required=True);p.add_argument('--flash',action='store_true');p.add_argument('--duration',type=int,default=125);a=p.parse_args()
OUT=ROOT/'output/software_v11_rtc_station';PROOF=OUT/'Pruefungen';PROOF.mkdir(exist_ok=True)
u=USBDevice()
def sample(s):return {k:s.get(k) for k in ['role','version','uptime_ms','reset_reason','last_task_watchdog','wifi_connected','ip','display','touch','hardware','clock_sync','elena','lift_simulator','free_heap']}
try:
    before=u.connect(a.port)['status'];assert before['role']=='ZENTRALE'
    assert before['p100_state']=='IDLE' and not before['service']['active'] and before['active_station']<0
    assert not before['fahrkorb']['pending'] and not before['maschinenraum']['pending']
    config=u.request('config_get')['config']
finally:u.close()
proof={'port':a.port,'flashed':a.flash,'before':sample(before),'samples':[],'usb_status_retries':0,'success':False}
files=[OUT/'firmware/zentrale'/n for n in ['bootloader.bin','partitions.bin','firmware.bin']]
proof['flashed_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
if a.flash:
    with (PROOF/'Zentrale_Flash.log').open('w',encoding='utf-8') as log:
        with patch.object(flash,'images',return_value=files):flash.program(a.port,'zentrale',output=lambda s:log.write(s+'\n'))
    time.sleep(2)
try:
    status=None
    for attempt in range(15):
        try:status=u.connect(a.port)['status'];break
        except Exception:u.close();time.sleep(1)
    assert status and status['version']=='0.11.8',status
    proof['public_configuration_unchanged']=config==u.request('config_get')['config'];assert proof['public_configuration_unchanged']
    start=time.monotonic()
    while True:
        try:status=u.request('status')['status']
        except TimeoutError:
            proof['usb_status_retries']+=1
            if proof['usb_status_retries']>2:raise
            u.close();status=u.connect(a.port)['status']
        proof['samples'].append(sample(status))
        (PROOF/'Zentrale_Hardware.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
        if time.monotonic()-start>=a.duration:break
        time.sleep(3)
    ss=proof['samples'];c=status['clock_sync'];h=status['hardware']
    proof['no_restart_observed']=all(y['uptime_ms']>x['uptime_ms'] for x,y in zip(ss,ss[1:]))
    proof['ntp_received']=c['ntp_received'];proof['rtc_synced']=c['rtc_synced'] and c['rtc_writes']>0 and h['rtc']
    proof['clock_consistent']=abs(c['system_utc']-h['epoch_utc'])<=3 and abs(c['system_utc']-int(time.time()))<=5
    proof['simulator_time_policy']=all(not s['lift_simulator']['running'] or s['lift_simulator']['paused'] or s['clock_sync']['time_valid'] for s in ss)
    proof['buffered']=all(all(s['display'][k] for k in ['buffered','psram_xip','rgb_isr_iram_safe','tls_external_alloc']) for s in ss)
    proof['frames_advanced']=ss[-1]['display']['frames']>ss[0]['display']['frames']
    proof['telemetry_delivered']=status['elena']['accepted']>0
    proof['historical_untimed_queue_blocked']=status['elena']['phase']=='PUFFER ZEITFEHLER'
    # Read the last 64 KiB of the real log through the same command as the tool.
    first=u.request('log_read',offset=0,limit=1);total=first['total'];offset=max(0,total-65536);raw=bytearray()
    while offset<total:
        r=u.request('log_read',offset=offset,limit=min(1024,total-offset));block=base64.b64decode(r['data_b64'],validate=True)
        raw.extend(block[:total-offset]);assert r['next_offset']>offset;offset=r['next_offset']
    text=raw.decode('utf-8',errors='replace')
    # Keep a compact proof of this release's boot only, not the site's older log.
    marker=';firmware;0.11.8';lines=text.splitlines();matches=[i for i,line in enumerate(lines) if marker in line]
    assert matches,'New firmware boot absent from SD log'
    selected='epoch_utc;boot_id;uptime_ms;event;detail\n'+'\n'.join(lines[matches[-1]:])+'\n'
    (PROOF/'Zentrale_SD_Diagnose.csv').write_text(selected,encoding='utf-8-sig')
    proof['sd_export_verified']=all(';'+event+';' in selected for event in ['firmware','clock_phase','ntp_received','rtc_ntp_synced','simulator_state','elena_phase'])
    proof['log_dropped']=h['log_dropped']
    proof['success']=all(proof[k] for k in ['public_configuration_unchanged','no_restart_observed','ntp_received','rtc_synced','clock_consistent','simulator_time_policy','buffered','frames_advanced','sd_export_verified'])
    (PROOF/'Zentrale_Hardware.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in proof.items() if k not in ['before','samples','flashed_sha256']},ensure_ascii=False));print(json.dumps(sample(status),ensure_ascii=False))
    assert proof['success']
finally:u.close()
