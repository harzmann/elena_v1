"""Copyright (c) 2026 Jörg Harzmann. Terminal rescue/false-alarm actions and trustworthy incident history."""
from sqlalchemy import select
import pytest
from elena import models as m
from elena.db import now
from .conftest import headers
from .test_pilot import p100


@pytest.fixture
def phone_end(db,monkeypatch):
    import elena.api as api
    requests=[]
    async def control(payload):
        assert payload['action']=='hangup'
        requests.append(payload['call_id'])
        call=db.get(m.Call,payload['call_id']);call.state='ended';call.ended_at=now();db.commit()
        return {'accepted':True}
    monkeypatch.setattr(api,'protocol_control',control)
    return requests


def test_confirmed_rescue_closes_case_and_call_in_one_step(client,db,dataset,phone_end):
    result=p100(client).json();identity=result['incident_id'];path=f'/api/v1/incidents/{identity}/status'
    assert client.post(path,headers=headers(),json={'status':'assigned'}).status_code==200
    assert client.post(path,headers=headers(),json={'status':'rescued','reason':'  '}).status_code==422
    response=client.post(path,headers=headers(),json={'status':'rescued','reason':'Befreiung vor Ort bestätigt'})
    assert response.status_code==200 and response.json()['status']=='closed'
    incident=db.get(m.Incident,identity)
    assert incident.closed_at and incident.rescued_at and incident.resolution=='Befreiung vor Ort bestätigt'
    assert db.get(m.Call,'call-1').ended_at is not None and phone_end==['call-1']
    assert identity not in {row['id'] for row in client.get('/api/v1/incidents',headers=headers()).json()}
    assert identity in {row['id'] for row in client.get('/api/v1/incidents?include_closed=true',headers=headers()).json()}
    assert client.post(path,headers=headers(),json={'status':'closed','reason':'Duplicate finish'}).status_code==409


def test_history_links_actions_and_notes_without_duplicate_text_and_names_actor(client,db,dataset,phone_end):
    member=db.scalar(select(m.Membership).where(m.Membership.subject=='operator'));member.display_name='Leitstelle Eins';db.commit()
    identity=p100(client).json()['incident_id'];base=f'/api/v1/incidents/{identity}'
    assert client.post(base+'/notes',headers=headers(),json={'text':'Rücksprache mit Hausmeister'}).status_code==201
    assert client.post(base+'/status',headers=headers(),json={'status':'false_alarm','reason':'Keine Person eingeschlossen'}).status_code==200
    detail=client.get(base,headers=headers()).json()
    assert detail['closed_at'] and detail['status']=='false_alarm' and not detail['rescued_at']
    history=detail['history'];assert [row['action'] for row in history]==['note','false_alarm']
    assert [row['text'] for row in history]==['Rücksprache mit Hausmeister','Keine Person eingeschlossen']
    assert all(row['author_name']=='Leitstelle Eins' for row in history)
    assert len(detail['notes'])==2
    assert client.get(base,headers=headers('sales')).status_code==403


def test_failed_hangup_keeps_case_open_without_false_completion_and_can_retry(client,db,dataset,monkeypatch,phone_end):
    import elena.api as api
    from fastapi import HTTPException
    real=api.protocol_control
    async def unavailable(payload):raise HTTPException(503,'Telefoniedienst nicht erreichbar')
    identity=p100(client).json()['incident_id'];path=f'/api/v1/incidents/{identity}/status'
    monkeypatch.setattr(api,'protocol_control',unavailable)
    response=client.post(path,headers=headers(),json={'status':'false_alarm','reason':'Funktionstest'})
    assert response.status_code==503
    row=db.get(m.Incident,identity);db.refresh(row)
    assert row.status=='new' and row.closed_at is None
    assert not db.scalars(select(m.Audit).where(m.Audit.action=='incident.false_alarm')).all()
    monkeypatch.setattr(api,'protocol_control',real)
    assert client.post(path,headers=headers(),json={'status':'false_alarm','reason':'Funktionstest'}).status_code==200
    assert phone_end==['call-1']


def test_terminal_change_ends_all_and_only_associated_active_calls_after_validation(client,db,dataset,phone_end):
    identity=p100(client).json()['incident_id']
    db.add_all([m.Call(id='second',endpoint='device-a',incident_id=identity,state='waiting'),
                m.Call(id='old',endpoint='device-a',incident_id=identity,state='ended',ended_at=now()),
                m.Call(id='other',endpoint='device-b',state='connected')]);db.commit()
    path=f'/api/v1/incidents/{identity}/status'
    assert client.post(path,headers=headers(),json={'status':'false_alarm','reason':'  '}).status_code==422
    assert client.post(path,headers=headers('reader'),json={'status':'false_alarm','reason':'No'}).status_code==403
    assert phone_end==[]
    assert client.post(path,headers=headers(),json={'status':'false_alarm','reason':'Funktionstest'}).status_code==200
    assert set(phone_end)=={'call-1','second'}
    assert db.get(m.Call,'other').ended_at is None


def test_legacy_notes_and_status_audits_remain_visible_without_guessing_association(client,db,dataset):
    identity=p100(client).json()['incident_id']
    db.add(m.Note(incident_id=identity,author='operator',text='Historische Notiz'))
    db.add(m.Audit(subject='operator',action='incident.rescued',target=identity,detail={}))
    db.commit()
    history=client.get(f'/api/v1/incidents/{identity}',headers=headers()).json()['history']
    assert any(row['action']=='note' and row['text']=='Historische Notiz' for row in history)
    assert any(row['action']=='rescued' for row in history)


def test_history_stays_in_authorized_customer_scope(client,db,dataset):
    result=p100(client,identity='other-customer',endpoint='device-b',lift='87654321')
    assert result.status_code==200
    assert client.get('/api/v1/incidents/'+result.json()['incident_id'],headers=headers('reader')).status_code in (403,404)
