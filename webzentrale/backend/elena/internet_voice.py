"""Authenticated outbound WSS datagram relay. No public SIP or arbitrary UDP targets.

Each preprovisioned cloud slot has a fixed private SIP/RTP socket pair. Asterisk
identifies the device by private source IP AND port; one device cannot select
another device's slot, endpoint or destination. Secrets stay in HTTP headers.
"""

import asyncio
import httpx
import logging
import re
import struct
import time
from collections import OrderedDict, deque
from starlette import websockets as ws_api
from fastapi import APIRouter, Depends, Header, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from . import models as m
from .auth import device_auth, digest_token
from .db import factory
from .settings import settings

router = APIRouter()
voice_router = APIRouter()
SLOT_COUNT = 25
BASE_PORT = 24000
AST_SIP_PORT = 5060
RTP_RANGE = range(10000, 10040)
ENDPOINT = re.compile(r"^internet(0[1-9]|1[0-9]|2[0-5])$")


def slot_of(endpoint):
    found = ENDPOINT.fullmatch(endpoint or "")
    return int(found[1]) if found else None


def hello(slot, identity, p100):
    cfg = settings()
    return {
        "protocol": "elena-voice-v1",
        "device_id": identity,
        "p100_id": p100,
        "local_ip": cfg.voice_relay_address,
        "peer_ip": cfg.voice_asterisk_address,
        "sip_port": BASE_PORT + 2 * slot,
        "rtp_port": BASE_PORT + 2 * slot + 1,
        "peer_sip_port": AST_SIP_PORT,
        "endpoint": f"internet{slot:02d}",
    }


def validate_sip(data, slot):
    """Keep the advertised return path in this authenticated slot, reject injection."""
    if len(data) > 8192 or b"\0" in data:
        raise ValueError("Invalid SIP length")
    try:
        head, body = data.decode("ascii").split("\r\n\r\n", 1)
    except (ValueError, UnicodeError):
        raise ValueError("Invalid SIP framing") from None
    lines = head.split("\r\n")
    fields = {}
    for line in lines[1:]:
        if not line or line[0].isspace() or ":" not in line:
            raise ValueError("Invalid SIP header")
        key, value = line.split(":", 1)
        key = key.strip().lower()
        if key in fields:
            raise ValueError("Duplicate SIP header")
        fields[key] = value.strip()
    if not {"via", "from", "to", "call-id", "cseq", "content-length"} <= fields.keys():
        raise ValueError("Missing SIP headers")
    if fields["content-length"] != str(len(body.encode("ascii"))):
        raise ValueError("Invalid SIP content length")
    cfg = settings()
    local = f"{cfg.voice_relay_address}:{BASE_PORT + 2 * slot}"
    if not lines[0].startswith("SIP/2.0 "):
        method, uri, version = lines[0].split(" ")
        if method not in {"INVITE", "ACK", "CANCEL", "BYE", "OPTIONS"} or version != "SIP/2.0":
            raise ValueError("Unsupported method")
        if uri != f"sip:leitstelle@{cfg.voice_asterisk_address}:5060":
            raise ValueError("Invalid destination")
    if fields.get("contact") not in {None, f"<sip:zentrale@{local}>"}:
        raise ValueError("Invalid SIP contact")
    if "route" in fields or "record-route" in fields or "refer-to" in fields:
        raise ValueError("Routing is not allowed")
    if body:
        if fields.get("content-type", "").lower() != "application/sdp":
            raise ValueError("Unsupported body")
        connections = [x for x in body.split("\r\n") if x.startswith("c=")]
        media = [x for x in body.split("\r\n") if x.startswith("m=")]
        if connections != [f"c=IN IP4 {cfg.voice_relay_address}"] or media != [
            f"m=audio {BASE_PORT + 2 * slot + 1} RTP/AVP 8"
        ]:
            raise ValueError("Invalid media return path")
    return data


def unpack_frame(frame, slot):
    if not isinstance(frame, bytes) or len(frame) < 3 or len(frame) > 8195:
        raise ValueError("Invalid voice frame")
    kind, port = frame[0], struct.unpack("!H", frame[1:3])[0]
    data = frame[3:]
    if kind == 0 and port == 0 and not data:
        return kind, port, data
    if kind == 1 and port == AST_SIP_PORT:
        return kind, port, validate_sip(data, slot)
    if kind == 2 and port in RTP_RANGE and 12 <= len(data) <= 1500 and data[0] >> 6 == 2 and data[1] & 127 == 8:
        return kind, port, data
    raise ValueError("Invalid voice destination or payload")


class Datagram(asyncio.DatagramProtocol):
    def __init__(self, kind, owner):
        self.kind, self.owner = kind, owner

    def datagram_received(self, data, addr):
        cfg = settings()
        if addr[0] != cfg.voice_asterisk_address:
            return
        if self.kind == 1 and (addr[1] != AST_SIP_PORT or len(data) > 8192):
            return
        if self.kind == 2 and (addr[1] not in RTP_RANGE or len(data) > 1500):
            return
        queue = self.owner.sip if self.kind == 1 else self.owner.media
        if queue.full():
            if self.kind == 1:
                self.owner.failed.set()
                return
            queue.get_nowait()
        queue.put_nowait((time.monotonic(), bytes([self.kind]) + struct.pack("!H", addr[1]) + data))
        self.owner.available.set()


class Session:
    def __init__(self):
        self.sip, self.media = asyncio.Queue(12), asyncio.Queue(8)
        self.available, self.failed = asyncio.Event(), asyncio.Event()
        self.transports = []
        self.operator_states = False
        self.state_sequence = 0

    async def open(self, slot):
        loop = asyncio.get_running_loop()
        try:
            for kind in (1, 2):
                transport, _ = await loop.create_datagram_endpoint(
                    lambda k=kind: Datagram(k, self),
                    local_addr=(settings().voice_relay_address, BASE_PORT + 2 * slot + kind - 1),
                )
                self.transports.append(transport)
        except BaseException:
            self.close()
            raise

    def close(self):
        for transport in self.transports:
            transport.close()

    async def send(self, websocket):
        while not self.failed.is_set():
            await self.available.wait()
            self.available.clear()
            while not self.sip.empty() or not self.media.empty():
                queue = self.sip if not self.sip.empty() else self.media
                at, frame = queue.get_nowait()
                if isinstance(frame,dict):
                    await asyncio.wait_for(websocket.send_json(frame),2)
                    continue
                if frame[0] == 2 and time.monotonic() - at > 0.16:
                    continue
                await asyncio.wait_for(websocket.send_bytes(frame), 2)


active = {}
auth_attempts = OrderedDict()
log = logging.getLogger("elena.internet_voice")


def publish_call_state(endpoint, dialog, state):
    slot=slot_of(endpoint)
    session=active.get(slot)
    if not session:
        return
    if not session.operator_states or not dialog:
        log.warning("Operator state omitted for %s: negotiated=%s, dialog_present=%s", endpoint,session.operator_states,bool(dialog))
        return
    session.state_sequence+=1
    frame={"event":"operator_state","sip_call_id":dialog,"sequence":session.state_sequence,"state":state}
    try:
        session.sip.put_nowait((time.monotonic(),frame))
        session.available.set()
    except asyncio.QueueFull:
        session.failed.set()  # A lost state must never leave a false speaking indicator.


def authenticated(identity, credential_hash, endpoint=None):
    with factory()() as db:
        # Authentication never needs the potentially large latest telemetry JSON.
        device = db.execute(
            select(m.Device.kind, m.Device.sip_endpoint, m.Device.p100_id).where(
                m.Device.id == identity, m.Device.enabled, m.Device.credential_hash == credential_hash
            )
        ).one_or_none()
        if (
            not device
            or device.kind != "elena"
            or not slot_of(device.sip_endpoint)
            or not re.fullmatch(r"[0-9]{8}", device.p100_id or "")
        ):
            return None
        if endpoint is not None and device.sip_endpoint != endpoint:
            return None
        return device.sip_endpoint, device.p100_id


@router.get("/api/v1/ingest/voice-profile")
def profile(
    device: m.Device = Depends(device_auth), expected: str | None = Header(default=None, alias="X-ELENA-Device-Id")
):
    if expected is not None and expected != device.id:
        raise HTTPException(403, "Gerätezugang gehört nicht zur Geräte-ID")
    slot = slot_of(device.sip_endpoint)
    if device.kind != "elena" or not slot:
        return {"configured": False}
    return {
        "configured": True,
        "protocol": "elena-voice-v1",
        "device_id": device.id,
        "p100_id": device.p100_id,
        "websocket_path": "/api/v1/ingest/voice",
        "transport": "wss",
        "port": 443,
    }


@voice_router.websocket("/api/v1/ingest/voice")
async def voice(websocket: WebSocket):
    cfg = settings()
    if not cfg.voice_relay_enabled:
        await websocket.close(code=1013)
        return
    address = websocket.client.host if websocket.client else "unknown"
    at = time.monotonic()
    attempts = auth_attempts.setdefault(address, deque())
    auth_attempts.move_to_end(address)
    while attempts and at - attempts[0] > 60:
        attempts.popleft()
    if len(attempts) >= 20:
        await websocket.close(code=1008)
        return
    attempts.append(at)
    while len(auth_attempts) > 1024:
        auth_attempts.popitem(last=False)
    identity = websocket.headers.get("x-elena-device-id", "")
    authorization = websocket.headers.get("authorization", "")
    if (
        not re.fullmatch(r"[a-f0-9-]{36}", identity)
        or not authorization.startswith("Bearer ")
        or len(authorization) > 110
    ):
        await websocket.close(code=1008)
        return
    credential = digest_token(authorization[7:])
    result = await asyncio.to_thread(authenticated, identity, credential)
    if not result:
        await websocket.close(code=1008)
        return
    attempts.clear()
    endpoint, p100 = result
    slot = slot_of(endpoint)
    if slot in active or len(active) >= SLOT_COUNT:
        await websocket.close(code=1013)
        return
    session = Session()
    session.operator_states = websocket.headers.get("x-elena-voice-features", "") == "operator-state-v1"
    active[slot] = session  # No await between reservation and duplicate check.
    sender = None
    try:
        await session.open(slot)
        await websocket.accept(
            subprotocol="elena-voice-v1" if "elena-voice-v1" in websocket.scope.get("subprotocols", []) else None
        )
        await websocket.send_json(hello(slot, identity, p100))
        sender = asyncio.create_task(session.send(websocket))
        checked, window, count = time.monotonic(), time.monotonic(), 0
        while True:
            incoming = asyncio.create_task(websocket.receive_bytes())
            done, _ = await asyncio.wait({incoming, sender}, timeout=25, return_when=asyncio.FIRST_COMPLETED)
            if incoming not in done:
                incoming.cancel()
                await asyncio.gather(incoming, return_exceptions=True)
                break
            frame = incoming.result()
            at = time.monotonic()
            if at - window >= 1:
                window, count = at, 0
            count += 1
            if count > 100:
                raise ValueError("Voice rate limit")
            kind, port, payload = unpack_frame(frame, slot)
            if at - checked >= 5:
                checked = at
                if not await asyncio.to_thread(authenticated, identity, credential, endpoint):
                    break
            if kind:
                session.transports[kind - 1].sendto(payload, (cfg.voice_asterisk_address, port))
            else:
                await websocket.send_bytes(b"\0\0\0")
    except (
        WebSocketDisconnect,
        getattr(ws_api, "WebSocketDisconnected", WebSocketDisconnect),
        ValueError,
        KeyError,
        TypeError,
        OSError,
        asyncio.TimeoutError,
    ):
        pass
    finally:
        if sender:
            sender.cancel()
            await asyncio.gather(sender, return_exceptions=True)
        session.close()
        # Tear down only this slot's channels before making the slot reusable.
        if cfg.ari_enabled:
            try:
                async with httpx.AsyncClient(
                    base_url=cfg.ari_url + "/", auth=(cfg.ari_user, cfg.ari_password), timeout=2
                ) as ari:
                    response = await ari.get("channels")
                    if response.status_code == 200:
                        for channel in response.json():
                            if channel.get("name", "").startswith("PJSIP/" + endpoint + "-"):
                                await ari.delete("channels/" + channel["id"])
            except (httpx.HTTPError, ValueError, KeyError):
                pass
        if active.get(slot) is session:
            active.pop(slot, None)
        try:
            await websocket.close(code=1000)
        except (
            RuntimeError,
            WebSocketDisconnect,
            getattr(ws_api, "WebSocketDisconnected", WebSocketDisconnect),
            OSError,
        ):
            pass
