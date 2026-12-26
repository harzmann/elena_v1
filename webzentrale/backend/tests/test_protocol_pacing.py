"""Media remains live during P100 gaps and while waiting for an operator."""
import asyncio
import json

import pytest

from elena.protocol.dsp import Dtmf, decode_alaw
from elena.protocol.server import Controller, Session


@pytest.mark.asyncio
@pytest.mark.parametrize("approved,ack,answered", [(False, False, False), (True, False, False), (True, True, False), (True, False, True)])
async def test_media_sends_silence_between_tones_and_after_identification(approved, ack, answered):
    controller = Controller()
    session = Session("paced-call", "device-a", "bridge", media="paced-media", approved=approved)
    session.collector.raw = "18"  # Telegram in progress: do not solicit another start tone.
    if ack:
        session.tones.queue("A")
    controller.sessions[session.channel] = session
    controller.media[session.media] = session
    operations=[]
    async def request(method,path,**params):operations.append((method,path));return {}
    async def state(*args,**kwargs):return {}
    controller.request=request;controller.state=state
    if answered:
        session.pending['operator-channel']={'endpoint':'operator01','replace':False}
        await controller.operator_answered(session,{'id':'operator-channel'})
        assert session.media=='paced-media' and controller.media[session.media] is session
        assert ('DELETE','channels/paced-media') not in operations

    class Socket:
        headers = {}

        def __init__(self):
            self.frames = []
            self.done = asyncio.Event()

        async def accept(self, **kwargs):
            pass

        async def receive_text(self):
            return json.dumps({"event": "MEDIA_START", "format": "alaw", "channel_id": session.media})

        async def send_bytes(self, data):
            self.frames.append(data)
            if len(self.frames) == 14:
                self.done.set()

        async def receive(self):
            await self.done.wait()
            return {"type": "websocket.disconnect"}

    async def close(*args, **kwargs):
        session.closing = True

    controller.close = close
    socket = Socket()
    try:
        await asyncio.wait_for(controller.media_socket(socket), timeout=1.5)
        assert len(socket.frames) == 14
        assert all(len(frame) == 160 for frame in socket.frames)
        assert all(frame == bytes([0xD5]) * 160 for frame in socket.frames[-4:])
        detector = Dtmf()
        digits = [digit for frame in socket.frames for digit in detector.feed(decode_alaw(frame))]
        assert digits == (["A"] if ack else [])
        if answered:
            await Controller.close(controller,session)
            assert ('DELETE','channels/paced-media') in operations
            assert ('DELETE','channels/operator-channel') in operations
            assert not controller.sessions and not controller.media
    finally:
        await controller.backend.aclose()
        await controller.ari.aclose()
