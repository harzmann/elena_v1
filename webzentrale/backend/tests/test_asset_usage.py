"""Asset cards must never display another asset's or tenant's usage."""
from datetime import timedelta
from elena.db import now
from elena.models import Aggregate
from .conftest import headers


def test_asset_usage_scopes_totals_and_hourly_values(client, dataset, db):
    bucket = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    for device, count in [(dataset['da'], 7), (dataset['db'], 19)]:
        db.add(Aggregate(device_id=device.id, bucket=bucket, trips=count, samples=3))
    db.commit()
    query = {'asset_id': dataset['aa'].id, 'start': (bucket-timedelta(hours=1)).isoformat()}
    result = client.get('/api/v1/analytics', headers=headers(), params=query)
    assert result.status_code == 200
    assert result.json()['trips'] == 7
    assert list(result.json()['by_hour'].values()) == [7]
    assert [a['asset_id'] for a in result.json()['assets']] == [dataset['aa'].id]
    assert client.get('/api/v1/analytics', headers=headers('reader'), params=query).status_code == 200
    # Even an explicitly supplied ID cannot widen a customer user's scope.
    query['asset_id'] = dataset['bb'].id
    assert client.get('/api/v1/analytics', headers=headers('reader'), params=query).status_code == 404
    query['asset_id'] = 'missing'
    assert client.get('/api/v1/analytics', headers=headers(), params=query).status_code == 404


def test_asset_usage_obeys_customer_and_date_filters(client, dataset, db):
    bucket = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    db.add(Aggregate(device_id=dataset['da'].id, bucket=bucket, trips=7, samples=3))
    db.commit()
    query = {'asset_id': dataset['aa'].id, 'customer_id': dataset['b'].id}
    result = client.get('/api/v1/analytics', headers=headers(), params=query).json()
    assert result['assets'] == [] and result['by_hour'] == {}
    query.pop('customer_id')
    query['start'] = (bucket+timedelta(hours=1)).isoformat()
    assert client.get('/api/v1/analytics', headers=headers(), params=query).json()['trips'] == 0
