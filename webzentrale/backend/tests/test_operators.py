"""Copyright (c) 2026 Jörg Harzmann. Presence, audio readiness, exclusive queue claims and safe offer release."""
from datetime import timedelta
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import asyncio
import importlib.util
from pathlib import Path
import threading
import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import select,text,update
from sqlalchemy.orm import sessionmaker
from elena import models as m,operators as ops
from elena.db import now
from elena.protocol.server import Controller,Session
from .conftest import headers
from .test_pilot import p100
from elena.auth import actor_for_subject
from elena.schemas import OperatorAction


@pytest.fixture
def workplaces(db,dataset,monkeypatch):
    for subject,endpoint in [('operator','operator01'),('dispatcher','operator02')]:
        member=db.scalar(select(m.Membership).where(m.Membership.subject==subject));member.sip_endpoint=endpoint;member.sip_secret='fixture-only';member.display_name=subject.title()
    db.commit()
    runtime={'known':True,'endpoints':{name:{'registered':True,'active':[],'pending':[]} for name in ('operator01','operator02')}}
    requests=[]
    async def snapshot(force=False):return runtime
    async def protocol(data):requests.append(data);return {'accepted':True,'released':True}
    monkeypatch.setattr(ops,'runtime_snapshot',snapshot);monkeypatch.setattr(ops,'protocol',protocol)
    return runtime,requests


def ready(client,subject='operator'):
    identity=str(uuid4());auth=headers(subject)
    response=client.post('/api/v1/operators/lease',headers=auth,json={'session_id':identity})
    assert response.status_code==200,response.text
    payload={'session_id':identity,'mode':'available','phone_registered':True,'microphone_ready':True,'output_ready':True,'audio_confirmed':True,'audio_issue':'none'}
    assert client.post('/api/v1/operators/heartbeat',headers=auth,json=payload).status_code==200
    return identity,payload


def waiting(client,db,identity='queue-1'):
    result=p100(client,identity=identity);assert result.status_code==200,result.text
    call=db.get(m.Call,identity);call.state='waiting';db.commit();return call


def workspace(client,subject='operator'):
    response=client.get('/api/v1/operators/workspace',headers=headers(subject));assert response.status_code==200,response.text
    return response.json()


@pytest.mark.parametrize('subject',['reader','customer-admin','sales'])
def test_only_dispatch_operators_can_access_presence_or_queue(client,dataset,subject):
    for method,path,body in [('GET','/workspace',None),('POST','/heartbeat',{'session_id':str(uuid4())}),('POST','/lease',{'session_id':str(uuid4())})]:
        result=client.request(method,'/api/v1/operators'+path,headers=headers(subject),json=body)
        assert result.status_code==403


def test_registration_presence_and_audio_are_separate_and_expire(client,db,dataset,workplaces):
    identity,payload=ready(client)
    row=next(row for row in workspace(client)['operators'] if row['subject']=='operator')
    assert row['status']=='available' and row['logged_in'] and row['phone_registered'] and row['audio_ready']
    assert 'fixture-only' not in str(workspace(client))
    assert client.post('/api/v1/operators/heartbeat',headers=headers(),json={**payload,'audio_confirmed':False}).status_code==200
    assert next(row for row in workspace(client)['operators'] if row['subject']=='operator')['status']=='not_ready'
    record=db.get(m.OperatorSession,identity);record.last_seen=now()-timedelta(seconds=46);db.commit()
    row=next(row for row in workspace(client)['operators'] if row['subject']=='operator')
    assert row['status']=='offline' and not row['logged_in'] and row['phone_registered']
    workplaces[0]['endpoints']['operator01']['active']=['active-call']
    assert next(row for row in workspace(client)['operators'] if row['subject']=='operator')['status']=='talking'


def test_one_live_phone_lease_per_operator_and_no_takeover_during_call(client,db,dataset,workplaces):
    first,_=ready(client);second=str(uuid4())
    assert client.post('/api/v1/operators/lease',headers=headers(),json={'session_id':second}).status_code==409
    result=client.post('/api/v1/operators/lease',headers=headers(),json={'session_id':second,'take_over':True})
    assert result.status_code==200 and result.json()['phone_claimed']
    assert not db.get(m.OperatorSession,first).phone_claimed
    workplaces[0]['endpoints']['operator01']['active']=['live']
    assert client.post('/api/v1/operators/lease',headers=headers(),json={'session_id':str(uuid4()),'take_over':True}).status_code==409


def test_session_ownership_and_reservation_fields_cannot_be_forged(client,db,dataset,workplaces):
    identity,payload=ready(client)
    assert client.post('/api/v1/operators/heartbeat',headers=headers('dispatcher'),json=payload).status_code==404
    assert client.post('/api/v1/operators/release-offer',headers=headers('dispatcher'),json={'session_id':identity}).status_code==404
    assert client.post('/api/v1/operators/heartbeat',headers=headers(),json={**payload,'active_call_id':'forged'}).status_code==422
    assert all(row['id']!=identity for row in workspace(client,'dispatcher')['sessions'])


def test_out_of_order_ready_heartbeat_cannot_overwrite_later_audio_failure(client,db,dataset,workplaces):
    identity,payload=ready(client)
    assert client.post('/api/v1/operators/heartbeat',headers=headers(),json={**payload,'sequence':20,'audio_confirmed':False,'audio_issue':'missing_device'}).status_code==200
    assert client.post('/api/v1/operators/heartbeat',headers=headers(),json={**payload,'sequence':19}).status_code==200
    row=db.get(m.OperatorSession,identity);assert not row.audio_confirmed and row.audio_issue=='missing_device' and row.heartbeat_sequence==20


def test_ambiguous_endpoint_mapping_does_not_allow_account_takeover(client,db,dataset,workplaces):
    member=db.scalar(select(m.Membership).where(m.Membership.subject=='dispatcher'));member.sip_endpoint='operator01';db.commit()
    assert client.post('/api/v1/operators/lease',headers=headers(),json={'session_id':str(uuid4()),'take_over':True}).status_code==409


def test_service_call_availability_requires_fresh_ready_workplace(client,db,dataset,workplaces):
    from .test_pilot import internal
    path='/internal/operators/operator01/available'
    assert client.get(path).status_code==401
    assert not client.get(path,headers=internal()).json()['available']
    identity,payload=ready(client)
    assert client.get(path,headers=internal()).json()['available']
    assert client.post('/api/v1/operators/heartbeat',headers=headers(),json={**payload,'mode':'pause'}).status_code==200
    assert not client.get(path,headers=internal()).json()['available']


def test_shared_queue_claims_exclude_other_operator_and_second_call(client,db,dataset,workplaces):
    first,_=ready(client);second,_=ready(client,'dispatcher');call=waiting(client,db)
    queue=workspace(client)['queue'];assert queue[0]['call_id']==call.id and queue[0]['asset_id']==dataset['aa'].id
    response=client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':first})
    assert response.status_code==200,response.text
    assert db.get(m.Incident,call.incident_id).assigned_to=='operator'
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers('dispatcher'),json={'session_id':second}).status_code==409
    other=waiting(client,db,'queue-2')
    assert client.post('/api/v1/operators/queue/'+other.id+'/connect',headers=headers(),json={'session_id':first}).status_code==409
    assert len(workplaces[1])==1


@pytest.mark.parametrize('problem',['audio','phone','stale','unknown'])
def test_unready_workplaces_cannot_accept_new_calls(client,db,dataset,workplaces,problem):
    identity,_=ready(client);call=waiting(client,db)
    row=db.get(m.OperatorSession,identity)
    if problem=='audio':row.microphone_ready=False
    elif problem=='phone':workplaces[0]['endpoints']['operator01']['registered']=False
    elif problem=='stale':row.last_seen=now()-timedelta(seconds=60)
    else:workplaces[0]['known']=False
    db.commit()
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':identity}).status_code==409
    assert not workplaces[1] and db.get(m.Incident,call.incident_id).assigned_to is None


def test_unknown_dial_result_retains_reservation_until_confirmed_cancel(client,db,dataset,workplaces,monkeypatch):
    identity,_=ready(client);call=waiting(client,db)
    async def uncertain(data):raise HTTPException(503,'Unconfirmed transport result')
    monkeypatch.setattr(ops,'protocol',uncertain)
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':identity}).status_code==503
    assert db.get(m.OperatorSession,identity).active_call_id==call.id
    assert client.post('/api/v1/operators/release-offer',headers=headers(),json={'session_id':identity}).status_code==503
    assert db.get(m.OperatorSession,identity).active_call_id==call.id
    async def cancelled(data):return {'released':True}
    monkeypatch.setattr(ops,'protocol',cancelled)
    assert client.post('/api/v1/operators/release-offer',headers=headers(),json={'session_id':identity}).status_code==200
    assert db.get(m.OperatorSession,identity).active_call_id is None
    incident=db.get(m.Incident,call.incident_id);assert incident.assigned_to is None and incident.status=='new'


def test_active_call_cannot_be_released_and_call_end_does_not_close_incident(client,db,dataset,workplaces):
    identity,_=ready(client);call=waiting(client,db)
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':identity}).status_code==200
    workplaces[0]['endpoints']['operator01']['active']=[call.id]
    assert client.post('/api/v1/operators/release-offer',headers=headers(),json={'session_id':identity}).status_code==409
    call.state='ended';call.ended_at=now();db.commit();workspace(client)
    assert db.get(m.OperatorSession,identity).active_call_id is None
    assert db.get(m.Incident,call.incident_id).status=='assigned'


@pytest.mark.asyncio
async def test_protocol_rejects_operator_already_in_another_call_and_cancels_only_pending():
    controller=Controller();controller.connected=True
    first=Session('one','device-a','bridge-one',approved=True);second=Session('two','device-b','bridge-two',approved=True)
    first.operator_endpoints['operator-channel']='operator01';first.operators.add('operator-channel')
    controller.sessions={'one':first,'two':second}
    calls=[]
    async def request(method,path,**params):calls.append((method,path,params));return {}
    controller.request=request
    try:
        with pytest.raises(HTTPException):await controller.dial_operator(second,'operator01')
        from elena.protocol.server import Control
        with pytest.raises(HTTPException):await controller.control(Control(action='cancel_offer',call_id='one',operator='operator01'))
        second.pending['pending-channel']={'endpoint':'operator02'}
        assert (await controller.control(Control(action='cancel_offer',call_id='two',operator='operator02')))['released']
        assert calls==[('DELETE','channels/pending-channel',{})]
        assert first.operators=={'operator-channel'} and not second.pending
    finally:await controller.backend.aclose();await controller.ari.aclose()


@pytest.mark.asyncio
async def test_incoming_identity_survives_answer_consuming_pending_offer():
    from elena.protocol.server import Control
    controller=Controller();controller.connected=True
    session=Session('accepted-call','device-a','bridge',approved=True,kind='alarm')
    session.operators.add('answered-channel');session.operator_endpoints['answered-channel']='operator01'
    controller.sessions={session.channel:session}
    try:
        result=await controller.control(Control(action='incoming',operator='operator01'))
        assert result['call_id']=='accepted-call' and result['kind']=='alarm'
        assert (await controller.control(Control(action='incoming',operator='operator02')))['kind']=='unknown'
    finally:await controller.backend.aclose();await controller.ari.aclose()


@pytest.mark.parametrize('same_operator',[False,True])
def test_simultaneous_claims_are_serialized_across_database_sessions(client,db,dataset,workplaces,monkeypatch,same_operator):
    if db.bind.dialect.name!='postgresql':pytest.skip('Production advisory locks require PostgreSQL')
    first,_=ready(client)
    second=first if same_operator else ready(client,'dispatcher')[0]
    call=waiting(client,db)
    other=waiting(client,db,'concurrent-second') if same_operator else call
    call_ids=[call.id,other.id];db.commit()
    barrier=threading.Barrier(2)
    async def synchronized_snapshot(force=False):
        await asyncio.to_thread(barrier.wait,timeout=10)
        return workplaces[0]
    monkeypatch.setattr(ops,'runtime_snapshot',synchronized_snapshot)
    maker=sessionmaker(db.bind,expire_on_commit=False)
    def claim(index):
        subject='operator' if index==0 or same_operator else 'dispatcher'
        with maker() as connection:
            actor=actor_for_subject(connection,subject)
            try:
                asyncio.run(ops.connect(call_ids[index],OperatorAction(session_id=first if index==0 else second),actor,connection))
                return 200
            except HTTPException as error:return error.status_code
            finally:connection.rollback()
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(claim,[0,1]))
    assert sorted(results)==[200,409] and len(workplaces[1])==1
    db.expire_all()
    assert len(list(db.scalars(select(m.OperatorSession).where(m.OperatorSession.active_call_id.is_not(None)))))==1


def test_stale_presence_cleanup_does_not_overwrite_new_call_reservation(client,db,dataset,workplaces):
    identity,_=ready(client);old=waiting(client,db,'old-ended');new=waiting(client,db,'new-reserved')
    old.state='ended';old.ended_at=now();record=db.get(m.OperatorSession,identity);record.active_call_id=old.id;db.commit()
    maker=sessionmaker(db.bind,expire_on_commit=False)
    with maker() as other:
        other.execute(update(m.OperatorSession).where(m.OperatorSession.id==identity).values(active_call_id=new.id));other.commit()
    ops.clear_finished(db,record);db.commit();db.refresh(record)
    assert record.active_call_id==new.id


def test_workstation_migration_preserves_existing_devices_calls_and_telemetry(client,db,dataset,sample):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample).status_code==200
    assert p100(client,identity='migration-alarm').status_code==200
    path=Path(__file__).parents[1]/'migrations/versions/eaa10d220010_operator_workstations.py'
    spec=importlib.util.spec_from_file_location('operator_migration',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    db.commit()
    with db.bind.begin() as connection:
        schema=connection.get_execution_options().get('schema_translate_map',{}).get(None)
        if schema:connection.exec_driver_sql('SET LOCAL search_path TO "'+schema+'"')
        tables=('devices','assets','calls','incidents','telemetry')
        before={table:connection.execute(text('SELECT * FROM '+table+' ORDER BY id')).all() for table in tables}
        with Operations.context(MigrationContext.configure(connection)):
            module.downgrade();module.upgrade()
        for table,rows in before.items():assert connection.execute(text('SELECT * FROM '+table+' ORDER BY id')).all()==rows
        assert connection.execute(text('SELECT count(*) FROM operator_sessions')).scalar()==0


def test_unanswered_offer_returns_to_queue_without_ending_emergency_call(client,db,dataset,workplaces):
    identity,_=ready(client);call=waiting(client,db)
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':identity}).status_code==200
    incident=db.get(m.Incident,call.incident_id);incident.updated_at=now()-timedelta(seconds=61);db.commit()
    result=workspace(client)
    assert db.get(m.OperatorSession,identity).active_call_id is None
    assert db.get(m.Incident,incident.id).assigned_to is None
    assert next(item for item in result['queue'] if item['id']==incident.id)['call_state']=='waiting'
    assert workplaces[1][-1]=={'action':'cancel_offer','call_id':call.id,'operator':'operator01'}
    assert db.get(m.Call,call.id).ended_at is None


def test_expiry_never_releases_connected_or_unconfirmed_call(client,db,dataset,workplaces,monkeypatch):
    identity,_=ready(client);call=waiting(client,db)
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':identity}).status_code==200
    incident=db.get(m.Incident,call.incident_id);incident.updated_at=now()-timedelta(seconds=61);db.commit()
    workplaces[0]['endpoints']['operator01']['active']=[call.id]
    workspace(client);assert db.get(m.OperatorSession,identity).active_call_id==call.id
    workplaces[0]['endpoints']['operator01']['active']=[]
    async def uncertain(data):raise HTTPException(503,'Unconfirmed cancellation')
    monkeypatch.setattr(ops,'protocol',uncertain)
    workspace(client);assert db.get(m.OperatorSession,identity).active_call_id==call.id


def test_admin_takeover_requires_reason_expected_owner_and_no_active_voice(client,db,dataset,workplaces):
    identity,_=ready(client,'dispatcher');call=waiting(client,db)
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers('dispatcher'),json={'session_id':identity}).status_code==200
    path='/api/v1/operators/incidents/'+call.incident_id+'/takeover';body={'expected_owner':'dispatcher','reason':'Operator no longer available'}
    assert client.post(path,headers=headers('dispatcher'),json=body).status_code==403
    assert client.post(path,headers=headers(),json={**body,'reason':' '}).status_code==422
    assert client.post(path,headers=headers(),json={**body,'expected_owner':'stale'}).status_code==409
    workplaces[0]['endpoints']['operator02']['active']=[call.id]
    assert client.post(path,headers=headers(),json=body).status_code==409
    workplaces[0]['endpoints']['operator02']['active']=[];workplaces[0]['endpoints']['operator02']['pending']=[call.id]
    assert client.post(path,headers=headers(),json=body).status_code==200
    assert db.get(m.Incident,call.incident_id).assigned_to=='operator'
    assert db.get(m.OperatorSession,identity).active_call_id is None
    assert db.get(m.Call,call.id).state=='waiting'
    assert workplaces[1][-1]['action']=='cancel_offer'


def test_voice_capacity_prevents_new_offer_without_claiming_incident(client,db,dataset,workplaces):
    identity,_=ready(client);call=waiting(client,db)
    workplaces[0].update(voice_capacity=2,voice_in_use=2)
    assert client.post('/api/v1/operators/queue/'+call.id+'/connect',headers=headers(),json={'session_id':identity}).status_code==409
    assert db.get(m.OperatorSession,identity).active_call_id is None
    assert db.get(m.Incident,call.incident_id).assigned_to is None
