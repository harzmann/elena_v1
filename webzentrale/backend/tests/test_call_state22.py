"""Copyright (c) 2026 Jörg Harzmann. P100 receipt, operator acceptance and connected media are independent states."""
import pytest
from fastapi import HTTPException
from sqlalchemy import select
from elena.protocol.server import Controller,Session,Control
from elena import internet_voice as relay,models as m
from elena.settings import settings
from elena.db import now
from .conftest import headers
from .test_pilot import p100
import httpx


@pytest.mark.asyncio
async def test_missing_stasis_dialog_is_resolved_and_retried_before_media_state():
    c=Controller();s=Session('call','internet01','bridge');payloads=[];lookups=[]
    async def request(method,path,**params):
        lookups.append((method,path,params))
        if len(lookups)==1:raise httpx.ConnectError('temporarily unavailable')
        return {'value':'actual-device-dialog@relay'}
    async def persist(path,payload):payloads.append(payload);return {}
    c.request=request;c.persist=persist
    try:
        await c.state(s,'identifying')
        assert payloads[-1]['sip_call_id']==''
        await c.state(s,'waiting')
        await c.state(s,'connected','operator01')
        assert len(lookups)==2
        assert lookups[-1]==('GET','channels/call/variable',{'variable':'CHANNEL(pjsip,call-id)'})
        assert payloads[-1]['sip_call_id']=='actual-device-dialog@relay'
    finally:await c.ari.aclose();await c.backend.aclose()


def test_internal_media_state_reaches_negotiated_device_websocket(client,voice_client,db,dataset,monkeypatch):
    device=dataset['da'];device.sip_endpoint='internet01';db.commit()
    monkeypatch.setattr(settings(),'voice_relay_enabled',True)
    async def open_without_udp(self,slot):pass
    monkeypatch.setattr(relay.Session,'open',open_without_udp)
    original=httpx.AsyncClient
    monkeypatch.setattr(relay.httpx,'AsyncClient',lambda **kw:original(**kw,transport=httpx.MockTransport(lambda req:httpx.Response(200,json=[]))))
    credentials={'Authorization':'Bearer '+dataset['tokens'][0],'X-ELENA-Device-Id':device.id,'X-ELENA-Voice-Features':'operator-state-v1'}
    c=Controller();session=Session('negotiated-call','internet01','bridge',sip_call_id='device-dialog@relay')
    async def persist(path,payload):
        response=client.post(path,headers={'Authorization':'Bearer '+settings().internal_token},json=payload)
        assert response.status_code==200
        return response.json()
    c.persist=persist
    with voice_client.websocket_connect('/api/v1/ingest/voice',headers=credentials) as socket:
        assert socket.receive_json()['endpoint']=='internet01'
        assert relay.active[1].operator_states
        for sequence,state in enumerate(('waiting','connecting','connected','ended'),1):
            voice_client.portal.call(c.state,session,state)
            assert socket.receive_json()=={'event':'operator_state','sip_call_id':'device-dialog@relay','sequence':sequence,'state':state}
    assert 1 not in relay.active
    voice_client.portal.call(c.ari.aclose)
    voice_client.portal.call(c.backend.aclose)


@pytest.mark.asyncio
async def test_two_calls_require_fresh_operator_media_confirmation_and_reject_wrong_operator():
    c=Controller();c.connected=True;events=[]
    async def request(*args,**kwargs):return {}
    async def state(session,value,operator=None):events.append((session.channel,value,operator))
    c.request=request;c.state=state
    try:
        for identity in ('first','second'):
            s=Session(identity,'internet01','bridge-'+identity,approved=True)
            c.sessions[identity]=s;s.pending['operator-'+identity]={'endpoint':'operator01','replace':False}
            await c.operator_answered(s,{'id':'operator-'+identity})
            assert events[-1][1]=='connecting' and not s.ready_operators
            with pytest.raises(HTTPException):await c.control(Control(action='media-ready',call_id=identity,operator='operator02'))
            await c.control(Control(action='media-ready',call_id=identity,operator='operator01'))
            assert events[-1]==(identity,'connected','operator01')
            await c.control(Control(action='media-lost',call_id=identity,operator='operator01'))
            assert events[-1][1]=='connecting' and not s.ready_operators
            await c.control(Control(action='media-ready',call_id=identity,operator='operator01'))
            await c.handle({'type':'StasisEnd','channel':{'id':'operator-'+identity}})
            assert events[-1][1]=='waiting' and not s.ready_operators
            await c.control(Control(action='hangup',call_id=identity))
            assert not c.sessions
    finally:await c.ari.aclose();await c.backend.aclose()


@pytest.mark.asyncio
async def test_relay_state_is_negotiated_bounded_and_endpoint_scoped(monkeypatch):
    first,other=relay.Session(),relay.Session();monkeypatch.setattr(relay,'active',{1:first,2:other})
    relay.publish_call_state('internet01','dialog-1','connected');assert first.sip.empty()
    first.operator_states=True
    for phase in ('identifying','waiting','connecting','connected','ended'):
        relay.publish_call_state('internet01','dialog-1',phase)
    frames=[first.sip.get_nowait()[1] for _ in range(5)]
    assert [f['sequence'] for f in frames]==[1,2,3,4,5]
    assert all(f['sip_call_id']=='dialog-1' for f in frames) and other.sip.empty()
    for _ in range(13):relay.publish_call_state('internet01','dialog-1','waiting')
    assert first.failed.is_set() and first.sip.qsize()==12


@pytest.mark.asyncio
async def test_callback_creates_paced_media_before_device_origination_and_releases_it():
    c=Controller();c.connected=True;operations=[]
    async def request(method,path,**params):
        operations.append((method,path,params))
        if path=='channels/externalMedia':c.started[params['channelId']].set()
        return {}
    async def state(*args,**kwargs):return {}
    c.request=request;c.state=state
    try:
        result=await c.control(Control(action='callback',endpoint='internet01',operator='operator01'))
        s=c.sessions[result['call_id']]
        assert s.approved and s.media in c.media
        assert next(i for i,op in enumerate(operations) if op[1]=='channels/externalMedia')<next(i for i,op in enumerate(operations) if op[1]=='channels')
        media=s.media;await c.control(Control(action='hangup',call_id=s.channel))
        assert any(method=='DELETE' and path=='channels/'+media for method,path,_ in operations)
        assert not c.media and not c.sessions
    finally:await c.ari.aclose();await c.backend.aclose()


def test_p100_waiting_is_not_speaking_and_end_restores_case_to_worklist(client,db,dataset):
    member=db.scalar(select(m.Membership).where(m.Membership.subject=='operator'));member.sip_endpoint='operator01';db.commit()
    identity=p100(client).json()['incident_id']
    auth={'Authorization':'Bearer '+settings().internal_token}
    def event(state,endpoint=None):
        return client.post('/internal/calls',headers=auth,json={'call_id':'call-1','endpoint':'device-a','state':state,'operator_endpoint':endpoint,'sip_call_id':'bound-dialog'})
    assert event('waiting').status_code==200
    assert db.get(m.Incident,identity).status=='new'
    assert event('connecting').status_code==200
    assert db.get(m.Incident,identity).status=='new'
    assert event('connected','operator01').status_code==200
    assert db.get(m.Incident,identity).status=='speaking'
    assert event('ended').status_code==200
    row=db.get(m.Incident,identity);db.refresh(row)
    assert row.status=='assigned' and row.closed_at is None
    assert 'call_ended' in [item['action'] for item in client.get('/api/v1/incidents/'+identity,headers=headers()).json()['history']]
    assert client.post('/api/v1/incidents/'+identity+'/status',headers=headers(),json={'status':'speaking'}).status_code==409


def test_emergency_history_filters_pages_and_keeps_customer_permissions(client,db,dataset):
    db.add(m.Membership(subject='scoped-tech',role='technician',customer_id=dataset['a'].id));db.commit()
    rows=[m.Incident(id=f'case-{i}',asset_id=dataset['aa'].id,title=f'Test {i}',category='alarm',status='closed' if i<3 else 'assigned',assigned_to='operator') for i in range(5)]
    rows.append(m.Incident(id='hidden',asset_id=dataset['bb'].id,title='Private B',category='alarm',status='closed'))
    rows.append(m.Incident(id='maintenance',asset_id=dataset['aa'].id,title='Service',category='check_overdue'))
    db.add_all(rows);db.commit()
    base='/api/v1/incidents?emergency_only=true'
    assert {r['id'] for r in client.get(base,headers=headers('scoped-tech')).json()}=={'case-3','case-4'}
    first=client.get(base+'&closed_only=true&limit=2',headers=headers('scoped-tech')).json()
    second=client.get(base+'&closed_only=true&limit=2&offset=2',headers=headers('scoped-tech')).json()
    assert {r['id'] for r in first+second}=={'case-0','case-1','case-2'}
    assert client.get(base+'&queue_only=true',headers=headers()).json()==[]
    db.add(m.Call(id='waiting-again',incident_id='case-4',state='waiting'));db.commit()
    assert [r['id'] for r in client.get(base+'&queue_only=true',headers=headers()).json()]==['case-4']
    assert client.get(base+'&closed_only=true&customer_id='+dataset['b'].id,headers=headers('scoped-tech')).json()==[]
    assert [r['id'] for r in client.get(base+'&closed_only=true&q=Test%201',headers=headers('scoped-tech')).json()]==['case-1']
    assert client.get(base+'&closed_only=true&q=%25',headers=headers('scoped-tech')).json()==[]
