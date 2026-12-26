"""Copyright (c) 2026 Jörg Harzmann. Reproducible physical PostgreSQL block-capacity experiment.

This CLI only operates on the dedicated prototype/test database. It never connects
to the production application, copies a deployment, or changes live retention.
"""
import argparse
import gzip
import hashlib
import json
import math
import os
import resource
import time
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from sqlalchemy import create_engine, text

from .codec import canonical
from .store import BlockStore
from .resources import container_limits

MODES = {'full': set(), 'measurement_times': {'id', 'event_id', 'digest'},
         'measurement_only': {'id', 'event_id', 'digest', 'received_at'}}


def rows(path, device=None, omit=()):
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        next(stream)
        for line in stream:
            row = json.loads(line)
            if device is None or row['device_id'] == device:
                yield {k: v for k, v in row.items() if k not in omit}


def calibrate_manifest(store, count):
    """Measure actual heap/index pages for the annual block directory shape.

    The 18-byte synthetic field reserves an external-TOAST-pointer-sized datum.
    It is not a measurement block and is never accessed by BlockStore.read().
    """
    with store.engine.begin() as db:
        db.execute(text('CREATE TABLE elena_block_prototype.sizing_manifest (LIKE elena_block_prototype.blocks INCLUDING ALL)'))
        db.execute(text('''INSERT INTO elena_block_prototype.sizing_manifest
            (id,device_id,min_us,max_us,records,sha256,data)
            SELECT n, '00000000-0000-0000-0000-'||lpad((n%100)::text,12,'0'),
                   (n/100)*3600000000, (n/100)*3600000000+3599999999,
                   4096, sha256(convert_to(n::text,'UTF8')), decode(repeat('00',18),'hex')
            FROM generate_series(1, :count) AS n'''), {'count': count})
    with store.engine.connect().execution_options(isolation_level='AUTOCOMMIT') as db:
        db.execute(text('VACUUM (ANALYZE) elena_block_prototype.sizing_manifest'))
        result = db.execute(text("""SELECT pg_total_relation_size('elena_block_prototype.sizing_manifest') AS total_bytes,
              pg_relation_size('elena_block_prototype.sizing_manifest') AS heap_bytes,
              pg_indexes_size('elena_block_prototype.sizing_manifest') AS index_bytes""")).mappings().one()
    return {'annual_block_rows': count, **{k: int(v) for k, v in result.items()}}


def physical_toast(engine):
    with engine.connect() as db:
        return int(db.scalar(text("SELECT pg_total_relation_size(reltoastrelid) FROM pg_class WHERE oid='elena_block_prototype.blocks'::regclass")))


def exercise_100_devices(store, path, devices):
    """A real logical append/read round-trip for 100 synthetic device identities.

    Eight existing records per device exercise scope and index fan-out. This is
    distinct from the annual capacity projection, not a year-long load test.
    """
    import itertools
    templates = {d['id']: list(itertools.islice(rows(path, d['id']), 8)) for d in devices}
    identities = [str(uuid5(NAMESPACE_URL, f'elena-storage-prototype/device/{i}')) for i in range(100)]
    total = 0
    started = time.monotonic()
    for i, device in enumerate(identities):
        batch = [{**x, 'device_id': device} for x in templates[devices[i % len(devices)]['id']]]
        store.append(device, batch, allowed_devices={device})
        restored = list(store.read(device, '2000-01-01T00:00:00Z', '2100-01-01T00:00:00Z', allowed_devices={device}))
        if [canonical(x) for x in batch] != [canonical(x) for x in restored]:
            raise RuntimeError('100-device round-trip failed')
        total += len(batch)
    return {'devices': 100, 'actual_records': total, 'exact_roundtrip': True, 'seconds': time.monotonic() - started,
            'annual_load_test': False}


def run(args):
    engine = create_engine(args.database, pool_size=1, max_overflow=0, hide_parameters=True)
    store = BlockStore(engine)
    store.initialize()
    with engine.connect() as db:
        if db.scalar(text('SELECT count(*) FROM elena_block_prototype.blocks')):
            raise RuntimeError('Use a fresh dedicated database; existing prototype blocks are preserved')
    with gzip.open(args.input, 'rt', encoding='utf-8') as stream:
        meta = json.loads(next(stream))['__meta__']
    rate = args.records_per_day
    annual = rate * 100 * 365
    # One extra calendar day and 10% more blocks allow boundary retention and
    # fragmented late-data blocks. No extra measurements are invented.
    block_count = math.ceil(100 * 366 * math.ceil(rate / 4096) * 1.10)
    result = {'complete': False, 'source_export_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest(),
              'window': meta, 'capacity': {'devices': 100, 'days': 365, 'budget_bytes': 20_000_000_000,
              'records_per_device_day': rate, 'annual_records': annual}, 'profiles': [],
              'budget': {'reserve_bytes': 4_000_000_000, 'hot_buffer_and_indexes_bytes': 1_000_000_000,
              'aggregates_metadata_incidents_bytes': 2_000_000_000, 'wal_budget_bytes': 1_000_000_000},
              'production_changed': False, 'omissions_authorized_for_deployment': False}
    result['manifest'] = calibrate_manifest(store, block_count)
    for mode in args.modes:
        for device in meta['devices']:
            expected = hashlib.sha256()
            def source():
                for row in rows(args.input, device['id'], MODES[mode]):
                    expected.update(canonical(row) + b'\n')
                    yield row
            with engine.begin() as db:
                db.execute(text('TRUNCATE elena_block_prototype.blocks RESTART IDENTITY'))
                lsn_before = db.scalar(text('SELECT pg_current_wal_insert_lsn()'))
            started = time.monotonic()
            count = store.restore_snapshot(source(), allowed_devices={device['id']},
                progress=lambda n: print(json.dumps({'progress': device['name'], 'mode': mode, 'records': n}), flush=True) if n % 16384 < 4096 else None)
            elapsed = time.monotonic() - started
            restored_hash, restored_count = hashlib.sha256(), 0
            for row in store.read(device['id'], meta['start'], meta['end'], allowed_devices={device['id']}):
                restored_hash.update(canonical(row) + b'\n')
                restored_count += 1
            if count != restored_count or expected.digest() != restored_hash.digest():
                raise RuntimeError('Database round-trip changed measurement data')
            size = store.physical_size()
            toast = physical_toast(engine)
            with engine.connect() as db:
                wal = int(db.scalar(text('SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(),cast(:lsn AS pg_lsn))'), {'lsn': lsn_before}))
            # Include physical TOAST pages and indexes, plus separately measured
            # main heap and directory indexes. Reserve covers bounded compaction.
            cold = toast / count * annual + result['manifest']['total_bytes']
            total = cold + sum(result['budget'].values())
            profile = {'device': device['name'], 'device_id': device['id'], 'mode': mode, 'omitted_fields': sorted(MODES[mode]),
                'source_records': count, 'exact_database_roundtrip': True, 'source_rows_sha256': expected.hexdigest(),
                'physical': size, 'toast_total_bytes_including_toast_index': toast,
                'import_seconds': elapsed, 'wal_generated_bytes': wal,
                'projected_cold_bytes': math.ceil(cold), 'projected_total_with_indices_and_reserve_bytes': math.ceil(total),
                'fits_20GB_under_budget_assumptions': total <= 20_000_000_000,
                'transport_fields_all_preserved': mode == 'full'}
            result['profiles'].append(profile)
            args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(json.dumps({'result': device['name'], 'mode': mode, 'records': count, 'projected_GB': round(total / 1e9, 3)}), flush=True)
    with engine.begin() as db:
        db.execute(text('TRUNCATE elena_block_prototype.blocks RESTART IDENTITY'))
    result['final_full_snapshot_records'] = store.restore_snapshot(rows(args.input), allowed_devices={x['id'] for x in meta['devices']})
    result['logical_100_device_check'] = exercise_100_devices(store, args.input, meta['devices'])
    with engine.connect() as db:
        result['database_bytes_at_end'] = int(db.scalar(text('SELECT pg_database_size(current_database())')))
        result['wal_directory_bytes_at_end'] = int(db.scalar(text('SELECT sum(size) FROM pg_ls_waldir()')))
        result['postgres_settings'] = dict(db.execute(text("SELECT name,setting FROM pg_settings WHERE name IN ('shared_buffers','work_mem','max_wal_size','min_wal_size','fsync','full_page_writes')")).all())
    result['peak_process_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    result['container_limits'] = container_limits()
    result['all_requested_modes_completed'] = args.modes
    result['complete'] = True
    full = [x for x in result['profiles'] if x['mode'] == 'full']
    result['capacity_accepted_for_all_profiles'] = len(full) == len(meta['devices']) and all(x['fits_20GB_under_budget_assumptions'] for x in full)
    # This still requires the representative real-device long-term/load/restore
    # acceptance described in the documentation, even if a profile fits.
    result['production_acceptance'] = False
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    engine.dispose()


def verify_restored(args):
    engine = create_engine(args.database, pool_size=1, max_overflow=0, hide_parameters=True)
    store = BlockStore(engine)
    with gzip.open(args.input, 'rt', encoding='utf-8') as stream:
        meta = json.loads(next(stream))['__meta__']
    result = {'complete': True, 'profiles': [], 'source_export_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest()}
    for device in meta['devices']:
        before, after = hashlib.sha256(), hashlib.sha256()
        count = restored_count = 0
        for row in rows(args.input, device['id']):
            before.update(canonical(row) + b'\n')
            count += 1
        for row in store.read(device['id'], meta['start'], meta['end'], allowed_devices={device['id']}):
            after.update(canonical(row) + b'\n')
            restored_count += 1
        if before.digest() != after.digest() or count != restored_count:
            raise RuntimeError('Fresh database restore changed original snapshot data')
        result['profiles'].append({'device': device['name'], 'records': count, 'exact': True, 'sha256': before.hexdigest()})
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--database', default=os.environ.get('ELENA_BLOCK_TEST_DATABASE'))
    parser.add_argument('--modes', nargs='+', choices=list(MODES), default=['full', 'measurement_times', 'measurement_only'])
    parser.add_argument('--records-per-day', type=float, default=52588.23529411765)
    parser.add_argument('--verify-restored', action='store_true')
    args = parser.parse_args()
    if not args.database or not args.input.is_file() or args.records_per_day <= 0:
        parser.error('Input, dedicated database and positive device rate are required')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    verify_restored(args) if args.verify_restored else run(args)


if __name__ == '__main__':
    main()
