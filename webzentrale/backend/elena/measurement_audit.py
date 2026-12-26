"""Copyright (c) 2026 Jörg Harzmann. Snapshot completeness against exact source rows and independent receipts.

The per-message uniqueness ledger is TEMPORARY and is not part of retained
storage. No source, block, receipt or retention setting is changed by this audit.
"""

from datetime import timedelta
import hashlib
from sqlalchemy import select, text, table, column, func
from sqlalchemy.orm import Session
from . import models as m
from .db import now
from .archive_store import canonical, telemetry_value, verify_journal
from .measurement_store import read_block, receipt_rows
from .measurement_reader import interval, boundary
from .long_term import verify_hour
from .case_archive import read_window


def audit(db, *, cutoff=None, verify_hours=True, progress=None):
    if db.in_transaction():
        raise ValueError("Completeness audit requires a fresh committed session")
    pg = db.bind.dialect.name == "postgresql"
    binary = "bytea" if pg else "BLOB"
    # CREATE TEMP must precede the read-only transaction. Keep this exact
    # connection reserved across commits, so a pooled session cannot lose it.
    with db.get_bind().connect() as connection:
        connection.execute(
            text(f"""CREATE TEMP TABLE measurement_audit_seen (
        id varchar(36) PRIMARY KEY,device varchar(36) NOT NULL,boot varchar(64) NOT NULL,
        sequence bigint NOT NULL,event varchar(36) NOT NULL,source_hash {binary} NOT NULL,
        UNIQUE(device,boot,sequence),UNIQUE(device,event))""")
        )
        connection.commit()
        session = Session(connection, expire_on_commit=False)
        try:
            return _audit(session, cutoff=cutoff, verify_hours=verify_hours, progress=progress)
        finally:
            session.rollback()
            session.close()
            connection.execute(text("DROP TABLE measurement_audit_seen"))
            connection.commit()


def _audit(db, *, cutoff=None, verify_hours=True, progress=None):
    cutoff = cutoff or now() - timedelta(minutes=20)
    pg = db.bind.dialect.name == "postgresql"
    if pg:
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
    seen = table("measurement_audit_seen", column("id"), column("source_hash"), schema="pg_temp" if pg else None)
    result = {
        "checked_at": now().isoformat(),
        "cutoff": cutoff.isoformat(),
        "source_changed": False,
        "blocks": 0,
        "indexed_records": 0,
        "eligible_hot_records": 0,
        "covered_hot_records": 0,
        "missing_hot_records": 0,
        "missing_receipts": 0,
        "receipts_without_raw": 0,
        "verified_hours": 0,
        "missing_hours": 0,
        "dirty_closed_hours": 0,
        "case_journals": 0,
        "evidence_windows": 0,
        "unavailable_evidence_windows": 0,
        "pending_evidence_windows": 0,
    }
    hours = set()
    manifest = hashlib.sha256()
    for block in db.scalars(select(m.MeasurementBlock).order_by(m.MeasurementBlock.id).execution_options(yield_per=1)):
        values = read_block(block)
        receipt = db.get(m.MeasurementReceipt, block.id)
        if receipt is None:
            result["missing_receipts"] += 1
            continue
        proof = receipt_rows(receipt)
        expected = sorted(
            [
                {key: v[key] for key in ("event_id", "sequence", "digest", "quality", "received_at", "effective_at")}
                for v in values
            ],
            key=lambda v: v["event_id"],
        )
        if (
            proof != expected
            or receipt.source_hash != block.source_hash
            or receipt.device_id != block.device_id
            or any(v["boot_id"] != receipt.boot_id for v in values)
        ):
            raise ValueError("Raw block and receipt identities differ")
        rows = []
        for value in values:
            rows.append(
                {
                    "id": value["id"],
                    "device": value["device_id"],
                    "boot": value["boot_id"],
                    "sequence": value["sequence"],
                    "event": value["event_id"],
                    "source_hash": hashlib.sha256(canonical(value)).digest(),
                }
            )
        # TEMP unique constraints detect duplicates across all blocks, not just
        # inside an individual encoder batch.
        db.execute(
            text("INSERT INTO measurement_audit_seen VALUES (:id,:device,:boot,:sequence,:event,:source_hash)"), rows
        )
        result["blocks"] += 1
        result["indexed_records"] += len(values)
        manifest.update(canonical([block.id, block.source_hash, len(values)]) + b"\n")
        from datetime import datetime

        for value in values:
            instant = datetime.fromisoformat(value["effective_at"])
            if datetime.fromisoformat(value["received_at"]) <= cutoff:
                hours.add((value["device_id"], instant.replace(minute=0, second=0, microsecond=0)))
        if progress:
            progress(dict(result))
    result["receipts_without_raw"] = int(
        db.scalar(
            select(func.count())
            .select_from(m.MeasurementReceipt)
            .where(~select(m.MeasurementBlock.id).where(m.MeasurementBlock.id == m.MeasurementReceipt.id).exists())
        )
        or 0
    )
    query = (
        select(m.Telemetry, seen.c.source_hash)
        .outerjoin(seen, seen.c.id == m.Telemetry.id)
        .where(m.Telemetry.received_at <= cutoff)
        .execution_options(yield_per=100)
    )
    for row, expected_hash in db.execute(query):
        result["eligible_hot_records"] += 1
        if expected_hash is None:
            result["missing_hot_records"] += 1
        else:
            if hashlib.sha256(canonical(telemetry_value(row))).digest() != bytes(expected_hash):
                raise ValueError("Indexed block differs from original hot source")
            result["covered_hot_records"] += 1
        hours.add((row.device_id, row.effective_at.replace(minute=0, second=0, microsecond=0)))
    result["original_fields_sha256"] = manifest.hexdigest()
    if verify_hours:
        for device, bucket in sorted(hours):
            if bucket + timedelta(hours=1) > cutoff:
                continue
            hour = db.scalar(
                select(m.LongTermHour).where(m.LongTermHour.device_id == device, m.LongTermHour.bucket == bucket)
            )
            if hour is None or not hour.verified or hour.needs_review:
                result["missing_hours"] += 1
                continue
            if db.scalar(
                select(m.DirtyBucket.id).where(m.DirtyBucket.device_id == device, m.DirtyBucket.bucket == bucket)
            ):
                result["dirty_closed_hours"] += 1
                continue
            verify_hour(hour)
            previous = boundary(db, device, bucket)
            source = hashlib.sha256()
            source.update(canonical({"previous": telemetry_value(previous) if previous else None}) + b"\n")
            for row in interval(db, device, bucket, bucket + timedelta(hours=1)):
                source.update(canonical(telemetry_value(row)) + b"\n")
            if source.hexdigest() != hour.source_hash:
                raise ValueError("Long-term hour input proof differs")
            result["verified_hours"] += 1
    for case in db.scalars(select(m.ArchiveCase).order_by(m.ArchiveCase.id).execution_options(yield_per=1)):
        verify_journal(db, case)
        result["case_journals"] += 1
    for window in db.scalars(select(m.ArchiveWindow).order_by(m.ArchiveWindow.id).execution_options(yield_per=1)):
        if window.verified:
            for value in read_window(db, window):
                pass
            result["evidence_windows"] += 1
        elif window.status == "unavailable":
            result["unavailable_evidence_windows"] += 1
        elif window.ends_at <= cutoff and window.status != "superseded":
            result["pending_evidence_windows"] += 1
    result["block_identity_complete"] = result["blocks"] > 0 and not any(
        result[k] for k in ("missing_hot_records", "missing_receipts", "receipts_without_raw")
    )
    result["long_term_complete"] = (
        verify_hours
        and result["verified_hours"] > 0
        and not result["missing_hours"]
        and not result["dirty_closed_hours"]
    )
    result["historical_evidence_complete"] = (
        not result["unavailable_evidence_windows"] and not result["pending_evidence_windows"]
    )
    result["deletion_released"] = False
    db.rollback()
    return result
