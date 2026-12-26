from datetime import timedelta
from uuid import uuid4
import pytest
from sqlalchemy import select, func
from elena import models as m
from elena.db import now
from elena.analytics import maintenance, process_dirty, report, retention
from elena.auth import digest_token
from elena.protocol.p100 import encode, decode, Collector
from elena.schemas import TelemetryInput
from elena.services import ingest
from elena.settings import settings
from .conftest import headers


def internal():
    return {"Authorization": "Bearer " + settings().internal_token}


def p100(client, kind=1, identity="call-1", endpoint="device-a", lift="12345678"):
    return client.post(
        "/internal/p100",
        headers=internal(),
        json={"call_id": identity, "endpoint": endpoint, "telegram": encode(kind, lift + ("200" if kind == 2 else ""))},
    )


def test_authentication_required(client):
    for path in ("/me", "/customers", "/assets", "/devices", "/analytics", "/incidents", "/administration", "/audit"):
        assert client.get("/api/v1" + path).status_code == 401
    assert client.post("/internal/p100", json={}).status_code == 401
    assert client.post("/api/v1/auth/dev", json={"password": "anything"}).status_code == 404


def test_customer_isolation_and_redaction(client, dataset):
    assert [x["name"] for x in client.get("/api/v1/customers", headers=headers("reader")).json()] == ["Alpha"]
    assets = client.get("/api/v1/assets", headers=headers("reader")).json()
    assert len(assets) == 1 and "rescue_instructions" not in assets[0]
    assert "contacts" not in assets[0]
    assert len(client.get("/api/v1/devices", headers=headers("reader")).json()) == 1
    assert "sip_endpoint" not in client.get("/api/v1/devices", headers=headers("reader")).json()[0]
    for identity in (dataset["db"].id, "missing"):
        assert client.get(f"/api/v1/devices/{identity}/commands", headers=headers("reader")).status_code == 403
    assert client.get("/api/v1/administration", headers=headers("reader")).status_code == 403


def test_customer_admin_cannot_reassign_or_create_for_other_customer(client, dataset):
    payload = {"customer_id": dataset["b"].id, "name": "Escalation"}
    assert client.post("/api/v1/assets", json=payload, headers=headers("customer-admin")).status_code == 403
    assert (
        client.put("/api/v1/assets/" + dataset["aa"].id, json=payload, headers=headers("customer-admin")).status_code
        == 422
    )


def test_service_grants_expiry_and_revocation(client, db, dataset):
    org = m.ServiceOrganization(name="Service")
    db.add(org)
    db.flush()
    db.add(m.Membership(subject="tech", role="technician", service_org_id=org.id))
    db.add(m.ServiceGrant(service_org_id=org.id, asset_id=dataset["aa"].id, expires_at=now() - timedelta(seconds=1)))
    db.commit()
    assert client.get("/api/v1/assets", headers=headers("tech")).json() == []
    grant = client.post(
        "/api/v1/service-grants", headers=headers(), json={"service_org_id": org.id, "asset_id": dataset["bb"].id}
    )
    assert grant.status_code == 201
    assert [x["id"] for x in client.get("/api/v1/assets", headers=headers("tech")).json()] == [dataset["bb"].id]
    assert client.delete("/api/v1/service-grants/" + grant.json()["id"], headers=headers()).status_code == 204
    assert client.get("/api/v1/assets", headers=headers("tech")).json() == []


def test_sales_cannot_read_incidents_notes_or_calls(client, dataset):
    result = p100(client)
    identity = result.json()["incident_id"]
    assert client.get("/api/v1/incidents", headers=headers("sales")).status_code == 403
    assert client.get("/api/v1/incidents/" + identity, headers=headers("sales")).status_code == 403
    assert client.get("/api/v1/calls", headers=headers("sales")).status_code == 403
    assert client.get("/api/v1/analytics", headers=headers("sales")).status_code == 200


def test_pilot_customer_cap(client, db, dataset):
    for i in range(8):
        db.add(m.Customer(name=f"Extra {i}"))
    db.commit()
    assert client.post("/api/v1/customers", headers=headers(), json={"name": "Eleven"}).status_code == 409


def test_pilot_device_cap(client, db, dataset):
    for i in range(23):
        db.add(
            m.Device(
                asset_id=dataset["aa"].id,
                name=f"Extra {i}",
                analytics_primary=False,
                credential_hash=digest_token(str(uuid4())),
                check_due_at=now(),
            )
        )
    db.commit()
    assert (
        client.post("/api/v1/devices", headers=headers(), json={"asset_id": dataset["aa"].id, "name": "26"}).status_code
        == 409
    )


def test_device_token_shown_once_and_rotated(client, dataset):
    result = client.post("/api/v1/devices", headers=headers(), json={"asset_id": dataset["aa"].id, "name": "New"})
    assert result.status_code == 201
    assert len(result.json()["device_token_once"]) >= 32
    assert all("credential_hash" not in x for x in client.get("/api/v1/devices", headers=headers()).json())
    identity = result.json()["id"]
    rotated = client.post(f"/api/v1/devices/{identity}/rotate-token", headers=headers()).json()
    assert rotated["device_token_once"] != result.json()["device_token_once"]


def test_telemetry_dedup_and_conflict(client, db, dataset, sample):
    auth = {"Authorization": "Bearer " + dataset["tokens"][0]}
    assert client.post("/api/v1/ingest/telemetry", json=sample, headers=auth).json()["duplicate"] is False
    assert client.post("/api/v1/ingest/telemetry", json=sample, headers=auth).json()["duplicate"] is True
    sample["metrics"]["trips"] = 999
    assert client.post("/api/v1/ingest/telemetry", json=sample, headers=auth).status_code == 409
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 1
    assert dataset["da"].last_check is None


def test_telemetry_identity_not_from_payload(client, dataset, sample):
    sample["device_id"] = dataset["db"].id
    assert (
        client.post(
            "/api/v1/ingest/telemetry", json=sample, headers={"Authorization": "Bearer " + dataset["tokens"][0]}
        ).status_code
        == 422
    )


def test_disk_reserve_defers_telemetry_but_keeps_alarm_path(client, db, dataset, sample, monkeypatch):
    from types import SimpleNamespace
    from fastapi import HTTPException
    import elena.services

    ingest(db, dataset["da"], TelemetryInput.model_validate(sample))
    db.commit()
    monkeypatch.setattr(elena.services, "settings", lambda: SimpleNamespace(
        environment="production", disk_path="/app", min_free_bytes=8 * 1024**3
    ))
    monkeypatch.setattr(elena.services.shutil, "disk_usage", lambda path: SimpleNamespace(free=8 * 1024**3))
    assert ingest(db, dataset["da"], TelemetryInput.model_validate(sample))["duplicate"]
    sample.update(event_id=str(uuid4()), sequence=sample["sequence"] + 1)
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], TelemetryInput.model_validate(sample))
    assert error.value.status_code == 507
    db.rollback()
    assert p100(client, identity="low-disk-alarm").json()["ack"] is True


@pytest.mark.parametrize(
    "change",
    [
        {"measured_at": "2026-01-01T10:00:00"},
        {"metrics": {"load_pct": 201}},
        {"metrics": {"trips": 70000, "counter_bits": 16}},
        {"metrics": {"door_pct": -1}},
    ],
)
def test_invalid_telemetry_rejected(client, dataset, sample, change):
    sample.update(change)
    assert (
        client.post(
            "/api/v1/ingest/telemetry", json=sample, headers={"Authorization": "Bearer " + dataset["tokens"][0]}
        ).status_code
        == 422
    )


def test_clock_skew_and_missing_time(db, dataset, sample):
    sample["measured_at"] = (now() + timedelta(hours=1)).isoformat()
    result = ingest(db, dataset["da"], TelemetryInput.model_validate(sample))
    assert "time_skew" in result["quality"]
    sample.update(event_id=str(uuid4()), sequence=2, measured_at=None)
    assert "time_unknown" in ingest(db, dataset["da"], TelemetryInput.model_validate(sample))["quality"]


def test_p100_vectors_and_collector():
    assert encode(1, "12345678") == "18123456782D"
    assert encode(3, "00000000") == "38000000000B"
    collector = Collector()
    raw = encode(2, "12345678200")
    result = None
    for i, character in enumerate(raw):
        result = collector.digit(character, i * 0.2)
    assert result == raw and decode(result)["kind"] == 2
    with pytest.raises(ValueError):
        decode(raw[:-1] + "0")
    with pytest.raises(ValueError):
        decode(encode(1, "ABCD*#01"))


def test_p100_durable_and_duplicate_alarm(client, db, dataset):
    result = p100(client)
    assert result.status_code == 200 and result.json()["ack"]
    incident_id = result.json()["incident_id"]
    assert db.get(m.Incident, incident_id) is not None
    assert p100(client).json()["duplicate"]
    assert p100(client, identity="call-2").json()["incident_id"] == incident_id
    assert db.scalar(select(func.count()).select_from(m.Incident)) == 1


def test_mismatched_p100_identity_not_acknowledged(client, dataset):
    result = p100(client, lift="87654321").json()
    assert result["ack"] is False
    assert result["incident_id"]


def test_p100_bad_checksum_not_acknowledged(client, dataset):
    assert (
        client.post(
            "/internal/p100",
            headers=internal(),
            json={"call_id": "bad", "endpoint": "device-a", "telegram": "181234567820"},
        ).status_code
        == 422
    )


def test_heartbeat_does_not_replace_check_call(client, db, dataset, sample):
    device = dataset["da"]
    device.check_due_at = now() - timedelta(hours=2)
    db.commit()
    maintenance(db)
    assert db.scalar(select(m.Incident).where(m.Incident.category == "check_overdue"))
    client.post("/api/v1/ingest/telemetry", json=sample, headers={"Authorization": "Bearer " + dataset["tokens"][0]})
    assert device.last_check is None
    result = p100(client, kind=3)
    assert result.json()["kind"] == "check" and device.last_check
    assert db.scalar(select(m.Incident).where(m.Incident.category == "check_overdue")).status == "closed"


def test_call_end_does_not_close_incident(client, db, dataset):
    result = p100(client).json()
    client.post(
        "/internal/calls", headers=internal(), json={"call_id": "call-1", "endpoint": "device-a", "state": "ended"}
    )
    assert db.get(m.Incident, result["incident_id"]).status == "new"


def test_rescue_required_and_assignment_exclusive(client, dataset, monkeypatch):
    import elena.api as api
    async def hangup(payload):
        assert payload['action']=='hangup'
        return {'accepted':True}
    monkeypatch.setattr(api,'protocol_control',hangup)
    identity = p100(client).json()["incident_id"]
    path = f"/api/v1/incidents/{identity}/status"
    assert client.post(path, headers=headers(), json={"status": "closed", "reason": "x"}).status_code == 409
    assert client.post(path, headers=headers("dispatcher"), json={"status": "assigned"}).status_code == 200
    assert client.post(path, headers=headers("reader"), json={"status": "speaking"}).status_code == 403
    assert client.post(path, headers=headers(), json={"status": "rescued"}).status_code == 422
    assert (
        client.post(path, headers=headers(), json={"status": "rescued", "reason": "Vor Ort bestätigt"}).status_code
        == 200
    )
    assert (
        client.post(path, headers=headers(), json={"status": "closed", "reason": "Einsatz beendet"}).status_code == 409
    )


def test_commands_are_whitelisted_and_authenticated(client, dataset):
    path = f"/api/v1/devices/{dataset['da'].id}/commands"
    assert client.post(path, headers=headers("reader"), json={"kind": "status"}).status_code == 403
    assert (
        client.post(path, headers=headers(), json={"kind": "configure", "parameters": {"outputs": 255}}).status_code
        == 422
    )
    assert (
        client.post(path, headers=headers(), json={"kind": "configure", "parameters": {"tone_ms": 61}}).status_code
        == 422
    )
    assert (
        client.post(
            path, headers=headers(), json={"kind": "configure", "parameters": {"aec_enabled": "yes"}}
        ).status_code
        == 422
    )
    assert (
        client.post(
            path, headers=headers(), json={"kind": "configure", "parameters": {"speaker_gain": 0.2}}
        ).status_code
        == 201
    )


def test_command_confirmation_scoped_and_idempotent(client, dataset):
    command = client.post(
        f"/api/v1/devices/{dataset['da'].id}/commands", headers=headers(), json={"kind": "status"}
    ).json()
    payload = {"command_id": command["id"], "status": "applied", "detail": "OK"}
    assert (
        client.post(
            "/api/v1/ingest/command-result", json=payload, headers={"Authorization": "Bearer " + dataset["tokens"][1]}
        ).status_code
        == 404
    )
    auth = {"Authorization": "Bearer " + dataset["tokens"][0]}
    assert client.post("/api/v1/ingest/command-result", json=payload, headers=auth).status_code == 200
    assert client.post("/api/v1/ingest/command-result", json=payload, headers=auth).json()["duplicate"]
    payload["status"] = "rejected"
    assert client.post("/api/v1/ingest/command-result", json=payload, headers=auth).status_code == 409


def test_csv_import_atomic_and_repeatable(client, dataset):
    csv = f"uptime_ms,utc_epoch,seq,state,floor,trips,load_pct\n1000,{int(now().timestamp())},1,Idle,0,1,45\n2000,{int(now().timestamp()) + 1},1,Open,1,2,55\n"
    path = f"/api/v1/devices/{dataset['da'].id}/import/csv?boot_id=csv-run-1"
    first = client.post(path, headers=headers(), files={"file": ("sim.csv", csv)}).json()
    assert first["accepted"] == 2
    assert client.post(path, headers=headers(), files={"file": ("sim.csv", csv)}).json()["duplicates"] == 2
    assert client.post(path, headers=headers(), files={"file": ("bad.csv", csv + "invalid\n")}).status_code == 422


def test_out_of_order_rollups_are_recomputed(db, dataset):
    start = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    for seq in (0, 3, 1, 2):
        ingest(
            db,
            dataset["da"],
            TelemetryInput(
                event_id=uuid4(),
                boot_id="ordered",
                sequence=seq,
                measured_at=start + timedelta(minutes=seq),
                source="simulator",
                quality="simulated",
                metrics={"trips": seq, "floor": seq, "load_pct": 50, "speed_mm_s": 1000},
            ),
        )
        db.commit()
        process_dirty(db)
    result = report(db, [dataset["aa"].id], start, start + timedelta(hours=1))
    assert result["trips"] == 3 and result["samples"] == 4
    assert result["floor_arrivals"] == {"1": 1, "2": 1, "3": 1}
    assert result["quality"]["simulated"] == 4
    assert result["assets"][0]["observed_seconds"] == 180


def test_counter_wrap_and_reboot_do_not_add_phantom_trips(db, dataset):
    start = now() - timedelta(hours=1)
    for seq, trips, boot in [(1, 65535, "old"), (2, 0, "old"), (3, 100, "new"), (4, 101, "new")]:
        ingest(
            db,
            dataset["da"],
            TelemetryInput(
                event_id=uuid4(),
                boot_id=boot,
                sequence=seq,
                measured_at=start + timedelta(seconds=seq * 60),
                source="simulator",
                quality="simulated",
                metrics={"trips": trips, "counter_bits": 16},
            ),
        )
    db.commit()
    process_dirty(db)
    assert sum(x.trips for x in db.scalars(select(m.Aggregate))) == 2


def test_report_scope_and_csv_formula_protection(client, db, dataset):
    dataset["aa"].name = "=HYPERLINK(1)"
    db.commit()
    report = client.get("/api/v1/analytics", headers=headers("reader")).json()
    assert [a["asset_id"] for a in report["assets"]] == [dataset["aa"].id]
    csv = client.get("/api/v1/analytics/export.csv", headers=headers("reader"))
    assert "'=HYPERLINK" in csv.text and "Aufzug B" not in csv.text
    assert "VERTRAULICH" not in csv.text
    pdf = client.get("/api/v1/analytics/export.pdf", headers=headers("reader"))
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_retention_preserves_open_incidents(db, dataset):
    old = now() - timedelta(days=400)
    db.add(m.Incident(asset_id=dataset["aa"].id, title="Open old", created_at=old, status="new"))
    db.add(m.Incident(asset_id=dataset["aa"].id, title="Closed old", created_at=old, status="closed", closed_at=old))
    db.commit()
    retention(db)
    # Source-history collection is held until the independent archive and its
    # references have passed the retention release, including closed legacy cases.
    assert {x.title for x in db.scalars(select(m.Incident))} == {"Open old", "Closed old"}


def test_expired_membership_rejected(client, db, dataset):
    db.add(m.Membership(subject="expired", role="operator_admin", expires_at=now() - timedelta(seconds=1)))
    db.commit()
    assert client.get("/api/v1/me", headers=headers("expired")).status_code == 403


def test_websocket_tickets_one_use_and_scoped(client, dataset):
    ticket = client.post("/api/v1/events/ticket", headers=headers("reader")).json()["ticket"]
    with client.websocket_connect("/api/v1/events?ticket=" + ticket, headers={"origin": settings().public_url}) as ws:
        data = ws.receive_json()
        assert [x["id"] for x in data["devices"]] == [dataset["da"].id]
        assert "incidents" not in data
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/v1/events?ticket=" + ticket, headers={"origin": settings().public_url}):
            pass


def test_websocket_wrong_origin_rejected(client, dataset):
    ticket = client.post("/api/v1/events/ticket", headers=headers()).json()["ticket"]
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/api/v1/events?ticket=" + ticket, headers={"origin": "https://attacker.invalid"}
        ):
            pass


def test_production_cannot_enable_development_auth():
    from elena.settings import Settings

    with pytest.raises(ValueError):
        Settings(environment="production", dev_password="unsafe")
