"""Copyright (c) 2026 Jörg Harzmann. Physical V1/V2 Pi archive comparison, with exact source checks."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

from sqlalchemy import create_engine, text

from .benchmark import rows
from .codec import canonical, decode, encode
from .resources import container_limits
from .store import BlockStore, bounded_batches

OMIT = {'id', 'event_id', 'digest'}


def table_bytes(db, name):
    # Names are selected only from the fixed local calibration table set.
    if name not in {'v1_payload', 'v2_payload', 'payload_stub', 'annual_directory'}:
        raise ValueError('Unknown temporary calibration relation')
    return int(db.scalar(text('SELECT pg_total_relation_size(cast(:name AS regclass))'), {'name': 'pg_temp.' + name}))


def directory_bytes(engine, count):
    with engine.begin() as db:
        db.execute(text('CREATE TEMP TABLE annual_directory (LIKE elena_block_prototype.blocks INCLUDING ALL) ON COMMIT DROP'))
        db.execute(text('''INSERT INTO annual_directory (id,device_id,min_us,max_us,records,sha256,data)
            SELECT n,'00000000-0000-0000-0000-'||lpad((n%100)::text,12,'0'),n::bigint*1000000,n::bigint*1000000+999999,
                   4096,sha256(convert_to(n::text,'UTF8')),decode(repeat('00',18),'hex')
            FROM generate_series(1,:count) AS n'''), {'count': count})
        return table_bytes(db, 'annual_directory')


def check_source(store, fixture, device, meta):
    source, restored = hashlib.sha256(), hashlib.sha256()
    count = actual = 0
    for row in rows(fixture, device['id']):
        source.update(canonical(row) + b'\n')
        count += 1
    for row in store.read(device['id'], meta['start'], meta['end'], allowed_devices={device['id']}):
        restored.update(canonical(row) + b'\n')
        actual += 1
    if count != actual or source.digest() != restored.digest():
        raise RuntimeError('Full source fields changed during archive readback')
    return {'device': device['name'], 'records': count, 'exact': True, 'sha256': source.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--database', required=True)
    parser.add_argument('--source-database')
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text(encoding='utf-8'))
    source_hash = hashlib.sha256(args.input.read_bytes()).hexdigest()
    if source_hash != baseline['source_export_sha256']:
        raise RuntimeError('Input differs from the original V1 experiment')
    with gzip.open(args.input, 'rt', encoding='utf-8') as stream:
        meta = json.loads(next(stream))['__meta__']
    devices = [d for d in meta['devices'] if d['name'].startswith('Pi-Labor')]
    engine = create_engine(args.database, pool_size=1, max_overflow=0, hide_parameters=True)
    store = BlockStore(engine)
    if args.verify_only:
        result = {'complete': True, 'profiles': [check_source(store, args.input, d, meta) for d in devices]}
        args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
        return
    store.initialize()
    result = {'complete': False, 'source_export_sha256': source_hash, 'profiles': [], 'omitted_capacity_fields': sorted(OMIT),
              'devices': 100, 'days': 365, 'retention_calendar_margin_days': 1, 'budget_bytes': 20_000_000_000,
              'reserve_bytes': 4_000_000_000, 'other_budget_bytes': 4_000_000_000, 'production_changed': False}
    source_engine = create_engine(args.source_database, pool_size=1, max_overflow=0, hide_parameters=True)
    result['legacy_archive_full_field_checks'] = [check_source(BlockStore(source_engine), args.input, d, meta) for d in devices]
    source_engine.dispose()
    if args.resume:
        result['full_field_records_written'] = store.physical_size()['record_count']
    else:
        result['full_field_records_written'] = store.restore_snapshot(
            (row for row in rows(args.input) if row['device_id'] in {d['id'] for d in devices}),
            allowed_devices={d['id'] for d in devices})
    result['new_archive_full_field_checks'] = [check_source(store, args.input, d, meta) for d in devices]
    if sum(p['records'] for p in result['new_archive_full_field_checks']) != result['full_field_records_written']:
        raise RuntimeError('Resume destination contains a different record inventory')
    rate = baseline['capacity']['records_per_device_day']
    annual = rate * 100 * 366
    for device in devices:
        count = batches = 0
        source_digest, v2_digest = hashlib.sha256(), hashlib.sha256()
        compressed = {'v1': 0, 'v2': 0}
        v2_count = 0
        with engine.begin() as db:
            for name in ['v1_payload', 'v2_payload', 'payload_stub']:
                db.execute(text(f'CREATE TEMP TABLE {name} (records integer NOT NULL,data bytea NOT NULL) ON COMMIT DROP'))
            for batch in bounded_batches(rows(args.input, device['id'], OMIT)):
                # This historical control remains V2 even when the general
                # prototype writer advances to a later lossless format.
                old, new = encode(batch, version=1), encode(batch, version=2)
                restored = decode(new)
                for a, b in zip(batch, restored, strict=True):
                    x, y = canonical(a) + b'\n', canonical(b) + b'\n'
                    if x != y:
                        raise RuntimeError('Optimized code changed a measurement, timestamp or quality field')
                    source_digest.update(x)
                    v2_digest.update(y)
                for label, blob in [('v1', old), ('v2', new)]:
                    db.execute(text(f'INSERT INTO {label}_payload VALUES (:records,:data)'), {'records': len(batch), 'data': blob})
                    compressed[label] += len(blob)
                count += len(batch)
                batches += 1
                v2_count += new.startswith(b'ELENAMB2')
                print(json.dumps({'progress': device['name'], 'records': count}), flush=True)
            previous = next(p for p in baseline['profiles'] if p['device'] == device['name'] and p['mode'] == 'measurement_times')
            if source_digest.hexdigest() != previous['source_rows_sha256'] or source_digest.digest() != v2_digest.digest():
                raise RuntimeError('Comparison dataset differs from original benchmark')
            copies = max(8, math.ceil(256 / batches))
            for name in ['v1_payload', 'v2_payload']:
                db.execute(text(f'INSERT INTO {name} SELECT records,data FROM {name} CROSS JOIN generate_series(1,:copies)'), {'copies': copies - 1})
            db.execute(text("INSERT INTO payload_stub SELECT records,decode(repeat('00',18),'hex') FROM v1_payload"))
            stub = table_bytes(db, 'payload_stub')
            growth = {label: table_bytes(db, label + '_payload') - stub + 8 * batches * copies for label in ['v1', 'v2']}
        annual_blocks = math.ceil(batches / count * annual * 1.10)
        manifest = directory_bytes(engine, annual_blocks)
        totals = {key: math.ceil(value / (count * copies) * annual + manifest + result['reserve_bytes'] + result['other_budget_bytes']) for key, value in growth.items()}
        profile = {'device': device['name'], 'records': count, 'source_sha256': source_digest.hexdigest(), 'exact_roundtrip': True,
                   'compressed_bytes': compressed, 'payload_saving_fraction': 1 - compressed['v2'] / compressed['v1'],
                   'physical_calibration': {'copies': copies, 'blocks': batches * copies, 'growth_bytes': growth},
                   'annual_directory_rows': annual_blocks, 'annual_directory_bytes': manifest,
                   'total_projected_bytes': totals, 'fits_20GB': totals['v2'] <= result['budget_bytes'],
                   'v2_blocks': v2_count, 'source_blocks': batches}
        result['profiles'].append(profile)
        print(json.dumps({'result': device['name'], 'totals_GB': {k: v / 1e9 for k, v in totals.items()}}), flush=True)
    result['container_limits'] = container_limits()
    result['all_profiles_fit_20GB'] = all(p['fits_20GB'] for p in result['profiles'])
    result['complete'] = True
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    engine.dispose()


if __name__ == '__main__':
    main()
