"""Copyright (c) 2026 Jörg Harzmann. Device lifecycle preserves credentials, ownership, monitoring and historical references."""
from datetime import timedelta
import importlib.util
from pathlib import Path
from uuid import uuid4
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select,text
from elena import models as m
from elena.analytics import maintenance,process_dirty
from elena.db import now
from .conftest import headers
from .test_pilot import p100


def get(client,row,role='operator'):
    response=client.get('/api/v1/devices/'+row.id,headers=headers(role))
    assert response.status_code==200,response.text
    return response.json()


def form(row,**changes):
    return {'asset_id':row['asset_id'],'name':row['name'],'revision':row['revision'],**changes}


def test_device_master_data_revision_and_history_are_separate_from_runtime(client,db,dataset,sample):
    device=dataset['da'];row=get(client,device);path='/api/v1/devices/'+device.id
    assert row['can_edit'] and row['can_archive'] and 'credential_hash' not in row
    # Live ingestion while the editor is open does not invalidate metadata revisions.
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample).status_code==200
    latest=device.latest.copy();seen=device.last_seen
    result=client.patch(path,headers=headers(),json=form(row,name=' Notrufgerät A ',manufacturer='ELENA',model='Test',serial_number='SN-123',installation_location='Schaltschrank',notes='Do not copy this note to audit'))
    assert result.status_code==200,result.text
    saved=result.json();assert saved['name']=='Notrufgerät A' and saved['revision']==2
    assert saved['serial_number']=='SN-123' and saved['installation_location']=='Schaltschrank'
    db.refresh(device);assert device.last_seen==seen and device.latest==latest
    assert client.patch(path,headers=headers(),json=form(row,name='Stale')).status_code==409
    # Omitted fields survive a metadata-only change.
    assert client.patch(path,headers=headers(),json=form(saved,name='Renamed')).status_code==200
    assert get(client,device)['serial_number']=='SN-123'
    history=client.get(path+'/history',headers=headers()).json()
    assert history[0]['detail']['fields']==['name']
    assert 'serial_number' in history[1]['detail']['fields']
    assert 'Do not copy this note' not in str(history) and 'SN-123' not in str(history)
    # Other devices at the same asset do not appear in this device's history.
    other=m.Device(asset_id=device.asset_id,name='Other',credential_hash=uuid4().hex*2,check_due_at=now(),analytics_primary=False)
    db.add(other);db.flush();db.add(m.Audit(subject='operator',action='device.updated',target=other.id,asset_id=device.asset_id,detail={'fields':['OTHER DEVICE']}));db.commit()
    assert 'OTHER DEVICE' not in str(client.get(path+'/history',headers=headers()).json())


def test_customer_admin_scope_and_redaction(client,db,dataset):
    device=dataset['da'];path='/api/v1/devices/'+device.id;row=get(client,device,'customer-admin')
    assert row['can_edit'] and 'credential_hash' not in row and 'p100_id' not in row and 'sip_endpoint' not in row
    assert client.patch(path,headers=headers('customer-admin'),json=form(row,name='Own device')).status_code==200
    for action,revision in [('archive',2),('restore',3)]:
        response=client.post(path+'/'+action,headers=headers('customer-admin'),json={'revision':revision,'reason':'Customer decision'})
        assert response.status_code==200,response.text
    foreign='/api/v1/devices/'+dataset['db'].id
    for suffix in ('','/history'):
        assert client.get(foreign+suffix,headers=headers('customer-admin')).status_code==404
    assert client.post(foreign+'/archive',headers=headers('customer-admin'),json={'revision':1,'reason':'Foreign'}).status_code==404
    assert client.patch(path,headers=headers(),json=form(get(client,device),asset_id=dataset['bb'].id)).status_code==422


@pytest.mark.parametrize('role',['reader','dispatcher','sales','service-tech','foreign-admin-with-grant'])
def test_read_and_service_access_do_not_allow_device_management(client,db,dataset,role):
    org=m.ServiceOrganization(name='Granted service');db.add(org);db.flush()
    db.add_all([m.Membership(subject='service-tech',role='technician',service_org_id=org.id),
        m.Membership(subject='foreign-admin-with-grant',role='customer_admin',customer_id=dataset['b'].id),
        m.Membership(subject='foreign-admin-with-grant',role='technician',service_org_id=org.id),
        m.ServiceGrant(service_org_id=org.id,asset_id=dataset['aa'].id)]);db.commit()
    row=get(client,dataset['da'],role);path='/api/v1/devices/'+row['id']
    assert not row['can_edit'] and not row['can_archive'] and 'archive_reason' not in row and 'credential_hash' not in row
    assert client.patch(path,headers=headers(role),json=form(row,name='Forbidden')).status_code==403
    assert client.get(path+'/history',headers=headers(role)).status_code==403
    for action in ('archive','restore'):
        assert client.post(path+'/'+action,headers=headers(role),json={'revision':1,'reason':'Forbidden'}).status_code==403


@pytest.mark.parametrize('bad',[{'name':'   '},{'revision':0},{'manufacturer':'x'*161},{'kind':'pico'},
    {'p100_id':'00000000'},{'sip_endpoint':'replacement'},{'enabled':False},{'credential_hash':'replacement'},
    {'analytics_primary':False},{'check_calls_enabled':False},{'check_interval_minutes':4320},{'check_due_at':'2027-01-01'},
    {'archived_at':'2026-01-01'}])
def test_device_editor_rejects_invalid_and_operational_changes(client,dataset,bad):
    row=get(client,dataset['da'])
    assert client.patch('/api/v1/devices/'+row['id'],headers=headers(),json=form(row,**bad)).status_code==422


def test_device_archive_preserves_monitoring_ingestion_calls_history_and_primary_source(client,db,dataset,sample):
    device=dataset['da'];path='/api/v1/devices/'+device.id
    device.check_due_at=now()-timedelta(hours=2);db.commit()
    preserved={key:getattr(device,key) for key in ('asset_id','kind','credential_hash','p100_id','sip_endpoint','enabled','analytics_primary','check_calls_enabled','check_due_at','check_interval_minutes','check_grace_minutes')}
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample).status_code==200
    process_dirty(db)
    alarm=p100(client,identity='before-device-archive').json()['incident_id']
    command=m.Command(device_id=device.id,author='operator',kind='status',payload={},expires_at=now()+timedelta(minutes=5));db.add(command);db.commit()
    historical={model.__tablename__:list(db.scalars(select(model.id))) for model in (m.Telemetry,m.Aggregate,m.Incident,m.Call,m.Command)}
    result=client.post(path+'/archive',headers=headers(),json={'revision':1,'reason':'Administrative archive'})
    assert result.status_code==200,result.text
    assert result.json()['archived_at'] and result.json()['revision']==2
    db.refresh(device)
    assert {key:getattr(device,key) for key in preserved}==preserved
    for model in (m.Telemetry,m.Aggregate,m.Incident,m.Call,m.Command):
        assert list(db.scalars(select(model.id)))==historical[model.__tablename__]
    assert any(d['id']==device.id for d in client.get('/api/v1/devices',headers=headers('reader')).json())
    assert any(i['id']==alarm for i in client.get('/api/v1/incidents',headers=headers()).json())
    analytics=client.get('/api/v1/analytics',headers=headers('reader')).json()
    assert any(a['asset_id']==device.asset_id and a['samples']>0 for a in analytics['assets'])
    maintenance(db)
    overdue=db.scalar(select(m.Incident).where(m.Incident.device_id==device.id,m.Incident.category=='check_overdue'))
    assert overdue and overdue.status=='new'
    followup={**sample,'event_id':str(uuid4()),'sequence':2,'measured_at':now().isoformat()}
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=followup).status_code==200
    assert device.last_check is None
    assert p100(client,identity='archived-device-alarm').status_code==200
    assert p100(client,kind=3,identity='archived-device-check').json()['kind']=='check'
    db.refresh(overdue);assert overdue.status=='closed' and device.last_check
    assert client.post(path+'/archive',headers=headers(),json={'revision':2,'reason':'Repeated'}).status_code==409
    assert client.post(path+'/restore',headers=headers(),json={'revision':1,'reason':'Stale'}).status_code==409
    dataset['a'].archived_at=dataset['aa'].archived_at=now();db.commit()
    restored=client.post(path+'/restore',headers=headers(),json={'revision':2,'reason':'Back in directory'})
    assert restored.status_code==200 and restored.json()['archived_at'] is None
    assert dataset['a'].archived_at and dataset['aa'].archived_at
    assert device.enabled and device.analytics_primary and device.credential_hash==preserved['credential_hash']
    assert [event['action'] for event in client.get(path+'/history',headers=headers()).json()]==['device.restored','device.archived']


@pytest.mark.parametrize('enabled',[True,False])
def test_restore_never_enables_device_or_control_calls_that_were_disabled(client,db,dataset,enabled):
    device=dataset['da'];device.kind='pico';device.enabled=enabled;device.check_calls_enabled=False;db.commit()
    due=device.check_due_at;path='/api/v1/devices/'+device.id
    for action,revision in [('archive',1),('restore',2)]:
        result=client.post(path+'/'+action,headers=headers(),json={'revision':revision,'reason':'Keep original runtime state'})
        assert result.status_code==200,result.text
    db.refresh(device);assert device.enabled is enabled and device.check_calls_enabled is False and device.check_due_at==due


def test_archive_requires_reason_and_revision_and_keeps_pilot_capacity_reserved(client,db,dataset):
    path='/api/v1/devices/'+dataset['da'].id+'/archive'
    for data in ({'revision':1,'reason':'  '},{'reason':'Missing revision'}):
        assert client.post(path,headers=headers(),json=data).status_code==422
    assert client.post(path,headers=headers(),json={'revision':1,'reason':'Archive'}).status_code==200
    db.add_all([m.Device(asset_id=dataset['aa'].id,name=f'Reserved {index}',credential_hash=uuid4().hex*2,check_due_at=now(),analytics_primary=False) for index in range(23)]);db.commit()
    assert client.post('/api/v1/devices',headers=headers(),json={'asset_id':dataset['aa'].id,'name':'Device 26'}).status_code==409


def test_device_migration_preserves_runtime_state_and_foreign_key_history(client,db,dataset,sample):
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample).status_code==200
    process_dirty(db);assert p100(client).status_code==200
    path=Path(__file__).parents[1]/'migrations/versions/df9f0d220009_device_lifecycle.py'
    spec=importlib.util.spec_from_file_location('device_lifecycle_migration',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    db.commit()
    with db.bind.begin() as connection:
        schema=connection.get_execution_options().get('schema_translate_map',{}).get(None)
        if schema:connection.exec_driver_sql('SET LOCAL search_path TO "'+schema+'"')
        query='SELECT id,asset_id,name,credential_hash,p100_id,sip_endpoint,check_calls_enabled,check_due_at,latest,enabled,analytics_primary FROM devices ORDER BY id'
        before=connection.execute(text(query)).all()
        history={table:connection.execute(text('SELECT * FROM '+table+' ORDER BY id')).all() for table in ('telemetry','aggregates','incidents','calls')}
        with Operations.context(MigrationContext.configure(connection)):
            module.downgrade();module.upgrade()
        assert connection.execute(text(query)).all()==before
        for table,rows in history.items():assert connection.execute(text('SELECT * FROM '+table+' ORDER BY id')).all()==rows
        assert all(row.revision==1 and row.archived_at is None for row in connection.execute(text('SELECT revision,archived_at FROM devices')))
