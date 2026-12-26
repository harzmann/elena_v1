"""Copyright (c) 2026 Jörg Harzmann. Retention safety, exact evidence, historical access and work order acceptance."""

from datetime import timedelta
from uuid import uuid4
import json
import pytest
from sqlalchemy import select, delete, func
from elena import models as m
from elena.db import now
from elena.analytics import rollup, retention
from elena.long_term import get_hour, verify_hour, queue_backfill
from elena.archive_store import ensure_case, verify_journal, canonical, digest, telemetry_value
from elena.case_archive import (
    sync_source,
    request_window,
    capture_window,
    read_window,
    invalidate_windows,
    process_sources,
    signal,
)
from elena.archive_retention import purge_verified_raw, readiness
from elena.settings import settings
from .conftest import headers


def series(db, device, start, values=(0, 1, 2), faults=None, quality=None, step=60):
    rows = []
    for i, value in enumerate(values):
        row = m.Telemetry(
            device_id=device.id,
            event_id=str(uuid4()),
            boot_id="archive-fixture",
            sequence=i,
            measured_at=start + timedelta(seconds=i * step, microseconds=123),
            effective_at=start + timedelta(seconds=i * step),
            received_at=start + timedelta(seconds=i * step, microseconds=456),
            source="simulator",
            quality=quality or ["simulated"],
            payload={
                "trips": value,
                "floor": i,
                "load_pct": 25 + i * 25,
                "fault": faults[i] if faults else 0,
                "firmware": "test-1",
                "_v2": {"points": {"load_pct": {"status": "valid", "method": "bus", "age_ms": 17 + i}}},
            },
            digest=str(i) * 64,
        )
        db.add(row)
        rows.append(row)
    db.commit()
    return rows


def fixture_hour(db, dataset, days=2, faults=None):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=days)
    rows = series(db, dataset["da"], at, faults=faults)
    rollup(db, dataset["da"].id, at)
    db.commit()
    return at, rows, get_hour(db, dataset["da"].id, at)


def test_exact_counter_facts_quality_weights_and_idempotence(db, dataset):
    at, rows, hour = fixture_hour(db, dataset)
    facts = verify_hour(hour)
    assert sum(item["delta"] for item in facts["facts"] if item["kind"] == "counter_interval" and item["valid"]) == 2
    assert hour.summary["aggregate"]["floor_arrivals"] == {"1": 1, "2": 1}
    assert hour.summary["point_quality"]["load_pct"] == {"valid": 3}
    assert hour.summary["weighted_load_sum"] == 4500 and hour.summary["load_observed_seconds"] == 120
    assert hour.summary["simulation"] is True
    identity, revision = hour.id, hour.revision
    rollup(db, dataset["da"].id, at)
    db.commit()
    assert hour.id == identity and hour.revision == revision
    hour.facts = hour.facts[:-1] + b"x"
    with pytest.raises(ValueError):
        verify_hour(hour)


def test_sealed_hour_cannot_be_rebuilt_from_partial_raw(db, dataset):
    at, rows, hour = fixture_hour(db, dataset)
    hour.raw_retired_at = now()
    db.delete(rows[0])
    db.commit()
    original = hour.summary_hash
    rollup(db, dataset["da"].id, at)
    db.commit()
    assert hour.summary_hash == original and hour.needs_review and not hour.verified
    aggregate = db.scalar(select(m.Aggregate))
    assert aggregate.trips == 2 and aggregate.samples == 3 and aggregate.quality_counts["archive_review"] == 1


@pytest.mark.parametrize("raw_days,enabled", [(3, False), (30, True)])
def test_short_retention_cannot_be_enabled_by_setting(db, dataset, monkeypatch, raw_days, enabled):
    _, rows, _ = fixture_hour(db, dataset, days=40)
    monkeypatch.setattr(settings(), "raw_days", raw_days)
    monkeypatch.setattr(settings(), "archive_72h_enabled", enabled)
    assert purge_verified_raw(db) is False
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 3
    assert readiness(db)["ready_for_72h"] is False


def test_first_stage_holds_raw_identities_even_after_normal_ttl(db, dataset):
    fixture_hour(db, dataset, days=40)
    assert purge_verified_raw(db) is False
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 3
    assert readiness(db)["raw_retirement_active"] is False


def test_normal_retention_requires_verified_hour_and_no_pending_evidence(db, dataset, monkeypatch):
    import elena.archive_retention as storage

    monkeypatch.setattr(storage, "raw_retirement_released", lambda: True)
    at, rows, hour = fixture_hour(db, dataset, days=40)
    case = ensure_case(db, "alarm", "fixture", "held", "held", at, dataset["aa"].id, dataset["da"].id)
    window = request_window(db, case, "trigger", at, at + timedelta(minutes=3))
    db.commit()
    assert not purge_verified_raw(db)
    capture_window(db, window)
    db.commit()
    assert purge_verified_raw(db)
    db.commit()
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0
    assert verify_hour(hour)["facts"] and len(list(read_window(db, window))) == 3


def test_missing_hour_or_corrupt_facts_holds_old_raw(db, dataset, monkeypatch):
    import elena.archive_retention as storage

    monkeypatch.setattr(storage, "raw_retirement_released", lambda: True)
    at, rows, hour = fixture_hour(db, dataset, days=40)
    hour.summary = {**hour.summary, "tamper": 1}
    db.commit()
    assert not purge_verified_raw(db)
    db.delete(hour)
    db.commit()
    assert not purge_verified_raw(db)
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 3


def test_exact_window_export_deduplicates_and_detects_damage(client, db, dataset):
    at, rows, hour = fixture_hour(db, dataset)
    case = ensure_case(db, "alarm", "fixture", "exact", "Exact", at, dataset["aa"].id, dataset["da"].id)
    window = request_window(db, case, "trigger", at, at + timedelta(minutes=3))
    db.commit()
    expected = [telemetry_value(row) for row in rows]
    assert capture_window(db, window)
    db.commit()
    assert list(read_window(db, window)) == expected
    blobs = db.scalar(select(func.count()).select_from(m.ArchiveBlob))
    capture_window(db, window)
    db.commit()
    assert db.scalar(select(func.count()).select_from(m.ArchiveBlob)) == blobs
    response = client.get("/api/v1/archive/windows/" + window.id + "/download", headers=headers())
    assert response.status_code == 200
    assert [json.loads(line) for line in response.text.splitlines()][1:] == expected
    blob = db.get(m.ArchiveBlob, window.manifest[0]["blob"])
    blob.data = b"damaged"
    db.commit()
    assert client.get("/api/v1/archive/windows/" + window.id + "/download", headers=headers()).status_code == 409


def test_late_row_invalidates_verified_window(db, dataset):
    at, _, _ = fixture_hour(db, dataset)
    case = ensure_case(db, "fault", "fixture", "late", "Late", at, dataset["aa"].id, dataset["da"].id)
    window = request_window(db, case, "trigger", at, at + timedelta(minutes=3))
    db.commit()
    capture_window(db, window)
    db.commit()
    generation = window.source_revision
    invalidate_windows(db, dataset["da"].id, at + timedelta(seconds=30))
    db.commit()
    db.refresh(window)
    assert not window.verified and window.source_revision == generation + 1
    with pytest.raises(ValueError):
        list(read_window(db, window))


def test_fault_recovery_unknown_start_and_missing_data(db, dataset):
    at, rows, _ = fixture_hour(db, dataset, faults=[0, 5, 0])
    case = db.scalar(select(m.ArchiveCase).where(m.ArchiveCase.source_kind == "telemetry_fault"))
    assert case.status == "resolved" and case.closed_at == rows[-1].effective_at
    assert case.snapshot["fault"]["onset_known"] is True
    verify_journal(db, case)
    db.delete(rows[-1])
    db.commit()
    rollup(db, dataset["da"].id, at)
    db.commit()
    assert case.status == "open" and case.closed_at is None
    assert case.event_count >= 2


def test_first_fault_without_prior_normal_has_unknown_onset(db, dataset):
    at, rows, _ = fixture_hour(db, dataset, faults=[5, 5, 5])
    case = db.scalar(select(m.ArchiveCase))
    assert case.status == "open" and case.snapshot["fault"]["onset_known"] is False
    assert db.scalar(select(func.count()).select_from(m.ArchiveCase)) == 1


def test_source_archive_survives_original_deletion_with_note_action_links(db, dataset):
    at = now() - timedelta(days=2)
    source = m.Incident(
        asset_id=dataset["aa"].id,
        device_id=dataset["da"].id,
        title="Notruf",
        created_at=at,
        status="false_alarm",
        closed_at=at + timedelta(minutes=4),
        resolution="Test",
    )
    db.add(source)
    db.flush()
    note = m.Note(incident_id=source.id, author="operator", text="Testnotruf", created_at=source.closed_at)
    db.add(note)
    db.flush()
    db.add(
        m.Audit(
            subject="operator",
            action="incident.false_alarm",
            target=source.id,
            asset_id=source.asset_id,
            customer_id=dataset["a"].id,
            detail={"note_id": note.id},
            created_at=source.closed_at,
        )
    )
    signal(db, "incident", source.id, "incident.created", {"category": "alarm"}, at=at)
    db.commit()
    sync_source(db, "incident", source.id)
    db.commit()
    case = db.scalar(select(m.ArchiveCase))
    count = case.event_count
    sync_source(db, "incident", source.id)
    db.commit()
    assert case.event_count == count
    event = db.scalar(select(m.ArchiveJournal).where(m.ArchiveJournal.action == "incident.false_alarm"))
    assert event.detail["note"]["text"] == "Testnotruf"
    db.delete(source)
    db.commit()
    assert verify_journal(db, case) and case.snapshot["source"]["resolution"] == "Test"
    case.snapshot = {**case.snapshot, "tamper": True}
    case.snapshot_hash = digest(case.snapshot)
    with pytest.raises(ValueError):
        verify_journal(db, case)


def test_archived_customer_is_pinned_and_source_reassignment_stops_projection(client, db, dataset):
    source = m.Incident(asset_id=dataset["aa"].id, device_id=dataset["da"].id, title="Owned A")
    db.add(source)
    db.commit()
    sync_source(db, "incident", source.id)
    db.commit()
    case = db.scalar(select(m.ArchiveCase))
    checksum = case.snapshot_hash
    dataset["aa"].customer_id = dataset["b"].id
    source.resolution = "SECRET NEW OWNER"
    db.commit()
    sync_source(db, "incident", source.id)
    db.commit()
    assert case.snapshot_hash == checksum and "SECRET NEW OWNER" not in canonical(case.snapshot).decode()
    db.add(m.Membership(subject="technician-b", role="technician", customer_id=dataset["b"].id))
    db.commit()
    assert client.get("/api/v1/archive/cases/" + case.id, headers=headers("technician-b")).status_code == 404
    assert client.get("/api/v1/archive/cases/" + case.id, headers=headers("customer-admin")).status_code == 403


def test_work_order_checklist_revision_documents_and_scopes(client, db, dataset):
    body = {
        "asset_id": dataset["aa"].id,
        "device_id": dataset["da"].id,
        "kind": "inspection",
        "title": "Jahresprüfung",
        "checklist": [{"id": "one", "text": "Notruf prüfen"}],
    }
    row = client.post("/api/v1/archive/cases", headers=headers(), json=body)
    assert row.status_code == 201, row.text
    case = row.json()
    path = "/api/v1/archive/cases/" + case["id"]
    update = {"revision": case["revision"], "status": "closed", "reason": "Prüfung", "checklist": body["checklist"]}
    assert client.patch(path, headers=headers(), json=update).status_code == 422
    update["checklist"][0]["result"] = "fail"
    assert client.patch(path, headers=headers(), json=update).status_code == 422
    update["checklist"][0]["note"] = "Taster defekt"
    result = client.patch(path, headers=headers(), json=update)
    assert result.status_code == 200, result.text
    assert client.patch(path, headers=headers(), json=update).status_code == 409
    assert client.post(path + "/notes", headers=headers(), json={"text": "Ergänzung nach Abschluss"}).status_code == 200
    doc = client.post(path + "/documents", headers=headers(), files={"file": ("Befund.txt", b"Befund", "text/plain")})
    assert doc.status_code == 201, doc.text
    assert client.get("/api/v1/archive/documents/" + doc.json()["id"], headers=headers()).content == b"Befund"
    assert client.get(path, headers=headers("reader")).status_code == 403
    assert client.get(path, headers=headers("sales")).status_code == 403
    detail = client.get(path, headers=headers()).json()
    assert detail["integrity_verified"] and detail["snapshot"]["work"]["checklist"][0]["note"] == "Taster defekt"


def test_backfill_progresses_past_hours_without_raw(db, dataset):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=5)
    for i in range(12):
        db.add(
            m.Aggregate(
                device_id=dataset["da"].id, bucket=at + timedelta(hours=i), counter_seconds=0, counter_invalid=0
            )
        )
    db.commit()
    queue_backfill(db)
    db.commit()
    queue_backfill(db)
    db.commit()
    assert db.scalar(select(func.count()).select_from(m.LongTermHour)) == 12
    assert db.scalar(select(func.count()).select_from(m.LongTermHour).where(m.LongTermHour.verified)) == 0


def test_year_reports_keep_stats_after_raw_retirement(client, db, dataset, monkeypatch):
    import elena.archive_retention as storage

    monkeypatch.setattr(storage, "raw_retirement_released", lambda: True)
    at, _, hour = fixture_hour(db, dataset, days=40)
    assert purge_verified_raw(db)
    db.commit()
    response = client.get("/api/v1/sales/insights?unit=year&customer_id=" + dataset["a"].id, headers=headers("sales"))
    assert response.status_code == 200, response.text
    data = response.json()
    asset = data["assets"][0]
    assert data["window"]["days"] == 365 and asset["current"]["trips"] == 2
    assert asset["current"]["long_term"]["verified_hours"] == 1 and asset["simulation"]
    assert not asset["comparison"]["available"] and "coverage" in asset["current"]["reasons"]
    db.execute(delete(m.Aggregate))
    db.commit()
    data = client.get(
        "/api/v1/sales/insights?unit=year&customer_id=" + dataset["a"].id, headers=headers("sales")
    ).json()
    assert data["assets"][0]["current"]["trips"] == 2
    result = client.post(
        "/api/v1/sales/reports",
        headers=headers("sales"),
        json={"customer_id": dataset["a"].id, "unit": "year", "language": "en"},
    )
    assert result.status_code == 201, result.text
    identity = result.json()["id"]
    assert (
        "Data originates from a simulation"
        in client.get("/api/v1/sales/reports/" + identity + "/export.csv", headers=headers("sales")).text
    )
    assert client.get("/api/v1/sales/reports/" + identity + "/export.pdf", headers=headers("sales")).content.startswith(
        b"%PDF"
    )


def test_window_generation_race_cannot_publish_stale_capture(db, dataset, monkeypatch):
    from elena import case_archive as module

    at, _, _ = fixture_hour(db, dataset)
    case = ensure_case(db, "fault", "fixture", "race", "Race", at, dataset["aa"].id, dataset["da"].id)
    window = request_window(db, case, "trigger", at, at + timedelta(minutes=3))
    db.commit()
    original = module.pack
    called = False

    def concurrent(value):
        nonlocal called
        if not called:
            called = True
            invalidate_windows(db, dataset["da"].id, at)
        return original(value)

    monkeypatch.setattr(module, "pack", concurrent)
    with pytest.raises(module.CaptureChanged):
        with db.begin_nested():
            capture_window(db, window)
    db.refresh(window)
    assert not window.verified and not window.manifest
    assert db.scalar(select(func.count()).select_from(m.ArchiveBlob)) == 0


def test_control_attempt_archives_deadline_invalid_telegram_and_state_changes(client, db, dataset):
    from .test_pilot import p100, internal
    from elena.protocol.p100 import encode

    device = dataset["da"]
    due = device.check_due_at
    result = p100(client, kind=3, identity="archive-check")
    assert result.status_code == 200
    # Retain exact receipt/deadline even if the worker has not run yet.
    sync_source(db, "call", "archive-check")
    db.commit()
    case = db.scalar(select(m.ArchiveCase).where(m.ArchiveCase.source_id == "archive-check"))
    event = db.scalar(
        select(m.ArchiveJournal).where(
            m.ArchiveJournal.case_id == case.id, m.ArchiveJournal.action == "control.received"
        )
    )
    assert event.detail["expected_due"] == due.isoformat() and event.detail["valid_control"]
    bad = encode(3, device.p100_id)
    bad = bad[:-2] + ("0" if bad[-2] != "0" else "1") + bad[-1]
    result = client.post(
        "/internal/p100", headers=internal(), json={"call_id": "bad-archive", "endpoint": "device-a", "telegram": bad}
    )
    assert result.status_code == 422
    sync_source(db, "call", "bad-archive")
    db.commit()
    case = db.scalar(select(m.ArchiveCase).where(m.ArchiveCase.source_id == "bad-archive"))
    assert case.kind == "call"
    assert db.scalar(
        select(m.ArchiveJournal).where(m.ArchiveJournal.case_id == case.id, m.ArchiveJournal.action == "p100.invalid")
    )
    verify_journal(db, case)


def test_pending_sources_are_processed_without_silent_errors(db, dataset):
    source = m.Incident(asset_id=dataset["aa"].id, device_id=dataset["da"].id, title="Background")
    db.add(source)
    db.flush()
    signal(db, "incident", source.id, "incident.created", {"category": "alarm"})
    db.commit()
    assert process_sources(db) == 1
    assert db.scalar(select(m.ArchiveCase).where(m.ArchiveCase.source_id == source.id))
    assert not db.scalar(select(m.ArchiveSourceDirty).where(m.ArchiveSourceDirty.error != ""))
