"""Copyright (c) 2026 Jörg Harzmann. Asset lifecycle must preserve emergency operation and data scope."""
from datetime import timedelta
import importlib.util
from pathlib import Path
from uuid import uuid4
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select, text
from elena import models as m
from elena.analytics import maintenance, process_dirty
from elena.db import now
from .conftest import headers
from .test_pilot import p100


def get(client, asset, role='operator'):
    response=client.get('/api/v1/assets/'+asset.id,headers=headers(role))
    assert response.status_code==200,response.text
    return response.json()


def form(row,**changes):
    return {'customer_id':row['customer_id'],'name':row['name'],'revision':row['revision'],**changes}


def test_asset_edit_revision_history_and_stable_links(client,db,dataset):
    row=get(client,dataset['aa']);path='/api/v1/assets/'+row['id']
    contacts=[{'name':'Erika','phone':'+4930123','legacy_extension':'preserved'}]
    saved=client.patch(path,headers=headers(),json=form(row,name=' Anlage A ',address='Neue Straße 2',building='Haus A',floors={'-1':'UG','0':'EG'},latitude=52.5,longitude=13.4,commissioned_year=2001,rated_load_kg=630,contacts=contacts,rescue_instructions='RESCUE PRIVATE'))
    assert saved.status_code==200,saved.text
    current=saved.json();assert current['name']=='Anlage A' and current['revision']==2
    assert current['contacts']==contacts and current['floors']=={'-1':'UG','0':'EG'}
    assert current['customer_id']==row['customer_id'] and dataset['da'].asset_id==row['id']
    assert client.patch(path,headers=headers(),json=form(row,name='Lost update')).status_code==409
    assert client.put(path,headers=headers(),json=form(row,name='Legacy overwrite')).status_code==409
    assert get(client,dataset['aa'])['name']=='Anlage A'
    history=client.get(path+'/history',headers=headers()).json()
    assert history[0]['action']=='asset.updated' and 'floors' in history[0]['detail']['fields']
    assert 'RESCUE PRIVATE' not in str(history) and '+4930123' not in str(history)


def test_own_customer_admin_can_manage_without_overwriting_hidden_rescue(client,db,dataset):
    dataset['aa'].contacts=[{'name':'SECRET','extension':'123'}];db.commit()
    row=get(client,dataset['aa'],'customer-admin');path='/api/v1/assets/'+row['id']
    assert row['can_edit'] and row['can_archive'] and not row['can_edit_rescue']
    assert 'contacts' not in row and 'rescue_instructions' not in row
    assert client.patch(path,headers=headers('customer-admin'),json=form(row,contacts=[])).status_code==403
    assert client.patch(path,headers=headers('customer-admin'),json=form(row,rescue_instructions='')).status_code==403
    saved=client.patch(path,headers=headers('customer-admin'),json=form(row,name='Own asset'))
    assert saved.status_code==200,saved.text
    privileged=get(client,dataset['aa']);assert privileged['contacts'][0]['extension']=='123' and privileged['rescue_instructions']=='VERTRAULICH A'
    for action,revision in [('archive',2),('restore',3)]:
        response=client.post(path+'/'+action,headers=headers('customer-admin'),json={'revision':revision,'reason':'Customer decision'})
        assert response.status_code==200,response.text
    assert client.patch('/api/v1/assets/'+dataset['bb'].id,headers=headers('customer-admin'),json=form(get(client,dataset['bb']))).status_code==404
    assert client.patch(path,headers=headers(),json=form(get(client,dataset['aa']),customer_id=dataset['b'].id)).status_code==422


@pytest.mark.parametrize('role',['reader','dispatcher','sales','service-tech'])
def test_read_access_does_not_grant_asset_administration(client,db,dataset,role):
    org=m.ServiceOrganization(name='Explicit service access');db.add(org);db.flush()
    db.add_all([m.Membership(subject='service-tech',role='technician',service_org_id=org.id),m.ServiceGrant(service_org_id=org.id,asset_id=dataset['aa'].id)]);db.commit()
    row=get(client,dataset['aa'],role);path='/api/v1/assets/'+row['id']
    assert not row['can_edit'] and not row['can_archive'] and 'archive_reason' not in row
    assert client.patch(path,headers=headers(role),json=form(row,name='Forbidden')).status_code==403
    for action in ('archive','restore'):
        assert client.post(path+'/'+action,headers=headers(role),json={'revision':1,'reason':'Forbidden'}).status_code==403
    assert client.get(path+'/history',headers=headers(role)).status_code==403


def test_archived_asset_keeps_monitoring_credentials_history_analytics_and_access(client,db,dataset,sample):
    asset=dataset['aa'];device=dataset['da'];path='/api/v1/assets/'+asset.id
    org=m.ServiceOrganization(name='Service');db.add(org);db.flush()
    grant=m.ServiceGrant(service_org_id=org.id,asset_id=asset.id);db.add(grant)
    device.check_due_at=now()-timedelta(hours=2);db.commit()
    before={key:getattr(device,key) for key in ('asset_id','credential_hash','p100_id','sip_endpoint','enabled','check_calls_enabled','check_due_at')}
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample).status_code==200
    process_dirty(db)
    historical=list(db.scalars(select(m.Telemetry.id)));aggregates=list(db.scalars(select(m.Aggregate.id)))
    alarm=p100(client,identity='before-archive').json()['incident_id']
    archived=client.post(path+'/archive',headers=headers(),json={'revision':1,'reason':'Administrative archive'})
    assert archived.status_code==200,archived.text
    assert archived.json()['archived_at'] and archived.json()['revision']==2
    db.refresh(device)
    assert {key:getattr(device,key) for key in before}==before
    assert db.get(m.ServiceGrant,grant.id).asset_id==asset.id
    assert list(db.scalars(select(m.Telemetry.id)))==historical and list(db.scalars(select(m.Aggregate.id)))==aggregates
    assert any(row['id']==asset.id for row in client.get('/api/v1/assets',headers=headers('reader')).json())
    assert any(row['id']==device.id for row in client.get('/api/v1/devices',headers=headers('reader')).json())
    assert any(row['id']==alarm for row in client.get('/api/v1/incidents',headers=headers()).json())
    assert any(row['asset_id']==asset.id for row in client.get('/api/v1/analytics',headers=headers('reader')).json()['assets'])
    maintenance(db)
    assert db.scalar(select(m.Incident).where(m.Incident.device_id==device.id,m.Incident.category=='check_overdue')).status=='new'
    followup={**sample,'event_id':str(uuid4()),'sequence':2,'measured_at':now().isoformat()}
    assert client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=followup).status_code==200
    assert p100(client,identity='archived-alarm').status_code==200
    assert p100(client,kind=3,identity='archived-check').json()['kind']=='check'
    assert db.get(m.Device,device.id).last_check
    assert db.scalar(select(m.Incident).where(m.Incident.device_id==device.id,m.Incident.category=='check_overdue')).status=='closed'
    # Customer and asset archive states are independent; restore never disables the device.
    dataset['a'].archived_at=now();db.commit()
    assert client.post(path+'/restore',headers=headers(),json={'revision':1,'reason':'Stale'}).status_code==409
    restored=client.post(path+'/restore',headers=headers(),json={'revision':2,'reason':'Return to directory'})
    assert restored.status_code==200 and restored.json()['archived_at'] is None
    assert dataset['a'].archived_at and db.get(m.Device,device.id).enabled
    assert {row['action'] for row in client.get(path+'/history',headers=headers()).json()}=={'asset.archived','asset.restored'}


@pytest.mark.parametrize('bad',[{'name':'   '},{'floors':{' ':'blank'}},{'latitude':91},{'commissioned_year':2000.5},{'archived_at':'2026-01-01'},{'revision':0}])
def test_asset_edit_validation(client,dataset,bad):
    row=get(client,dataset['aa'])
    assert client.patch('/api/v1/assets/'+row['id'],headers=headers(),json=form(row,**bad)).status_code==422


def test_archive_requires_reason_and_revision(client,dataset):
    path='/api/v1/assets/'+dataset['aa'].id+'/archive'
    for data in ({'revision':1,'reason':'  '},{'reason':'Missing revision'},{'revision':0,'reason':'Invalid'}):
        assert client.post(path,headers=headers(),json=data).status_code==422


def test_asset_migration_preserves_existing_rows_and_device_relationships(db,dataset):
    path=Path(__file__).parents[1]/'migrations/versions/ce8f0d220008_asset_lifecycle.py'
    spec=importlib.util.spec_from_file_location('asset_lifecycle_migration',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    db.commit()
    with db.bind.begin() as connection:
        schema=connection.get_execution_options().get('schema_translate_map',{}).get(None)
        if schema: connection.exec_driver_sql('SET LOCAL search_path TO "'+schema+'"')
        prior=connection.execute(text('SELECT id,customer_id,name,rescue_instructions FROM assets ORDER BY id')).all()
        devices=connection.execute(text('SELECT id,asset_id,credential_hash,enabled,check_calls_enabled FROM devices ORDER BY id')).all()
        with Operations.context(MigrationContext.configure(connection)):
            module.downgrade();module.upgrade()
        assert connection.execute(text('SELECT id,customer_id,name,rescue_instructions FROM assets ORDER BY id')).all()==prior
        assert connection.execute(text('SELECT id,asset_id,credential_hash,enabled,check_calls_enabled FROM devices ORDER BY id')).all()==devices
        assert all(row.revision==1 and row.archived_at is None for row in connection.execute(text('SELECT revision,archived_at FROM assets')))
