"""Copyright (c) 2026 Jörg Harzmann. Short comparisons retain gaps, timestamps, scope and simulation evidence."""
import csv
import io
from datetime import datetime, timedelta, timezone
import pytest
from pypdf import PdfReader
from sqlalchemy import update
from elena import models as m
from elena import sales_analysis as analysis
from .conftest import headers
from .test_sales import fill


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(analysis, 'now', lambda: datetime(2026,12,15,20,37,tzinfo=timezone.utc))


def hours(db,dataset):
    dataset['da'].kind='pico'
    win=analysis.windows(unit='hour')
    fill(db,dataset['da'],win['reference_start'],win['reference_end'],10,quality_counts={'simulated':1},sources={'simulator':1})
    fill(db,dataset['da'],win['start'],win['end'],20,quality_counts={'simulated':1},sources={'simulator':1})
    return win


def get(client,**params):
    response=client.get('/api/v1/sales/insights',headers=headers('reader'),params=params)
    assert response.status_code==200,response.text
    assert len(response.json()['assets'])==1
    return response.json()


def test_latest_completed_hour_compares_the_previous_hour_with_simulation(client,db,dataset):
    win=hours(db,dataset)
    data=get(client,unit='hour')
    assert datetime.fromisoformat(data['window']['end'])==win['end']
    assert data['window']['alignment']=='previous_hour'
    a=data['assets'][0];c=a['comparison']
    assert a['simulation'] and c['available'] and not c['partial']
    assert (c['reference_trips'],c['current_trips'],c['delta_pct'])==(10,20,100)
    assert c['matched_hours']==1 and not c['trend_eligible']
    assert a['current']['hourly_quality'][0]['counter_coverage_pct']==100
    assert all(r['kind']!='usage_review' for r in a['recommendations'])


@pytest.mark.parametrize('bad,reason',[
    ({'counter_seconds':None},'legacy'),({'quality_counts':{'simulated':1,'time_skew':1}},'time_skew'),
    ({'quality_counts':{'estimated':1,'simulated':1}},'estimated'),({'counter_invalid':1},'counter_rejected'),
    ({'quality_counts':{'simulated':1,'time_unknown':9}},'time_unknown'),
    ({'quality_counts':{'unknown':1}},'unknown'),({'quality_counts':{}},'quality')])
def test_hourly_invalid_values_do_not_become_a_change(client,db,dataset,bad,reason):
    win=hours(db,dataset)
    db.execute(update(m.Aggregate).where(m.Aggregate.device_id==dataset['da'].id,m.Aggregate.bucket==win['start']).values(**bad));db.commit()
    a=get(client,unit='hour')['assets'][0]
    assert not a['comparison']['available'] and a['comparison']['delta_pct'] is None
    assert a['current']['hourly_quality'][0]['state']=='limited'
    pair=a['comparison']['hour_pairs'][0]
    assert not pair['included'] and reason in pair['current'][0]['reasons']
    assert pair['reference'][0]['reasons']==[]


def test_daily_partial_comparison_uses_only_shared_valid_hours_and_exports(client,db,dataset,tmp_path):
    dataset['da'].kind='pico'
    win=analysis.windows(unit='day')
    for key,finish,trips in [('start','end',2),('reference_start','reference_end',1)]:
        start=win[key]+timedelta(hours=12)
        fill(db,dataset['da'],start,start+timedelta(hours=2),trips,quality_counts={'simulated':1},sources={'simulator':1})
    db.execute(update(m.Aggregate).where(m.Aggregate.device_id==dataset['da'].id,
        m.Aggregate.bucket==win['reference_start']+timedelta(hours=12)).values(counter_seconds=1200));db.commit()
    data=get(client,unit='day');a=data['assets'][0];c=a['comparison']
    assert data['window']['partial_day'] and data['window']['alignment']=='same_hours_previous_day'
    assert len(a['current']['hourly_quality'])==21
    assert c['available'] and c['partial'] and c['matched_hours']==1 and c['delta_pct']==100
    assert (c['current_trips'],c['reference_trips'])==(2,1)
    assert a['current']['trips']==4 and a['current']['coverage_pct']<10
    assert not c['trend_eligible']
    assert a['current']['hourly_quality'][0]['state']=='missing'
    assert a['current']['hourly_quality'][0]['trips'] is None
    assert a['reference']['hourly_quality'][12]['state']=='limited'
    pairs=c['hour_pairs']
    used=[p for p in pairs if p['included']]
    assert len(used)==c['matched_hours']==1
    assert sum(p['current'][0]['trips'] for p in used)==c['current_trips']
    assert sum(p['reference'][0]['trips'] for p in used)==c['reference_trips']
    assert pairs[0]['current'][0]['reasons']==['missing'] and not pairs[0]['included']
    assert pairs[12]['current'][0]['reasons']==[] and pairs[12]['reference'][0]['reasons']==['counter']
    assert pairs[13]['included']
    for language in ('de','en'):
        made=client.post('/api/v1/sales/reports',headers=headers('reader'),json={'customer_id':dataset['a'].id,'unit':'day','language':language})
        assert made.status_code==201,made.text
        path='/api/v1/sales/reports/'+made.json()['id']
        pdf=client.get(path+'/export.pdf',headers=headers('reader')).content
        text=' '.join(' '.join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
        assert ('Teilvergleich' if language=='de' else 'Partial comparison') in text
        assert ('Pico Fahrstuhlsimulator' if language=='de' else 'Pico elevator simulator') in text
        assert ('Lücken oder eingeschränkte Stunden' if language=='de' else 'Missing or limited') in text
        assert '21:00 +0100' in text
        assert ('Stundenpaare und Ausschlussgründe' if language=='de' else 'Hour pairs and exclusion reasons') in text
        assert ('Ausgeschlossen' if language=='de' else 'Excluded') in text
        rows=list(csv.reader(io.StringIO(client.get(path+'/export.csv',headers=headers('reader')).content.decode('utf-8-sig')),delimiter=';'))
        assert ('Teilvergleich' if language=='de' else 'Partial comparison') in rows[4]
        header=next(i for i,row in enumerate(rows) if row==[('Stundenpaare und Ausschlussgründe' if language=='de' else 'Hour pairs and exclusion reasons')])
        details=rows[header+2:]
        assert sum(row[3]==('Verglichen' if language=='de' else 'Compared') for row in details)==1
        assert any(('90' in row[5] and row[3]==('Ausgeschlossen' if language=='de' else 'Excluded')) for row in details)
        (tmp_path/f'daily-{language}.pdf').write_bytes(pdf)


def test_empty_current_day_before_first_completed_hour_is_not_zero_usage(client,db,dataset,monkeypatch):
    monkeypatch.setattr(analysis,'now',lambda:datetime(2026,12,14,23,20,tzinfo=timezone.utc))
    data=get(client,unit='day')
    assert data['window']['start']==data['window']['end']
    a=data['assets'][0]
    assert not a['comparison']['available'] and a['current']['trips'] is None
    assert a['current']['hourly_quality']==[]


def test_daily_daylight_saving_gap_and_repeated_hour_remain_explicit(client,db,dataset):
    win=analysis.windows(unit='day',end=datetime(2026,10,26).date())
    fill(db,dataset['da'],win['reference_start'],win['end'],1)
    a=get(client,unit='day',end='2026-10-26')['assets'][0]
    assert len(a['current']['hourly_quality'])==25 and len(a['reference']['hourly_quality'])==24
    assert a['comparison']['partial'] and a['comparison']['matched_hours']==23
    assert a['comparison']['delta_pct']==0
    assert 'clock_change' in a['comparison']['reasons']
    repeated=[p for p in a['comparison']['hour_pairs'] if len(p['current'])==2]
    assert len(repeated)==1 and not repeated[0]['included'] and 'clock_change' in repeated[0]['reasons']
    assert sum(p['included'] for p in a['comparison']['hour_pairs'])==23
    # Consecutive elapsed hours across the repeated local 02:00 remain distinct instants.
    a=get(client,unit='hour',hour_end='2026-10-25T02:00:00Z')['assets'][0]
    assert a['comparison']['available'] and a['comparison']['matched_hours']==1


def test_short_windows_validate_time_and_keep_tenant_scope(client,db,dataset):
    for params in [dict(unit='hour',hour_end='2026-12-15T21:00:00Z'),dict(unit='hour',hour_end='2026-12-15T20:30:00Z'),
        dict(unit='hour',hour_end='2026-12-15T20:00:00'),dict(unit='day',end='2026-12-17'),dict(unit='hour',end='2026-12-15')]:
        assert client.get('/api/v1/sales/insights',headers=headers('reader'),params=params).status_code==422
    assert client.get('/api/v1/sales/insights',headers=headers('reader'),params={'unit':'day','customer_id':dataset['b'].id}).status_code==404
    assert client.post('/api/v1/sales/reports',headers=headers('reader'),json={'customer_id':dataset['a'].id,'unit':'day','month':'2026-11'}).status_code==422


def test_pending_or_changed_source_blocks_even_short_comparisons(client,db,dataset):
    win=hours(db,dataset)
    db.add(m.DirtyBucket(device_id=dataset['da'].id,bucket=win['start']));db.commit()
    assert not get(client,unit='hour')['assets'][0]['comparison']['available']
    pair=get(client,unit='hour')['assets'][0]['comparison']['hour_pairs'][0]
    assert not pair['included'] and 'pending' in pair['reasons']
    assert pair['current'][0]['reasons']==pair['reference'][0]['reasons']==[]
    db.add(m.Audit(subject='operator',action='analytics.source_selected',target=dataset['da'].id,asset_id=dataset['aa'].id,created_at=win['start']));db.commit()
    assert 'source_changed' in get(client,unit='hour')['assets'][0]['comparison']['reasons']
