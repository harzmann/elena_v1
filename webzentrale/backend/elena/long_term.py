"""Copyright (c) 2026 Jörg Harzmann. Versioned hourly evidence independent of raw telemetry lifetime."""

from collections import Counter, defaultdict
from datetime import timedelta
import hashlib
from sqlalchemy import select
from . import models as m
from .db import now
from .archive_store import canonical, digest, json_value, pack, unpack, telemetry_value

VERSION = "long-term-1.0"
BAD = {"unknown", "estimated", "time_unknown", "time_skew"}
AGG_FIELDS = (
    "samples",
    "trips",
    "load_sum",
    "load_samples",
    "max_load",
    "fault_samples",
    "observed_seconds",
    "moving_seconds",
    "floor_arrivals",
    "quality_counts",
    "sources",
    "counter_seconds",
    "counter_invalid",
    "fault_episodes",
)


def get_hour(db, device, bucket):
    return db.scalar(select(m.LongTermHour).where(m.LongTermHour.device_id == device, m.LongTermHour.bucket == bucket))


def mark_review(db, hour, reason):
    hour.needs_review = True
    hour.review_reason = reason
    hour.verified = False
    aggregate = db.scalar(
        select(m.Aggregate).where(m.Aggregate.device_id == hour.device_id, m.Aggregate.bucket == hour.bucket)
    )
    if aggregate:
        aggregate.quality_counts = {**aggregate.quality_counts, "archive_review": 1}


def can_rebuild(db, device, bucket):
    saved = get_hour(db, device, bucket)
    if not saved:
        return True
    source = db.get(m.Device, device)
    asset = db.get(m.Asset, source.asset_id)
    if saved.raw_retired_at is not None:
        mark_review(db, saved, "raw_history_retired")
        return False
    if saved.asset_id != source.asset_id or saved.customer_id != asset.customer_id:
        mark_review(db, saved, "historical_assignment_changed")
        return False
    return True


def usable(row):
    return (
        row
        and not BAD.intersection(row.quality)
        and row.payload.get("_v2", {}).get("acquisition", {}).get("connection", "online") == "online"
    )


def anchor(row):
    if not row:
        return None
    keys = ("trips", "counter_bits", "counter_epoch", "trips_resolution", "moving", "speed_mm_s", "fault", "floor")
    return json_value(
        {
            "at": row.effective_at,
            "measured_at": row.measured_at,
            "boot": row.boot_id,
            "sequence": row.sequence,
            "quality": row.quality,
            "values": {key: row.payload[key] for key in keys if key in row.payload},
        }
    )


def counter_fact(previous, current):
    if not previous or previous.boot_id != current.boot_id or current.sequence <= previous.sequence:
        return None
    old, new = previous.payload, current.payload
    before, after = old.get("trips"), new.get("trips")
    seconds = (current.effective_at - previous.effective_at).total_seconds()
    bits = new.get("counter_bits", 32)
    resolution = new.get("trips_resolution", 1)
    if (
        before is None
        or after is None
        or old.get("counter_bits", 32) != bits
        or old.get("counter_epoch") != new.get("counter_epoch")
        or old.get("trips_resolution", 1) != resolution
    ):
        return None
    delta = ((after - before) % (2**bits)) * resolution
    valid = 0 < seconds <= 3600 and delta <= max(resolution, int(seconds / 2) + resolution - 1)
    if delta == 0 and valid:
        return None
    return json_value(
        {
            "kind": "counter_interval",
            "from": previous.effective_at,
            "to": current.effective_at,
            "boot": current.boot_id,
            "sequence": [previous.sequence, current.sequence],
            "delta": delta if valid else None,
            "raw_delta": delta,
            "valid": valid,
            "resolution": resolution,
            "counter_epoch": new.get("counter_epoch"),
            "arrival_floor": new.get("floor")
            if valid and delta == 1 and resolution == 1 and new.get("floor") is not None and new["floor"] >= 0
            else None,
            "quality": sorted(set(previous.quality + current.quality)),
            "timing": "observed_counter_interval",
        }
    )


def save_hour(db, device_id, bucket, rows, previous, aggregate):
    device = db.get(m.Device, device_id)
    asset = db.get(m.Asset, device.asset_id)
    source = hashlib.sha256()
    source.update(canonical({"previous": telemetry_value(previous) if previous else None}) + b"\n")
    for row in rows:
        source.update(canonical(telemetry_value(row)) + b"\n")
    checksum = source.hexdigest()
    saved = get_hour(db, device_id, bucket)
    if (
        saved
        and saved.source_hash == checksum
        and saved.rule_version == VERSION
        and saved.verified
        and not saved.needs_review
    ):
        verify_hour(saved)
        return saved
    facts = []
    histogram = Counter()
    point_quality = defaultdict(Counter)
    weighted_sum = load_seconds = fault_seconds = 0.0
    confirmed = 0
    prev = previous
    for row in rows:
        metrics = row.payload
        value = metrics.get("load_pct")
        label = "unknown"
        if value is not None and usable(row):
            label = (
                "100+"
                if value > 100
                else "75-100"
                if value >= 75
                else "50-75"
                if value >= 50
                else "25-50"
                if value >= 25
                else "0-25"
            )
        histogram[label] += 1
        for key, point in metrics.get("_v2", {}).get("points", {}).items():
            point_quality[key][point.get("status", "unknown")] += 1
        fact = counter_fact(prev, row)
        if fact:
            facts.append(fact)
            if fact["valid"]:
                confirmed += fact["delta"]
        if prev:
            seconds = (row.effective_at - prev.effective_at).total_seconds()
            duration = max(0, (row.effective_at - max(prev.effective_at, bucket)).total_seconds())
            if (
                row.boot_id != prev.boot_id
                or row.sequence <= prev.sequence
                or seconds > 180
                or not usable(row)
                or not usable(prev)
            ):
                gap = json_value(
                    {
                        "kind": "observation_gap",
                        "from": prev.effective_at,
                        "to": row.effective_at,
                        "reason": "boot_changed"
                        if row.boot_id != prev.boot_id
                        else "sequence_regressed"
                        if row.sequence <= prev.sequence
                        else "long_interval"
                        if seconds > 180
                        else "quality",
                        "quality": sorted(set(prev.quality + row.quality)),
                    }
                )
                prior = facts[-1] if facts else {}
                if (
                    prior.get("kind") == "observation_gap"
                    and prior["to"] == gap["from"]
                    and prior["reason"] == gap["reason"]
                    and prior["quality"] == gap["quality"]
                ):
                    prior["to"] = gap["to"]
                else:
                    facts.append(gap)
            elif 0 < seconds <= 180:
                old_load = prev.payload.get("load_pct")
                if old_load is not None:
                    weighted_sum += old_load * duration
                    load_seconds += duration
                if prev.payload.get("fault") not in (None, 0, "0", "None", "none", "", "Normal"):
                    fault_seconds += duration
        prev = row
    if confirmed != aggregate.trips:
        raise ValueError("Long-term counter facts disagree with the hourly aggregate")
    value = {
        "version": VERSION,
        "bucket": bucket,
        "device_id": device_id,
        "first_anchor": anchor(previous),
        "last_anchor": anchor(rows[-1] if rows else previous),
        "facts": facts,
    }
    blob, blob_hash, _ = pack(value)
    if canonical(unpack(blob, blob_hash)) != canonical(value):
        raise ValueError("Long-term fact roundtrip differs")
    summary = json_value(
        {
            "aggregate": {key: getattr(aggregate, key) for key in AGG_FIELDS},
            "load_histogram": dict(histogram),
            "point_quality": {k: dict(v) for k, v in point_quality.items()},
            "weighted_load_sum": weighted_sum,
            "load_observed_seconds": load_seconds,
            "fault_observed_seconds": fault_seconds,
            "source_samples": len(rows),
            "simulation": bool(any("simulated" in r.quality for r in rows)),
            "rule_version": VERSION,
            "ownership_basis": "captured_at_archiving",
        }
    )
    if saved is None:
        saved = m.LongTermHour(
            device_id=device_id, asset_id=asset.id, customer_id=asset.customer_id, bucket=bucket, revision=1
        )
        db.add(saved)
    else:
        saved.revision += 1
    saved.source_hash = checksum
    saved.source_samples = len(rows)
    saved.rule_version = VERSION
    saved.summary = summary
    saved.summary_hash = digest(summary)
    saved.facts = blob
    saved.facts_hash = blob_hash
    saved.facts_count = len(facts)
    saved.verified = True
    saved.needs_review = False
    saved.review_reason = ""
    saved.updated_at = now()
    db.flush()
    verify_hour(saved)
    from .fault_archive import project_hour

    project_hour(db, device, bucket, rows, previous)
    return saved


def verify_hour(row):
    if not row.verified or row.needs_review or digest(row.summary) != row.summary_hash:
        raise ValueError("Long-term summary is incomplete or damaged")
    value = unpack(bytes(row.facts), row.facts_hash)
    if value.get("version") != row.rule_version or len(value.get("facts", [])) != row.facts_count:
        raise ValueError("Long-term fact manifest differs")
    return value


def queue_backfill(db, limit=1):
    from .services import mark_dirty

    # Datetime arithmetic in SQLite differs; use the indexed aggregate candidates,
    # then perform the explicit portable source lookup on each bounded candidate.
    candidates = db.scalars(
        select(m.Aggregate)
        .where(
            ~select(m.LongTermHour.id)
            .where(m.LongTermHour.device_id == m.Aggregate.device_id, m.LongTermHour.bucket == m.Aggregate.bucket)
            .exists(),
            m.Aggregate.bucket >= now() - timedelta(days=30),
        )
        .order_by(m.Aggregate.bucket)
        .limit(10)
    )
    queued = 0
    for row in candidates:
        from .measurement_reader import has_hour
        if has_hour(db,row.device_id,row.bucket):
            mark_dirty(db, row.device_id, row.bucket)
            queued += 1
            if queued >= limit:
                break
        else:
            device = db.get(m.Device, row.device_id)
            asset = db.get(m.Asset, device.asset_id)
            value = {"version": VERSION, "bucket": row.bucket, "device_id": row.device_id, "facts": []}
            blob, key, _ = pack(value)
            summary = json_value(
                {
                    "aggregate": {name: getattr(row, name) for name in AGG_FIELDS},
                    "rule_version": VERSION,
                    "basis": "legacy_aggregate_without_raw_evidence",
                }
            )
            db.add(
                m.LongTermHour(
                    device_id=device.id,
                    asset_id=asset.id,
                    customer_id=asset.customer_id,
                    bucket=row.bucket,
                    rule_version=VERSION,
                    source_hash="",
                    source_samples=0,
                    summary=summary,
                    summary_hash=digest(summary),
                    facts=blob,
                    facts_hash=key,
                    facts_count=0,
                    verified=False,
                    needs_review=True,
                    review_reason="source_unavailable",
                    raw_retired_at=now(),
                )
            )
    return queued
