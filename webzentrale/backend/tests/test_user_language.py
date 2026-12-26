from sqlalchemy import select
from elena import models as m
from .conftest import headers


def test_language_defaults_to_german_and_persists_per_identity(client, dataset, db):
    assert client.get('/api/v1/me', headers=headers('reader')).json()['language'] == 'de'
    changed = client.patch('/api/v1/me/preferences', headers=headers('reader'), json={'language': 'en'})
    assert changed.status_code == 200 and changed.json()['language'] == 'en'
    assert client.get('/api/v1/me', headers=headers('reader')).json()['language'] == 'en'
    assert client.get('/api/v1/me', headers=headers('customer-admin')).json()['language'] == 'de'
    # A new request/session for the same identity sees the server-side preference.
    assert db.get(m.UserPreference, 'reader').language == 'en'
    assert client.patch('/api/v1/me/preferences', headers=headers('reader'), json={'language': 'de'}).status_code == 200
    assert client.get('/api/v1/me', headers=headers('reader')).json()['language'] == 'de'


def test_preference_has_no_subject_override_and_rejects_unknown_languages(client, dataset):
    for payload in [{'language': 'fr'}, {'language': 'en-US'}, {'language': 'en', 'subject': 'operator'}]:
        assert client.patch('/api/v1/me/preferences', headers=headers('reader'), json=payload).status_code == 422
    assert client.patch('/api/v1/me/preferences', json={'language': 'en'}).status_code == 401
    assert client.get('/api/v1/me', headers=headers('operator')).json()['language'] == 'de'


def test_only_operator_admin_can_preset_another_user(client, dataset):
    path = '/api/v1/administration/users/reader/preferences'
    for subject in ['reader', 'customer-admin', 'dispatcher']:
        assert client.patch(path, headers=headers(subject), json={'language': 'en'}).status_code == 403
    assert client.patch(path, headers=headers(), json={'language': 'en'}).status_code == 200
    assert client.get('/api/v1/me', headers=headers('reader')).json()['language'] == 'en'
    assert client.patch('/api/v1/administration/users/missing/preferences', headers=headers(), json={'language': 'en'}).status_code == 404


def test_admin_preset_on_membership_creation_and_shared_memberships(client, dataset, db):
    response = client.post('/api/v1/memberships', headers=headers(), json={
        'subject': 'new-user', 'role': 'customer_reader', 'customer_id': dataset['a'].id, 'language': 'en',
    })
    assert response.status_code == 201
    # Adding another permission does not reset an existing identity's language.
    response = client.post('/api/v1/memberships', headers=headers(), json={
        'subject': 'new-user', 'role': 'customer_reader', 'customer_id': dataset['b'].id,
    })
    assert response.status_code == 201
    assert client.get('/api/v1/me', headers=headers('new-user')).json()['language'] == 'en'
    members = client.get('/api/v1/administration', headers=headers()).json()['memberships']
    assert {row['language'] for row in members if row['subject'] == 'new-user'} == {'en'}
    assert len(list(db.scalars(select(m.UserPreference).where(m.UserPreference.subject == 'new-user')))) == 1
