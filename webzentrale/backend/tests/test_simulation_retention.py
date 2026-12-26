"""Copyright (c) 2026 Jörg Harzmann. Fresh simulation epochs and evidence-safe automatic 72-hour expiry."""

from datetime import timedelta
from uuid import uuid4
import pytest
from fastapi import HTTPException
from sqlalchemy import select, delete, func
from elena import models as m
from elena.db import now
from elena.services import ingest
from elena.settings import settings
from elena.schemas import TelemetryInput
from elena.analytics import rollup
from elena.measurement_store import compact_once
from elena.measurement_reader import boundary
from elena.archive_retention import purge_verified_raw, readiness
from elena.archive_store import ensure_case, verify_journal
from elena.case_archive import request_window, capture_window, read_window
from elena.simulation_run import reset_all_movements
from elena.block_retention import purge_blocks


def series(db, device, at, first=0):
    messages = []
    for i in range(4):
        value = TelemetryInput(
            event_id=uuid4(),
            boot_id="daily-profile",
            sequence=first + i,
            measured_at=at + timedelta(seconds=i * 60),
            source="simulator",
            quality="simulated",
            metrics={"trips": first + i, "floor": i % 3, "load_pct": 25, "fault": 0},
        )
        ingest(db, device, value, received=at + timedelta(seconds=i * 60 + 1))
        messages.append(value)
    db.commit()
    rollup(db, device.id, at)
    db.execute(delete(m.DirtyBucket))
    db.commit()
    return messages


def enable(monkeypatch):
    for key, value in dict(raw_days=3, identity_days=3, ingest_max_age_days=3, archive_72h_enabled=True).items():
        monkeypatch.setattr(settings(), key, value)


def test_72h_expiry_preserves_hour_and_complete_case_and_holds_pending_window(db, dataset, monkeypatch):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    series(db, dataset["da"], at)
    compact_once(db, force=True)
    hour = db.scalar(select(m.LongTermHour))
    checksum = hour.summary_hash
    case = ensure_case(db, "alarm", "fixture", "case", "Case", at, dataset["aa"].id, dataset["da"].id)
    window = request_window(db, case, "trigger", at, at + timedelta(minutes=4))
    db.commit()
    enable(monkeypatch)
    assert readiness(db)["ready_for_72h"]
    assert not purge_verified_raw(db)
    assert hour.raw_retired_at is None
    assert db.scalar(select(func.count()).select_from(m.MeasurementBlock)) == 1
    capture_window(db, window)
    db.commit()
    assert purge_verified_raw(db)
    db.commit()
    for model in (m.Telemetry, m.MeasurementBlock, m.MeasurementReceipt):
        assert db.scalar(select(func.count()).select_from(model)) == 0
    assert hour.summary_hash == checksum and hour.raw_retired_at is not None
    assert len(list(read_window(db, window))) == 4
    verify_journal(db, case)


@pytest.mark.parametrize("damage", ["hour", "block", "receipt", "unindexed"])
def test_72h_never_discards_unproved_or_corrupt_data(db, dataset, monkeypatch, damage):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    series(db, dataset["da"], at)
    if damage != "unindexed":
        compact_once(db, force=True)
    if damage == "hour":
        db.scalar(select(m.LongTermHour)).facts = b"damaged"
    if damage == "block":
        db.scalar(select(m.MeasurementBlock)).data = b"damaged"
    if damage == "receipt":
        db.scalar(select(m.MeasurementReceipt)).data = b"damaged"
    db.commit()
    enable(monkeypatch)
    assert not purge_verified_raw(db)
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 4


def test_boundary_survives_expiry_across_consecutive_hours(db, dataset, monkeypatch):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    series(db, dataset["da"], at)
    compact_once(db, force=True)
    series(db, dataset["da"], at + timedelta(hours=1), first=4)
    compact_once(db, force=True)
    enable(monkeypatch)
    purge_blocks(db, limit=1)
    previous = boundary(db, dataset["da"].id, at + timedelta(hours=1))
    assert previous.sequence == 3
    assert purge_blocks(db, limit=1)
    assert db.scalar(select(func.count()).select_from(m.MeasurementBlock)) == 0


def test_reset_preserves_master_data_cases_and_excludes_buffered_previous_run(db, dataset):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=1)
    messages = series(db, dataset["da"], at)
    compact_once(db, force=True)
    case = ensure_case(db, "alarm", "fixture", "keep-case", "Keep", at, dataset["aa"].id, dataset["da"].id)
    db.commit()
    credential = dataset["da"].credential_hash
    result = reset_all_movements(db)
    assert result["removed"]["telemetry"] == 4 and result["removed"]["measurement_blocks"] == 1
    assert dataset["da"].credential_hash == credential and db.get(m.ArchiveCase, case.id)
    assert db.scalar(select(func.count()).select_from(m.LongTermHour)) == 0
    assert not dataset["da"].latest
    for old in (
        messages[0],
        messages[0].model_copy(update={"measured_at": now()}),
        messages[0].model_copy(update={"measured_at": None}),
    ):
        response = ingest(db, dataset["da"], old)
        assert response["accepted"] and response["excluded"]
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0
    fresh = messages[0].model_copy(update={"event_id": uuid4(), "sequence": 100, "measured_at": now()})
    assert not ingest(db, dataset["da"], fresh).get("excluded")
    db.commit()
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 1
    assert dataset["da"].latest and db.get(m.ArchiveCase, case.id)


def test_released_retention_does_not_ack_missing_recent_raw_block(db, dataset, monkeypatch):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=1)
    messages = series(db, dataset["da"], at)
    compact_once(db, force=True)
    db.execute(delete(m.Telemetry))
    db.execute(delete(m.MeasurementBlock))
    db.commit()
    enable(monkeypatch)
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], messages[0])
    assert error.value.status_code == 503


def test_documented_sequence_gap_does_not_hold_expiry(db, dataset, monkeypatch):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    messages = series(db, dataset["da"], at)
    extra = messages[-1].model_copy(
        update={"event_id": uuid4(), "sequence": 10, "measured_at": at + timedelta(minutes=5)}
    )
    assert "sequence_gap" in ingest(db, dataset["da"], extra, received=at + timedelta(minutes=5, seconds=1))["quality"]
    db.commit()
    rollup(db, dataset["da"].id, at)
    db.execute(delete(m.DirtyBucket))
    db.commit()
    compact_once(db, force=True)
    enable(monkeypatch)
    assert purge_verified_raw(db)
    assert db.scalar(select(m.LongTermHour)).verified


def test_raw_expiry_counts_from_receipt_not_measurement(db, dataset, monkeypatch):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    series(db, dataset["da"], at)
    for row in db.scalars(select(m.Telemetry)):
        row.received_at += timedelta(days=2)
    db.commit()
    compact_once(db, force=True)
    enable(monkeypatch)
    assert purge_verified_raw(db)
    assert db.scalar(select(func.count()).select_from(m.MeasurementBlock)) == 1


def test_expired_retry_is_rejected_without_endless_temporary_error(db, dataset, monkeypatch):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    messages = series(db, dataset["da"], at)
    compact_once(db, force=True)
    enable(monkeypatch)
    assert purge_verified_raw(db)
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], messages[0])
    assert error.value.status_code == 422


def test_batch_explicitly_reports_excluded_old_run_messages(client, db, dataset):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=1)
    messages = series(db, dataset["da"], at)
    reset_all_movements(db)
    fresh = messages[0].model_copy(update={"event_id": uuid4(), "sequence": 100, "measured_at": now()})
    response = client.post(
        "/api/v1/ingest/telemetry/batch",
        json={"samples": [messages[0].model_dump(mode="json"), fresh.model_dump(mode="json")]},
        headers={"Authorization": "Bearer " + dataset["tokens"][0], "X-ELENA-Device-Id": dataset["da"].id},
    )
    assert response.status_code == 200, response.text
    assert response.json()["excluded_previous_run"] == 1 and response.json()["duplicates"] == 0
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 1


@pytest.mark.parametrize("tamper", [False, True])
def test_documented_empty_case_window_is_final_and_tampering_holds_raw(db, dataset, monkeypatch, tamper):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    series(db, dataset["da"], at)
    compact_once(db, force=True)
    case = ensure_case(db, "alarm", "fixture", "gap-case", "Gap", at, dataset["aa"].id, dataset["da"].id)
    window = request_window(db, case, "trigger", at + timedelta(minutes=20), at + timedelta(minutes=23))
    db.commit()
    capture_window(db, window)
    db.commit()
    assert window.status == "unavailable" and window.records == 0
    if tamper:
        window.coverage = {**window.coverage, "scope": "invented"}
        db.commit()
    enable(monkeypatch)
    assert purge_verified_raw(db) is (not tamper)
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == (4 if tamper else 0)
    assert db.get(m.ArchiveWindow, window.id).status == "unavailable"


def test_request_started_before_epoch_cannot_cross_reset(db, dataset):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=1)
    messages = series(db, dataset["da"], at)
    before = now()
    reset_all_movements(db)
    sample = messages[0].model_copy(
        update={"event_id": uuid4(), "boot_id": "unseen", "sequence": 500, "measured_at": now()}
    )
    assert ingest(db, dataset["da"], sample, received=before)["excluded"]
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0
