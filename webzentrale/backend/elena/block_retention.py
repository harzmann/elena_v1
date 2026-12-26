"""Copyright (c) 2026 Jörg Harzmann. Per-block 72-hour expiry after exact analysis and case-evidence checks."""

from datetime import datetime, timedelta
import hashlib
from sqlalchemy import select, delete
from . import models as m
from .db import now
from .archive_store import canonical, digest, telemetry_value, verify_journal
from .measurement_store import read_block, receipt_rows
from .measurement_reader import interval, boundary
from .long_term import get_hour, verify_hour
from .case_archive import read_window
from .settings import settings


def seal_hour(db, device, bucket, cutoff):
    if bucket + timedelta(hours=1) > cutoff:
        return "hour_inside_late_window"
    hour = get_hour(db, device, bucket)
    if hour is None or not hour.verified or hour.needs_review:
        return "hour_missing_or_unverified"
    if db.scalar(select(m.DirtyBucket.id).where(m.DirtyBucket.device_id == device, m.DirtyBucket.bucket == bucket)):
        return "hour_pending"
    verify_hour(hour)
    windows = list(
        db.scalars(
            select(m.ArchiveWindow).where(
                m.ArchiveWindow.device_id == device,
                m.ArchiveWindow.starts_at < bucket + timedelta(hours=1, minutes=5),
                m.ArchiveWindow.ends_at > bucket - timedelta(minutes=5),
                m.ArchiveWindow.status != "superseded",
            )
        )
    )
    for window in windows:
        verify_journal(db, db.get(m.ArchiveCase, window.case_id))
        if not window.verified:
            if not documented_empty_window(db, window):
                return "case_window_not_verified"
            continue
        for value in read_window(db, window):
            pass
    if hour.raw_retired_at is None:
        previous = boundary(db, device, bucket)
        proof = hashlib.sha256(canonical({"previous": telemetry_value(previous) if previous else None}) + b"\n")
        count = 0
        for row in interval(db, device, bucket, bucket + timedelta(hours=1)):
            proof.update(canonical(telemetry_value(row)) + b"\n")
            count += 1
        if proof.hexdigest() != hour.source_hash or count != hour.source_samples:
            return "hour_input_proof_differs"
        hour.raw_retired_at = now()
    return None


def purge_blocks(db, *, limit=16):
    from .services import lock

    cutoff = now() - timedelta(hours=72)
    candidates = list(
        db.scalars(
            select(m.MeasurementBlock)
            .where(m.MeasurementBlock.last_received < cutoff)
            .order_by(m.MeasurementBlock.last_received, m.MeasurementBlock.id)
            .limit(limit * 4)
        )
    )
    result = {
        "checked_at": now().isoformat(),
        "cutoff": cutoff.isoformat(),
        "deleted_blocks": 0,
        "deleted_records": 0,
        "held": [],
    }
    for block in candidates:
        if db.scalar(
            select(m.Call.id)
            .where(m.Call.ended_at.is_(None), m.Call.state.in_(("identifying", "waiting", "connecting", "connected")))
            .limit(1)
        ):
            result["held"].append("active_voice_call")
            break
        lock(db, "device:" + block.device_id)
        try:
            with db.begin_nested():
                values = read_block(block)
                receipt = db.get(m.MeasurementReceipt, block.id)
                if receipt is None or receipt.source_hash != block.source_hash or receipt.device_id != block.device_id:
                    raise ValueError("Independent receipt is missing or differs")
                expected = sorted(
                    [
                        {
                            key: v[key]
                            for key in ("event_id", "sequence", "digest", "quality", "received_at", "effective_at")
                        }
                        for v in values
                    ],
                    key=lambda v: v["event_id"],
                )
                if receipt_rows(receipt) != expected or any(v["boot_id"] != receipt.boot_id for v in values):
                    raise ValueError("Independent receipt values differ")
                if receipt.last_received >= now() - timedelta(days=settings().identity_days):
                    reason = "identity_horizon_not_reached"
                elif db.scalar(select(m.ArchiveSourceDirty.id).limit(1)):
                    reason = "source_archive_pending"
                else:
                    reason = None
                    for bucket in sorted(
                        {
                            datetime.fromisoformat(v["effective_at"]).replace(minute=0, second=0, microsecond=0)
                            for v in values
                        }
                    ):
                        reason = seal_hour(db, block.device_id, bucket, cutoff)
                        if reason:
                            break
                if reason:
                    # A blocked group must not leave a partial retirement seal.
                    raise Held(reason)
                ids = [v["id"] for v in values]
                # One exact boundary sample per device preserves the predecessor
                # for the first still-retained hour, not a second raw history.
                edge = db.get(m.MeasurementState, "edge:" + block.device_id)
                latest = max(values, key=lambda v: (v["effective_at"], v["sequence"], v["id"]))
                if edge is None:
                    edge = m.MeasurementState(id="edge:" + block.device_id)
                    db.add(edge)
                previous = edge.detail.get("row") if edge.detail else None
                if previous is None or (latest["effective_at"], latest["sequence"], latest["id"]) > (
                    previous["effective_at"],
                    previous["sequence"],
                    previous["id"],
                ):
                    edge.detail = {
                        "row": latest,
                        "asset_id": block.asset_id,
                        "customer_id": block.customer_id,
                        "sha256": hashlib.sha256(canonical(latest)).hexdigest(),
                    }
                    edge.updated_at = now()
                db.execute(delete(m.MeasurementQueue).where(m.MeasurementQueue.telemetry_id.in_(ids)))
                db.execute(delete(m.Telemetry).where(m.Telemetry.id.in_(ids)))
                db.delete(receipt)
                db.delete(block)
                db.flush()
                result["deleted_blocks"] += 1
                result["deleted_records"] += len(values)
        except Held as exc:
            result["held"].append(str(exc))
        except ValueError as exc:
            result["held"].append("integrity_error:" + str(exc)[:120])
        db.commit()  # Release this device before the next bounded block.
        if result["deleted_blocks"] >= limit:
            break
    state = db.get(m.MeasurementState, "retention-72h")
    if state is None:
        state = m.MeasurementState(id="retention-72h")
        db.add(state)
    state.detail = result
    state.updated_at = now()
    db.commit()
    # Unindexed old rows remain until a verified block is available.
    pending = db.scalar(select(m.Telemetry.id).where(m.Telemetry.received_at < cutoff).limit(1))
    remaining = db.scalar(select(m.MeasurementBlock.id).where(m.MeasurementBlock.last_received < cutoff).limit(1))
    return not result["held"] and pending is None and remaining is None


class Held(Exception):
    pass


def documented_empty_window(db, window):
    """An explicitly journaled gap is final evidence, not an unfinished capture."""
    if window.status != "unavailable" or window.records or window.manifest or not window.checked_at:
        return False
    if window.checked_at < window.ends_at + timedelta(minutes=2) or window.source_hash != hashlib.sha256().hexdigest():
        return False
    detail_expected = dict(
        window_id=window.id, manifest=[], records=0, source_hash=window.source_hash, coverage=window.coverage
    )
    key = digest(
        {
            "case": window.case_id,
            "source": "window:" + window.id + ":" + str(window.source_revision),
            "action": "evidence.unavailable",
            "detail": detail_expected,
        }
    )
    event = db.scalar(
        select(m.ArchiveJournal).where(
            m.ArchiveJournal.case_id == window.case_id,
            m.ArchiveJournal.source_key == key,
        )
    )
    if not event or event.action != "evidence.unavailable":
        return False
    detail = event.detail
    if any(
        detail.get(key) != value
        for key, value in dict(
            window_id=window.id, manifest=[], records=0, source_hash=window.source_hash, coverage=window.coverage
        ).items()
    ):
        return False
    try:
        start = datetime.fromisoformat(window.coverage["stored_start"])
        end = datetime.fromisoformat(window.coverage["stored_end"])
        if (
            datetime.fromisoformat(window.coverage["requested_start"]) != window.starts_at
            or datetime.fromisoformat(window.coverage["requested_end"]) != window.ends_at
        ):
            return False
    except (KeyError, TypeError, ValueError):
        return False
    if not start <= window.starts_at < window.ends_at <= end:
        return False
    return next(interval(db, window.device_id, start, end), None) is None
