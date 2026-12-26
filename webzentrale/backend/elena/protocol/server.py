"""Asterisk ARI + chan_websocket bridge, bounded to the pilot call workload.

P100 is decoded from in-band PCMA audio. No audio is stored. The configured
PJSIP device endpoints must use dtmf_mode=none so Asterisk does not squelch tones.
"""

import asyncio
import base64
import contextlib
import hmac
import json
import logging
import re
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from uuid import uuid4
import httpx
import websockets
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict
from .dsp import Dtmf, ToneStream, decode_alaw, encode_alaw
from .p100 import Collector
from ..auth import internal_auth
from ..settings import settings
from ..logging_utils import protect_websocket_logs
from ..internet_voice import voice_router, publish_call_state
from ..db import factory

protect_websocket_logs()

log = logging.getLogger("elena.protocol")


@dataclass
class Session:
    channel: str
    endpoint: str
    bridge: str
    media: str = ""
    created: float = field(default_factory=time.monotonic)
    approved: bool = False
    kind: str = "unknown"
    raw: str = ""
    operators: set = field(default_factory=set)
    operator_endpoints: dict = field(default_factory=dict)
    pending: dict = field(default_factory=dict)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    collector: Collector = field(default_factory=Collector)
    detector: Dtmf = field(default_factory=Dtmf)
    tones: ToneStream = field(default_factory=ToneStream)
    failures: int = 0
    service_name: str = ""
    caller: str = ""
    called: str = ""
    outgoing: bool = False
    closing: bool = False
    sip_call_id: str = ""
    ready_operators: set = field(default_factory=set)
    p100_pending: bool = False


class Controller:
    def __init__(self):
        cfg = settings()
        self.ari = httpx.AsyncClient(base_url=cfg.ari_url + "/", auth=(cfg.ari_user, cfg.ari_password), timeout=5)
        self.backend = httpx.AsyncClient(
            base_url="http://api:8000", timeout=5, headers={"Authorization": "Bearer " + cfg.internal_token}
        )
        self.sessions: dict[str, Session] = {}
        self.media: dict[str, Session] = {}
        self.started: dict[str, asyncio.Event] = {}
        self.tasks = set()
        self.connected = False

    async def request(self, method, path, **params):
        response = await self.ari.request(method, path, params=params)
        response.raise_for_status()
        return response.json() if response.content else {}

    async def persist(self, path, payload):
        response = await self.backend.post(path, json=payload)
        response.raise_for_status()
        return response.json()

    async def state(self, session, value, operator_endpoint=None):
        # A StasisStart snapshot can precede publication of protocol_id. Resolve
        # the established PJSIP dialog before sending operator media state.
        if not session.sip_call_id:
            try:
                result = await self.request("GET", f"channels/{session.channel}/variable", variable="CHANNEL(pjsip,call-id)")
                session.sip_call_id = result.get("value", "")
            except httpx.HTTPError:
                log.warning("SIP dialog lookup unavailable for endpoint %s", session.endpoint)
        persisted = await self.persist(
            "/internal/calls",
            {
                "call_id": session.channel,
                "endpoint": session.endpoint,
                "state": value,
                "outgoing": session.outgoing,
                "operator_endpoint": operator_endpoint,
                "sip_call_id": session.sip_call_id,
            },
        )
        # Copyright (c) 2026 Jörg Harzmann. Keep media on the protocol loop and
        # advertise only the call state acknowledged by the persistence API.
        if (persisted.get("id") == session.channel
                and persisted.get("endpoint") == session.endpoint
                and persisted.get("state") == value
                and (not persisted.get("ended_at") or value in {"ended", "interrupted"})):
            publish_call_state(session.endpoint, session.sip_call_id, value)
        return persisted

    def spawn(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        task.add_done_callback(self.task_result)

    @staticmethod
    def task_result(task):
        if not task.cancelled() and task.exception():
            log.error("Call operation failed", exc_info=task.exception())

    async def incoming(self, channel):
        match = re.fullmatch(r"PJSIP/([a-zA-Z0-9_-]+)-[0-9a-fA-F]{8}", channel["name"])
        if not match:
            await self.request("DELETE", f"channels/{channel['id']}")
            return
        session = Session(channel["id"], match[1], "elena-" + str(uuid4()), sip_call_id=channel.get("protocol_id", ""))
        self.sessions[session.channel] = session
        try:
            # Keep capacity available for checking calls; never acknowledge an unpersisted alarm.
            if len(self.sessions) > 8:
                raise RuntimeError("Identification capacity exceeded")
            await self.state(session, "identifying")
            await self.request("POST", "bridges", bridgeId=session.bridge, type="mixing,proxy_media")
            await self.request("POST", f"channels/{session.channel}/answer")
            await self.request("POST", f"bridges/{session.bridge}/addChannel", channel=session.channel)
            session.media = "media-" + str(uuid4())
            self.media[session.media] = session
            self.started[session.media] = asyncio.Event()
            await self.request(
                "POST",
                "channels/externalMedia",
                channelId=session.media,
                app="elena",
                external_host="elena-protocol",
                transport="websocket",
                encapsulation="none",
                format="alaw",
                transport_data="f(json)",
            )
            # externalMedia creation returns before the channel has entered Stasis.
            await asyncio.wait_for(self.started[session.media].wait(), 5)
            await self.request("POST", f"bridges/{session.bridge}/addChannel", channel=session.media)
            self.started.pop(session.media, None)
        except Exception:
            await self.close(session, interrupted=True)
            raise

    async def incoming_service(self, channel, number):
        match = re.fullmatch(r"PJSIP/(service[0-9]{2})-[0-9a-fA-F]{8}", channel.get("name", ""))
        if not match or not re.fullmatch(r"[A-Za-z0-9_+.*@-]{1,128}", number):
            await self.request("DELETE", f"channels/{channel['id']}")
            return
        session = Session(channel["id"], match[1], "elena-" + str(uuid4()), approved=True, kind="service")
        self.sessions[session.channel] = session
        admitted = False
        try:
            route = await self.persist(
                "/internal/service-entry",
                {
                    "call_id": session.channel,
                    "endpoint": session.endpoint,
                    "called_number": number,
                    "caller_number": channel.get("caller", {}).get("number", "")[:80],
                },
            )
            admitted = True
            session.service_name = route["name"]
            session.caller, session.called = route["caller"], route["number"]
            if sum(bool(s.operators or s.pending) for s in self.sessions.values()) >= settings().max_voice_calls:
                raise RuntimeError("Both voice channels occupied")
            await self.request("POST", "bridges", bridgeId=session.bridge, type="mixing,proxy_media")
            await self.request("POST", f"channels/{session.channel}/ring")
            self.spawn(self.offer_service(session, route["operators"]))
        except Exception:
            if admitted:
                await self.close(session, interrupted=True)
            else:
                self.sessions.pop(session.channel, None)
                with contextlib.suppress(httpx.HTTPError):
                    await self.request("DELETE", f"channels/{session.channel}")
            raise

    async def offer_service(self, session, operators):
        for operator in operators:
            if session.closing or session.operators:
                return
            try:
                endpoint = await self.request("GET", "endpoints/PJSIP/" + operator)
                if endpoint.get("state") != "online" or endpoint.get("channel_ids"):
                    continue
                availability=await self.backend.get("/internal/operators/"+operator+"/available")
                availability.raise_for_status()
                if not availability.json().get("available"):continue
                await self.dial_operator(session, operator)
            except (httpx.HTTPError, HTTPException):
                continue
            until = time.monotonic() + 31
            while time.monotonic() < until and not session.closing and not session.operators and session.pending:
                await asyncio.sleep(0.2)
            if session.operators or session.closing:
                return
            for identity in list(session.pending):
                with contextlib.suppress(httpx.HTTPError):
                    await self.request("DELETE", "channels/" + identity)
                session.pending.pop(identity, None)
        if not session.operators and not session.closing:
            await self.close(session, interrupted=True)

    async def telegram(self, session, raw):
        if session.approved or session.p100_pending:
            return
        session.p100_pending = True
        try:
            await self._persist_telegram(session, raw)
        finally:
            session.p100_pending = False

    async def _persist_telegram(self, session, raw):
        try:
            result = await self.persist(
                "/internal/p100", {"call_id": session.channel, "endpoint": session.endpoint, "telegram": raw}
            )
            if not result.get("ack"):
                session.failures += 1
                session.tones.queue("C")
                return
        except httpx.HTTPStatusError as exc:
            session.failures += 1
            if exc.response.status_code == 422:
                session.tones.queue("C")
                return
            # Database errors/auth failures must never produce a positive tone.
            log.error("P100 persistence rejected; withholding positive acknowledgement")
            return
        except httpx.HTTPError:
            session.failures += 1
            log.error("P100 backend unreachable; withholding positive acknowledgement")
            return
        session.raw, session.kind = raw, result["kind"]
        await asyncio.sleep(0.25)
        session.tones.queue("A")
        # Allow ACK to leave the media queue before any media handover/hangup.
        await asyncio.sleep(0.5)
        session.approved = True
        if session.kind in {"check", "fault"}:
            await self.close(session)
        else:
            await self.state(session, "waiting")

    async def media_socket(self, ws):
        await ws.accept(subprotocol="media" if "media" in ws.headers.get("sec-websocket-protocol", "") else None)
        session = None
        sender = None
        try:
            first = json.loads(await asyncio.wait_for(ws.receive_text(), 5))
            if first.get("event") != "MEDIA_START" or first.get("format") != "alaw":
                await ws.close(code=1008)
                return
            session = self.media.get(first.get("channel_id"))
            if session is None:
                await ws.close(code=1008)
                return

            async def send_tones():
                next_start = time.monotonic() + 0.2
                while session.channel in self.sessions and session.media in self.media:
                    at = time.monotonic()
                    if not session.approved and not session.p100_pending and not session.collector.raw and not session.raw and at >= next_start:
                        session.tones.queue("D")
                        next_start = at + 2.5
                    # Keep a paced PCMA stream during gaps and while waiting
                    # for an operator. Silence is media, not a dead connection.
                    await ws.send_bytes(encode_alaw(session.tones.render()))
                    await asyncio.sleep(0.02)

            sender = asyncio.create_task(send_tones())
            while True:
                message = await ws.receive()
                if message["type"] == "websocket.disconnect":
                    break
                payload = message.get("bytes")
                if payload is not None and not session.approved:
                    if len(payload) > 65500:
                        await ws.close(code=1009)
                        return
                    for digit in session.detector.feed(decode_alaw(payload)):
                        raw = session.collector.digit(digit, time.monotonic())
                        if raw:
                            await self.telegram(session, raw)
        except (ValueError, asyncio.TimeoutError, WebSocketDisconnect, RuntimeError):
            log.warning("P100 media socket ended")
        finally:
            if sender:
                sender.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await sender
            if session and not session.approved and not session.closing:
                await self.close(session, interrupted=True)

    async def dial_operator(self, session, operator, replace=False):
        if any(operator in other.operator_endpoints.values() or any(pending.get("endpoint")==operator for pending in other.pending.values()) for other in self.sessions.values()):
            raise HTTPException(409,"Operator hat bereits ein Gespräch oder Gesprächsangebot")
        if (
            not (session.operators or session.pending)
            and sum(bool(s.operators or s.pending) for s in self.sessions.values()) >= settings().max_voice_calls
        ):
            raise HTTPException(409, "Beide Pilot-Sprachkanäle sind belegt")
        identity = "operator-" + str(uuid4())
        session.pending[identity] = {"endpoint": operator, "replace": replace}
        try:
            await self.request(
                "POST",
                "channels",
                channelId=identity,
                endpoint="PJSIP/" + operator,
                app="elena",
                appArgs="operator," + session.channel,
                timeout=30,
                **(
                    {
                        "callerId": "Service "
                        + session.called
                        + " <"
                        + (session.caller if re.fullmatch(r"[+0-9*#]{1,40}", session.caller) else "anonymous")
                        + ">"
                    }
                    if session.kind == "service"
                    else {}
                ),
            )
        except Exception:
            session.pending.pop(identity, None)
            raise

    async def operator_answered(self, session, channel):
        async with session.lock:
            await self._operator_answered(session,channel)

    async def _operator_answered(self, session, channel):
        pending = session.pending.pop(channel["id"], None)
        if not pending or session.closing:
            await self.request("DELETE", f"channels/{channel['id']}")
            return
        previous = set(session.operators)
        if session.kind == "service" and not previous:
            await self.request("POST", f"channels/{session.channel}/answer")
            await self.request("POST", f"bridges/{session.bridge}/addChannel", channel=session.channel)
        await self.request("POST", f"bridges/{session.bridge}/addChannel", channel=channel["id"])
        session.operators.add(channel["id"])
        session.operator_endpoints[channel["id"]]=pending["endpoint"]
        # Keep the paced silence source in the mixing bridge. SIP answer does
        # not imply ICE/DTLS media is ready; the device's RTP watchdog must
        # remain fed during handover, microphone pauses and renegotiation.
        if pending["replace"]:
            for old in previous:
                with contextlib.suppress(httpx.HTTPError):
                    await self.request("DELETE", f"channels/{old}")
                session.operators.discard(old)
                session.operator_endpoints.pop(old,None)
                session.ready_operators.discard(old)
        await self.state(session, "connected" if session.ready_operators else "connecting")

    async def control(self, data):
        if not self.connected:
            raise HTTPException(503, "Asterisk-Verbindung fehlt")
        if data.action=="operators":
            endpoints=await self.request("GET","endpoints/PJSIP")
            result={}
            for endpoint in endpoints:
                name=endpoint["resource"]
                active=[session.channel for session in self.sessions.values() if name in session.operator_endpoints.values()]
                pending=[session.channel for session in self.sessions.values() if any(item.get("endpoint")==name for item in session.pending.values())]
                tracked={channel for session in self.sessions.values() for channel in [*session.operators,*session.pending]}
                if any(channel not in tracked for channel in endpoint.get("channel_ids",[])):active.append("external")
                ready=[session.channel for session in self.sessions.values() if any(session.operator_endpoints.get(channel)==name for channel in session.ready_operators)]
                result[name]={"registered":endpoint.get("state")=="online","active":active,"pending":pending,"ready":ready}
            return {"endpoints":result,"voice_capacity":settings().max_voice_calls,"voice_in_use":sum(bool(session.operators or session.pending) for session in self.sessions.values())}
        if data.action=="cancel_offer":
            session=self.sessions.get(data.call_id)
            if not session:return {"released":True}
            async with session.lock:
                if data.operator in session.operator_endpoints.values() or session.operators and not session.operator_endpoints:
                    raise HTTPException(409,"Aktives Gespräch kann nicht als Angebot freigegeben werden")
                for identity,pending in list(session.pending.items()):
                    if pending.get("endpoint")==data.operator:
                        try:await self.request("DELETE","channels/"+identity)
                        except httpx.HTTPStatusError as error:
                            if error.response.status_code!=404:raise
                        session.pending.pop(identity,None)
            return {"released":True}
        if data.action == "incoming":
            for session in self.sessions.values():
                if data.operator in session.operator_endpoints.values() or any(value.get("endpoint") == data.operator for value in session.pending.values()):
                    return {
                        "kind": "callback" if session.outgoing else session.kind,
                        "call_id":session.channel,
                        "caller_number": session.caller,
                        "called_number": session.called,
                        "service_name": session.service_name,
                    }
            return {"kind": "unknown"}
        if data.action == "callback":
            if sum(bool(s.operators or s.pending) for s in self.sessions.values()) >= settings().max_voice_calls:
                raise HTTPException(409, "Beide Pilot-Sprachkanäle sind belegt")
            identity = "callback-" + str(uuid4())
            session = Session(identity, data.endpoint, "elena-" + str(uuid4()), approved=True, outgoing=True)
            self.sessions[identity] = session
            session.pending["callback_operator"] = {"endpoint": data.operator}
            try:
                await self.state(session, "waiting")
                await self.request("POST", "bridges", bridgeId=session.bridge, type="mixing,proxy_media")
                # Callbacks also need paced RTP while the browser is still ringing.
                session.media="media-"+str(uuid4());self.media[session.media]=session
                self.started[session.media]=asyncio.Event()
                await self.request("POST","channels/externalMedia",channelId=session.media,app="elena",
                                   external_host="elena-protocol",transport="websocket",encapsulation="none",
                                   format="alaw",transport_data="f(json)")
                await asyncio.wait_for(self.started[session.media].wait(),5)
                await self.request("POST",f"bridges/{session.bridge}/addChannel",channel=session.media)
                self.started.pop(session.media,None)
                session.pending["callback_operator"] = {"endpoint": data.operator}
                await self.request(
                    "POST",
                    "channels",
                    channelId=identity,
                    endpoint="PJSIP/" + data.endpoint,
                    app="elena",
                    appArgs="callback_device," + identity,
                    timeout=30,
                )
            except Exception:
                await self.close(session, interrupted=True)
                raise
            return {"accepted": True, "call_id": identity}
        session = self.sessions.get(data.call_id)
        if not session:
            if data.action == "hangup":
                try:
                    await self.request("GET", f"channels/{data.call_id}")
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code == 404:
                        return {"accepted": True, "ended": True}
                    raise
                raise HTTPException(409, "Gespräch ist nicht mehr dem Telefoniedienst zugeordnet")
            raise HTTPException(404, "Aktives Gespräch nicht gefunden")
        async with session.lock:
            if data.action == "hangup":
                await self.close(session)
            elif data.action in {"media-ready", "media-lost"}:
                channels={identity for identity,endpoint in session.operator_endpoints.items() if endpoint==data.operator}
                if not channels or session.closing:
                    raise HTTPException(409, "Kein angenommenes Gespräch an diesem Arbeitsplatz")
                if data.action=="media-ready":session.ready_operators.update(channels)
                else:session.ready_operators.difference_update(channels)
                await self.state(session,"connected" if session.ready_operators else "connecting",data.operator)
            elif data.action in {"connect", "transfer", "conference"}:
                if not session.approved or session.kind in {"check", "fault"}:
                    raise HTTPException(409, "P100-Identifikation noch nicht bestätigt")
                if data.action == "connect":
                    if session.operators or session.pending:
                        raise HTTPException(409, "Gespräch bereits angenommen oder in Vermittlung")
                    if (
                        sum(bool(s.operators or s.pending) for s in self.sessions.values())
                        >= settings().max_voice_calls
                    ):
                        raise HTTPException(409, "Beide Pilot-Sprachkanäle sind belegt")
                    await self.dial_operator(session, data.operator)
                else:
                    if not session.operators or not data.target:
                        raise HTTPException(409, "Aktives Gespräch und Ziel erforderlich")
                    await self.dial_operator(session, data.target, replace=data.action == "transfer")
            else:
                raise HTTPException(422, "Unbekannte Aktion")
        return {"accepted": True}

    async def close(self, session, interrupted=False):
        if session.closing:
            return
        session.closing = True
        # End the device leg first; an operator BYE alone only leaves the bridge.
        # Preserve the session on ARI failure so an explicit hangup can be retried.
        channels = dict.fromkeys([session.channel, *session.operators, *session.pending, session.media])
        try:
            for path in [f"channels/{channel}" for channel in channels if channel not in {"", "callback_operator"}] + [f"bridges/{session.bridge}"]:
                try:
                    await self.request("DELETE", path)
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code != 404:
                        raise
        except httpx.HTTPError:
            session.closing = False
            raise
        self.sessions.pop(session.channel, None)
        self.media.pop(session.media, None)
        self.started.pop(session.media, None)
        try:
            await self.state(session, "interrupted" if interrupted else "ended")
        except httpx.HTTPError:
            log.exception("Could not persist call end; worker will flag stale session")

    async def handle(self, event):
        kind, channel = event.get("type"), event.get("channel", {})
        identity = channel.get("id", "")
        args = event.get("args", [])
        if kind == "StasisStart" and identity in self.started:
            self.started[identity].set()
            return
        if kind == "StasisStart" and args:
            if args[0] == "incoming":
                await self.incoming(channel)
            elif args[0] == "service" and len(args) > 1:
                await self.incoming_service(channel, args[1])
            elif args[0] == "operator" and len(args) > 1:
                session = self.sessions.get(args[1])
                if session:
                    await self.operator_answered(session, channel)
                else:
                    await self.request("DELETE", f"channels/{identity}")
            elif args[0] == "callback_device" and len(args) > 1:
                session = self.sessions.get(args[1])
                if session:
                    session.sip_call_id=channel.get("protocol_id", "")
                    await self.request("POST", f"bridges/{session.bridge}/addChannel", channel=identity)
                    operator = session.pending.pop("callback_operator")["endpoint"]
                    await self.dial_operator(session, operator)
        elif kind in {"ChannelDestroyed", "StasisEnd"}:
            if identity in self.sessions:
                await self.close(self.sessions[identity])
            else:
                for session in list(self.sessions.values()):
                    async with session.lock:
                        if session.closing:
                            continue
                        if identity in session.operators:
                            session.operators.remove(identity)
                            session.operator_endpoints.pop(identity,None)
                            session.ready_operators.discard(identity)
                            if not session.operators:
                                if session.kind == "service":
                                    await self.close(session)
                                else:
                                    await self.state(session, "waiting")
                            else:
                                await self.state(session,"connected" if session.ready_operators else "connecting")
                        session.pending.pop(identity, None)

    async def watch(self):
        cfg = settings()
        url = cfg.ari_url.replace("http://", "ws://").replace("https://", "wss://") + "/events?app=elena"
        auth = base64.b64encode(f"{cfg.ari_user}:{cfg.ari_password}".encode()).decode()
        while True:
            try:
                async with websockets.connect(
                    url, additional_headers={"Authorization": "Basic " + auth}, max_size=262144, max_queue=32
                ) as socket:
                    self.connected = True
                    log.info("Asterisk ARI connected")
                    async for message in socket:
                        self.spawn(self.handle(json.loads(message)))
            except asyncio.CancelledError:
                raise
            except Exception:
                log.warning("Asterisk ARI unavailable; retry in 3 seconds")
            finally:
                self.connected = False
                for session in list(self.sessions.values()):
                    try:
                        await self.close(session, interrupted=True)
                    except httpx.HTTPError:
                        log.warning("Call teardown deferred until ARI recovers")
            await asyncio.sleep(3)

    async def expire(self):
        while True:
            for session in list(self.sessions.values()):
                if time.monotonic() - session.created > (600 if session.approved else 20) or session.failures >= 3:
                    try:
                        await self.close(session, interrupted=not session.approved)
                    except httpx.HTTPError:
                        log.warning("Call teardown failed; retrying on next expiry pass")
            await asyncio.sleep(1)


controller = None


@asynccontextmanager
async def lifespan(app):
    global controller
    if settings().voice_relay_enabled:
        # Construct the small auth pool once before accepting concurrent WSS
        # connections. Database work itself stays off the media event loop.
        await asyncio.to_thread(factory)
    controller = Controller()
    tasks = []
    if settings().ari_enabled:
        tasks = [asyncio.create_task(controller.watch()), asyncio.create_task(controller.expire())]
    yield
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    for session in list(controller.sessions.values()):
        with contextlib.suppress(httpx.HTTPError):
            await controller.close(session, interrupted=True)
    for task in list(controller.tasks):
        task.cancel()
    await asyncio.gather(*list(controller.tasks), return_exceptions=True)
    await controller.ari.aclose()
    await controller.backend.aclose()


app = FastAPI(title="ELENA protocol service", lifespan=lifespan)
app.include_router(voice_router)


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str
    call_id: str = ""
    endpoint: str = ""
    operator: str = ""
    target: str = ""


@app.get("/health")
def health():
    return {
        "ari_connected": bool(controller and controller.connected),
        "sessions": len(controller.sessions) if controller else 0,
    }


@app.post("/control", dependencies=[Depends(internal_auth)])
async def control(data: Control):
    for value in (data.endpoint, data.operator, data.target):
        if value and not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", value):
            raise HTTPException(422, "Ungültiger SIP-Endpunkt")
    try:
        return await controller.control(data)
    except httpx.HTTPError:
        raise HTTPException(503, "Asterisk-Aktion fehlgeschlagen")


@app.websocket("/media")
async def media(ws: WebSocket, token: str = ""):
    if not settings().media_token or not hmac.compare_digest(token, settings().media_token):
        await ws.close(code=1008)
        return
    await controller.media_socket(ws)
