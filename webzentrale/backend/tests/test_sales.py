"""Sales evidence, comparable calendars, workflow isolation and frozen customer output."""
import io
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from sqlalchemy import insert, select, update, delete
from pypdf import PdfReader
from elena import models as m
from elena import sales_analysis as analysis
from elena.analytics import rollup, queue_quality_backfill
from elena.auth import actor_for_subject
from .conftest import headers

END = "2026-03-02"


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(analysis, "now", lambda: datetime(2026, 12, 15, 12, tzinfo=timezone.utc))


def fill(db, device, start, end, trips=1, **overrides):
    at, rows = start, []
    while at < end:
        value = {"id": str(uuid4()), "device_id": device.id, "bucket": at, "samples": 1, "trips": trips,
                 "load_sum": 45, "load_samples": 1, "max_load": 45, "fault_samples": 0,
                 "observed_seconds": 3600, "moving_seconds": 10, "counter_seconds": 3600,
                 "counter_invalid": 0, "fault_episodes": 0, "floor_arrivals": {"1": trips},
                 "quality_counts": {"measured": 1}, "sources": {"elena": 1}}
        value.update(overrides)
        rows.append(value)
        at += timedelta(hours=1)
    db.execute(insert(m.Aggregate), rows)
    db.commit()


def complete(db, dataset, end=END, weeks=4, current=2, reference=1):
    win = analysis.windows(weeks, datetime.fromisoformat(end).date())
    fill(db, dataset['da'], win['reference_start'], win['reference_end'], reference)
    fill(db, dataset['da'], win['start'], win['end'], current)
    return win


def result(client, subject='operator', end=END, weeks=4, **params):
    response = client.get('/api/v1/sales/insights', headers=headers(subject), params={'end': end, 'weeks': weeks, **params})
    assert response.status_code == 200, response.text
    return response.json()


def test_comparison_uses_verified_matching_hours_and_explains_thresholds(client, db, dataset):
    win = complete(db, dataset)
    data = result(client)
    asset = next(a for a in data['assets'] if a['asset_id'] == dataset['aa'].id)
    assert asset['current']['state'] == 'usable'
    assert asset['comparison']['delta_pct'] == 100
    assert asset['comparison']['matched_hours'] == 672
    assert asset['comparison']['trend_eligible']
    assert data['policy']['coverage_pct'] == 90
    assert 'usage_review' in [r['kind'] for r in asset['recommendations']]
    # A rejected counter interval does not contribute even when other data covers that hour.
    db.execute(update(m.Aggregate).where(m.Aggregate.device_id == dataset['da'].id, m.Aggregate.bucket == win['start']).values(trips=9000, counter_invalid=1))
    db.commit()
    asset = result(client)['assets'][0]
    assert asset['comparison']['matched_hours'] == 671
    assert asset['comparison']['current_trips'] == 1342
    assert asset['comparison']['delta_pct'] == 100
    assert 'counter_rejected' in asset['current']['warnings']


@pytest.mark.parametrize('quality', [{'simulated': 1, 'time_skew': 1}, {'estimated': 1}, {'measured': 1, 'time_skew': 1}])
def test_uncertain_data_does_not_produce_a_sales_trend(client, db, dataset, quality):
    win = analysis.windows(4, datetime.fromisoformat(END).date())
    fill(db, dataset['da'], win['reference_start'], win['end'], 3, quality_counts=quality)
    asset = result(client)['assets'][0]
    assert not asset['comparison']['available']
    assert asset['comparison']['delta_pct'] is None
    assert [r['kind'] for r in asset['recommendations']] == ['data_review']


@pytest.mark.parametrize('kind,quality,source', [
    ('pico', {'simulated': 1}, 'simulator'),
    ('logger', {'measured': 1, 'simulated': 1}, 'elena'),
    ('logger', {'measured': 1}, 'simulator'),
])
def test_simulation_supports_comparison_and_workflow_with_frozen_label(client, db, dataset, kind, quality, source):
    dataset['da'].kind=kind
    win=analysis.windows(4, datetime.fromisoformat(END).date())
    fill(db,dataset['da'],win['reference_start'],win['reference_end'],1,quality_counts=quality,sources={source:1})
    fill(db,dataset['da'],win['start'],win['end'],2,quality_counts=quality,sources={source:1},max_load=110,fault_samples=1,fault_episodes=1)
    a=result(client)['assets'][0]
    assert a['simulation'] and a['current']['state']=='simulation' and a['current']['data_usable']
    assert a['comparison']['available'] and a['comparison']['delta_pct']==100
    assert {'usage_review','load_review','service_review'} <= {r['kind'] for r in a['recommendations']}
    response=client.post('/api/v1/sales/opportunities',headers=headers('sales'),json={
        'asset_id':a['asset_id'],'kind':'usage_review','weeks':4,'end':END,'evidence_hash':a['evidence_hash']})
    assert response.status_code==201,response.text
    case=response.json()
    changed=client.patch('/api/v1/sales/opportunities/'+case['id'],headers=headers('sales'),json={
        'revision':1,'status':'confirmed','owner':'Demo reviewer','next_step':'Review simulated usage','comment':''})
    assert changed.status_code==200
    assert changed.json()['evidence']['asset']['simulation']
    assert changed.json()['evidence']==case['evidence']
    # Simulation alone is allowed, but a missing day still prevents a valid comparison.
    db.execute(delete(m.Aggregate).where(m.Aggregate.device_id==dataset['da'].id,
        m.Aggregate.bucket>=win['start'],m.Aggregate.bucket<win['start']+timedelta(days=1)))
    db.commit()
    assert not result(client)['assets'][0]['comparison']['available']


def test_mixed_customer_reports_label_simulation_in_pdf_and_csv_in_both_languages(client,db,dataset,tmp_path):
    import csv
    from elena.sales_words import tr
    win=complete(db,dataset)
    dataset['bb'].customer_id=dataset['a'].id
    dataset['db'].kind='pico'
    fill(db,dataset['db'],win['reference_start'],win['end'],3,quality_counts={'simulated':1},sources={'simulator':1})
    for language in ('de','en'):
        made=client.post('/api/v1/sales/reports',headers=headers('reader'),json={'customer_id':dataset['a'].id,'weeks':4,'end':END,'language':language})
        assert made.status_code==201,made.text
        path='/api/v1/sales/reports/'+made.json()['id']
        snapshot=client.get(path,headers=headers('reader')).json()['snapshot']
        assert len(snapshot['assets'])==2
        assert [a['simulation'] for a in snapshot['assets']]==[False,True]
        document=client.get(path+'/export.pdf',headers=headers('reader')).content
        pages=[' '.join(page.extract_text().split()) for page in PdfReader(io.BytesIO(document)).pages]
        notice=tr(analysis.SIMULATION_NOTICE,language)
        assert notice in pages[0] and notice not in pages[1] and notice in pages[2]
        raw=client.get(path+'/export.csv',headers=headers('reader')).content.decode('utf-8-sig')
        rows=list(csv.reader(io.StringIO(raw),delimiter=';'))
        records=[dict(zip(rows[3],row)) for row in rows[4:6]]
        assert records[0][tr('Datenhinweis',language)]==''
        assert records[1][tr('Datenhinweis',language)]==notice
        (tmp_path/f'mixed-report-{language}.pdf').write_bytes(document)


def test_reference_only_simulation_stays_labelled(client,db,dataset):
    win=analysis.windows(4,datetime.fromisoformat(END).date())
    fill(db,dataset['da'],win['reference_start'],win['reference_end'],1,quality_counts={'simulated':1},sources={'simulator':1})
    fill(db,dataset['da'],win['start'],win['end'],2)
    asset=result(client)['assets'][0]
    assert asset['current']['state']=='usable' and asset['reference']['state']=='simulation'
    assert asset['simulation'] and asset['comparison']['available']
    assert asset['comparison']['delta_pct']==100


def test_missing_counter_proof_and_absent_data_are_not_zero_usage(client, db, dataset):
    win = analysis.windows(1, datetime.fromisoformat(END).date())
    fill(db, dataset['da'], win['start'], win['end'], 0, counter_seconds=None, counter_invalid=None, fault_episodes=None)
    assets = result(client, weeks=1)['assets']
    assert assets[0]['current']['trips'] is None
    assert 'legacy' in assets[0]['current']['reasons']
    assert assets[1]['current']['trips'] is None
    assert assets[1]['current']['state'] == 'missing'
    assert not assets[0]['comparison']['available']


def test_missing_whole_day_cannot_hide_in_good_total_coverage(client, db, dataset):
    win = complete(db, dataset)
    db.execute(delete(m.Aggregate).where(m.Aggregate.device_id == dataset['da'].id,
        m.Aggregate.bucket >= win['start'], m.Aggregate.bucket < win['start']+timedelta(days=1)))
    db.commit()
    a = result(client)['assets'][0]
    assert a['current']['coverage_pct'] > 95
    assert not a['comparison']['available']


def test_daylight_saving_hour_is_excluded_without_a_false_usage_change(client, db, dataset):
    complete(db, dataset, end='2026-10-26', weeks=1, current=1)
    a = result(client, end='2026-10-26', weeks=1)['assets'][0]
    assert a['current']['trips'] == 169
    assert a['reference']['trips'] == 168
    assert a['comparison']['available']
    assert a['comparison']['delta_pct'] == 0
    assert a['comparison']['matched_hours'] == 167
    assert 'clock_change' in a['comparison']['reasons']
    assert not a['comparison']['trend_eligible']


def test_zero_reference_is_only_reported_when_observed_and_verified(client, db, dataset):
    complete(db, dataset, reference=0)
    a = result(client)['assets'][0]
    assert a['comparison']['from_zero']
    assert a['comparison']['delta_pct'] is None
    assert a['comparison']['reference_trips'] == 0


def test_source_change_and_pending_rollup_disable_comparison(client, db, dataset):
    win = complete(db, dataset)
    db.add(m.Audit(subject='operator', action='analytics.source_selected', target=dataset['da'].id,
        asset_id=dataset['aa'].id, created_at=win['start']+timedelta(days=1)))
    db.add(m.DirtyBucket(device_id=dataset['da'].id, bucket=win['start']))
    db.commit()
    a = result(client)['assets'][0]
    assert not a['comparison']['available']
    assert 'pending' in a['current']['reasons']
    assert 'source_changed' in a['comparison']['reasons']


def test_quiet_window_load_and_age_need_evidence_not_just_age(client, db, dataset):
    win = complete(db, dataset)
    dataset['aa'].commissioned_year = 1980
    db.execute(update(m.Aggregate).where(m.Aggregate.device_id == dataset['da'].id, m.Aggregate.bucket >= win['start']).values(max_load=110))
    # Four observed Monday mornings with zero verified trips form a repeated quiet window.
    for day in range(0, 28, 7):
        start = win['start']+timedelta(days=day, hours=8)
        db.execute(update(m.Aggregate).where(m.Aggregate.device_id == dataset['da'].id,
            m.Aggregate.bucket >= start, m.Aggregate.bucket < start+timedelta(hours=3)).values(trips=0))
    db.commit()
    a = result(client)['assets'][0]
    kinds = [r['kind'] for r in a['recommendations']]
    assert a['quiet_window']['observed_windows'] == 4
    assert 'maintenance_window' in kinds and 'load_review' in kinds and 'energy_review' in kinds
    assert 'condition_review' not in kinds
    db.execute(update(m.Aggregate).where(m.Aggregate.device_id == dataset['da'].id, m.Aggregate.bucket == win['start']).values(fault_episodes=1))
    db.commit()
    assert 'condition_review' in [r['kind'] for r in result(client)['assets'][0]['recommendations']]


def create_case(client, db, dataset):
    complete(db, dataset)
    a = result(client)['assets'][0]
    response = client.post('/api/v1/sales/opportunities', headers=headers('sales'), json={
        'asset_id': a['asset_id'], 'kind': 'usage_review', 'weeks': 4, 'end': END, 'evidence_hash': a['evidence_hash']})
    assert response.status_code == 201, response.text
    return response.json()


def test_workflow_freezes_evidence_checks_transitions_and_lost_updates(client, db, dataset):
    case = create_case(client, db, dataset)
    path = '/api/v1/sales/opportunities/'+case['id']
    update_data = {'revision': 1, 'status': 'confirmed', 'owner': 'Service Lead', 'next_step': 'Review evidence', 'follow_up': '2026-12-20', 'comment': 'INTERNAL-SECRET'}
    assert client.patch(path, headers=headers('reader'), json=update_data).status_code == 403
    changed = client.patch(path, headers=headers('sales'), json=update_data)
    assert changed.status_code == 200 and changed.json()['revision'] == 2
    assert changed.json()['evidence'] == case['evidence']
    assert client.patch(path, headers=headers('sales'), json=update_data).status_code == 409
    update_data.update(revision=2, status='implemented', comment='')
    assert client.patch(path, headers=headers('sales'), json=update_data).status_code == 422
    update_data.update(comment='Confirmed with operator')
    assert client.patch(path, headers=headers('sales'), json=update_data).status_code == 200
    assert len(client.get(path, headers=headers('sales')).json()['history']) == 3
    assert client.get(path, headers=headers('reader')).status_code == 403
    assert client.get('/api/v1/sales/opportunities', headers=headers('reader')).status_code == 403
    assert client.patch(path, headers=headers('sales'), json={**update_data, 'revision': 3, 'status':'offer'}).status_code == 422


def test_opportunity_cannot_accept_stale_or_client_invented_evidence(client, db, dataset):
    complete(db, dataset)
    a = result(client)['assets'][0]
    body = {'asset_id':a['asset_id'], 'kind':'usage_review', 'weeks':4, 'end':END, 'evidence_hash':'0'*64}
    assert client.post('/api/v1/sales/opportunities',headers=headers(),json=body).status_code == 409
    body['evidence_hash']=a['evidence_hash'];body['evidence']={}
    assert client.post('/api/v1/sales/opportunities',headers=headers(),json=body).status_code == 422


def test_customer_reports_are_frozen_scoped_localised_and_exclude_internal_notes(client, db, dataset, tmp_path):
    case = create_case(client, db, dataset)
    case_row=db.get(m.SalesOpportunity, case['id']);case_row.comment='INTERNAL-SECRET';case_row.owner='PRIVATE-OWNER'
    dataset['aa'].name=' \t=HYPERLINK("bad") <tag>'
    db.commit()
    assert len(result(client,subject='reader')['assets']) == 1
    assert client.get('/api/v1/sales/insights',headers=headers('reader'),params={'customer_id':dataset['b'].id}).status_code == 404
    ids=[]
    for language in ['de','en']:
        created=client.post('/api/v1/sales/reports',headers=headers('reader'),json={'customer_id':dataset['a'].id,'weeks':4,'end':END,'language':language})
        assert created.status_code == 201, created.text
        identity=created.json()['id'];ids.append(identity)
        snapshot=client.get('/api/v1/sales/reports/'+identity,headers=headers('reader')).json()['snapshot']
        assert len(snapshot['assets']) == 1
        assert 'INTERNAL-SECRET' not in str(snapshot) and 'PRIVATE-OWNER' not in str(snapshot)
        pdf=client.get('/api/v1/sales/reports/'+identity+'/export.pdf',headers=headers('reader'))
        assert pdf.status_code == 200, pdf.text[:100] if not pdf.content.startswith(b'%PDF') else ''
        reader=PdfReader(io.BytesIO(pdf.content))
        assert 'Permission is hereby granted' in reader.metadata.subject
        text='\n'.join(page.extract_text() for page in reader.pages)
        assert ('Kundenbericht' if language=='de' else 'Customer report') in text
        assert '<tag>' in text and 'INTERNAL-SECRET' not in text
        csv=client.get('/api/v1/sales/reports/'+identity+'/export.csv',headers=headers('reader')).content.decode('utf-8-sig')
        assert "' \t=HYPERLINK" in csv and 'INTERNAL-SECRET' not in csv
        (tmp_path/f'report-{language}.pdf').write_bytes(pdf.content)
    old=client.get('/api/v1/sales/reports/'+ids[0],headers=headers('reader')).json()
    old_pdf=client.get('/api/v1/sales/reports/'+ids[0]+'/export.pdf',headers=headers('reader')).content
    db.execute(update(m.Aggregate).where(m.Aggregate.device_id == dataset['da'].id).values(trips=999))
    db.commit()
    assert client.get('/api/v1/sales/reports/'+ids[0],headers=headers('reader')).json() == old
    assert client.get('/api/v1/sales/reports/'+ids[0]+'/export.pdf',headers=headers('reader')).content == old_pdf
    # Revoking access also revokes access to an old report that contains the asset.
    member=db.scalar(select(m.Membership).where(m.Membership.subject=='reader'))
    member.customer_id=dataset['b'].id;db.commit()
    assert client.get('/api/v1/sales/reports/'+ids[0]+'/export.pdf',headers=headers('reader')).status_code == 404
    assert client.get('/api/v1/sales/reports',headers=headers('reader'),params={'customer_id':dataset['a'].id}).json() == []


def test_month_reports_align_weekdays_and_reject_future_or_invalid_month(client, dataset):
    response=client.post('/api/v1/sales/reports',headers=headers(),json={'customer_id':dataset['a'].id,'month':'2026-11'})
    assert response.status_code == 201
    win=response.json()['window']
    assert datetime.fromisoformat(win['start']).astimezone(analysis.BERLIN).weekday() == datetime.fromisoformat(win['reference_start']).astimezone(analysis.BERLIN).weekday()
    for body in [{'month':'2026-13'},{'month':'2027-01'},{'month':'2026-12'},{'month':'2026-11','end':END}]:
        assert client.post('/api/v1/sales/reports',headers=headers(),json={'customer_id':dataset['a'].id,**body}).status_code == 422


def test_rollup_counts_fault_onsets_and_verifies_zero_trip_intervals(db, dataset):
    start=datetime(2026,3,1,10,tzinfo=timezone.utc)
    for seq,fault in enumerate([0,5,5,5,0,6,6]):
        db.add(m.Telemetry(device_id=dataset['da'].id,event_id=str(uuid4()),boot_id='fault-series',sequence=seq,
            effective_at=start+timedelta(seconds=seq*60),source='elena',quality=['measured'],payload={'trips':0,'fault':fault},digest='x'*64))
    db.commit();rollup(db,dataset['da'].id,start);db.commit()
    row=db.scalar(select(m.Aggregate))
    assert row.fault_samples == 5 and row.fault_episodes == 2
    assert row.counter_seconds == 360 and row.trips == 0


def test_quality_backfill_pauses_for_active_call_and_is_bounded(db,dataset):
    from elena.db import now
    at=now().replace(minute=0,second=0,microsecond=0)-timedelta(hours=8)
    fill(db,dataset['da'],at,at+timedelta(hours=6),counter_seconds=None,counter_invalid=None)
    for seq in range(6):
        db.add(m.Telemetry(device_id=dataset['da'].id,event_id=str(uuid4()),boot_id='backfill',sequence=seq,
            effective_at=at+timedelta(hours=seq),source='elena',quality=['measured'],payload={'trips':seq},digest='x'*64))
    db.add(m.Call(id='busy',state='connected'));db.commit()
    queue_quality_backfill(db)
    assert list(db.scalars(select(m.DirtyBucket))) == []
    db.get(m.Call,'busy').state='ended';db.commit();queue_quality_backfill(db)
    assert len(list(db.scalars(select(m.DirtyBucket)))) == 3


def test_parallel_customer_documents_keep_their_own_unicode_text(client, db, dataset):
    from concurrent.futures import ThreadPoolExecutor
    from copy import deepcopy
    from elena.sales_report import render_pdf
    complete(db, dataset)
    snapshot=result(client,customer_id=dataset['a'].id)
    def render(index):
        value=deepcopy(snapshot)
        value['assets'][0]['customer_name']=f'Kunde-{index} ÄÖÜ ß'
        meta={'id':str(uuid4()),'created_at':'2026-03-03T12:00:00+00:00'}
        pdf=render_pdf(value,'de',meta)
        reader=PdfReader(io.BytesIO(pdf))
        text='\n'.join(page.extract_text() for page in reader.pages)
        assert f'Kunde-{index} ÄÖÜ ß' in text
        assert all(f'Kunde-{other}' not in text for other in range(5) if other != index)
        return len(pdf)
    with ThreadPoolExecutor(max_workers=5) as pool:
        assert all(size>1000 for size in pool.map(render,range(5)))
