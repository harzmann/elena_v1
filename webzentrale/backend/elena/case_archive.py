"""Copyright (c) 2026 Jörg Harzmann. Durable case projection and exact diagnostic windows.

Window publication uses a generation compare-and-swap. A late ingestion cannot
race an older capture into a falsely verified state. Source journals survive
the deletion of their original call/note/incident tables.
"""

from datetime import timedelta
import hashlib
from sqlalchemy import select, update, or_
from . import models as m
from .db import now
from .archive_store import (
    canonical,
    digest,
    json_value,
    pack,
    unpack,
    telemetry_value,
    ensure_case,
    append_event,
    replace_snapshot,
    queue_source,
    verify_journal,
)


class CaptureChanged(Exception):
    pass


def signal(db, kind, identity, action, detail, actor="protocol", at=None):
    value = json_value(detail)
    instant = at or now()
    db.add(
        m.ArchiveSignal(
            source_kind=kind,
            source_id=identity,
            action=action,
            actor=actor,
            occurred_at=instant,
            detail=value,
            digest=digest(
                {"kind": kind, "id": identity, "action": action, "at": instant, "actor": actor, "detail": value}
            ),
        )
    )
    queue_source(db, kind, identity)


def request_window(db, case, kind, start, end, device_id=None):
    device_id = device_id or case.device_id
    if not device_id:
        return None
    row = db.scalar(
        select(m.ArchiveWindow).where(
            m.ArchiveWindow.case_id == case.id, m.ArchiveWindow.device_id == device_id, m.ArchiveWindow.kind == kind
        )
    )
    if row is None:
        row = m.ArchiveWindow(case_id=case.id, device_id=device_id, kind=kind, starts_at=start, ends_at=end)
        db.add(row)
        db.flush()
    elif row.starts_at != start or row.ends_at != end or row.status == "superseded":
        row.starts_at = start
        row.ends_at = end
        row.source_revision += 1
        row.status = "pending"
        row.verified = False
    return row


def invalidate_windows(db, device_id, at):
    # Include the 5-minute storage boundary, without rounding original times.
    lower = at.replace(minute=at.minute // 5 * 5, second=0, microsecond=0)
    db.execute(
        update(m.ArchiveWindow)
        .where(
            m.ArchiveWindow.device_id == device_id,
            m.ArchiveWindow.starts_at < lower + timedelta(minutes=5),
            m.ArchiveWindow.ends_at >= lower,
        )
        .values(source_revision=m.ArchiveWindow.source_revision + 1, verified=False, status="pending")
        .execution_options(synchronize_session=False)
    )


def public_columns(row):
    return json_value({column.name: getattr(row, column.name) for column in row.__table__.columns})


def safe_config(value):
    if isinstance(value, dict):
        return {
            key: (
                "<redacted>"
                if any(part in key.lower() for part in ("password", "secret", "token", "credential", "private_key"))
                else safe_config(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [safe_config(item) for item in value]
    return value


def append_sources(db, case, audits, notes, signals):
    by_id = {note.id: note for note in notes}
    linked = set()
    for event in audits:
        note = by_id.get((event.detail or {}).get("note_id"))
        if note and note.author == event.subject:
            linked.add(note.id)
        detail = {
            "audit": public_columns(event),
            "note": public_columns(note) if note and note.author == event.subject else None,
        }
        append_event(db, case, event.action, event.subject, event.created_at, detail, "audit:" + event.id)
    for note in notes:
        if note.id not in linked:
            append_event(
                db,
                case,
                "incident.note",
                note.author,
                note.created_at,
                {"note": public_columns(note)},
                "note:" + note.id,
            )
    for event in signals:
        expected = digest(
            {
                "kind": event.source_kind,
                "id": event.source_id,
                "action": event.action,
                "at": event.occurred_at,
                "actor": event.actor,
                "detail": event.detail,
            }
        )
        if expected != event.digest:
            raise ValueError("Original call signal is damaged")
        append_event(db, case, event.action, event.actor, event.occurred_at, event.detail, "signal:" + event.id)


def sync_source(db, kind, identity):
    from .services import lock

    lock(db, "archive-source:" + kind + ":" + identity)
    if kind == "command":
        command = db.get(m.Command, identity)
        if command:
            for case in db.scalars(
                select(m.ArchiveCase).where(
                    m.ArchiveCase.device_id == command.device_id,
                    m.ArchiveCase.source_kind == "incident",
                    m.ArchiveCase.opened_at <= command.created_at + timedelta(minutes=10),
                    or_(
                        m.ArchiveCase.closed_at.is_(None),
                        m.ArchiveCase.closed_at >= command.created_at - timedelta(minutes=20),
                    ),
                )
            ):
                queue_source(db, "incident", case.source_id)
        return
    source = db.get(m.Incident if kind == "incident" else m.Call, identity)
    if source is None:
        return
    if kind == "incident":
        asset_id = source.asset_id
        device_id = source.device_id
        calls = list(
            db.scalars(select(m.Call).where(m.Call.incident_id == identity).order_by(m.Call.created_at, m.Call.id))
        )
        notes = list(
            db.scalars(select(m.Note).where(m.Note.incident_id == identity).order_by(m.Note.created_at, m.Note.id))
        )
        case_kind = (
            "control"
            if source.category == "check_overdue"
            else "alarm"
            if source.category == "alarm"
            else "fault"
            if source.category == "fault"
            else "identity"
        )
        title = source.title
        closed = source.closed_at
    else:
        device_id = source.device_id
        device = db.get(m.Device, device_id) if device_id else None
        asset_id = device.asset_id if device else None
        calls = [source]
        notes = []
        case_kind = "control" if source.kind == "check" else "call"
        title = (
            ("Kontrollruf" if case_kind == "control" else "Rufversuch")
            + " · "
            + (device.name if device else source.endpoint)
        )
        closed = source.ended_at
        if source.incident_id:
            queue_source(db, "incident", source.incident_id)
    # Bound one source projection. Oversized sources remain queued with an error,
    # never silently truncated or acknowledged as a complete archive.
    targets = [identity] + [c.id for c in calls]
    audits = list(
        db.scalars(
            select(m.Audit).where(m.Audit.target.in_(targets)).order_by(m.Audit.created_at, m.Audit.id).limit(2001)
        )
    )
    signals = list(
        db.scalars(
            select(m.ArchiveSignal)
            .where(
                or_(
                    (m.ArchiveSignal.source_kind == kind) & (m.ArchiveSignal.source_id == identity),
                    (m.ArchiveSignal.source_kind == "call") & (m.ArchiveSignal.source_id.in_([c.id for c in calls])),
                )
            )
            .order_by(m.ArchiveSignal.occurred_at, m.ArchiveSignal.id)
            .limit(2001)
        )
    )
    if max(len(audits), len(signals), len(notes), len(calls)) > 2000:
        raise ValueError("Large case requires paged archive import")
    case = ensure_case(db, case_kind, kind, identity, title, source.created_at, asset_id, device_id)
    context = case.snapshot["context"]
    current_asset = db.get(m.Asset, asset_id) if asset_id else None
    if case.asset_id != asset_id or (current_asset and current_asset.customer_id != case.customer_id):
        append_event(
            db,
            case,
            "source.assignment_changed",
            "archive",
            now(),
            {"reason": "Historical ownership is pinned; later source changes require review."},
            "assignment_changed",
        )
        return
    case.status = "closed" if closed else "open"
    case.closed_at = closed
    commands = []
    if device_id:
        query = select(m.Command).where(
            m.Command.device_id == device_id, m.Command.created_at >= source.created_at - timedelta(minutes=10)
        )
        if closed:
            query = query.where(m.Command.created_at <= closed + timedelta(minutes=20))
        commands = list(db.scalars(query.order_by(m.Command.created_at).limit(201)))
        if len(commands) > 200:
            raise ValueError("Large diagnostic history requires paged archive import")
    content = {
        "context": context,
        "source": public_columns(source),
        "source_kind": kind,
        "calls": [public_columns(c) for c in calls],
        "notes": [public_columns(note) for note in notes],
        "commands": [safe_config(public_columns(command)) for command in commands],
        "audit_count": len(audits),
        "signal_count": len(signals),
        "legacy_intermediate_call_states": bool(calls and not signals),
        "rule_version": "case-archive-1.0",
    }
    append_sources(db, case, audits, notes, signals)
    replace_snapshot(db, case, content, at=closed or source.created_at)
    if kind == "incident" and device_id:
        request_window(
            db, case, "trigger", source.created_at - timedelta(minutes=10), source.created_at + timedelta(minutes=20)
        )
        if closed:
            request_window(db, case, "closure", closed - timedelta(minutes=5), closed + timedelta(minutes=5))
    verify_journal(db, case)


def process_sources(db, limit=4):
    jobs = list(
        db.scalars(
            select(m.ArchiveSourceDirty)
            .where(or_(m.ArchiveSourceDirty.next_attempt_at.is_(None), m.ArchiveSourceDirty.next_attempt_at <= now()))
            .order_by(m.ArchiveSourceDirty.created_at)
            .limit(limit)
        )
    )
    for job in jobs:
        try:
            with db.begin_nested():
                sync_source(db, job.source_kind, job.source_id)
            db.delete(job)
        except Exception as error:
            job.attempts += 1
            job.error = type(error).__name__ + ": " + str(error)[:160]
            job.next_attempt_at = now() + timedelta(minutes=1)
        db.commit()
    # Initial projection of existing calls/incidents, bounded and without rewriting
    # their source timestamps. Changed sources are queued at their write path.
    for model, kind in [(m.Incident, "incident"), (m.Call, "call")]:
        row = db.scalar(
            select(model)
            .where(
                ~select(m.ArchiveCase.id)
                .where(m.ArchiveCase.source_kind == kind, m.ArchiveCase.source_id == model.id)
                .exists(),
                ~select(m.ArchiveSourceDirty.id)
                .where(m.ArchiveSourceDirty.source_kind == kind, m.ArchiveSourceDirty.source_id == model.id)
                .exists(),
            )
            .order_by(model.created_at)
            .limit(1)
        )
        if row:
            queue_source(db, kind, row.id)
    db.commit()
    return len(jobs)


def capture_window(db, window):
    if window.ends_at > now() - timedelta(minutes=2):
        return False
    generation = window.source_revision
    start = window.starts_at.replace(minute=window.starts_at.minute // 5 * 5, second=0, microsecond=0)
    end = window.ends_at.replace(minute=window.ends_at.minute // 5 * 5, second=0, microsecond=0)
    if end < window.ends_at:
        end += timedelta(minutes=5)
    retired = db.scalar(
        select(m.LongTermHour.id)
        .where(
            m.LongTermHour.device_id == window.device_id,
            m.LongTermHour.bucket < end,
            m.LongTermHour.bucket >= start.replace(minute=0),
            m.LongTermHour.raw_retired_at.is_not(None),
        )
        .limit(1)
    )
    if retired:
        raise ValueError("Raw interval has been retired; existing evidence requires a reviewed merge")
    source_hash = hashlib.sha256()
    manifest = []
    chunk = []
    group = None
    count = 0
    first = last = None
    max_gap = 0

    def store_chunk():
        if not chunk:
            return
        value = {"version": 1, "records": chunk}
        data, key, raw_size = pack(value)
        if canonical(unpack(data, key)) != canonical(value):
            raise ValueError("Evidence roundtrip differs")
        existing = db.get(m.ArchiveBlob, key)
        if existing is None:
            db.add(m.ArchiveBlob(id=key, data=data, raw_bytes=raw_size, records=len(chunk)))
        elif bytes(existing.data) != data:
            raise ValueError("Evidence content key collision")
        manifest.append(
            {"blob": key, "records": len(chunk), "first": chunk[0]["effective_at"], "last": chunk[-1]["effective_at"]}
        )
        db.flush()

    from .measurement_reader import interval
    case=db.get(m.ArchiveCase,window.case_id)
    for row in interval(db,window.device_id,start,end,scope=(case.asset_id,case.customer_id)):
        slot = row.effective_at.replace(minute=row.effective_at.minute // 5 * 5, second=0, microsecond=0)
        if chunk and (slot != group or len(chunk) >= 256):
            store_chunk()
            chunk = []
        value = telemetry_value(row)
        chunk.append(value)
        group = slot
        source_hash.update(canonical(value) + b"\n")
        count += 1
        if first is None:
            first = row.effective_at
        if last:
            max_gap = max(max_gap, (row.effective_at - last).total_seconds())
        last = row.effective_at
    store_chunk()
    coverage = json_value(
        {
            "requested_start": window.starts_at,
            "requested_end": window.ends_at,
            "stored_start": start,
            "stored_end": end,
            "first_observation": first,
            "last_observation": last,
            "largest_observed_gap_seconds": max_gap,
            "scope": "all_available_accepted_rows",
            "measurement_continuity_guaranteed": False,
        }
    )
    status = "verified" if count else "unavailable"
    changed = db.execute(
        update(m.ArchiveWindow)
        .where(m.ArchiveWindow.id == window.id, m.ArchiveWindow.source_revision == generation)
        .values(
            manifest=manifest,
            source_hash=source_hash.hexdigest(),
            records=count,
            coverage=coverage,
            verified=bool(count),
            status=status,
            revision=m.ArchiveWindow.revision + 1,
            checked_at=now(),
        )
        .execution_options(synchronize_session=False)
    )
    if changed.rowcount != 1:
        raise CaptureChanged("New source arrived during evidence capture")
    db.refresh(window)
    case = db.get(m.ArchiveCase, window.case_id)
    append_event(
        db,
        case,
        "evidence." + status,
        "archive",
        now(),
        {
            "window_id": window.id,
            "manifest": manifest,
            "source_hash": window.source_hash,
            "records": count,
            "coverage": coverage,
        },
        "window:" + window.id + ":" + str(generation),
    )
    return True


def process_windows(db, limit=1):
    windows = list(
        db.scalars(
            select(m.ArchiveWindow)
            .where(
                or_(
                    m.ArchiveWindow.status == "pending",
                    (m.ArchiveWindow.status == "error") & (m.ArchiveWindow.checked_at < now() - timedelta(minutes=5)),
                ),
                m.ArchiveWindow.ends_at <= now() - timedelta(minutes=2),
            )
            .order_by(m.ArchiveWindow.ends_at)
            .limit(limit)
        )
    )
    for window in windows:
        try:
            with db.begin_nested():
                capture_window(db, window)
        except CaptureChanged:
            pass
        except Exception as error:
            window.status = "error"
            window.verified = False
            window.checked_at = now()
            window.coverage = {**window.coverage, "error": type(error).__name__ + ": " + str(error)[:160]}
        db.commit()
    return len(windows)


def read_window(db, window):
    if not window.verified:
        raise ValueError("Evidence window has not been verified")
    count = 0
    checksum = hashlib.sha256()
    for part in window.manifest:
        blob = db.get(m.ArchiveBlob, part["blob"])
        if blob is None:
            raise ValueError("Referenced evidence blob is missing")
        value = unpack(bytes(blob.data), blob.id)
        if value.get("version") != 1 or len(value.get("records", [])) != part["records"]:
            raise ValueError("Evidence manifest differs")
        for row in value["records"]:
            if row.get("device_id") != window.device_id:
                raise ValueError("Evidence device scope differs")
            checksum.update(canonical(row) + b"\n")
            count += 1
            yield row
    if count != window.records or checksum.hexdigest() != window.source_hash:
        raise ValueError("Evidence source checksum differs")
