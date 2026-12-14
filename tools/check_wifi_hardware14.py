"""Selected central only: optional normal DIO flash, then USB WLAN diagnosis.

No configuration writes, credential reads or real call requests.
"""
from pathlib import Path
import argparse,hashlib,json,sys,time
from unittest.mock import patch
ROOT=Path(__file__).absolute().parents[1]
sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.usb_config import USBDevice
from notruf_simulator import flash

p=argparse.ArgumentParser();p.add_argument('--port',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--flash',action='store_true');args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
u=USBDevice()
try:
    before=u.connect(args.port)['status']
    assert before['role']=='ZENTRALE',before['role']
    assert before['p100_state']=='IDLE' and not before['service']['active'],'Active call/service: stop'
    config_before=u.request('config_get')['config']
finally:u.close()
proof={'port':args.port,'before':{k:before.get(k) for k in ['version','configured','wifi_connected','ip','uptime_ms']},'flashed':args.flash,'samples':[]}
if args.flash:
    folder=args.out.parent/'firmware/zentrale'
    files=[folder/name for name in ['bootloader.bin','partitions.bin','firmware.bin']]
    assert all(f.is_file() for f in files)
    proof['flashed_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    with (args.out/'Flash.log').open('w',encoding='utf-8') as log:
        with patch.object(flash,'images',return_value=files):flash.program(args.port,'zentrale',output=lambda s:log.write(s+'\n'))
    time.sleep(3)
try:
    last=None
    for attempt in range(12):
        try:
            u.connect(args.port);last=u.request('status')['status'];break
        except Exception:
            u.close();time.sleep(1)
    assert last is not None,'No USB status after restart'
    assert last['version']=='0.11.4',last['version']
    proof['public_configuration_unchanged']=config_before==u.request('config_get')['config']
    assert proof['public_configuration_unchanged']
    u.request('wifi_diagnose')
    for attempt in range(24):
        last=u.request('status')['status'];diag=last['wifi_diagnostics']
        proof['samples'].append({'uptime_ms':last['uptime_ms'],'wifi_connected':last['wifi_connected'],'diagnosis':diag})
        if not diag['running']:break
        time.sleep(1)
    for attempt in range(3):
        time.sleep(2);last=u.request('status')['status']
        proof['samples'].append({'uptime_ms':last['uptime_ms'],'wifi_connected':last['wifi_connected'],'diagnosis':last['wifi_diagnostics']})
    proof['after']={k:last.get(k) for k in ['version','configured','wifi_connected','ip','uptime_ms','reset_reason','touch','display','network','p100_state','service']}
    proof['success']=last['version']=='0.11.4' and last['display']['buffered'] and last['display']['dma_bounce_lines']==10
    proof['wlan_connected']=last['wifi_connected']
    proof['internet_elena_tested']=False
    (args.out/'Hardware_WLAN.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'hardware_start':proof['success'],'wlan_connected':proof['wlan_connected'],'after':proof['after'],'diagnosis':last['wifi_diagnostics']},ensure_ascii=False))
finally:u.close()
