"""Copyright (c) 2026 Jörg Harzmann. Atomic verified publication of raw blocks and durable identity receipts."""

from datetime import datetime, timedelta
import hashlib
import uuid
from sqlalchemy import select, or_, and_, func, delete
from sqlalchemy.orm import defer
from . import models as m
from .db import now
from .archive_store import canonical, digest, pack, unpack, telemetry_value
from . import receipt_codec as rc

LIMIT = 512
META = (
    "id",
    "device_id",
    "asset_id",
    "customer_id",
    "first_effective",
    "last_effective",
    "first_received",
    "last_received",
    "records",
    "codec",
    "data_hash",
    "source_hash",
)


def block_metadata(block):
    return {key: getattr(block, key) for key in META}


def rows_hash(rows):
    value = hashlib.sha256()
    for row in rows:
        value.update(canonical(row) + b"\n")
    return value.hexdigest()


def receipt_rows(row):
    if not row.verified or hashlib.sha256(row.event_bloom).digest() != row.bloom_hash:
        raise ValueError("Receipt filter is unverified or damaged")
    values = rc.decode(bytes(row.event_keys), bytes(row.data), row.keys_hash, row.data_hash)
    if (
        len(values) != row.records
        or min(v["sequence"] for v in values) != row.min_sequence
        or max(v["sequence"] for v in values) != row.max_sequence
    ):
        raise ValueError("Receipt sequence manifest differs")
    if (
        min(datetime.fromisoformat(v["received_at"]) for v in values) != row.first_received
        or max(datetime.fromisoformat(v["received_at"]) for v in values) != row.last_received
    ):
        raise ValueError("Receipt time manifest differs")
    if rc.bloom([uuid.UUID(v["event_id"]).bytes for v in values]) != row.event_bloom:
        raise ValueError("Receipt filter differs from exact keys")
    return values


def find_receipt(db, device_id, event_id, boot_id, sequence):
    key = uuid.UUID(str(event_id)).bytes
    by_sequence = (
        (m.MeasurementReceipt.boot_id == boot_id)
        & (m.MeasurementReceipt.min_sequence <= sequence)
        & (m.MeasurementReceipt.max_sequence >= sequence)
    )
    query = select(m.MeasurementReceipt).where(m.MeasurementReceipt.device_id == device_id)
    if db.bind.dialect.name == "postgresql":
        matches = [
            func.get_byte(m.MeasurementReceipt.event_bloom, b // 8).op("&")(1 << (b % 8)) != 0 for b in rc.bits(key)
        ]
        # A corrupt negative filter must be examined, never used to hide a replay.
        query = query.where(
            or_(
                by_sequence,
                func.sha256(m.MeasurementReceipt.event_bloom) != m.MeasurementReceipt.bloom_hash,
                and_(*matches),
            )
        )
    candidates = db.scalars(query.options(defer(m.MeasurementReceipt.data), defer(m.MeasurementReceipt.event_keys)))
    found = []
    for row in candidates:
        if hashlib.sha256(row.event_bloom).digest() != row.bloom_hash:
            raise ValueError("Receipt filter checksum differs")
        seq_candidate = row.boot_id == boot_id and row.min_sequence <= sequence <= row.max_sequence
        if not seq_candidate and not rc.maybe(row.event_bloom, key):
            continue
        keys = bytes(row.event_keys)
        if rc.sha(keys) != row.keys_hash or len(keys) != 16 * row.records:
            raise ValueError("Receipt key directory checksum differs")
        if not seq_candidate and rc.find(keys, key) is None:
            continue
        for value in receipt_rows(row):
            if value["event_id"] == str(event_id) or (row.boot_id == boot_id and value["sequence"] == sequence):
                found.append(
                    {
                        **value,
                        "boot_id": row.boot_id,
                        "device_id": row.device_id,
                        "receipt_id": row.id,
                        "source_hash": row.source_hash,
                    }
                )
    if len(found) > 1:
        raise ValueError("Identity occurs in multiple durable receipts")
    return found[0] if found else None


def verify_duplicate_storage(db, saved):
    from .archive_retention import raw_retirement_released

    block = db.get(m.MeasurementBlock, saved["receipt_id"])
    if block is None:
        if raw_retirement_released() and datetime.fromisoformat(saved["received_at"]) < now() - timedelta(days=3):
            return
        raise ValueError("Acknowledged raw block is missing before retention release")
    if block.source_hash != saved["source_hash"]:
        raise ValueError("Receipt is detached from its raw source")
    fingerprint = (
        id(db.get_transaction()),
        block.id,
        block.verified,
        block.metadata_hash,
        rc.sha(block.data),
        digest(block_metadata(block)),
    )
    cache = db.info.setdefault("verified_duplicate_blocks", {})
    if fingerprint not in cache:
        # A session may process many retries, but verification is shared only
        # inside the same transaction and for these actual immutable bytes.
        values = read_block(block)
        cache.clear()
        cache[fingerprint] = {(v["boot_id"], v["sequence"], v["event_id"], v["digest"]) for v in values}
    if (saved["boot_id"], saved["sequence"], saved["event_id"], saved["digest"]) not in cache[fingerprint]:
        raise ValueError("Receipt identity is absent from its raw source")


def add_range(ranges, sequence):
    # Sparse gaps remain gaps. A high-water mark alone is never duplicate proof.
    left = sequence
    right = sequence
    result = []
    placed = False
    for start, end in ranges:
        if end + 1 < left:
            result.append([start, end])
        elif right + 1 < start:
            if not placed:
                result.append([left, right])
                placed = True
            result.append([start, end])
        else:
            left = min(left, start)
            right = max(right, end)
    if not placed:
        result.append([left, right])
    return result


def register_boot(db, values):
    if not values:
        return
    device, boot = values[0]["device_id"], values[0]["boot_id"]
    ledger = db.get(m.MeasurementBoot, (device, boot))
    ranges = unpack(bytes(ledger.ranges), ledger.ranges_hash) if ledger else []
    for value in values:
        ranges = add_range(ranges, value["sequence"])
    if ledger is None:
        ledger = m.MeasurementBoot(device_id=device, boot_id=boot, high_sequence=-1)
        db.add(ledger)
    newest = max(values, key=lambda v: v["sequence"])
    if newest["sequence"] > ledger.high_sequence:
        ledger.anchor, ledger.anchor_hash, _ = pack(newest)
        ledger.high_sequence = newest["sequence"]
    ledger.ranges, ledger.ranges_hash, _ = pack(ranges)
    ledger.updated_at = now()
    db.flush()


def sequence_seen(db, device, boot, sequence):
    ledger = db.get(m.MeasurementBoot, (device, boot))
    return bool(ledger and any(a <= sequence <= b for a, b in unpack(bytes(ledger.ranges), ledger.ranges_hash)))


def boot_anchor(db, device, boot):
    ledger = db.get(m.MeasurementBoot, (device, boot))
    return unpack(bytes(ledger.anchor), ledger.anchor_hash) if ledger else None


def queue_row(db, row):
    db.add(m.MeasurementQueue(telemetry_id=row.id, device_id=row.device_id))
    register_boot(db, [telemetry_value(row)])


def scan_legacy(db, limit=2048):
    state = db.get(m.MeasurementState, "legacy-v1")
    if state is None:
        state = m.MeasurementState(id="legacy-v1", cursor="", completed=False)
        db.add(state)
        db.flush()
    if state.completed:
        return 0
    rows = list(
        db.execute(
            select(m.Telemetry.id, m.Telemetry.device_id)
            .where(m.Telemetry.id > state.cursor)
            .order_by(m.Telemetry.id)
            .limit(limit)
        )
    )
    existing = set(
        db.scalars(
            select(m.MeasurementQueue.telemetry_id).where(m.MeasurementQueue.telemetry_id.in_([r.id for r in rows]))
        )
    )
    for row in rows:
        if row.id not in existing:
            db.add(m.MeasurementQueue(telemetry_id=row.id, device_id=row.device_id))
    if rows:
        state.cursor = rows[-1].id
    state.completed = len(rows) < limit
    state.updated_at = now()
    db.commit()
    return len(rows)


def read_block(row):
    from .measurement_blocks.codec import decode

    if not row.verified or digest(block_metadata(row)) != row.metadata_hash or rc.sha(row.data) != row.data_hash:
        raise ValueError("Measurement block manifest or checksum differs")
    if not bytes(row.data).startswith(row.codec.encode("ascii")):
        raise ValueError("Measurement codec manifest differs")
    values = decode(bytes(row.data))
    if (
        len(values) != row.records
        or rows_hash(values) != row.source_hash
        or any(v["device_id"] != row.device_id for v in values)
    ):
        raise ValueError("Measurement block source differs")
    times = [datetime.fromisoformat(v["effective_at"]) for v in values]
    receipts = [datetime.fromisoformat(v["received_at"]) for v in values]
    if (min(times), max(times), min(receipts), max(receipts)) != (
        row.first_effective,
        row.last_effective,
        row.first_received,
        row.last_received,
    ):
        raise ValueError("Measurement block time index differs")
    return values


def prepare(values):
    from .measurement_blocks.codec import encode, decode

    values = sorted(values, key=lambda v: (v["sequence"], v["id"]))
    blob = encode(values, version=3)
    if [canonical(v) for v in decode(blob)] != [canonical(v) for v in values]:
        raise ValueError("Measurement block roundtrip differs")
    index = rc.encode(values)
    actual = rc.decode(index["event_keys"], index["data"], index["keys_hash"], index["data_hash"])
    expected = sorted(
        [
            {key: v[key] for key in ("event_id", "sequence", "digest", "quality", "received_at", "effective_at")}
            for v in values
        ],
        key=lambda v: v["event_id"],
    )
    if actual != expected:
        raise ValueError("Identity receipt roundtrip differs")
    return values, blob, index


def publish(db, values, blob, index, *, remove_hot=False):
    from .services import lock

    device_id = values[0]["device_id"]
    lock(db, "device:" + device_id)
    ids = [v["id"] for v in values]
    original = list(
        db.scalars(select(m.Telemetry).where(m.Telemetry.id.in_(ids)).order_by(m.Telemetry.sequence, m.Telemetry.id))
    )
    if [telemetry_value(row) for row in original] != values:
        raise ValueError("Hot source changed before block publication")
    already = existing_sequences(
        db, device_id, values[0]["boot_id"], min(v["sequence"] for v in values), max(v["sequence"] for v in values)
    )
    if any(v["sequence"] in already for v in values):
        raise ValueError("Concurrent block publication; retry from queue")
    device = db.get(m.Device, device_id)
    asset = db.get(m.Asset, device.asset_id)
    identity = str(uuid.uuid4())
    checksum = rows_hash(values)
    receipt = m.MeasurementReceipt(
        id=identity,
        device_id=device_id,
        boot_id=values[0]["boot_id"],
        min_sequence=min(v["sequence"] for v in values),
        max_sequence=max(v["sequence"] for v in values),
        first_received=min(r.received_at for r in original),
        last_received=max(r.received_at for r in original),
        records=len(values),
        source_hash=checksum,
        verified=True,
        **index,
    )
    block = m.MeasurementBlock(
        id=identity,
        device_id=device_id,
        asset_id=asset.id,
        customer_id=asset.customer_id,
        first_effective=min(r.effective_at for r in original),
        last_effective=max(r.effective_at for r in original),
        first_received=receipt.first_received,
        last_received=receipt.last_received,
        records=len(values),
        codec=blob[:8].decode("ascii"),
        data=blob,
        data_hash=rc.sha(blob),
        source_hash=checksum,
        verified=True,
    )
    block.metadata_hash = digest(block_metadata(block))
    db.add_all([receipt, block])
    db.flush()
    if read_block(block) != values or len(receipt_rows(receipt)) != len(values):
        raise ValueError("Published readback differs")
    register_boot(db, values)
    from .services import mark_dirty

    buckets = {datetime.fromisoformat(v["effective_at"]).replace(minute=0, second=0, microsecond=0) for v in values}
    present = set(
        db.scalars(
            select(m.LongTermHour.bucket).where(
                m.LongTermHour.device_id == device_id, m.LongTermHour.bucket.in_(buckets), m.LongTermHour.verified
            )
        )
    )
    for bucket in buckets - present:
        mark_dirty(db, device_id, bucket)
    db.execute(delete(m.MeasurementQueue).where(m.MeasurementQueue.telemetry_id.in_(ids)))
    if remove_hot:
        db.execute(delete(m.Telemetry).where(m.Telemetry.id.in_(ids)))
    db.flush()
    return identity


def existing_sequences(db, device, boot, first, last):
    result = {}
    for receipt in db.scalars(
        select(m.MeasurementReceipt).where(
            m.MeasurementReceipt.device_id == device,
            m.MeasurementReceipt.boot_id == boot,
            m.MeasurementReceipt.min_sequence <= last,
            m.MeasurementReceipt.max_sequence >= first,
        )
    ):
        for value in receipt_rows(receipt):
            if value["sequence"] in result:
                raise ValueError("Duplicate sequence in receipt archive")
            result[value["sequence"]] = {**value, "receipt_id": receipt.id}
    return result


def compact_once(db, *, force=False, remove_hot=False):
    from .settings import settings

    if remove_hot and not settings().measurement_hot_compaction_enabled:
        raise ValueError("Hot compaction is not enabled")
    before = now() if force else now() - timedelta(minutes=15)
    query = (
        select(m.Telemetry)
        .join(m.MeasurementQueue, m.MeasurementQueue.telemetry_id == m.Telemetry.id)
        .where(or_(m.MeasurementQueue.retry_at.is_(None), m.MeasurementQueue.retry_at <= now()))
    )
    first = db.scalar(
        query.where(m.Telemetry.received_at <= before).order_by(m.MeasurementQueue.created_at, m.Telemetry.id).limit(1)
    )
    if first is None:
        return 0
    values = [
        telemetry_value(row)
        for row in db.scalars(
            query.where(m.Telemetry.device_id == first.device_id, m.Telemetry.boot_id == first.boot_id)
            .order_by(m.Telemetry.sequence, m.Telemetry.id)
            .limit(LIMIT)
        )
    ]
    old = existing_sequences(
        db, first.device_id, first.boot_id, min(v["sequence"] for v in values), max(v["sequence"] for v in values)
    )
    fresh = []
    duplicates = []
    for value in values:
        saved = old.get(value["sequence"])
        if saved:
            if any(
                saved[key] != value[key] for key in ("event_id", "digest", "quality", "received_at", "effective_at")
            ):
                raise ValueError("Existing receipt conflicts with source")
            duplicates.append(value["id"])
        else:
            fresh.append(value)
    if duplicates:
        if remove_hot:
            from .services import lock

            lock(db, "device:" + first.device_id)
            copied = {}
            for identity in {old[v["sequence"]]["receipt_id"] for v in values if v["id"] in duplicates}:
                block = db.get(m.MeasurementBlock, identity)
                if block is None:
                    raise ValueError("Lossless raw block is missing; hot copy is retained")
                for value in read_block(block):
                    copied[value["id"]] = value
            current = list(db.scalars(select(m.Telemetry).where(m.Telemetry.id.in_(duplicates))))
            for row in current:
                if telemetry_value(row) != copied.get(row.id):
                    raise ValueError("Hot duplicate differs from its verified raw block")
            db.execute(delete(m.Telemetry).where(m.Telemetry.id.in_(duplicates)))
        db.execute(delete(m.MeasurementQueue).where(m.MeasurementQueue.telemetry_id.in_(duplicates)))
        db.commit()
    # Compression has no database transaction or device lock. Ingestion and
    # control-call deadlines never wait behind an expensive encoder.
    db.commit()
    if fresh:
        prepared, blob, index = prepare(fresh)
        publish(db, prepared, blob, index, remove_hot=remove_hot)
        db.commit()
    return len(values)


def process_handoff(db):
    from .settings import settings
    import shutil

    cfg = settings()
    if cfg.environment == "production" and shutil.disk_usage(cfg.disk_path).free < cfg.min_free_bytes + 1024**3:
        return 0
    # One consumer; the lease is nonblocking and separate from all device locks.
    lease = None
    if db.bind.dialect.name == "postgresql":
        lease = db.get_bind().connect().execution_options(isolation_level="AUTOCOMMIT")
        acquired = lease.scalar(select(func.pg_try_advisory_lock(20871123488)))
        if not acquired:
            lease.close()
            return 0
    try:
        # Bound the migration queue as well as each codec batch. New messages
        # retain their atomic handoff even while the legacy scan is throttled.
        pending = db.scalar(select(func.count()).select_from(m.MeasurementQueue)) or 0
        if pending <= max(4096, cfg.max_devices * 1024):
            scan_legacy(db, limit=2048)
        try:
            result = compact_once(db, remove_hot=settings().measurement_hot_compaction_enabled)
            state = db.get(m.MeasurementState, "compactor")
            if state and state.detail.get("message"):
                state.detail = {"last_error": state.detail, "resolved_at": now().isoformat()}
                state.updated_at = now()
                db.commit()
            return result
        except Exception as exc:
            db.rollback()
            state = db.get(m.MeasurementState, "compactor")
            if state is None:
                state = m.MeasurementState(id="compactor")
                db.add(state)
            state.detail = {"error_type": type(exc).__name__, "message": str(exc)[:160], "at": now().isoformat()}
            state.updated_at = now()
            db.commit()
            raise
    finally:
        if db.bind.dialect.name == "postgresql":
            try:
                lease.execute(select(func.pg_advisory_unlock(20871123488)))
            finally:
                lease.close()
