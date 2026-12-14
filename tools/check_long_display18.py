"""Observe active central beyond the reported five-minute flicker interval."""
from pathlib import Path
import json,sys,time
ROOT=Path(__file__).absolute().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.usb_config import USBDevice
OUT=ROOT/'output/software_v11_rtc_station/Pruefungen';u=USBDevice()
proof={'samples':[],'success':False,'usb_read_retries':0,'diagnostics':[]}
started=time.monotonic()
control=OUT/'Display_Vergleich.json';applied=None
try:
    u.connect('COM3')
    while True:
        if control.exists():
            requested=json.loads(control.read_text(encoding='utf-8'))
            if requested!=applied:
                u.request('display_diagnostic',**requested);applied=requested
                proof['diagnostics'].append({'monotonic':time.monotonic(),**requested})
        try:s=u.request('status')['status']
        except TimeoutError:
            proof['usb_read_retries']+=1
            if proof['usb_read_retries']>2:raise
            continue
        proof['samples'].append({k:s.get(k) for k in ['version','uptime_ms','reset_reason','display','touch','hardware','elena','clock_sync','lift_simulator','free_heap']})
        (OUT/'Zentrale_Langlauf.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
        if time.monotonic()-started>=480:break
        time.sleep(5)
    ss=proof['samples'];proof['no_restart_observed']=all(y['uptime_ms']>x['uptime_ms'] for x,y in zip(ss,ss[1:]));proof['success']=proof['no_restart_observed'] and s['clock_sync']['time_valid'] and s['elena']['accepted']>0
    (OUT/'Zentrale_Langlauf.json').write_text(json.dumps(proof,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in proof.items() if k!='samples'}))
finally:
    # Never leave a temporary frozen display behind after the experiment.
    if applied and applied.get('freeze'):u.request('display_diagnostic',freeze=False)
    u.close()
