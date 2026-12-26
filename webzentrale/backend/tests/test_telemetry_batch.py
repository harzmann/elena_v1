"""Copyright (c) 2026 Jörg Harzmann. Durable per-device batch contract."""
import copy
from uuid import uuid4
from sqlalchemy import select, func
from elena.models import Telemetry
from .test_telemetry_v2 import v2


def batch(client, dataset, samples, device=None):
    return client.post('/api/v1/ingest/telemetry/batch', json={'samples': samples}, headers={
        'Authorization': 'Bearer ' + dataset['tokens'][0],
        'X-ELENA-Device-Id': device or dataset['da'].id})


def events(sample, count):
    result = []
    for i in range(count):
        item = copy.deepcopy(sample)
        item.update(sequence=i + 1, event_id=str(uuid4()))
        result.append(item)
    return result


def test_batch_commits_all_and_retry_deduplicates(client, dataset, db, sample):
    samples = events(v2(sample), 64)
    first = batch(client, dataset, samples)
    assert first.status_code == 200, first.text
    assert first.json() == {'accepted': True, 'device_id': dataset['da'].id,
                            'event_ids': [x['event_id'] for x in samples], 'duplicates': 0,'excluded_previous_run':0}
    receipts=list(db.scalars(select(Telemetry.received_at)))
    assert len(set(receipts))==1
    # Lost response: exact replay after the first transaction was committed.
    assert batch(client, dataset, samples).json()['duplicates'] == 64
    assert list(db.scalars(select(Telemetry.received_at)))==receipts
    assert db.scalar(select(func.count()).select_from(Telemetry)) == 64
    assert client.get('/api/v1/ingest/capabilities', headers={
        'Authorization': 'Bearer ' + dataset['tokens'][0]}).json()['telemetry_batch']['max_records'] == 64


def test_conflict_rolls_back_valid_prefix(client, dataset, db, sample):
    samples = events(sample, 2)
    assert batch(client, dataset, samples[1:]).status_code == 200
    samples[1]['metrics']['floor'] = 3
    assert batch(client, dataset, samples).status_code == 409
    assert db.scalar(select(func.count()).select_from(Telemetry)) == 1
    assert db.scalar(select(Telemetry.event_id)) == samples[1]['event_id']


def test_auth_bounds_and_schema_reject_before_write(client, dataset, db, sample):
    assert batch(client, dataset, [sample], dataset['db'].id).status_code == 403
    assert batch(client, dataset, []).status_code == 422
    assert batch(client, dataset, events(sample, 65)).status_code == 422
    bad = copy.deepcopy(sample)
    bad['unexpected'] = True
    assert batch(client, dataset, [sample, bad]).status_code == 422
    assert client.post('/api/v1/ingest/telemetry/batch', json={'samples': [sample]}).status_code == 401
    assert db.scalar(select(func.count()).select_from(Telemetry)) == 0
