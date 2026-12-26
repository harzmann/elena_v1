"""Copyright (c) 2026 Jörg Harzmann. Live index handoff, replay safety, atomicity and source equivalence."""

from datetime import timedelta
import hashlib
import random
from uuid import uuid4
import pytest
from fastapi import HTTPException
from sqlalchemy import select, delete, func
from elena import models as m
from elena.db import now
from elena.services import ingest
from elena.schemas import TelemetryInput
from elena.settings import settings
from elena.measurement_store import (
    compact_once,
    scan_legacy,
    receipt_rows,
    read_block,
    prepare,
    publish,
    add_range,
    find_receipt,
)
from elena.measurement_reader import interval, boundary
from elena.archive_store import canonical, telemetry_value, ensure_case, verify_journal
from elena.case_archive import request_window, capture_window, read_window
from elena.analytics import rollup
from elena.long_term import get_hour
from elena.archive_retention import readiness, purge_verified_raw
from .conftest import headers


def examples(db, device, count=4):
    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(days=2)
    events = []
    for i in range(count):
        data = TelemetryInput(
            event_id=uuid4(),
            boot_id="index-fixture",
            sequence=i,
            measured_at=at + timedelta(seconds=i * 60, microseconds=123),
            source="simulator",
            quality="simulated",
            metrics={"trips": i, "floor": i % 3, "load_pct": 25.25, "fault": 5 if i == 1 else 0},
        )
        ingest(db, device, data, received=at + timedelta(seconds=i * 60, microseconds=456))
        events.append(data)
    db.commit()
    return at, events


def compact(db, monkeypatch):
    monkeypatch.setattr(settings(), "measurement_hot_compaction_enabled", True)
    return compact_once(db, force=True, remove_hot=True)


def test_exact_replay_after_hot_rows_are_transferred_and_cross_key_conflicts(client, db, dataset, monkeypatch):
    at, events = examples(db, dataset["da"])
    assert compact(db, monkeypatch) == 4
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0
    headers_device = {"Authorization": "Bearer " + dataset["tokens"][0]}
    response = client.post("/api/v1/ingest/telemetry", headers=headers_device, json=events[1].model_dump(mode="json"))
    assert response.status_code == 200 and response.json()["duplicate"] is True
    assert db.scalar(select(func.count()).select_from(m.MeasurementReceipt)) == 1
    for value in [
        events[1].model_copy(update={"event_id": uuid4()}),
        events[1].model_copy(update={"boot_id": "different", "sequence": 500}),
        events[1].model_copy(update={"metrics": events[1].metrics.model_copy(update={"load_pct": 90})}),
    ]:
        response = client.post("/api/v1/ingest/telemetry", headers=headers_device, json=value.model_dump(mode="json"))
        assert response.status_code == 409, response.text
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0


def test_block_reads_rollup_and_fault_evidence_match_before_and_after_transfer(db, dataset, monkeypatch):
    at, _ = examples(db, dataset["da"])
    device = dataset["da"].id
    expected = [telemetry_value(row) for row in interval(db, device, at, at + timedelta(hours=1))]
    rollup(db, device, at)
    db.commit()
    hour = get_hour(db, device, at)
    summary = hour.summary_hash
    source = hour.source_hash
    assert compact(db, monkeypatch) == 4
    actual = [telemetry_value(row) for row in interval(db, device, at, at + timedelta(hours=1))]
    assert actual == expected
    rollup(db, device, at)
    db.commit()
    assert hour.summary_hash == summary and hour.source_hash == source
    assert boundary(db, device, at + timedelta(minutes=2)).sequence == 1
    assert boundary(db, device, at + timedelta(minutes=2), following=True).sequence == 2
    case = ensure_case(db, "alarm", "fixture", "index", "Index test", at, dataset["aa"].id, device)
    window = request_window(db, case, "trigger", at, at + timedelta(minutes=4))
    db.commit()
    capture_window(db, window)
    db.commit()
    assert list(read_window(db, window)) == expected
    assert verify_journal(db, case)


def test_shadow_reads_do_not_count_the_same_source_twice(db, dataset):
    at, _ = examples(db, dataset["da"])
    assert compact_once(db, force=True) == 4
    assert len(list(interval(db, dataset["da"].id, at, at + timedelta(hours=1)))) == 4
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 4
    block=db.scalar(select(m.MeasurementBlock))
    assert block.codec==bytes(block.data[:8]).decode('ascii')
    row = db.scalar(select(m.Telemetry))
    row.payload = {**row.payload, "fault": 99}
    db.commit()
    with pytest.raises(ValueError):
        list(interval(db, dataset["da"].id, at, at + timedelta(hours=1)))


def test_existing_shadow_can_transfer_only_its_identical_hot_copy(db, dataset, monkeypatch):
    at, _ = examples(db, dataset["da"])
    assert compact_once(db, force=True) == 4
    state = m.MeasurementState(id="legacy-v1", cursor="", completed=False)
    db.add(state)
    db.commit()
    scan_legacy(db)
    assert compact(db, monkeypatch) == 4
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0
    assert len(list(interval(db, dataset["da"].id, at, at + timedelta(hours=1)))) == 4


@pytest.mark.parametrize("column", ["event_bloom", "event_keys", "data"])
def test_damaged_receipt_cannot_hide_a_conflict_or_acknowledge_data(db, dataset, monkeypatch, column):
    _, events = examples(db, dataset["da"])
    compact(db, monkeypatch)
    row = db.scalar(select(m.MeasurementReceipt))
    value = bytearray(getattr(row, column))
    value[0] ^= 1
    setattr(row, column, bytes(value))
    db.commit()
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], events[1])
    assert error.value.status_code == 503
    # Also exercise a new sequence with an existing event ID, not only the boot range.
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], events[1].model_copy(update={"boot_id": "new", "sequence": 999}))
    assert error.value.status_code == 503


def test_missing_identity_never_becomes_a_false_duplicate_or_new_measurement(db, dataset, monkeypatch):
    _, events = examples(db, dataset["da"])
    compact(db, monkeypatch)
    db.execute(delete(m.MeasurementReceipt))
    db.commit()
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], events[2])
    assert error.value.status_code == 503
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 0


def test_corrupt_raw_block_does_not_acknowledge_a_retry_before_retention_release(db, dataset, monkeypatch):
    _, events = examples(db, dataset["da"])
    compact(db, monkeypatch)
    assert ingest(db, dataset["da"], events[1])["duplicate"]
    db.commit()
    block = db.scalar(select(m.MeasurementBlock))
    block.data = block.data[:-1] + bytes([block.data[-1] ^ 1])
    db.commit()
    with pytest.raises(HTTPException) as error:
        ingest(db, dataset["da"], events[1])
    assert error.value.status_code == 503


def test_publication_rolls_back_both_blocks_and_preserves_hot_source(db, dataset, monkeypatch):
    from elena import measurement_store as module

    examples(db, dataset["da"])
    monkeypatch.setattr(
        module, "read_block", lambda row: (_ for _ in ()).throw(ValueError("Injected readback failure"))
    )
    with pytest.raises(ValueError):
        compact_once(db, force=True)
    db.rollback()
    assert db.scalar(select(func.count()).select_from(m.MeasurementBlock)) == 0
    assert db.scalar(select(func.count()).select_from(m.MeasurementReceipt)) == 0
    assert db.scalar(select(func.count()).select_from(m.Telemetry)) == 4
    assert db.scalar(select(func.count()).select_from(m.MeasurementQueue)) == 4


def test_late_missing_sequence_is_accepted_but_a_seen_sequence_is_not(db, dataset, monkeypatch):
    _, events = examples(db, dataset["da"])
    # Remove an unacknowledged fixture sequence from both hot source and boot ledger.
    row = db.scalar(select(m.Telemetry).where(m.Telemetry.sequence == 2))
    db.delete(row)
    db.delete(db.get(m.MeasurementBoot, (dataset["da"].id, "index-fixture")))
    db.commit()
    compact(db, monkeypatch)
    assert ingest(db, dataset["da"], events[2])["duplicate"] is False
    db.commit()
    assert ingest(db, dataset["da"], events[3])["duplicate"] is True


def test_legacy_scan_is_resumable_and_double_queueing_is_idempotent(db, dataset):
    examples(db, dataset["da"])
    db.execute(delete(m.MeasurementQueue))
    db.commit()
    assert scan_legacy(db, limit=2) == 2
    assert scan_legacy(db, limit=2) == 2
    assert scan_legacy(db, limit=2) == 0
    assert compact_once(db, force=True) == 4
    state = db.get(m.MeasurementState, "legacy-v1")
    state.cursor = ""
    state.completed = False
    db.commit()
    scan_legacy(db)
    assert compact_once(db, force=True) == 4
    assert db.scalar(select(func.count()).select_from(m.MeasurementBlock)) == 1
    assert db.scalar(select(func.count()).select_from(m.MeasurementQueue)) == 0


def test_outdated_preparation_cannot_publish_duplicate_receipts(db, dataset):
    examples(db, dataset["da"])
    values = [telemetry_value(row) for row in db.scalars(select(m.Telemetry).order_by(m.Telemetry.sequence))]
    prepared, blob, index = prepare(values)
    publish(db, prepared, blob, index)
    db.commit()
    with pytest.raises(ValueError):
        publish(db, prepared, blob, index)
    db.rollback()
    assert db.scalar(select(func.count()).select_from(m.MeasurementReceipt)) == 1


def test_persistent_ranges_preserve_sparse_gaps():
    rng = random.Random(492)
    ranges = []
    seen = set()
    for _ in range(500):
        value = rng.randrange(2000)
        seen.add(value)
        ranges = add_range(ranges, value)
        assert {n for a, b in ranges for n in range(a, b + 1)} == seen


def test_new_index_does_not_release_either_retention_switch(db, dataset):
    examples(db, dataset["da"])
    compact_once(db, force=True)
    status = readiness(db)
    assert status["identity_days"] == 30 and status["measurement_blocks"] == 1
    assert status["release_checks"]["rolling_block_ingestion_integrated"]
    assert not status["ready_for_72h"] and not status["raw_retirement_active"]
    assert purge_verified_raw(db) is False


def test_full_snapshot_checks_hot_source_receipts_hours_and_incomplete_handoff(db, dataset):
    from elena.measurement_audit import audit

    at, _ = examples(db, dataset["da"])
    compact_once(db, force=True)
    rollup(db, dataset["da"].id, at)
    db.execute(delete(m.DirtyBucket))
    db.commit()
    result = audit(db, cutoff=now() - timedelta(hours=1))
    assert result["block_identity_complete"] and result["long_term_complete"]
    assert result["covered_hot_records"] == 4 and result["indexed_records"] == 4
    assert not result["deletion_released"]
    row = m.Telemetry(
        device_id=dataset["da"].id,
        event_id=str(uuid4()),
        boot_id="not-indexed",
        sequence=0,
        received_at=at,
        effective_at=at,
        source="simulator",
        quality=["simulated"],
        payload={},
        digest="a" * 64,
    )
    db.add(row)
    db.commit()
    result = audit(db, cutoff=now() - timedelta(hours=1), verify_hours=False)
    assert not result["block_identity_complete"] and result["missing_hot_records"] == 1


def test_v2_point_quality_and_original_times_survive_transfer(client, db, dataset, sample, monkeypatch):
    from .test_telemetry_v2 import v2, send

    at = now() - timedelta(days=2)
    sample["measured_at"] = at.isoformat()
    value = v2(sample)
    value["points"]["load_pct"]["status"] = "stale"
    value["points"]["load_pct"]["age_ms"] = 17865
    assert send(client, dataset, value).status_code == 200
    expected = telemetry_value(db.scalar(select(m.Telemetry)))
    compact(db, monkeypatch)
    row = next(interval(db, dataset["da"].id, at - timedelta(seconds=1), at + timedelta(seconds=1)))
    assert telemetry_value(row) == expected
    assert row.payload["_v2"]["raw_metrics"]["load_pct"] == 45
    assert "load_pct" not in row.payload
    assert send(client, dataset, value).json()["duplicate"] is True


def test_mqtt_and_http_validate_the_same_versioned_envelope(sample):
    from .test_telemetry_v2 import v2
    from elena.worker import TELEMETRY_ENVELOPE
    from elena.schemas import TelemetryV2

    value = v2(sample)
    assert TELEMETRY_ENVELOPE.validate_python(value).model_dump(mode="json") == TelemetryV2.model_validate(
        value
    ).model_dump(mode="json")


def test_receipt_horizon_cannot_be_shorter_than_late_acceptance():
    from elena.settings import Settings

    with pytest.raises(ValueError):
        Settings(environment="test", identity_days=3, ingest_max_age_days=30)


def test_compactor_lease_stays_on_its_reserved_connection(db, dataset):
    if db.bind.dialect.name != "postgresql":
        pytest.skip("PostgreSQL session lease")
    from sqlalchemy import text
    from elena.measurement_store import process_handoff

    examples(db, dataset["da"])
    with db.get_bind().connect().execution_options(isolation_level="AUTOCOMMIT") as lease:
        assert lease.scalar(text("select pg_try_advisory_lock(20871123488)"))
        try:
            assert process_handoff(db) == 0
        finally:
            lease.execute(text("select pg_advisory_unlock(20871123488)"))
    assert process_handoff(db) == 4
    assert db.scalar(select(func.count()).select_from(m.MeasurementBlock)) == 1


def test_live_hour_cooldown_defers_without_losing_dirty_work(db,dataset):
    from elena.services import mark_dirty
    from elena.analytics import process_dirty
    at=now().replace(minute=0,second=0,microsecond=0)
    for sequence in [0,1]:
        db.add(m.Telemetry(device_id=dataset['da'].id,event_id=str(uuid4()),boot_id='live',sequence=sequence,
            effective_at=at+timedelta(seconds=sequence*60),source='simulator',quality=['simulated'],payload={'trips':sequence},digest='a'*64))
    mark_dirty(db,dataset['da'].id,at);db.commit()
    assert process_dirty(db,limit=1,cooldown_seconds=60)==1
    mark_dirty(db,dataset['da'].id,at);db.commit()
    assert process_dirty(db,limit=1,cooldown_seconds=60)==0
    assert db.scalar(select(m.DirtyBucket.id).where(m.DirtyBucket.bucket==at))
    assert process_dirty(db,limit=1)==1


def test_real_100_device_identity_fanout_remains_scoped(db, dataset):
    from elena.measurement_store import queue_row

    at = now() - timedelta(days=1)
    shared = str(uuid4())
    devices = []
    for i in range(100):
        asset = m.Asset(customer_id=dataset["a"].id, name="Synthetic load " + str(i))
        db.add(asset)
        db.flush()
        device = m.Device(asset_id=asset.id, name="Synthetic " + str(i), credential_hash="synthetic-" + str(i))
        db.add(device)
        db.flush()
        row = m.Telemetry(
            device_id=device.id,
            event_id=shared,
            boot_id="synthetic-boot",
            sequence=i,
            effective_at=at,
            received_at=at,
            source="simulator",
            quality=["simulated"],
            payload={"trips": i},
            digest=hashlib.sha256(str(i).encode()).hexdigest(),
        )
        db.add(row)
        db.flush()
        queue_row(db, row)
        devices.append(device.id)
    db.commit()
    for _ in range(100):
        assert compact_once(db, force=True) == 1
    for i, device in enumerate(devices):
        result = find_receipt(db, device, shared, "synthetic-boot", i)
        assert result["sequence"] == i and result["device_id"] == device
    assert find_receipt(db, dataset["da"].id, shared, "synthetic-boot", 0) is None
