"""Copyright (c) 2026 Jörg Harzmann. V1 stability and V2 observation acceptance."""
import copy
from datetime import timedelta
import hashlib
import json
from uuid import uuid4
from sqlalchemy import select
from elena.models import Telemetry,Aggregate
from elena.db import now
from elena.analytics import rollup


def v2(sample):
    value=copy.deepcopy(sample)
    value.update(schema_version=2,source='modbus')
    value['metrics']={'floor':1,'moving':True,'trips':10,'load_pct':45}
    value['acquisition']={'protocol':'modbus_tcp','origin':'physical','profile':'test-own','revision':'1','connection':'online'}
    value['points']={key:{'status':'valid','method':'measured','age_ms':0,'observed_at':value['measured_at']} for key in value['metrics']}
    return value


def send(client,dataset,value):
    return client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0],'X-ELENA-Device-Id':dataset['da'].id},json=value)


def test_v1_default_version_and_duplicate_digest_stay_identical(client,dataset,db,sample):
    from elena.schemas import TelemetryInput
    expected=hashlib.sha256(json.dumps(TelemetryInput.model_validate(sample).model_dump(mode='json'),sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert send(client,dataset,sample).status_code==200
    stored=db.scalar(select(Telemetry))
    assert stored.digest==expected and '_v2' not in stored.payload
    without=copy.deepcopy(sample);without.pop('schema_version')
    result=send(client,dataset,without)
    assert result.status_code==200,result.text
    assert result.json()['duplicate'] is True


def test_v2_metadata_quality_and_duplicate_identity(client,dataset,db,sample):
    value=v2(sample)
    response=send(client,dataset,value)
    assert response.status_code==200,response.text
    assert send(client,dataset,value).json()['duplicate'] is True
    stored=db.scalar(select(Telemetry))
    assert stored.payload['_v2']['acquisition']['origin']=='physical'
    assert dataset['da'].latest['schema_version']==2
    value['metrics']['floor']=2
    assert send(client,dataset,value).status_code==409


def test_stale_field_excluded_from_current_values_but_evidence_retained(client,dataset,db,sample):
    value=v2(sample);value['points']['load_pct']['status']='stale'
    assert send(client,dataset,value).status_code==200
    row=db.scalar(select(Telemetry))
    assert 'load_pct' not in row.payload
    assert row.payload['_v2']['raw_metrics']['load_pct']==45
    assert 'load_pct' not in dataset['da'].latest['metrics']


def test_offline_is_not_a_mechanical_fault_or_zero_measurement(client,dataset,db,sample):
    value=v2(sample);value['acquisition']['connection']='offline'
    assert send(client,dataset,value).status_code==200
    assert dataset['da'].latest['metrics']=={'counter_bits':32,'trips_resolution':1}
    assert dataset['da'].latest['acquisition']['connection']=='offline'


def test_invalid_v2_missing_quality_and_synthetic_mislabel_rejected(client,dataset,sample):
    value=v2(sample);value['points'].pop('floor')
    assert send(client,dataset,value).status_code==422
    value=v2(sample);value['acquisition']['origin']='simulated'
    assert send(client,dataset,value).status_code==422
    value['quality']='simulated'
    assert send(client,dataset,value).status_code==200


def test_unknown_versions_and_v1_extensions_rejected(client,dataset,sample):
    value=v2(sample);value['schema_version']=3
    assert send(client,dataset,value).status_code==422
    value=v2(sample);value['schema_version']=1
    assert send(client,dataset,value).status_code==422


def test_moving_without_numeric_speed_contributes_to_usage(client,dataset,db,sample):
    timestamp=now().replace(minute=0,second=0,microsecond=0)-timedelta(hours=1)
    for i in range(2):
        value=v2(sample);value.update(event_id=str(uuid4()),sequence=i+1,measured_at=(timestamp+timedelta(seconds=i*10)).isoformat())
        assert send(client,dataset,value).status_code==200
    rollup(db,dataset['da'].id,timestamp)
    row=db.scalar(select(Aggregate))
    assert row.moving_seconds==10


def test_v2_capabilities_authenticated(client,dataset):
    assert client.get('/api/v1/ingest/capabilities').status_code==401
    answer=client.get('/api/v1/ingest/capabilities',headers={'Authorization':'Bearer '+dataset['tokens'][0]})
    assert answer.json()=={'telemetry_versions':[1,2],'device_id':dataset['da'].id,
                          'telemetry_batch':{'max_records':64,'path':'/api/v1/ingest/telemetry/batch'}}


def test_coarse_counter_quantisation_does_not_infer_floor_arrivals(client,dataset,db,sample):
    timestamp=now().replace(minute=0,second=0,microsecond=0)-timedelta(hours=1)
    for i in range(2):
        value=v2(sample);value.update(event_id=str(uuid4()),sequence=i+1,measured_at=(timestamp+timedelta(seconds=i)).isoformat())
        value['metrics'].update(trips=10+i,trips_resolution=100,counter_epoch='same')
        assert send(client,dataset,value).status_code==200
    rollup(db,dataset['da'].id,timestamp)
    row=db.scalar(select(Aggregate))
    assert row.trips==100 and row.floor_arrivals=={} and row.quality_counts['counter_coarse']==1


def test_counter_epoch_change_never_counts_as_trip(client,dataset,db,sample):
    timestamp=now().replace(minute=0,second=0,microsecond=0)-timedelta(hours=1)
    for i in range(2):
        value=v2(sample);value.update(event_id=str(uuid4()),sequence=i+1,measured_at=(timestamp+timedelta(seconds=i*10)).isoformat())
        value['metrics'].update(trips=10+i,counter_epoch=str(i))
        assert send(client,dataset,value).status_code==200
    rollup(db,dataset['da'].id,timestamp)
    assert db.scalar(select(Aggregate)).trips==0
