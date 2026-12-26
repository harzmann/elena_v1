#!/usr/bin/env python3
"""Copyright (c) 2026 Joerg Harzmann. Stable kernel receive CPU; never change steering during a call."""
import argparse,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voice.central_ipc import request


def cpu_mask(text):
    online=set()
    for item in text.strip().split(','):
        parts=item.split('-');lo=int(parts[0]);hi=int(parts[-1])
        if not 0<=lo<=hi<4096:raise ValueError('Invalid online CPU list')
        online.update(range(lo,hi+1))
    cpu=2 if 2 in online else min(online)
    return format(1<<cpu,'x')


def permit():
    if not Path('/run/elena-central/control.sock').exists():return True
    try:return bool(request({'action':'network_permit'},runtime='/run/elena-central')['allowed'])
    except (OSError,ValueError,KeyError):return False


def configure(sysfs=Path('/sys'),interface=None,allowed=permit):
    if interface is not None and (interface in ('.','..') or not re.fullmatch(r'[A-Za-z0-9_.-]{1,15}',interface)):raise ValueError('Invalid interface')
    mask=cpu_mask((sysfs/'devices/system/cpu/online').read_text());changes=[]
    devices=[sysfs/'class/net'/interface] if interface is not None else sorted((sysfs/'class/net').iterdir())
    for device in devices:
        if device.name=='lo':continue
        for path in sorted((device/'queues').glob('rx-*/rps_cpus')):
            before=path.read_text().strip()
            if int(before.replace(',',''),16)!=int(mask,16):changes.append((path,before))
    if changes and not allowed():return {'deferred':True,'reason':'call active or control unavailable','changed':[]}
    result={'cpu_mask':mask,'changed':[],'errors':[]}
    for path,before in changes:
        try:
            path.write_text(mask+'\n');after=path.read_text().strip()
            if int(after.replace(',',''),16)!=int(mask,16):raise OSError('Receive CPU readback mismatch')
            result['changed'].append({'path':str(path),'before':before,'after':after})
        except OSError as error:result['errors'].append({'path':str(path),'error':type(error).__name__})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--interface');a=p.parse_args()
    try:
        result=configure(interface=a.interface)
        if result.get('changed') or result.get('errors'):print(json.dumps(result),flush=True)
    except (OSError,ValueError) as error:
        # A tuning failure must not stop emergency service startup.
        print(json.dumps({'receive_setup_error':type(error).__name__}),flush=True)


if __name__=='__main__':main()
