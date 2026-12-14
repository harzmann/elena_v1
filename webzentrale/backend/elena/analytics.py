from collections import Counter, defaultdict
from datetime import timedelta
from sqlalchemy import select, delete
from .db import now
from .models import Aggregate, Asset, Audit, Call, Command, Device, DirtyBucket, Incident, Telemetry, WebTicket
from .services import lock, open_incident
from .settings import settings


def rollup(db, device_id, bucket):
    lock(db, "device:" + device_id)
    end = bucket + timedelta(hours=1)
    rows = list(
        db.scalars(
            select(Telemetry)
            .where(Telemetry.device_id == device_id, Telemetry.effective_at >= bucket, Telemetry.effective_at < end)
            .order_by(Telemetry.effective_at, Telemetry.sequence)
        )
    )
    row = db.scalar(select(Aggregate).where(Aggregate.device_id == device_id, Aggregate.bucket == bucket))
    if row is None:
        row = Aggregate(device_id=device_id, bucket=bucket)
        db.add(row)
    row.samples = row.trips = row.load_samples = row.fault_samples = 0
    row.load_sum = row.max_load = row.observed_seconds = row.moving_seconds = 0
    floors, qualities, sources = Counter(), Counter(), Counter()
    prev = db.scalar(
        select(Telemetry)
        .where(Telemetry.device_id == device_id, Telemetry.effective_at < bucket)
        .order_by(Telemetry.effective_at.desc(), Telemetry.sequence.desc())
        .limit(1)
    )
    # Each hourly ledger starts at its own boundary; a missing interval is never booked as travel time.
    for sample in rows:
        metrics = sample.payload
        row.samples += 1
        qualities.update(sample.quality)
        sources.update([sample.source])
        if metrics.get("load_pct") is not None and "unknown" not in sample.quality:
            row.load_sum += metrics["load_pct"]
            row.load_samples += 1
            row.max_load = max(row.max_load, metrics["load_pct"])
        if metrics.get("fault") not in (None, 0, "0", "None", "none", "", "Normal"):
            row.fault_samples += 1
        if prev and sample.boot_id == prev.boot_id and sample.sequence > prev.sequence:
            seconds = (sample.effective_at - prev.effective_at).total_seconds()
            # Do not silently fill long gaps or assign time across an hour boundary.
            observed = max(0, (sample.effective_at - max(prev.effective_at, bucket)).total_seconds())
            if 0 < seconds <= 180:
                row.observed_seconds += observed
                if abs(prev.payload.get("speed_mm_s") or 0) > 0:
                    row.moving_seconds += observed
            old, new = prev.payload.get("trips"), metrics.get("trips")
            bits = metrics.get("counter_bits", 32)
            if old is not None and new is not None and prev.payload.get("counter_bits", 32) == bits:
                delta = (new - old) % (2**bits)
                # Reject implausible resets; at most one journey per two seconds.
                if 0 < seconds <= 3600 and delta <= max(1, int(seconds / 2)):
                    row.trips += delta
                    if delta == 1 and metrics.get("floor") is not None and metrics["floor"] >= 0:
                        floors[str(metrics["floor"])] += delta
        prev = sample
    row.floor_arrivals, row.quality_counts, row.sources = dict(floors), dict(qualities), dict(sources)
    db.flush()


def process_dirty(db, limit=100):
    dirty = list(db.scalars(select(DirtyBucket).order_by(DirtyBucket.bucket).limit(limit)))
    for item in dirty:
        rollup(db, item.device_id, item.bucket)
        db.delete(item)
        db.commit()  # Release this device before processing another backlog bucket.
    return len(dirty)


def maintenance(db):
    at = now()
    for device in db.scalars(select(Device).where(Device.enabled)):
        lock(db, "device:" + device.id)
        db.refresh(device)
        if device.check_calls_enabled and at > device.check_due_at + timedelta(minutes=device.check_grace_minutes):
            open_incident(db, device, "check_overdue", "Kontrollruf überfällig · " + device.name)
    for call in db.scalars(
        select(Call).where(
            Call.state.in_(("identifying", "waiting", "connected")), Call.created_at < at - timedelta(minutes=15)
        )
    ):
        call.state, call.ended_at = "interrupted", at
    for command in db.scalars(
        select(Command).where(Command.status.in_(("queued", "sent", "deferred")), Command.expires_at <= at)
    ):
        command.status = "expired"
    db.execute(delete(WebTicket).where(WebTicket.expires_at < at))
    db.commit()


def retention(db):
    """Run after rollups; history deletes only completed calls and closed incidents."""
    cfg, at = settings(), now()
    raw_before = at - timedelta(days=cfg.raw_days)
    if db.scalar(select(DirtyBucket).where(DirtyBucket.bucket < raw_before).limit(1)):
        return False
    db.execute(delete(Telemetry).where(Telemetry.effective_at < raw_before))
    # Calendar-month cutoff, retaining complete months.
    month = at.year * 12 + at.month - 1 - cfg.aggregate_months
    aggregate_before = at.replace(
        year=month // 12, month=month % 12 + 1, day=1, hour=0, minute=0, second=0, microsecond=0
    )
    db.execute(delete(Aggregate).where(Aggregate.bucket < aggregate_before))
    history_before = at - timedelta(days=cfg.history_days)
    db.execute(delete(Call).where(Call.ended_at < history_before))
    closed = select(Incident.id).where(
        Incident.closed_at < history_before, ~select(Call.id).where(Call.incident_id == Incident.id).exists()
    )
    db.execute(delete(Incident).where(Incident.id.in_(closed)))
    db.execute(delete(Command).where(Command.expires_at < history_before))
    db.execute(delete(Audit).where(Audit.created_at < history_before))
    db.commit()
    return True


def report(db, ids, start, end):
    devices = list(db.scalars(select(Device).where(Device.asset_id.in_(ids), Device.analytics_primary, Device.enabled)))
    device_map = {d.id: d for d in devices}
    values = db.scalars(
        select(Aggregate).where(Aggregate.device_id.in_(device_map), Aggregate.bucket >= start, Aggregate.bucket < end)
    ).yield_per(500)
    by_hour, by_floor, quality, sources = Counter(), Counter(), Counter(), Counter()
    by_asset = defaultdict(
        lambda: {
            "trips": 0,
            "samples": 0,
            "fault_samples": 0,
            "load_sum": 0,
            "load_samples": 0,
            "max_load_pct": 0,
            "observed_seconds": 0,
            "moving_seconds": 0,
        }
    )
    for item in values:
        current = by_asset[device_map[item.device_id].asset_id]
        for key in (
            "trips",
            "samples",
            "fault_samples",
            "load_sum",
            "load_samples",
            "observed_seconds",
            "moving_seconds",
        ):
            current[key] += getattr(item, key)
        current["max_load_pct"] = max(current["max_load_pct"], item.max_load)
        by_hour[item.bucket.isoformat()] += item.trips
        by_floor.update(item.floor_arrivals)
        quality.update(item.quality_counts)
        sources.update(item.sources)
    assets = {a.id: a for a in db.scalars(select(Asset).where(Asset.id.in_(ids)))}
    result, opportunities = [], []
    for identity, asset in assets.items():
        item = by_asset[identity]
        load_count, load_sum = item.pop("load_samples"), item.pop("load_sum")
        item.update(
            asset_id=identity,
            name=asset.name,
            customer_id=asset.customer_id,
            average_load_pct=round(load_sum / load_count, 1) if load_count else None,
            coverage_pct=round(
                min(
                    100,
                    100
                    * item["observed_seconds"]
                    / max(1, (end - start).total_seconds() * sum(d.asset_id == identity for d in devices)),
                ),
                1,
            ),
        )
        reasons = []
        if item["fault_samples"] >= 3:
            reasons.append("Mindestens drei Messungen mit Störungsstatus: Servicebedarf prüfen")
        if item["max_load_pct"] > 100:
            reasons.append("Überlast gemeldet: Lastmessung und Nutzungsprofil prüfen")
        if asset.commissioned_year and now().year - asset.commissioned_year >= 20:
            reasons.append("Anlagenalter mindestens 20 Jahre: Modernisierungsberatung prüfen")
        if reasons:
            opportunities.append(
                {
                    "asset_id": identity,
                    "name": asset.name,
                    "reasons": reasons,
                    "basis": "Regelbasierte Hinweise, keine Ausfallprognose",
                }
            )
        result.append(item)
    return {
        "start": start,
        "end": end,
        "assets": result,
        "trips": sum(x["trips"] for x in result),
        "samples": sum(x["samples"] for x in result),
        "by_hour": dict(sorted(by_hour.items())),
        "floor_arrivals": dict(by_floor),
        "quality": dict(quality),
        "sources": dict(sources),
        "opportunities": opportunities,
        "limitations": [
            "Keine Personenzählung",
            "Haltestellenankünfte nur bei eindeutig zuordenbaren Fahrten",
            "Datenlücken sind keine nachgewiesenen Stillstände",
            "Lastwerte sind Prozentwerte",
        ],
    }
