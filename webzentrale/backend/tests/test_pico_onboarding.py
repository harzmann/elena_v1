from datetime import timedelta
from sqlalchemy import select
from elena import models as m
from elena.db import now
from elena.analytics import maintenance
from .conftest import headers


def test_pico_telemetry_does_not_require_check_calls(client, db, dataset):
    response = client.post("/api/v1/devices", headers=headers(), json={
        "asset_id": dataset["aa"].id, "name": "Pico Wi-Fi", "kind": "pico",
    })
    assert response.status_code == 201
    identity = response.json()["id"]
    assert response.json()["check_calls_enabled"] is False
    device = db.get(m.Device, identity)
    device.check_due_at = now() - timedelta(days=1)
    dataset["da"].check_due_at = now() - timedelta(days=1)
    db.commit()
    maintenance(db)
    assert db.scalar(select(m.Incident).where(m.Incident.device_id == identity)) is None
    assert db.scalar(select(m.Incident).where(m.Incident.device_id == dataset["da"].id, m.Incident.category == "check_overdue"))
    value = next(d for d in client.get("/api/v1/devices", headers=headers()).json() if d["id"] == identity)
    assert value["check_overdue"] is False


def test_check_monitoring_rights_and_emergency_device_protection(client, dataset):
    device = client.post("/api/v1/devices", headers=headers(), json={
        "asset_id": dataset["aa"].id, "name": "Pico P100 test", "kind": "pico",
    }).json()
    url = f"/api/v1/devices/{device['id']}/check-monitoring"
    assert client.patch(url, headers=headers("customer-admin"), json={"enabled": True}).status_code == 403
    assert client.patch(url, headers=headers(), json={"enabled": True}).json()["check_calls_enabled"] is True
    assert client.patch(url, headers=headers(), json={"enabled": False}).json()["check_calls_enabled"] is False
    assert client.patch(f"/api/v1/devices/{dataset['da'].id}/check-monitoring", headers=headers(), json={"enabled": False}).status_code == 422
    assert client.post("/api/v1/devices", headers=headers(), json={
        "asset_id": dataset["aa"].id, "name": "Emergency", "kind": "elena", "check_calls_enabled": False,
    }).status_code == 422


def test_device_identity_and_backlog_binding(client, dataset, sample):
    auth = {"Authorization": "Bearer " + dataset["tokens"][0]}
    identity = client.get("/api/v1/ingest/identity", headers=auth)
    assert identity.status_code == 200 and identity.json()["device_id"] == dataset["da"].id
    assert "credential_hash" not in identity.json()
    assert client.get("/api/v1/ingest/identity").status_code == 401
    wrong = {**auth, "X-ELENA-Device-Id": dataset["db"].id}
    assert client.post("/api/v1/ingest/telemetry", headers=wrong, json=sample).status_code == 403
    correct = {**auth, "X-ELENA-Device-Id": dataset["da"].id}
    assert client.post("/api/v1/ingest/telemetry", headers=correct, json=sample).json()["accepted"] is True
    assert client.post("/api/v1/ingest/telemetry", headers=correct, json=sample).json()["duplicate"] is True


def test_disabling_pico_checks_does_not_close_rescue_incident(client, db, dataset):
    device = client.post("/api/v1/devices", headers=headers(), json={
        "asset_id": dataset["aa"].id, "name": "Pico check simulator", "kind": "pico", "check_calls_enabled": True,
    }).json()
    identity = device["id"]
    check = m.Incident(device_id=identity, asset_id=dataset["aa"].id, category="check_overdue", title="Test check", status="new")
    alarm = m.Incident(device_id=identity, asset_id=dataset["aa"].id, category="alarm", title="Test alarm", status="new")
    db.add_all([check, alarm])
    db.commit()
    assert client.patch(f"/api/v1/devices/{identity}/check-monitoring", headers=headers(), json={"enabled": False}).status_code == 200
    db.refresh(check)
    db.refresh(alarm)
    assert check.status == "closed" and "kein Kontrollruf empfangen" in check.resolution
    assert alarm.status == "new" and alarm.closed_at is None
    assert db.get(m.Device, identity).last_check is None
