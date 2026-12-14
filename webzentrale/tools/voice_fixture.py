"""Private integration fixture, NOT a production SIP implementation."""

import ctypes
import json
import os
import socket
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "/lab/pc")
sys.path.insert(0, "/lab/tests")
from notruf_simulator import dsp, sip
from test_software import native

role = os.environ["FIXTURE_ROLE"]
local = socket.gethostbyname(socket.gethostname())
peer = socket.gethostbyname("asterisk")
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind((local, 5070))
s.setblocking(False)
r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
r.bind((local, 40000))
r.setblocking(False)
sent = received = voice = 0
start = time.monotonic()
due = 0
seq = stamp = 0
result = {"role": role, "success": False}

if role.startswith("device"):
    core = native()
    h = core.core_new()
    core.core_config(h, local.encode(), peer.encode(), 5070, 5060, 40000)
    core.core_station(h, 1)
    core.core_dial(h, 0)
    buf = ctypes.create_string_buffer(8193)
    packet = ctypes.create_string_buffer(172)
    begun = False
    voice_at = None
    lift = "12345678" if role == "device-a" else "87654321"
    try:
        while time.monotonic() - start < 45:
            elapsed = time.monotonic() - start
            now = int(elapsed * 1000)
            core.core_tick(h, now)
            while True:
                n = core.core_sip_pop(h, buf, len(buf))
                if n <= 0:
                    break
                s.sendto(buf.raw[:n], (peer, 5060))
            try:
                while True:
                    data, addr = s.recvfrom(8192)
                    core.core_sip_rx(h, data, now)
            except BlockingIOError:
                pass
            if core.core_sip_state(h) == 2 and not begun:
                assert core.core_p100_begin(h, 1, lift.encode(), now, 0, 0)
                begun = True
            try:
                while True:
                    data, addr = r.recvfrom(2048)
                    pt, rxseq, rxstamp, ssrc, payload = dsp.parse_rtp(data)
                    if pt == 8 and len(payload) == 160:
                        pcm = dsp.decode_alaw(payload)
                        received += 1
                        core.core_audio_rx(h, pcm.ctypes.data, len(pcm), now)
                        if (
                            core.core_p100_state(h) == 4
                            and np.sqrt(np.mean(pcm.astype(float) ** 2)) > 1000
                        ):
                            voice += 1
            except BlockingIOError:
                pass
            if begun and elapsed >= due:
                due = elapsed + 0.02
                phase = core.core_p100_state(h)
                if phase == 4:
                    if voice_at is None:
                        voice_at = time.monotonic()
                    samples = np.rint(
                        5000 * np.sin((np.arange(160) + stamp) * 2 * np.pi * 440 / 8000)
                    ).astype(np.int16)
                    r.sendto(
                        dsp.rtp(samples, seq, stamp, 1234),
                        (peer, core.core_remote_rtp(h)),
                    )
                else:
                    n = core.core_rtp_out(h, packet, seq, stamp)
                    r.sendto(packet.raw[:n], (peer, core.core_remote_rtp(h)))
                seq = (seq + 1) & 65535
                stamp += 160
                sent += 1
                if phase == 6:
                    raise RuntimeError("P100 failed")
            if voice_at and time.monotonic() - voice_at > 12:
                core.core_hangup(h, now)
                for _ in range(10):
                    n = core.core_sip_pop(h, buf, len(buf))
                    if n <= 0:
                        break
                    s.sendto(buf.raw[:n], (peer, 5060))
                break
            time.sleep(0.002)
        result.update(
            success=voice > 20,
            acknowledged=voice_at is not None,
            received_audio_frames=voice,
            rtp_received=received,
            rtp_sent=sent,
        )
    except Exception as exc:  # noqa: BLE001 - record failure and always tear down the test fixture
        result["error"] = str(exc)
    finally:
        core.core_delete(h)
else:
    dialog = None
    voice_at = None
    try:
        while time.monotonic() - start < 50:
            elapsed = time.monotonic() - start
            try:
                while True:
                    raw, addr = s.recvfrom(8192)
                    message = sip.parse(raw)
                    if message.method == "INVITE":
                        ip, port = sip.audio_address(message.body, peer)
                        body = sip.sdp(local, 40000, 42)
                        to = message.headers["to"]
                        if ";tag=" not in to:
                            to += ";tag=operator"
                        response = (
                            f"SIP/2.0 200 OK\r\nVia: {message.headers['via']}\r\nFrom: {message.headers['from']}\r\nTo: {to}\r\nCall-ID: {message.headers['call-id']}\r\nCSeq: {message.headers['cseq']}\r\nContact: <sip:operator@{local}:5070>\r\nContent-Type: application/sdp\r\nContent-Length: {len(body)}\r\n\r\n"
                            + body
                        ).encode()
                        s.sendto(response, addr)
                        dialog = (ip, port)
                        voice_at = voice_at or time.monotonic()
                    elif message.method in ("OPTIONS", "BYE", "CANCEL"):
                        response = (
                            f"SIP/2.0 200 OK\r\nVia: {message.headers['via']}\r\nFrom: {message.headers['from']}\r\nTo: {message.headers['to']}\r\nCall-ID: {message.headers['call-id']}\r\nCSeq: {message.headers['cseq']}\r\nContent-Length: 0\r\n\r\n"
                        ).encode()
                        s.sendto(response, addr)
                        if message.method == "BYE":
                            dialog = None
            except BlockingIOError:
                pass
            try:
                while True:
                    data, addr = r.recvfrom(2048)
                    pt, _, _, _, payload = dsp.parse_rtp(data)
                    if pt == 8:
                        received += 1
                        pcm = dsp.decode_alaw(payload)
                        if np.sqrt(np.mean(pcm.astype(float) ** 2)) > 1000:
                            voice += 1
            except BlockingIOError:
                pass
            if dialog and elapsed >= due:
                due = elapsed + 0.02
                pcm = np.rint(
                    5000 * np.sin((np.arange(160) + stamp) * 2 * np.pi * 880 / 8000)
                ).astype(np.int16)
                r.sendto(dsp.rtp(pcm, seq, stamp, 4321), dialog)
                seq = (seq + 1) & 65535
                stamp += 160
                sent += 1
            if voice_at and time.monotonic() - voice_at > 16:
                break
            time.sleep(0.002)
        result.update(
            success=voice > 20,
            received_audio_frames=voice,
            rtp_received=received,
            rtp_sent=sent,
        )
    except Exception as exc:  # noqa: BLE001 - record failure and always tear down the test fixture
        result["error"] = str(exc)
Path("/results/" + role + ".json").write_text(json.dumps(result), encoding="utf-8")
print(json.dumps(result))
raise SystemExit(0 if result["success"] else 1)
