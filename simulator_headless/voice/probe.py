#!/usr/bin/env python3
"""Copyright (c) 2026 Joerg Harzmann. Linux cloud transport reference, no audio hardware.

Only explicit type-3 check calls and private incoming callbacks are supported.
The original PCMA/P100/SIP/jitter code is used; this does not certify acoustics.
"""
import argparse
import asyncio
import ctypes as C
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import time
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent


def library():
    from verify_release import verify, native_record, sha
    expected = verify(HERE.parent)['identity']
    path = HERE.parent / 'build/libelena_voice.so'
    receipt = json.loads((HERE.parent / 'build/build-receipt.json').read_text())
    if receipt['identity'] != expected or receipt.get('voice_sha256') != sha(path) or native_record(path) != expected:
        raise ValueError('Voice library differs from verified release and finished build')
    c = C.CDLL(str(path))
    ptr, uint, text = C.c_void_p, C.c_uint, C.c_char_p
    signatures = {
        'voice_identity': (text, []), 'voice_new': (ptr, [text, text, uint, uint, uint]),
        'voice_delete': (None, [ptr]), 'voice_tick': (None, [ptr, uint]),
        'voice_sip_pop': (C.c_int, [ptr, ptr, uint]),
        'voice_sip_rx': (None, [ptr, text, uint, uint]),
        'voice_state': (C.c_int, [ptr]), 'voice_callback': (C.c_int, [ptr]),
        'voice_dial_check': (C.c_int, [ptr, uint]),
        'voice_p100_check': (C.c_int, [ptr, text, uint]),
        'voice_p100_state': (C.c_int, [ptr]), 'voice_p100_attempts': (C.c_int, [ptr]),
        'voice_remote_port': (uint, [ptr]), 'voice_hangup': (None, [ptr, uint]),
        'voice_rtp_rx': (C.c_int, [ptr, text, uint]),
        'voice_reset_playout': (None, [ptr]), 'voice_playout': (C.c_int, [ptr, uint]),
        'voice_rtp_tx': (C.c_int, [ptr, ptr, uint, uint, uint]),
        'voice_metric': (uint, [ptr, uint]),
    }
    for name, (result, args) in signatures.items():
        f = getattr(c, name); f.restype = result; f.argtypes = args
    return c


def configuration(path):
    if path.stat().st_mode & 0o077:
        raise ValueError('Private configuration must have mode 0600')
    v = json.loads(path.read_text())
    url = urlsplit(v['url'])
    if url.scheme != 'wss' or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('Verified TLS websocket URL required')
    if v.get('test_scope') != 'private-bench26' or not v.get('device_id') or not v.get('token'):
        raise ValueError('Dedicated private test configuration required')
    if v.get('ip_tos', 0) not in (0, 160, 192):
        raise ValueError('Unsupported diagnostic priority')
    if not isinstance(v.get('p100_id'), str) or len(v['p100_id']) != 8 or not v['p100_id'].isdigit():
        raise ValueError('Dedicated eight-digit P100 ID required')
    return v


def write_status(path, metrics):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(metrics, indent=2)); pending.replace(path)


async def run(args):
    import websockets
    cfg = configuration(args.config); core = library(); start = time.monotonic()
    now = lambda: int((time.monotonic() - start) * 1000) & 0xffffffff
    metrics = dict(connected=False, reference_only=True, acoustic_test=False,
                   received=0, transmitted=0, scheduler_missed=0, receive_gap_ms=0,
                   send_max_ms=0, callbacks=0, p100_failed=False, check_acknowledged=False,
                   heartbeats_sent=0, heartbeats_received=0)
    h = None; out = C.create_string_buffer(9000); packet = C.create_string_buffer(2048)
    ssl_context = ssl.create_default_context()
    async with websockets.connect(cfg['url'], ssl=ssl_context,
            subprotocols=['elena-voice-v1'], extra_headers={
                'Authorization': 'Bearer ' + cfg['token'], 'X-ELENA-Device-Id': cfg['device_id']},
            max_size=9000, max_queue=8, write_limit=16384,
            ping_interval=20, ping_timeout=20, close_timeout=3) as ws:
        hello = json.loads(await asyncio.wait_for(ws.recv(), 15))
        if hello.get('device_id') != cfg['device_id'] or hello.get('protocol') != 'elena-voice-v1' or hello.get('p100_id') != cfg['p100_id']:
            raise ValueError('Unexpected device hello')
        sock = ws.transport.get_extra_info('socket')
        level, option = (socket.IPPROTO_IPV6, socket.IPV6_TCLASS) if sock.family == socket.AF_INET6 else (socket.IPPROTO_IP, socket.IP_TOS)
        sock.setsockopt(level, option, cfg.get('ip_tos', 0))
        h = core.voice_new(hello['local_ip'].encode(), hello['peer_ip'].encode(),
                           hello['sip_port'], hello['rtp_port'], int.from_bytes(os.urandom(4), 'little') or 1)
        metrics['connected'] = True
        async def send(frame):
            at = time.monotonic(); await asyncio.wait_for(ws.send(frame), 3)
            metrics['send_max_ms'] = max(metrics['send_max_ms'], (time.monotonic() - at) * 1000)
        async def reader():
            previous = None
            async for frame in ws:
                if not isinstance(frame, bytes) or len(frame) < 3:
                    continue
                if frame == b'\x00\x00\x00':
                    metrics['heartbeats_received'] += 1
                elif frame[0] == 1:
                    core.voice_sip_rx(h, frame[3:], len(frame) - 3, now())
                elif frame[0] == 2:
                    at = time.monotonic()
                    if previous is not None:
                        metrics['receive_gap_ms'] = max(metrics['receive_gap_ms'], (at - previous) * 1000)
                    previous = at; metrics['received'] += 1
                    core.voice_rtp_rx(h, frame[3:], len(frame) - 3)
        task = asyncio.create_task(reader())
        seq = stamp = 0; ssrc = int.from_bytes(os.urandom(4), 'little') or 1
        due = time.monotonic(); report_due = due; heartbeat_due = due + 10
        previous_state = 0; check_started = False
        if args.check_call:
            data = cfg.get('p100_id', '')
            if not data.isdigit() or len(data) != 8:
                raise ValueError('Type-3 check requires dedicated P100 ID')
            if not core.voice_dial_check(h, now()):
                raise RuntimeError('Check call rejected')
        try:
            while time.monotonic() - start < args.seconds:
                if task.done():
                    await task
                    raise ConnectionError('Transport closed')
                core.voice_tick(h, now())
                if time.monotonic() >= heartbeat_due:
                    await send(b'\x00\x00\x00')
                    metrics['heartbeats_sent'] += 1; heartbeat_due = time.monotonic() + 10
                while True:
                    n = core.voice_sip_pop(h, out, len(out))
                    if n < 0: raise ValueError('SIP frame exceeds bound')
                    if not n: break
                    await send(b'\x01' + struct.pack('!H', 5060) + out.raw[:n])
                state = core.voice_state(h)
                if state == 2 and previous_state != 2:
                    core.voice_reset_playout(h); due = time.monotonic(); seq = stamp = 0
                previous_state = state
                if core.voice_callback(h): metrics['callbacks'] += 1
                if args.check_call and state == 2 and not check_started:
                    check_started = bool(core.voice_p100_check(h, cfg['p100_id'].encode(), now()))
                    if not check_started: raise RuntimeError('Check start rejected')
                if state == 2 and time.monotonic() >= due:
                    at = time.monotonic(); skipped = max(0, int((at - due) / .02))
                    metrics['scheduler_missed'] += skipped
                    due += (skipped + 1) * .02
                    core.voice_playout(h, now())
                    n = core.voice_rtp_tx(h, packet, seq, stamp, ssrc)
                    await send(b'\x02' + struct.pack('!H', core.voice_remote_port(h)) + packet.raw[:n])
                    seq = (seq + 1) & 65535; stamp = (stamp + 160) & 0xffffffff
                    metrics['transmitted'] += 1
                    phase = core.voice_p100_state(h)
                    if check_started and phase in (4, 5):
                        metrics['check_acknowledged'] = True; core.voice_hangup(h, now())
                    if check_started and phase == 6:
                        metrics['p100_failed'] = True; raise RuntimeError('P100 check failed')
                if time.monotonic() >= report_due:
                    report_due += 1
                    metrics.update(elapsed_s=round(time.monotonic() - start, 3), sip_state=state,
                        p100_attempts=core.voice_p100_attempts(h),
                        jitter={name: core.voice_metric(h, i) for i, name in enumerate(('lost', 'late', 'overflow', 'resync', 'queued'))})
                    write_status(args.output, metrics)
                await asyncio.sleep(.002)
        finally:
            task.cancel(); await asyncio.gather(task, return_exceptions=True)
            core.voice_delete(h)
            metrics['connected'] = False; write_status(args.output, metrics)
    return metrics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, default=Path('/etc/elena-voice-lab.json'))
    p.add_argument('--output', type=Path, default=Path('/var/lib/elena-voice-lab/status.json'))
    p.add_argument('--seconds', type=int, default=1800)
    p.add_argument('--check-call', action='store_true', help='Explicit dedicated type-3 check only')
    p.add_argument('--verify-only', action='store_true')
    a = p.parse_args()
    if a.verify_only:
        library(); print('Verified native voice reference; no connection made'); return
    if not 1 <= a.seconds <= 86400: p.error('seconds must be 1..86400')
    asyncio.run(run(a))


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(HERE.parent))
    main()
