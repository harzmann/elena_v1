"""Copyright (c) 2026 Jörg Harzmann. Sparse fault observations, with honest unknown boundaries."""

from datetime import timedelta
from sqlalchemy import select
from . import models as m
from .archive_store import digest, json_value, telemetry_value, ensure_case, replace_snapshot

NORMAL = (0, "0", "None", "none", "", "Normal")


def known_fault(row):
    if not row or "unknown" in row.quality or "estimated" in row.quality:
        return None
    metadata = row.payload.get("_v2", {})
    if metadata.get("acquisition", {}).get("connection", "online") != "online":
        return None
    point = metadata.get("points", {}).get("fault")
    if point and point.get("status") != "valid":
        return None
    value = row.payload.get("fault")
    return None if value is None else 0 if value in NORMAL else value


def project_hour(db, device, bucket, rows, previous):
    asset = db.get(m.Asset, device.asset_id)
    expected = set()
    prev = previous
    for row in rows:
        value = known_fault(row)
        before = known_fault(prev)
        seconds = (row.effective_at - prev.effective_at).total_seconds() if prev else None
        continuous = bool(prev and row.boot_id == prev.boot_id and row.sequence > prev.sequence and 0 <= seconds <= 180)
        timed = continuous and not {"time_unknown", "time_skew"}.intersection(prev.quality + row.quality)
        kind = None
        if value is not None:
            if value != 0 and (before != value or not continuous):
                # A gap is an observed section, not another confirmed physical onset.
                kind = (
                    "start"
                    if before == 0 and timed
                    else "change"
                    if before not in (0, None, value) and timed
                    else "unknown_start"
                )
            elif value == 0 and before not in (0, None):
                kind = "clear"
        if kind:
            identity = digest({"device": device.id, "boot": row.boot_id, "sequence": row.sequence})
            expected.add(identity)
            snapshot = json_value(
                {
                    "trigger": telemetry_value(row),
                    "previous": telemetry_value(prev) if prev else None,
                    "source_quality": row.quality,
                    "interval_seconds": seconds,
                    "boundary": "observed",
                    "onset_known": kind == "start",
                }
            )
            record = db.get(m.ArchiveFaultEvent, identity)
            if record is None:
                record = m.ArchiveFaultEvent(
                    id=identity,
                    device_id=device.id,
                    asset_id=asset.id,
                    customer_id=asset.customer_id,
                    bucket=bucket,
                    occurred_at=row.effective_at,
                    boot_id=row.boot_id,
                    sequence=row.sequence,
                )
                db.add(record)
            record.kind = kind
            record.code = {"value": value}
            record.onset_known = kind == "start"
            record.active = True
            record.snapshot = snapshot
            record.digest = digest({"kind": kind, "code": record.code, "snapshot": snapshot})
        prev = row
    # A late observation can invalidate an earlier interpretation; retain the
    # old case journal and mark its source as superseded, never silently delete it.
    for record in db.scalars(
        select(m.ArchiveFaultEvent).where(
            m.ArchiveFaultEvent.device_id == device.id, m.ArchiveFaultEvent.bucket == bucket
        )
    ):
        if record.id not in expected:
            record.active = False
    db.flush()
    events = list(
        db.scalars(
            select(m.ArchiveFaultEvent).where(
                m.ArchiveFaultEvent.device_id == device.id,
                m.ArchiveFaultEvent.bucket == bucket,
                m.ArchiveFaultEvent.active,
            )
        )
    )
    for event in events:
        if event.kind == "clear":
            continue
        case = ensure_case(
            db,
            "fault",
            "telemetry_fault",
            event.id,
            "Fehlerbeobachtung · " + device.name,
            event.occurred_at,
            event.asset_id,
            event.device_id,
            event.customer_id,
        )
        from .case_archive import request_window

        request_window(
            db, case, "trigger", event.occurred_at - timedelta(minutes=10), event.occurred_at + timedelta(minutes=20)
        )
    affected = db.scalars(
        select(m.ArchiveCase).where(
            m.ArchiveCase.device_id == device.id,
            m.ArchiveCase.source_kind == "telemetry_fault",
            m.ArchiveCase.opened_at < bucket + timedelta(hours=1),
            (m.ArchiveCase.closed_at.is_(None)) | (m.ArchiveCase.closed_at >= bucket),
        )
    )
    for case in affected:
        origin = db.get(m.ArchiveFaultEvent, case.source_id)
        if origin is None or not origin.active or origin.kind == "clear":
            status = "superseded"
            end = None
        else:
            end = db.scalar(
                select(m.ArchiveFaultEvent)
                .where(
                    m.ArchiveFaultEvent.device_id == device.id,
                    m.ArchiveFaultEvent.active,
                    (m.ArchiveFaultEvent.occurred_at > origin.occurred_at)
                    | (
                        (m.ArchiveFaultEvent.occurred_at == origin.occurred_at)
                        & (m.ArchiveFaultEvent.boot_id == origin.boot_id)
                        & (m.ArchiveFaultEvent.sequence > origin.sequence)
                    ),
                    m.ArchiveFaultEvent.kind.in_(("clear", "change")),
                )
                .order_by(m.ArchiveFaultEvent.occurred_at, m.ArchiveFaultEvent.sequence, m.ArchiveFaultEvent.id)
                .limit(1)
            )
            status = "resolved" if end else "open"
        case.status = status
        case.closed_at = end.occurred_at if end else None
        content = {
            **case.snapshot,
            "fault": {
                "code": origin.code if origin else None,
                "onset_known": origin.onset_known if origin else False,
                "observation": origin.snapshot if origin else None,
                "source_active": bool(origin and origin.active),
                "observed_end": end.occurred_at if end else None,
                "end_reason": end.kind if end else None,
                "end_quality": end.snapshot.get("source_quality") if end else None,
            },
        }
        replace_snapshot(
            db, case, content, "fault.observation_updated", at=(end.occurred_at if end else case.opened_at)
        )
        if end:
            from .case_archive import request_window

            request_window(
                db, case, "recovery", end.occurred_at - timedelta(minutes=5), end.occurred_at + timedelta(minutes=5)
            )
        else:
            old = db.scalar(
                select(m.ArchiveWindow).where(m.ArchiveWindow.case_id == case.id, m.ArchiveWindow.kind == "recovery")
            )
            if old and old.status != "superseded":
                old.status = "superseded"
                old.verified = False
                old.source_revision += 1
