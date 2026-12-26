"""Copyright (c) 2026 Jörg Harzmann. Lossless archive and retention regression cases."""
import copy
import os
import random
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

pytest.importorskip('zstandard')
from elena.measurement_blocks.codec import BlockError, MAX_RECORDS, canonical, decode, encode
from elena.measurement_blocks.store import BlockStore, Conflict, ScopeError, bounded_batches


def sample(device='device-a', sequence=0, at='2026-01-01T00:00:00+00:00'):
    return {'device_id': device, 'boot_id': 'boot-1', 'sequence': sequence, 'event_id': str(uuid4()),
            'measured_at': at, 'effective_at': at, 'received_at': at, 'quality': ['simulated'],
            'payload': {'floor': 0, 'load': 1.0, 'point': {'status': 'valid', 'observed_at': at}}}


def test_codec_preserves_every_type_time_null_missing_and_container():
    rows = [sample(sequence=i) for i in range(12)]
    variants = [None, {}, {'a': None}, [1, 1.0, -0.0, None, {}, 'ä'], '', True, False, 2**90, -2**90, 1.0, -0.0, {'nested': {'child': []}}]
    forms = ['2026-01-01T00:00:00Z', '2026-01-01 01:00:00.123400+01:00', '2025-12-31T23:00:00.000001-01:00']
    for i, row in enumerate(rows):
        row['payload']['dynamic'] = variants[i]
        row['payload']['point']['observed_at'] = forms[i % 3]
        row['payload']['quality'] = ['unknown', 'stale', 'invalid'][i % 3]
        row['measured_at'] = None if i % 2 else row['measured_at']
        if i % 3:
            row['payload']['optional'] = None
    restored = decode(encode(rows))
    assert [canonical(x) for x in restored] == [canonical(x) for x in rows]
    restored[0]['payload']['dynamic'] = 'edited'
    assert restored[1]['payload']['dynamic'] == {}


def test_randomized_numeric_and_timestamp_roundtrip():
    rng = random.Random(39173)
    rows = []
    for i in range(500):
        at = (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=rng.randrange(100_000_000))).isoformat()
        row = sample(sequence=i, at=at)
        row['payload'].update(value=rng.uniform(-1e90, 1e90), counter=rng.randrange(-2**63, 2**63), zero=-0.0)
        rows.append(row)
    assert [canonical(x) for x in decode(encode(rows))] == [canonical(x) for x in rows]


def test_predictive_pi_times_ages_and_legacy_compatibility():
    from elena.measurement_blocks.predictive import MAGIC, encode_predictive, packed, unpacked
    rows = []
    origin = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for i in range(512):
        row = sample(sequence=i, at=(origin + timedelta(seconds=i)).isoformat())
        points = {}
        for j in range(15):
            age = (i * 73 + j * 3) % 1200
            captured = origin + timedelta(seconds=i, microseconds=j * 31 + i % 7 - age * 1000)
            points[str(j)] = {'age_ms': age, 'observed_at': captured.isoformat(), 'status': 'valid'}
        if i % 13 == 0:
            points['7']['observed_at'] = None
            points['7']['status'] = 'unknown'
        if i % 17 == 0:
            del points['9']
        row['payload']['_v2'] = {'points': points, 'raw_metrics': {'floor': i % 7}}
        row['payload']['floor'] = i % 7
        row['received_at'] = (origin + timedelta(seconds=i, microseconds=19)).isoformat()
        rows.append(row)
    legacy = encode(rows, version=1)
    predictive = encode_predictive(rows, prefer_smallest=False)
    assert predictive.startswith(MAGIC)
    assert len(encode(rows)) <= len(legacy)
    assert [canonical(x) for x in decode(legacy)] == [canonical(x) for x in rows]
    assert [canonical(x) for x in decode(predictive)] == [canonical(x) for x in rows]
    for values in [[-2**63, 2**63-1] * 200, [0, 2**100, -2**100] * 100, list(range(1024))]:
        descriptor, data = packed(values)
        assert unpacked(descriptor, data, len(values)) == values
    for damaged in [predictive[:-1], predictive + b'trailing', predictive[:35] + bytes([predictive[35] ^ 16]) + predictive[36:]]:
        with pytest.raises(BlockError):
            decode(damaged)


def test_v3_age_clock_and_graph_preserve_partial_points_and_old_formats():
    from elena.measurement_blocks.predictive import AGE_MAGIC, encode_predictive
    origin=datetime(2026,1,1,tzinfo=timezone.utc)
    rows=[]
    for i in range(600):
        row=sample(sequence=i,at=(origin+timedelta(milliseconds=113*i+17)).isoformat())
        row['payload']['_v2']={'points':{}}
        for name,interval in [('floor',17),('target',29),('position',17),('state',29)]:
            age=(i%interval)*113
            row['payload']['_v2']['points'][name]={'age_ms':age,'observed_at':(origin+timedelta(milliseconds=113*i-age)).isoformat(),
                                                'status':'stale' if age>1500 else 'valid'}
        if i%7==0:del row['payload']['_v2']['points']['target']
        if i%11==0:row['payload']['_v2']['points']['floor']['age_ms']=None
        rows.append(row)
    archive=encode_predictive(rows,version=3,prefer_smallest=False)
    assert archive.startswith(AGE_MAGIC)
    for blob in [archive,encode(rows,version=1),encode(rows,version=2),encode(rows)]:
        assert [canonical(x) for x in decode(blob)]==[canonical(x) for x in rows]
    for corrupt in [archive[:-1],archive+b'extra',b'ELENAMB2'+archive[8:]]:
        with pytest.raises(BlockError):decode(corrupt)


def test_v3_clock_predictor_is_used_and_exact_across_large_age_values():
    import json,struct
    from elena.measurement_blocks.codec import Cursor
    from elena.measurement_blocks.predictive import AGE_MAGIC, encode_predictive, inflate
    origin=datetime(2026,1,1,tzinfo=timezone.utc)
    jitter=random.Random(77891)
    rows=[]
    for i in range(500):
        elapsed=113*i+jitter.randrange(97)
        row=sample(sequence=i,at=(origin+timedelta(milliseconds=elapsed)).isoformat())
        row['payload']['point']['age_ms']=1000000000+elapsed
        rows.append(row)
    blob=encode_predictive(rows,version=3,prefer_smallest=False)
    cursor=Cursor(blob[len(AGE_MAGIC):])
    header=json.loads(inflate(cursor.take(struct.unpack('<I',cursor.take(4))[0])))
    assert any(s['predictor']['kind']=='base_ms' for s in header['specs'])
    assert [canonical(x) for x in decode(blob)]==[canonical(x) for x in rows]


@pytest.mark.parametrize('mutate', [lambda x: x[:-1], lambda x: x + b'extra', lambda x: x[:20] + bytes([x[20] ^ 128]) + x[21:], lambda x: b'unknown' + x])
def test_corrupt_or_trailing_block_fails_closed(mutate):
    with pytest.raises(BlockError):
        decode(mutate(encode([sample()])))


def test_input_limits_and_invalid_json():
    for rows in [[], [sample()] * (MAX_RECORDS + 1), [{'nan': float('nan')}], [{str(i): i for i in range(257)}],
                 [{'nested': [{1: 'non-string-key'}]}], [{'tuple': (1, 2)}]]:
        with pytest.raises((BlockError, ValueError)):
            encode(rows)


def test_streaming_boundaries_preserve_order_and_exact_rows():
    rows = [sample(sequence=i) for i in range(8)] + [sample('device-b')]
    rows[7]['effective_at'] = '2026-01-02T00:00:00Z'
    batches = list(bounded_batches(iter(rows), max_records=3, max_bytes=2000))
    assert all(len(x) <= 3 for x in batches)
    assert [canonical(y) for x in batches for y in decode(encode(x))] == [canonical(x) for x in rows]
    with pytest.raises(BlockError):
        list(bounded_batches([sample()], max_bytes=10))


@pytest.fixture
def store():
    dsn = os.environ.get('ELENA_BLOCK_TEST_DATABASE')
    if not dsn:
        pytest.skip('Dedicated block-test PostgreSQL DSN not configured')
    engine = create_engine(dsn)
    result = BlockStore(engine)
    result.initialize()
    with engine.begin() as db:
        db.execute(text('TRUNCATE elena_block_prototype.blocks RESTART IDENTITY'))
    yield result
    engine.dispose()


def read_all(store, device='device-a'):
    return list(store.read(device, '2025-01-01T00:00:00Z', '2028-01-01T00:00:00Z', allowed_devices={device}))


def test_atomic_append_replay_late_rows_and_scope(store):
    rows = [sample(sequence=i) for i in range(5)]
    assert store.append('device-a', rows, allowed_devices={'device-a'})['accepted'] == 5
    replay = copy.deepcopy(rows)
    replay[0]['received_at'] = '2026-02-01T00:00:00Z'
    assert store.append('device-a', replay, allowed_devices={'device-a'})['duplicates'] == 5
    assert [canonical(x) for x in read_all(store)] == [canonical(x) for x in rows]
    late = sample(sequence=99, at='2025-12-31T23:59:59.999999Z')
    store.append('device-a', [late], allowed_devices={'device-a'})
    assert len(read_all(store)) == 6
    with pytest.raises(ScopeError):
        list(store.read('device-a', '2025-01-01T00:00:00Z', '2028-01-01T00:00:00Z', allowed_devices={'device-b'}))
    with pytest.raises(ScopeError):
        store.append('device-a', rows, allowed_devices={'device-b'})
    bad = copy.deepcopy(rows[0])
    bad['payload']['floor'] = 7
    bad['digest'] = rows[0].get('digest', 'untrusted')
    with pytest.raises(Conflict):
        store.append('device-a', [sample(sequence=100), bad], allowed_devices={'device-a'})
    assert len(read_all(store)) == 6  # Failed mixed batch was fully rolled back.
    reused = sample(sequence=200)
    reused['event_id'] = rows[0]['event_id']
    with pytest.raises(Conflict):
        store.append('device-a', [reused], allowed_devices={'device-a'})


def test_retention_365_day_boundary_receipt_and_clock_fault(store):
    row = sample(at='2026-01-01T00:00:00.000001Z')
    row['received_at'] = '2026-01-02T00:00:00.000001Z'
    row['payload']['point']['observed_at'] = '2099-01-02T00:00:00.000001Z'
    row['quality'].append('time_skew')
    store.append('device-a', [row], allowed_devices={'device-a'})
    assert store.purge_expired(now=datetime(2027, 1, 1, tzinfo=timezone.utc)) == 0
    assert store.purge_expired(now=datetime(2027, 1, 2, 0, 0, 0, 1, tzinfo=timezone.utc)) == 0
    assert read_all(store)[0]['payload']['point']['observed_at'] == '2099-01-02T00:00:00.000001Z'
    assert store.purge_expired(now=datetime(2027, 1, 2, 0, 0, 0, 2, tzinfo=timezone.utc)) == 1
    with pytest.raises(ValueError):
        store.purge_expired(days=364)


def test_database_corruption_and_reconnect(store):
    row = sample()
    store.append('device-a', [row], allowed_devices={'device-a'})
    assert [canonical(x) for x in read_all(BlockStore(store.engine))] == [canonical(row)]
    with store.engine.begin() as db:
        db.execute(text("UPDATE elena_block_prototype.blocks SET data='corrupt'::bytea"))
    with pytest.raises(BlockError):
        read_all(store)


def test_archive_read_uses_server_cursor_for_bounded_client_memory(store):
    from sqlalchemy import event
    store.append('device-a', [sample(sequence=i) for i in range(10)], allowed_devices={'device-a'})
    cursors = []
    def observe(connection, cursor, statement, parameters, context, executemany):
        if statement.lstrip().startswith('SELECT') and '.blocks.data' in statement:
            cursors.append(getattr(cursor, 'name', None))
    event.listen(store.engine, 'after_cursor_execute', observe)
    try:
        assert len(read_all(store)) == 10
        assert cursors and all(cursors), 'Archive SELECT must use a real PostgreSQL server-side cursor'
    finally:
        event.remove(store.engine, 'after_cursor_execute', observe)


def test_snapshot_restore_is_atomic_and_refuses_existing_data(store):
    from sqlalchemy.exc import IntegrityError
    rows = [sample(sequence=i) for i in range(10)]
    def broken_source():
        yield from [sample(sequence=i, at='2025-12-30T00:00:00Z') for i in range(5)]
        yield from rows
        yield rows[0]  # Duplicate source identity in a later block.
    with pytest.raises(IntegrityError):
        store.restore_snapshot(broken_source(), allowed_devices={'device-a'})
    assert store.physical_size()['record_count'] == 0
    assert store.restore_snapshot(iter(rows), allowed_devices={'device-a'}) == 10
    assert [canonical(x) for x in read_all(store)] == [canonical(x) for x in rows]
    with pytest.raises(BlockError):
        store.restore_snapshot(iter(rows), allowed_devices={'device-a'})
