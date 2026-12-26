"""Copyright (c) 2026 Jörg Harzmann. A documented manual review never substitutes for a valid check call."""
from datetime import timedelta
import pytest
from sqlalchemy import select
from elena import models as m
from elena.db import now
from elena.analytics import maintenance
from .conftest import headers
from .test_pilot import p100

def overdue(db,dataset):
    device=dataset['da'];device.last_check=now()-timedelta(days=2);device.check_due_at=now()-timedelta(hours=1);db.commit()
    maintenance(db)
    return db.scalar(select(m.Incident).where(m.Incident.device_id==device.id,m.Incident.category=='check_overdue')),device

def test_manual_check_review_keeps_deadline_and_is_reported_again(client,db,dataset):
    case,device=overdue(db,dataset);last,due=device.last_check,device.check_due_at
    url='/api/v1/incidents/'+case.id+'/status'
    assert client.post(url,headers=headers(),json={'status':'assigned'}).status_code==200
    for action in ('rescued','false_alarm'):
        assert client.post(url,headers=headers(),json={'status':action,'reason':'Inappropriate for a check call'}).status_code==409
    assert client.post(url,headers=headers(),json={'status':'intervention'}).status_code==200
    assert client.post(url,headers=headers(),json={'status':'closed','reason':'  '}).status_code==422
    assert client.post(url,headers=headers(),json={'status':'closed','reason':'Prüfung dokumentiert; Kontrollruf weiterhin ausstehend'}).status_code==200
    db.refresh(case);db.refresh(device)
    assert case.status=='closed' and case.closed_at and case.rescued_at is None
    assert device.check_calls_enabled and device.last_check==last and device.check_due_at==due
    history=client.get('/api/v1/incidents/'+case.id,headers=headers()).json()['history']
    assert history[-1]['action']=='closed' and history[-1]['text'].startswith('Prüfung dokumentiert')
    maintenance(db);maintenance(db)
    active=list(db.scalars(select(m.Incident).where(m.Incident.device_id==device.id,m.Incident.category=='check_overdue',m.Incident.status.in_(('new','assigned','intervention')))))
    assert len(active)==1 and active[0].id!=case.id

def test_valid_check_call_closes_review_with_explicit_protocol_history(client,db,dataset):
    case,device=overdue(db,dataset)
    response=p100(client,kind=3,identity='valid-check')
    assert response.status_code==200 and response.json()['ack']
    assert response.json()['incident_id']==case.id
    db.refresh(case);db.refresh(device)
    assert case.status=='closed' and case.rescued_at is None and device.last_check>case.created_at
    assert device.check_due_at==device.last_check+timedelta(minutes=device.check_interval_minutes)
    history=client.get('/api/v1/incidents/'+case.id,headers=headers()).json()['history']
    assert history[-1]['action']=='check_received' and history[-1]['author_name']=='Telefoniedienst'
    assert history[-1]['text']=='Gültiger Kontrollruf empfangen'

def test_check_review_keeps_operator_ownership_and_customer_permissions(client,db,dataset):
    case,device=overdue(db,dataset)
    url='/api/v1/incidents/'+case.id+'/status'
    assert client.post(url,headers=headers('reader'),json={'status':'assigned'}).status_code==403
    assert client.post(url,headers=headers('dispatcher'),json={'status':'assigned'}).status_code==200
    db.add(m.Membership(subject='other-dispatcher',role='dispatcher'));db.commit()
    assert client.post(url,headers=headers('other-dispatcher'),json={'status':'closed','reason':'Another operator owns it'}).status_code==409
    assert client.post(url,headers=headers(),json={'status':'closed','reason':'Administrative review'}).status_code==200

def test_unified_cases_and_check_log_filters_keep_asset_permissions(client,db,dataset):
    case,device=overdue(db,dataset)
    db.add_all([m.Incident(id='technical-case',asset_id=dataset['aa'].id,device_id=device.id,category='fault',title='Technical case'),
                m.Membership(subject='scoped-tech',role='technician',customer_id=dataset['a'].id),
                m.Call(id='check-a',device_id=device.id,endpoint='device-a',kind='check',state='ended'),
                m.Call(id='check-a2',device_id=device.id,endpoint='device-a',kind='check',state='ended'),
                m.Call(id='check-b',device_id=dataset['db'].id,endpoint='device-b',kind='check',state='ended')]);db.commit()
    assert {x['id'] for x in client.get('/api/v1/incidents?queue_only=true',headers=headers()).json()}=={case.id,'technical-case'}
    assert [x['id'] for x in client.get('/api/v1/incidents?category=check_overdue',headers=headers()).json()]==[case.id]
    assert [x['id'] for x in client.get('/api/v1/incidents?category=fault',headers=headers()).json()]==['technical-case']
    assert client.get('/api/v1/incidents?category=invalid',headers=headers()).status_code==422
    rows=[]
    for offset in (0,1):rows+=client.get('/api/v1/calls?kind=check&limit=1&offset='+str(offset),headers=headers('scoped-tech')).json()
    assert {x['id'] for x in rows}=={'check-a','check-a2'}
    assert client.get('/api/v1/calls?kind=check&customer_id='+dataset['b'].id,headers=headers('scoped-tech')).json()==[]
    assert {x['id'] for x in client.get('/api/v1/calls?kind=check&q=12345678',headers=headers('scoped-tech')).json()}=={'check-a','check-a2'}
    assert client.get('/api/v1/calls?kind=check&q=%25',headers=headers()).json()==[]
