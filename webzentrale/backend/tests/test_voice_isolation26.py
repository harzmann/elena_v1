"""Copyright (c) 2026 Jörg Harzmann. Media survives an occupied ordinary API loop."""
from concurrent.futures import Future, ThreadPoolExecutor
import threading
import httpx
import pytest
from fastapi.websockets import WebSocketDisconnect
from starlette.responses import JSONResponse
from starlette.routing import Route
from sqlalchemy import event
from elena import internet_voice as relay
from elena import models
from elena.auth import digest_token
from elena.api import app as api_app
from elena.protocol import server as protocol
from elena.settings import settings


def test_voice_authentication_does_not_load_telemetry_entity(db,dataset):
    device=dataset['da'];device.sip_endpoint='internet01';db.commit()
    def reject_entity_load(*args):
        raise AssertionError('voice authentication loaded the full telemetry entity')
    event.listen(models.Device,'load',reject_entity_load)
    try:
        assert relay.authenticated(device.id,digest_token(dataset['tokens'][0]))==('internet01','12345678')
        assert relay.authenticated(device.id,digest_token(dataset['tokens'][1])) is None
        assert relay.authenticated(device.id,digest_token(dataset['tokens'][0]),'internet02') is None
    finally:event.remove(models.Device,'load',reject_entity_load)


def test_protocol_media_continues_while_ordinary_api_is_blocked(client,voice_client,db,dataset,monkeypatch):
    device=dataset['da'];device.sip_endpoint='internet01';db.commit()
    monkeypatch.setattr(settings(),'voice_relay_enabled',True)
    async def no_udp(self,slot):pass
    monkeypatch.setattr(relay.Session,'open',no_udp)
    credentials={'Authorization':'Bearer '+dataset['tokens'][0],'X-ELENA-Device-Id':device.id}
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect('/api/v1/ingest/voice',headers=credentials):pass
    entered,released=threading.Event(),threading.Event()
    async def occupied(request):
        entered.set()
        if not released.wait(5):raise AssertionError('test API not released')
        return JSONResponse({'finished':True})
    monkeypatch.setattr(api_app.router,'routes',api_app.router.routes+[Route('/test-only/occupied-api',occupied)])
    with voice_client.websocket_connect('/api/v1/ingest/voice',headers=credentials) as socket:
        assert socket.receive_json()['endpoint']=='internet01'
        with ThreadPoolExecutor(max_workers=1) as pool:
            request=pool.submit(client.get,'/test-only/occupied-api')
            try:
                assert entered.wait(2)
                packet=bytes([0x80,8])+bytes(170)
                media=relay.Datagram(2,relay.active[1])
                voice_client.portal.call(media.datagram_received,packet,('172.30.88.10',10000))
                # Bound a failing relay without releasing the occupied API loop.
                incoming=Future()
                def receive():
                    try:incoming.set_result(socket.receive_bytes())
                    except BaseException as error:incoming.set_exception(error)
                reader=threading.Thread(target=receive,daemon=True);reader.start()
                try:
                    assert incoming.result(timeout=2)==b'\x02\x27\x10'+packet
                    assert not request.done()
                finally:
                    released.set();socket.close();reader.join(timeout=2)
            finally:released.set()
            assert request.result(timeout=2).status_code==200


@pytest.mark.asyncio
@pytest.mark.parametrize('reply,expected',[
    ({'id':'call','endpoint':'internet01','state':'connected','ended_at':None},True),
    ({'id':'other','endpoint':'internet01','state':'connected'},False),
    ({'id':'call','endpoint':'internet02','state':'connected'},False),
    ({'id':'call','endpoint':'internet01','state':'ended'},False),
    ({'id':'call','endpoint':'internet01','state':'connected','ended_at':'2026-12-18T00:00:00Z'},False),
])
async def test_only_matching_persisted_state_is_published(reply,expected,monkeypatch):
    c=protocol.Controller();events=[]
    async def persist(path,payload):return reply
    c.persist=persist
    monkeypatch.setattr(protocol,'publish_call_state',lambda *args:events.append(args))
    try:
        assert await c.state(protocol.Session('call','internet01','bridge',sip_call_id='dialog'),'connected')==reply
        assert events==([('internet01','dialog','connected')] if expected else [])
    finally:await c.ari.aclose();await c.backend.aclose()


@pytest.mark.asyncio
async def test_failed_call_persistence_cannot_publish_connected(monkeypatch):
    c=protocol.Controller();events=[]
    async def persist(path,payload):raise httpx.ConnectError('test backend unavailable')
    c.persist=persist;monkeypatch.setattr(protocol,'publish_call_state',lambda *args:events.append(args))
    try:
        with pytest.raises(httpx.ConnectError):
            await c.state(protocol.Session('call','internet01','bridge',sip_call_id='dialog'),'connected')
        assert not events
    finally:await c.ari.aclose();await c.backend.aclose()
