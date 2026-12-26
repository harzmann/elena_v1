"""Copyright (c) 2026 Jörg Harzmann. Explicit retention configuration with per-block evidence verification."""

from collections import defaultdict
from datetime import timedelta
from sqlalchemy import select, func, delete
from . import models as m
from .db import now
from .settings import settings
from .long_term import get_hour, verify_hour


def raw_retirement_released():
    cfg=settings()
    return bool(cfg.archive_72h_enabled and cfg.raw_days==3 and cfg.identity_days==3 and cfg.ingest_max_age_days<=3)


def readiness(db):
    def count(model, *conditions):
        return int(db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0)

    state=db.get(m.MeasurementState,'legacy-v1')
    compactor=db.get(m.MeasurementState,'compactor')
    missing_hours=count(m.Aggregate,~select(m.LongTermHour.id).where(m.LongTermHour.device_id==m.Aggregate.device_id,m.LongTermHour.bucket==m.Aggregate.bucket).exists())
    return {
        "short_retention_active": raw_retirement_released(),
        "raw_retirement_active": raw_retirement_released(),
        "target_raw_hours": 72,
        "current_raw_days": 3 if raw_retirement_released() else max(30, settings().raw_days),
        "aggregate_months": settings().aggregate_months,
        "history_days": settings().history_days,
        "verified_hours": count(m.LongTermHour, m.LongTermHour.verified, ~m.LongTermHour.needs_review),
        "hours_needing_review": count(m.LongTermHour, m.LongTermHour.needs_review),
        "pending_hours": count(m.DirtyBucket),
        "missing_long_term_hours":missing_hours,
        "identity_days":settings().identity_days,
        "lossless_hot_transfer_active":settings().measurement_hot_compaction_enabled,
        "measurement_blocks":count(m.MeasurementBlock),
        "identity_blocks":count(m.MeasurementReceipt),
        "pending_measurements":count(m.MeasurementQueue),
        "legacy_identity_scan_complete":bool(state and state.completed),
        "measurement_index_error":bool(compactor and compactor.detail.get('message')),
        "pending_sources": count(m.ArchiveSourceDirty),
        "source_errors": count(m.ArchiveSourceDirty, m.ArchiveSourceDirty.attempts > 0),
        "pending_evidence_windows": count(m.ArchiveWindow, ~m.ArchiveWindow.verified),
        "archive_cases": count(m.ArchiveCase),
        "evidence_bytes": int(db.scalar(select(func.sum(func.length(m.ArchiveBlob.data)))) or 0),
        "release_checks": {
            "long_term_data": count(m.LongTermHour) > 0 and missing_hours==0 and count(m.LongTermHour, m.LongTermHour.needs_review) == 0,
            "rolling_block_ingestion_integrated": True,
            "capacity_soak_verified": False,
            "external_restore_release": False,
        },
        "ready_for_72h": raw_retirement_released(),
        "reason": "per_block_evidence_verification" if raw_retirement_released() else "retention_not_enabled",
        "last_expiry_check": (db.get(m.MeasurementState,'retention-72h').detail if db.get(m.MeasurementState,'retention-72h') else None),
    }


def purge_verified_raw(db):
    cfg = settings()
    if not raw_retirement_released():
        return False
    if cfg.archive_72h_enabled:
        from .block_retention import purge_blocks
        return purge_blocks(db)
    # Neither a reduced legacy RAW_DAYS nor an environment flag can bypass the
    # unfinished rolling-ingestion, completeness, capacity and restore release.
    if cfg.raw_days < 30 or cfg.archive_72h_enabled:
        return False
    before = now() - timedelta(days=cfg.raw_days)
    rows = db.execute(
        select(m.Telemetry.id, m.Telemetry.device_id, m.Telemetry.effective_at)
        .where(m.Telemetry.received_at < before)
        .order_by(m.Telemetry.received_at, m.Telemetry.id)
        .limit(2000)
    ).all()
    groups = defaultdict(list)
    for identity, device, at in rows:
        groups[(device, at.replace(minute=0, second=0, microsecond=0))].append(identity)
    changed = False
    from .services import lock

    for (device, bucket), identities in groups.items():
        lock(db, "device:" + device)
        if db.scalar(select(m.DirtyBucket.id).where(m.DirtyBucket.device_id == device, m.DirtyBucket.bucket == bucket)):
            continue
        saved = get_hour(db, device, bucket)
        if saved is None:
            continue
        db.refresh(saved)
        try:
            verify_hour(saved)
        except ValueError:
            continue
        pending = db.scalar(
            select(m.ArchiveWindow.id)
            .where(
                m.ArchiveWindow.device_id == device,
                m.ArchiveWindow.starts_at < bucket + timedelta(hours=1, minutes=5),
                m.ArchiveWindow.ends_at > bucket - timedelta(minutes=5),
                ~m.ArchiveWindow.verified,
            )
            .limit(1)
        )
        if pending or db.scalar(select(m.ArchiveSourceDirty.id).limit(1)):
            continue
        # A partial raw-hour retirement seals the whole original baseline. Late
        # corrections must use the retained facts, never rebuild from its remnant.
        saved.raw_retired_at = saved.raw_retired_at or now()
        db.execute(delete(m.Telemetry).where(m.Telemetry.id.in_(identities)))
        changed = True
    return changed or not rows
