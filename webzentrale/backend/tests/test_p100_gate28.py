"""Copyright (c) 2026 Joerg Harzmann. No repeated request tone during awaited P100 persistence."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import numpy as np
import pytest

from elena.protocol import server
from elena.protocol.p100 import encode
from elena.protocol.server import Controller, Session


class ObservedTones:
    def __init__(self):
        self.queued = []

    def queue(self, value):
        self.queued.append(value)

    def render(self):
        return np.zeros(160, dtype=np.int16)


class MediaSocket:
    headers = {"sec-websocket-protocol": "media"}

    def __init__(self):
        self.messages = asyncio.Queue()

    async def accept(self, **kwargs):
        pass

    async def receive_text(self):
        return json.dumps({"event": "MEDIA_START", "format": "alaw", "channel_id": "media28"})

    async def send_bytes(self, data):
        pass

    async def receive(self):
        return await self.messages.get()


@pytest.mark.asyncio
async def test_completed_telegram_does_not_restart_request_while_storage_waits(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(server, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    controller = Controller()
    session = Session("call28", "device-a", "bridge28", media="media28")
    session.tones = ObservedTones()
    controller.sessions[session.channel] = session
    controller.media[session.media] = session
    controller.close = AsyncMock()
    entered, release = asyncio.Event(), asyncio.Event()

    async def persist(path, value):
        entered.set()
        await release.wait()
        return {"ack": True, "kind": "check"}

    controller.persist = persist
    socket = MediaSocket()
    task = asyncio.create_task(controller.media_socket(socket))
    try:
        await asyncio.sleep(0.03)
        clock[0] = 0.3
        for _ in range(30):
            if session.tones.queued:
                break
            await asyncio.sleep(0.01)
        assert session.tones.queued == ["D"]
        # A complete telegram empties Collector.raw before the async storage
        # request returns. The next periodic D deadline has already elapsed.
        clock[0] = 3.0
        session.collector.raw = encode(3, "12345678")[:-1]
        session.collector.last_at = clock[0]
        session.detector.feed = lambda data: [encode(3, "12345678")[-1]]
        await socket.messages.put({"type": "websocket.receive", "bytes": b"\xd5" * 160})
        await asyncio.wait_for(entered.wait(), 1)
        await asyncio.sleep(0.1)
        assert session.collector.raw == "" and not session.approved
        assert session.tones.queued == ["D"], "request tone restarted during in-flight persistence"
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await controller.backend.aclose()
        await controller.ari.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["rejected", "invalid", "unavailable", "network"])
async def test_failed_storage_releases_request_gate_without_positive_ack(failure):
    controller = Controller()
    session = Session("failed28", "device-a", "bridge28")
    session.tones = ObservedTones()

    async def persist(path, value):
        assert session.p100_pending and not session.approved
        if failure == "rejected":
            return {"ack": False}
        if failure == "network":
            raise httpx.ConnectError("test persistence unavailable")
        request = httpx.Request("POST", "http://test/internal/p100")
        response = httpx.Response(422 if failure == "invalid" else 503, request=request)
        raise httpx.HTTPStatusError("test persistence rejected", request=request, response=response)

    controller.persist = persist
    try:
        await controller.telegram(session, encode(3, "12345678"))
        assert not session.p100_pending and not session.approved
        assert "A" not in session.tones.queued
        assert session.tones.queued == (["C"] if failure in {"rejected", "invalid"} else [])
    finally:
        await controller.backend.aclose()
        await controller.ari.aclose()
