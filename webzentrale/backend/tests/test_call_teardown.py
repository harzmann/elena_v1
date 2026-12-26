"""Copyright (c) 2026 Jörg Harzmann. Complete call teardown and repeat-call regression checks."""
import httpx
import asyncio
import pytest
from elena.protocol.server import Controller, Session, Control
from elena import models as m
from elena.settings import settings
from .test_pilot import p100


@pytest.mark.asyncio
async def test_explicit_hangup_ends_device_operator_and_media_and_next_call_is_available():
    controller=Controller();controller.connected=True
    operations=[];states=[]
    async def request(method,path,**params):
        operations.append((method,path))
        if method=='GET':
            raise httpx.HTTPStatusError('gone',request=httpx.Request(method,'http://pbx/'+path),response=httpx.Response(404))
        return {}
    async def state(session,value,operator=None):states.append((session.channel,value))
    controller.request=request;controller.state=state
    try:
        for identity in ('first','second'):
            session=Session(identity,'device-a','bridge-'+identity,media='media-'+identity,approved=True)
            session.operators={'operator-'+identity};session.operator_endpoints={'operator-'+identity:'operator01'}
            controller.sessions[identity]=session;controller.media[session.media]=session
            assert (await controller.control(Control(action='hangup',call_id=identity)))['accepted']
            assert operations[-4:]==[('DELETE','channels/'+identity),('DELETE','channels/operator-'+identity),
                                      ('DELETE','channels/media-'+identity),('DELETE','bridges/bridge-'+identity)]
            assert not controller.sessions and not controller.media
            assert (await controller.control(Control(action='hangup',call_id=identity)))['ended']
        assert states==[('first','ended'),('second','ended')]
    finally:await controller.backend.aclose();await controller.ari.aclose()


@pytest.mark.asyncio
async def test_ari_failure_is_reported_and_tracked_session_survives_for_retry():
    controller=Controller();controller.connected=True
    session=Session('call','device-a','bridge',media='media',approved=True)
    controller.sessions['call']=session;controller.media['media']=session
    states=[]
    async def fail(method,path,**params):raise httpx.ConnectError('offline')
    async def ok(*args,**kwargs):return {}
    async def state(session,value,*args):states.append(value)
    controller.request=fail;controller.state=state
    try:
        with pytest.raises(httpx.ConnectError):await controller.control(Control(action='hangup',call_id='call'))
        assert controller.sessions['call'] is session and not session.closing and states==[]
        controller.request=ok
        await controller.control(Control(action='hangup',call_id='call'))
        assert not controller.sessions and states==['ended']
    finally:await controller.backend.aclose();await controller.ari.aclose()


@pytest.mark.asyncio
async def test_unplanned_operator_disconnect_keeps_emergency_recoverable_in_queue():
    controller=Controller();session=Session('call','device-a','bridge',approved=True)
    session.operators={'operator'};session.operator_endpoints={'operator':'operator01'}
    controller.sessions['call']=session;states=[]
    async def state(session,value,*args):states.append(value)
    controller.state=state
    try:
        await controller.handle({'type':'StasisEnd','channel':{'id':'operator'}})
        assert controller.sessions['call'] is session and not session.closing and states==['waiting']
    finally:await controller.backend.aclose();await controller.ari.aclose()


@pytest.mark.asyncio
async def test_expiry_loop_survives_ari_failure_and_keeps_call_for_retry(monkeypatch):
    controller=Controller();session=Session('call','device-a','bridge',created=0)
    controller.sessions['call']=session;attempts=[]
    async def unavailable(*args,**kwargs):attempts.append(True);raise httpx.ConnectError('offline')
    async def stop_after_pass(delay):raise asyncio.CancelledError()
    controller.request=unavailable
    monkeypatch.setattr(asyncio,'sleep',stop_after_pass)
    try:
        with pytest.raises(asyncio.CancelledError):await controller.expire()
        assert attempts and controller.sessions['call'] is session and not session.closing
    finally:await controller.backend.aclose();await controller.ari.aclose()


def test_late_waiting_or_connected_event_never_revives_ended_call(client,db,dataset):
    identity=p100(client).json()['incident_id']
    auth={'Authorization':'Bearer '+settings().internal_token}
    payload={'call_id':'call-1','endpoint':'device-a','state':'ended'}
    assert client.post('/internal/calls',headers=auth,json=payload).status_code==200
    ended=db.get(m.Call,'call-1').ended_at
    for state in ('waiting','connected'):
        assert client.post('/internal/calls',headers=auth,json={**payload,'state':state}).json()['state']=='ended'
    assert db.get(m.Call,'call-1').ended_at==ended
    assert db.get(m.Incident,identity).status=='new'
