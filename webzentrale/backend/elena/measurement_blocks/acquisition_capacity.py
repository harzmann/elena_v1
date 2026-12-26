"""Copyright (c) 2026 Jörg Harzmann. Exact V2/V3 comparison on newly captured Pi telemetry.

Only dedicated prototype databases are permitted by BlockStore. Original fixtures
stay private; reports expose sizes/hashes, not measurement bodies.
"""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
from sqlalchemy import create_engine, text
from .benchmark import rows
from .codec import canonical, decode, encode
from .pi_optimization import directory_bytes
from .resources import container_limits
from .store import BlockStore, bounded_batches

OMIT={'id','event_id','digest'}
RATE=52588.23529411765


def footprint(db,name):
    if name not in {'v2_payload','v3_payload','stub'}:raise ValueError('Unknown calibration table')
    return int(db.scalar(text('SELECT pg_total_relation_size(cast(:name AS regclass))'),{'name':'pg_temp.'+name}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--database',required=True);parser.add_argument('--archive',action='store_true')
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args()
    with gzip.open(args.input,'rt',encoding='utf-8') as stream:meta=json.loads(next(stream))['__meta__']
    devices=[d for d in meta['devices'] if d['name'] in {'Pi-Labor 01','Pi-Labor 04'}]
    if len(devices)!=2:raise ValueError('Two Pi comparison profiles required')
    engine=create_engine(args.database,pool_size=1,max_overflow=0,hide_parameters=True)
    store=BlockStore(engine)
    if args.verify_only:
        checks=[]
        for device in devices:
            original=hashlib.sha256();restored=hashlib.sha256();n=actual=0
            for row in rows(args.input,device['id']):original.update(canonical(row)+b'\n');n+=1
            for row in store.read(device['id'],meta['start'],meta['end'],allowed_devices={device['id']}):restored.update(canonical(row)+b'\n');actual+=1
            if n!=actual or original.digest()!=restored.digest():raise RuntimeError('Restored full-field archive differs')
            checks.append({'device':device['name'],'records':n,'sha256':original.hexdigest(),'exact':True})
        args.output.write_text(json.dumps({'complete':True,'profiles':checks},indent=2),encoding='utf-8');return
    store.initialize()
    result={'complete':False,'source_export_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),'window':meta,
        'devices':100,'days':365,'calendar_margin_days':1,'records_per_device_day':RATE,'budget_bytes':20_000_000_000,
        'other_budget_bytes':4_000_000_000,'reserve_bytes':4_000_000_000,'omitted_capacity_fields':sorted(OMIT),
        'short_partial_blocks_are_conservative':True,'profiles':[],'production_storage_changed':False}
    if args.archive:
        allowed={d['id'] for d in devices}
        result['full_field_records_archived']=store.restore_snapshot((r for r in rows(args.input) if r['device_id'] in allowed),allowed_devices=allowed)
    annual=RATE*100*366
    for device in devices:
        sizes={2:0,3:0};count=batches=raw_bytes=0;digest=hashlib.sha256()
        with engine.begin() as db:
            for name in ['v2_payload','v3_payload','stub']:db.execute(text(f'CREATE TEMP TABLE {name} (records integer NOT NULL,data bytea NOT NULL) ON COMMIT DROP'))
            for original in bounded_batches(rows(args.input,device['id'])):
                # Check V3 on ALL fields, not just the capacity variant.
                full=encode(original,version=3)
                if [canonical(x) for x in decode(full)]!=[canonical(x) for x in original]:raise RuntimeError('Full-field V3 roundtrip changed data')
                batch=[{k:v for k,v in row.items() if k not in OMIT} for row in original]
                raw_bytes+=sum(len(canonical(r))+1 for r in batch)
                for version in [2,3]:
                    blob=encode(batch,version=version)
                    if [canonical(x) for x in decode(blob)]!=[canonical(x) for x in batch]:raise RuntimeError('Capacity roundtrip changed data')
                    sizes[version]+=len(blob)
                    db.execute(text(f'INSERT INTO v{version}_payload VALUES (:n,:data)'),{'n':len(batch),'data':blob})
                for row in original:digest.update(canonical(row)+b'\n')
                count+=len(batch);batches+=1
                print(json.dumps({'device':device['name'],'records':count}),flush=True)
            if not count:raise RuntimeError('No fresh Pi records')
            copies=max(8,math.ceil(256/batches))
            for version in [2,3]:
                db.execute(text(f'INSERT INTO v{version}_payload SELECT records,data FROM v{version}_payload CROSS JOIN generate_series(1,:copies)'),{'copies':copies-1})
            db.execute(text("INSERT INTO stub SELECT records,decode(repeat('00',18),'hex') FROM v2_payload"))
            base=footprint(db,'stub')
            growth={v:footprint(db,f'v{v}_payload')-base+8*batches*copies for v in [2,3]}
        # Use the observed partial-block sizes conservatively. Do not duplicate
        # rows or invent timestamps to fake a full-block compression ratio.
        annual_blocks=math.ceil(batches/count*annual*1.10)
        manifest=directory_bytes(engine,annual_blocks)
        totals={v:math.ceil(growth[v]/(count*copies)*annual+manifest+8_000_000_000) for v in [2,3]}
        item={'device':device['name'],'records':count,'source_full_field_sha256':digest.hexdigest(),'all_fields_exact':True,
            'source_blocks':batches,'compressed_bytes':sizes,'physical_bytes_per_record':{v:growth[v]/(count*copies) for v in [2,3]},
            'physical_calibration':{'copies':copies,'blocks':batches*copies,'growth_bytes':growth},'annual_directory_rows':annual_blocks,
            'annual_directory_bytes':manifest,'total_projected_bytes':totals,'fits_20GB':totals[3]<=20_000_000_000,
            'mean_uncompressed_core_bytes':raw_bytes/count,'full_size_block_sample_available':count>=4096}
        result['profiles'].append(item)
        args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps({'device':device['name'],'total_GB':{v:x/1e9 for v,x in totals.items()}}),flush=True)
    result['container_limits']=container_limits();result['complete']=True
    result['all_profiles_fit_20GB']=all(p['fits_20GB'] for p in result['profiles'])
    args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')


if __name__=='__main__':main()
