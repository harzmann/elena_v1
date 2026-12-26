"""Copyright (c) 2026 Jörg Harzmann. Bounded exact blobs and append-only case journals."""

from datetime import datetime
import hashlib
import json
import zlib
from sqlalchemy import select
from . import models as m
from .db import now

MAX_RAW = 16 * 1024 * 1024
RULE = "archive-1.0"


def canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
        default=lambda v: v.isoformat() if isinstance(v, datetime) else unsupported(v),
    ).encode("utf-8")


def unsupported(value):
    raise ValueError("Unsupported archive value: " + type(value).__name__)


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def json_value(value):
    return json.loads(canonical(value))


def pack(value):
    raw = canonical(value)
    if len(raw) > MAX_RAW:
        raise ValueError("Archive portion exceeds bounded raw size")
    data = zlib.compress(raw, 6)
    return data, hashlib.sha256(data).hexdigest(), len(raw)


def unpack(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Archive checksum differs")
    reader = zlib.decompressobj()
    try:
        raw = reader.decompress(data, MAX_RAW + 1)
    except zlib.error as exc:
        raise ValueError("Invalid compressed archive blob") from exc
    if len(raw) > MAX_RAW or not reader.eof or reader.unused_data or reader.unconsumed_tail:
        raise ValueError("Invalid or oversized archive blob")
    return json.loads(raw)


def telemetry_value(row):
    return json_value({column.name: getattr(row, column.name) for column in m.Telemetry.__table__.columns})


def asset_snapshot(db, asset_id, device_id=None):
    asset = db.get(m.Asset, asset_id) if asset_id else None
    device = db.get(m.Device, device_id) if device_id else None
    return json_value(
        {
            "captured_at": now(),
            "basis": "state_at_archiving",
            "asset": {
                key: getattr(asset, key)
                for key in (
                    "id",
                    "customer_id",
                    "name",
                    "address",
                    "revision",
                    "floors",
                    "contacts",
                    "rescue_instructions",
                )
            }
            if asset
            else None,
            "device": {
                key: getattr(device, key)
                for key in (
                    "id",
                    "asset_id",
                    "name",
                    "kind",
                    "revision",
                    "manufacturer",
                    "model",
                    "serial_number",
                    "p100_id",
                )
            }
            if device
            else None,
        }
    )


def append_event(db, case, action, actor, at, detail, source):
    from .services import lock

    lock(db, "archive-case:" + case.id)
    body = json_value(detail)
    source_key = digest({"case": case.id, "source": source, "action": action, "detail": body})
    if db.scalar(select(m.ArchiveJournal.id).where(m.ArchiveJournal.source_key == source_key)):
        return
    previous = db.scalar(
        select(m.ArchiveJournal)
        .where(m.ArchiveJournal.case_id == case.id)
        .order_by(m.ArchiveJournal.position.desc())
        .limit(1)
    )
    position = previous.position + 1 if previous else 1
    prior = previous.digest if previous else ""
    envelope = {
        "case_id": case.id,
        "position": position,
        "source_key": source_key,
        "action": action,
        "actor": actor,
        "occurred_at": at,
        "detail": body,
        "previous_hash": prior,
    }
    db.add(m.ArchiveJournal(**envelope, digest=digest(envelope)))
    case.event_count = position
    db.flush()


def verify_journal(db, case):
    previous = ""
    position = 0
    last_snapshot = None
    for row in db.scalars(
        select(m.ArchiveJournal).where(m.ArchiveJournal.case_id == case.id).order_by(m.ArchiveJournal.position)
    ):
        value = {
            key: getattr(row, key)
            for key in (
                "case_id",
                "position",
                "source_key",
                "action",
                "actor",
                "occurred_at",
                "detail",
                "previous_hash",
            )
        }
        if row.position != position + 1 or row.previous_hash != previous or digest(value) != row.digest:
            raise ValueError("Archive journal integrity check failed")
        previous = row.digest
        position = row.position
        if "snapshot_hash" in row.detail:
            last_snapshot = row.detail["snapshot_hash"]
    if position != case.event_count or digest(case.snapshot) != case.snapshot_hash:
        raise ValueError("Archive case snapshot integrity check failed")
    if last_snapshot is not None and last_snapshot != case.snapshot_hash:
        raise ValueError("Archive snapshot is not the last journal revision")
    return True


def queue_source(db, kind, identity):
    from .services import lock

    lock(db, "archive-source:" + kind + ":" + identity)
    if not db.scalar(
        select(m.ArchiveSourceDirty.id).where(
            m.ArchiveSourceDirty.source_kind == kind, m.ArchiveSourceDirty.source_id == identity
        )
    ):
        db.add(m.ArchiveSourceDirty(source_kind=kind, source_id=identity))


def ensure_case(
    db, kind, source_kind, source_id, title, opened_at, asset_id=None, device_id=None, customer_id=None, actor="archive"
):
    from .services import lock

    lock(db, "archive-source:" + source_kind + ":" + source_id)
    case = db.scalar(
        select(m.ArchiveCase).where(m.ArchiveCase.source_kind == source_kind, m.ArchiveCase.source_id == source_id)
    )
    if case:
        return case
    asset = db.get(m.Asset, asset_id) if asset_id else None
    snapshot = {"rule_version": RULE, "context": asset_snapshot(db, asset_id, device_id)}
    case = m.ArchiveCase(
        kind=kind,
        source_kind=source_kind,
        source_id=source_id,
        title=title,
        opened_at=opened_at,
        asset_id=asset_id,
        device_id=device_id,
        customer_id=customer_id or (asset.customer_id if asset else None),
        created_by=actor,
        snapshot=snapshot,
        snapshot_hash=digest(snapshot),
    )
    db.add(case)
    db.flush()
    return case


def replace_snapshot(db, case, content, action="source.updated", actor="archive", at=None):
    value = json_value(content)
    checksum = digest(value)
    if case.snapshot_hash == checksum:
        return False
    old_hash = case.snapshot_hash
    case.snapshot = value
    case.snapshot_hash = checksum
    case.revision += 1
    case.updated_at = now()
    append_event(
        db,
        case,
        action,
        actor,
        at or now(),
        {"previous_hash": old_hash, "snapshot_hash": checksum, "snapshot": value},
        checksum,
    )
    return True
