"""Copyright (c) 2026 Jörg Harzmann. Amortized physical payload/TOAST calibration.

Temporary payload and pointer-stub tables isolate storage growth from fixed
relation overhead. They are never exposed as valid measurement archives.
"""
import argparse
import hashlib
import json
import math
import os
import resource
from pathlib import Path

from sqlalchemy import create_engine, text

from .benchmark import MODES, rows
from .codec import canonical, decode, encode
from .store import BlockStore, bounded_batches
from .resources import container_limits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--database', default=os.environ.get('ELENA_BLOCK_TEST_DATABASE'))
    args = parser.parse_args()
    result = json.loads(args.baseline.read_text(encoding='utf-8'))
    if not result.get('complete') or hashlib.sha256(args.input.read_bytes()).hexdigest() != result['source_export_sha256']:
        raise RuntimeError('Complete matching baseline required')
    engine = create_engine(args.database, pool_size=1, max_overflow=0, hide_parameters=True)
    BlockStore(engine)  # Reject production database names before mutations.
    devices = result['window']['devices']
    retained_records = result['capacity']['records_per_device_day'] * 100 * 366
    result['capacity']['retained_records_projection_366_days'] = retained_records
    for profile in result['profiles']:
        candidates = [d['id'] for d in devices if d['name'] == profile['device']]
        device_id = profile.get('device_id')
        if device_id is None:
            if len(candidates) != 1:
                raise RuntimeError('Ambiguous device name in older baseline; use a device-ID baseline')
            device_id = candidates[0]
        profile['device_id'] = device_id
        with engine.begin() as db:
            db.execute(text('CREATE TEMP TABLE sizing_payload (records integer NOT NULL,data bytea NOT NULL) ON COMMIT DROP'))
            db.execute(text('CREATE TEMP TABLE sizing_stub (records integer NOT NULL,data bytea NOT NULL) ON COMMIT DROP'))
            count = block_count = 0
            original_hash, restored_hash = hashlib.sha256(), hashlib.sha256()
            for batch in bounded_batches(rows(args.input, device_id, MODES[profile['mode']])):
                blob = encode(batch)
                for source_row, restored_row in zip(batch, decode(blob), strict=True):
                    a, b = canonical(source_row) + b'\n', canonical(restored_row) + b'\n'
                    if a != b:
                        raise RuntimeError('Calibration changed source values, times or quality')
                    original_hash.update(a)
                    restored_hash.update(b)
                db.execute(text('INSERT INTO sizing_payload VALUES (:records,:data)'), {'records': len(batch), 'data': blob})
                count += len(batch)
                block_count += 1
            if count != profile['source_records'] or original_hash.hexdigest() != profile['source_rows_sha256'] or original_hash.digest() != restored_hash.digest():
                raise RuntimeError('Calibration source differs from measured database snapshot')
            copies = max(8, math.ceil(256 / block_count))
            db.execute(text('INSERT INTO sizing_payload SELECT records,data FROM sizing_payload CROSS JOIN generate_series(1,:copies)'), {'copies': copies - 1})
            db.execute(text("INSERT INTO sizing_stub SELECT records,decode(repeat('00',18),'hex') FROM sizing_payload"))
            actual = int(db.scalar(text("SELECT pg_total_relation_size('pg_temp.sizing_payload')")))
            stub = int(db.scalar(text("SELECT pg_total_relation_size('pg_temp.sizing_stub')")))
            copied_records = int(db.scalar(text('SELECT sum(records) FROM sizing_payload')))
            if copied_records != count * copies or actual <= stub:
                raise RuntimeError('Invalid physical calibration inventory')
            # Eight extra bytes per block cover pointer/alignment differences
            # between the synthetic 18-byte datum and an actual TOAST pointer.
            payload_growth = actual - stub + 8 * block_count * copies
            per_record = payload_growth / copied_records
            cold = per_record * retained_records + result['manifest']['total_bytes']
            total = cold + sum(result['budget'].values())
            profile['initial_conservative_total_bytes'] = profile['projected_total_with_indices_and_reserve_bytes']
            profile['calibration'] = {'copies': copies, 'physical_blocks': block_count * copies, 'copied_records': copied_records,
                'actual_relation_bytes': actual, 'stub_relation_bytes': stub, 'alignment_allowance_bytes': 8 * block_count * copies,
                'payload_storage_bytes_per_record': per_record, 'exact_source_roundtrip': True}
            profile['projected_cold_bytes'] = math.ceil(cold)
            profile['projected_total_with_indices_and_reserve_bytes'] = math.ceil(total)
            profile['fits_20GB_under_budget_assumptions'] = total <= 20_000_000_000
        print(json.dumps({'profile': profile['device'], 'mode': profile['mode'], 'total_GB': round(total / 1e9, 3)}), flush=True)
    result['physical_payload_calibration_complete'] = True
    result['calibration_peak_process_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    result['calibration_container_limits'] = container_limits()
    full = [p for p in result['profiles'] if p['mode'] == 'full']
    result['capacity_accepted_for_all_profiles'] = len(full) == len(devices) and all(p['fits_20GB_under_budget_assumptions'] for p in full)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    engine.dispose()


if __name__ == '__main__':
    main()
