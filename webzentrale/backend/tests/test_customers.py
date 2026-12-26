"""Copyright (c) 2026 Jörg Harzmann. Customer scope, recoverable archive, concurrency and communication integrity."""
from datetime import timedelta
from uuid import uuid4
import pytest
from sqlalchemy import select
from elena import models as m
from elena.db import now
from elena.schemas import CustomerInput
from .conftest import headers
from .test_pilot import p100


def form(row,**changes):
    result={name:row[name] for name in CustomerInput.model_fields if name in row}
    result.update(revision=row['revision'],**changes)
    return result


def test_customer_master_data_and_contact_ids_round_trip(client,db,dataset):
    data={'name':'  Beispiel GmbH  ','customer_number':'K-0003','contact':'Bisheriger Kontakttext',
        'address':{'street':'Musterstraße 1','postal_code':'01234','city':'Dresden','country':'Deutschland'},
        'billing_address':{'street':'Rechnung 2','postal_code':'01001','city':'Dresden'},
        'phone':'+49 351 123','email':'zentrale@example.invalid','website':'https://example.invalid','vat_id':'DE-TEST',
        'notes':'INTERNAL CUSTOMER NOTE','contacts':[{'name':'Erika Beispiel','email':'erika@example.invalid','primary':True,'position':'Technik'}]}
    created=client.post('/api/v1/customers',headers=headers(),json=data)
    assert created.status_code==201,created.text
    row=created.json()
    assert row['name']=='Beispiel GmbH' and row['revision']==1
    assert row['address']['postal_code']=='01234' and row['billing_address']['postal_code']=='01001'
    UUID=row['contacts'][0]['id'];assert str(uuid4())!=UUID and len(UUID)==36
    assert client.get('/api/v1/customers/'+row['id'],headers=headers('sales')).json()['contacts'][0]['id']==UUID
    assert client.post('/api/v1/customers',headers=headers(),json=data).status_code==409
    changed=client.patch('/api/v1/customers/'+row['id'],headers=headers('sales'),json=form(row,name='Beispiel AG'))
    assert changed.status_code==200 and changed.json()['revision']==2
    assert changed.json()['contacts'][0]['id']==UUID
    assert client.patch('/api/v1/customers/'+row['id'],headers=headers(),json=form(row,name='Lost update')).status_code==409
    history=client.get('/api/v1/customers/'+row['id']+'/history',headers=headers()).json()
    assert history[0]['detail']['fields']==['name']
    assert 'INTERNAL CUSTOMER NOTE' not in str(history)


def test_customer_scope_internal_fields_and_write_permissions(client,db,dataset):
    row=dataset['aa'];customer=dataset['a'];customer.notes='PRIVATE';customer.vat_id='PRIVATE-VAT';customer.billing_address={'street':'PRIVATE-BILLING'}
    customer.contacts=[{'id':str(uuid4()),'name':'Own contact','email':'own@example.invalid'}]
    db.commit()
    path='/api/v1/customers/'+customer.id
    basic=client.get(path,headers=headers('reader')).json()
    assert basic['contacts'][0]['name']=='Own contact'
    assert 'notes' not in basic and 'billing_address' not in basic and 'vat_id' not in basic
    assert not basic['can_edit'] and not basic['can_view_internal']
    assert client.get('/api/v1/customers/'+dataset['b'].id,headers=headers('reader')).status_code==404
    for role in ('reader','customer-admin','dispatcher'):
        source=client.get(path,headers=headers()).json()
        assert client.patch(path,headers=headers(role),json=form(source,name='Forbidden')).status_code==403
        assert client.get(path+'/communications',headers=headers(role)).status_code==403
        assert client.get(path+'/history',headers=headers(role)).status_code==403
    assert client.post(path+'/archive',headers=headers('sales'),json={'revision':1,'reason':'Forbidden'}).status_code==403
    assert client.get(path,headers=headers('sales')).json()['notes']=='PRIVATE'
    # Explicit service access does not expose a customer-wide personal contact list or internal fields.
    org=m.ServiceOrganization(name='Granted service');db.add(org);db.flush()
    db.add_all([m.Membership(subject='customer-tech',role='technician',service_org_id=org.id),m.ServiceGrant(service_org_id=org.id,asset_id=row.id)]);db.commit()
    service=client.get(path,headers=headers('customer-tech')).json()
    assert service['id']==customer.id and 'contacts' not in service and 'notes' not in service


def test_archive_is_recoverable_without_stopping_alarm_telemetry_or_access(client,db,dataset,sample):
    path='/api/v1/customers/'+dataset['a'].id
    made=client.post(path+'/archive',headers=headers(),json={'revision':1,'reason':'Vertrag beendet'})
    assert made.status_code==200,made.text
    archived=made.json();assert archived['archived_at'] and archived['revision']==2
    assert any(c['id']==dataset['a'].id for c in client.get('/api/v1/customers',headers=headers('reader')).json())
    assert len(client.get('/api/v1/assets',headers=headers('reader')).json())==1
    assert client.post('/api/v1/assets',headers=headers(),json={'name':'New asset','customer_id':dataset['a'].id}).status_code==409
    assert db.get(m.Device,dataset['da'].id).enabled and db.get(m.Device,dataset['da'].id).check_calls_enabled
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample).status_code==200
    assert p100(client,identity='archived-customer-alarm').status_code==200
    restored=client.post(path+'/restore',headers=headers(),json={'revision':2,'reason':'Vertrag erneuert'})
    assert restored.status_code==200 and restored.json()['archived_at'] is None and restored.json()['revision']==3
    assert db.get(m.Asset,dataset['aa'].id).customer_id==dataset['a'].id
    assert client.post(path+'/restore',headers=headers(),json={'revision':2,'reason':'Stale'}).status_code==409


@pytest.mark.parametrize('bad',[{'name':'   '},{'email':'not-an-email'},{'website':'javascript:alert(1)'},
    {'website':'https://user:password@example.invalid'},{'archived_at':'2026-01-01'},
    {'contacts':[{'name':'A','primary':True},{'name':'B','primary':True}]},
    {'contacts':[{'id':'same-invalid','name':'A'}]}])
def test_customer_validation(client,dataset,bad):
    assert client.post('/api/v1/customers',headers=headers(),json={'name':'Validation',**bad}).status_code==422


def test_communications_scope_pagination_and_frozen_contact_snapshot(client,db,dataset):
    path='/api/v1/customers/'+dataset['a'].id
    contact_id=str(uuid4());dataset['a'].contacts=[{'id':contact_id,'name':'Original contact'}];db.commit()
    body={'channel':'phone','direction':'outbound','subject':'Servicegespräch','body':'Technische Anforderungen besprochen','contact_id':contact_id,'occurred_at':'2026-01-01T10:00:00+01:00'}
    first=client.post(path+'/communications',headers=headers('sales'),json=body)
    assert first.status_code==201,first.text
    assert first.json()['contact_name']=='Original contact'
    assert client.post(path+'/communications',headers=headers('reader'),json=body).status_code==403
    assert client.post('/api/v1/customers/'+dataset['b'].id+'/communications',headers=headers('sales'),json=body).status_code==404
    dataset['a'].contacts=[];db.commit()
    for i in range(3):
        assert client.post(path+'/communications',headers=headers('sales'),json={**body,'subject':f'Follow-up {i}','contact_id':None}).status_code==201
    page=client.get(path+'/communications?limit=2',headers=headers('sales')).json()
    assert len(page['items'])==2 and page['next_cursor']
    next_page=client.get(path+'/communications',headers=headers('sales'),params={'limit':2,'cursor':page['next_cursor']}).json()
    assert len(next_page['items'])==2 and next_page['next_cursor'] is None
    all_rows=page['items']+next_page['items']
    assert len({row['id'] for row in all_rows})==4
    assert next(row for row in all_rows if row['id']==first.json()['id'])['contact_name']=='Original contact'
    assert client.get('/api/v1/customers/'+dataset['b'].id+'/communications',headers=headers('sales'),params={'cursor':first.json()['id']}).status_code==404
    assert client.post(path+'/communications',headers=headers('sales'),json={**body,'contact_id':None,'occurred_at':(now()+timedelta(days=1)).isoformat()}).status_code==422
    assert client.post(path+'/communications',headers=headers('sales'),json={**body,'contact_id':None,'occurred_at':'2026-01-01T10:00:00'}).status_code==422


def test_archived_customer_still_counts_towards_pilot_cap(client,db,dataset):
    dataset['a'].archived_at=now()
    db.add_all([m.Customer(name=f'Historical {i}',archived_at=now()) for i in range(8)]);db.commit()
    assert client.post('/api/v1/customers',headers=headers(),json={'name':'Eleventh'}).status_code==409
