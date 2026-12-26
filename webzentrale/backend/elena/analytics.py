from collections import Counter, defaultdict
from datetime import timedelta
from sqlalchemy import select, delete, or_
from .db import now
from .models import Aggregate, Asset, Audit, Call, Command, Device, DirtyBucket, Incident, Telemetry, WebTicket
from .services import lock, open_incident
from .settings import settings
from .models import CustomerReport, SalesOpportunity


def rollup(db, device_id, bucket):
    lock(db, "device:" + device_id)
    from .long_term import can_rebuild
    if not can_rebuild(db,device_id,bucket):return False
    end = bucket + timedelta(hours=1)
    from .measurement_reader import interval,boundary
    rows=list(interval(db,device_id,bucket,end))
    row = db.scalar(select(Aggregate).where(Aggregate.device_id == device_id, Aggregate.bucket == bucket))
    if row is None:
        row = Aggregate(device_id=device_id, bucket=bucket)
        db.add(row)
    row.samples = row.trips = row.load_samples = row.fault_samples = 0
    row.load_sum = row.max_load = row.observed_seconds = row.moving_seconds = 0
    row.counter_seconds = row.counter_invalid = row.fault_episodes = 0
    floors, qualities, sources = Counter(), Counter(), Counter()
    prev=boundary(db,device_id,bucket)
    # Each hourly ledger starts at its own boundary; a missing interval is never booked as travel time.
    boundary_previous=prev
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
            connection_ok = all(p.payload.get("_v2", {}).get("acquisition", {}).get("connection", "online") == "online" for p in (prev, sample))
            if 0 < seconds <= 180 and connection_ok:
                row.observed_seconds += observed
                if prev.payload.get("moving", abs(prev.payload.get("speed_mm_s") or 0) > 0):
                    row.moving_seconds += observed
                normal = (0, "0", "None", "none", "", "Normal")
                if prev.payload.get("fault") in normal and metrics.get("fault") is not None and metrics["fault"] not in normal:
                    row.fault_episodes += 1
            old, new = prev.payload.get("trips"), metrics.get("trips")
            bits = metrics.get("counter_bits", 32)
            resolution = metrics.get("trips_resolution", 1)
            same_epoch = prev.payload.get("counter_epoch") == metrics.get("counter_epoch")
            if old is not None and new is not None and prev.payload.get("counter_bits", 32) == bits and same_epoch and prev.payload.get("trips_resolution", 1) == resolution:
                delta = ((new - old) % (2**bits)) * resolution
                # Coarse counters advance in blocks; allow one quantisation step.
                if 0 < seconds <= 3600 and delta <= max(resolution, int(seconds / 2) + resolution - 1):
                    row.trips += delta
                    if resolution > 1:
                        qualities.update(["counter_coarse"])
                    if seconds <= 180:
                        row.counter_seconds += observed
                    if delta == 1 and resolution == 1 and metrics.get("floor") is not None and metrics["floor"] >= 0:
                        floors[str(metrics["floor"])] += delta
                elif 0 < seconds <= 3600:
                    row.counter_invalid += 1
        prev = sample
    row.floor_arrivals, row.quality_counts, row.sources = dict(floors), dict(qualities), dict(sources)
    db.flush()
    from .long_term import save_hour
    save_hour(db,device_id,bucket,rows,boundary_previous,row)


def process_dirty(db, limit=100, cooldown_seconds=0):
    query=select(DirtyBucket)
    if cooldown_seconds:
        from .models import LongTermHour
        query=query.outerjoin(LongTermHour,(LongTermHour.device_id==DirtyBucket.device_id)&(LongTermHour.bucket==DirtyBucket.bucket)).where(
            or_(DirtyBucket.bucket<now().replace(minute=0,second=0,microsecond=0),LongTermHour.id.is_(None),
                LongTermHour.updated_at<now()-timedelta(seconds=cooldown_seconds)))
    dirty = list(db.scalars(query.order_by(DirtyBucket.bucket).limit(limit)))
    for item in dirty:
        rollup(db, item.device_id, item.bucket)
        db.delete(item)
        db.commit()  # Release this device before processing another backlog bucket.
    if len(dirty) < limit:
        queue_quality_backfill(db)
        from .long_term import queue_backfill
        if not db.scalar(select(Call.id).where(Call.state.in_(("identifying","waiting","connected"))).limit(1)):
            queue_backfill(db)
        db.commit()
    return len(dirty)


def queue_quality_backfill(db):
    """Bounded quality upgrade of retained raw history; never infer metadata for expired data."""
    if db.scalar(select(Call.id).where(Call.state.in_(("identifying", "waiting", "connected"))).limit(1)):
        return
    # Timestamp arithmetic differs by database: select recent candidates first, then check their raw rows.
    candidates = list(db.scalars(select(Aggregate).where(
        Aggregate.counter_invalid.is_(None), Aggregate.bucket >= now() - timedelta(days=settings().raw_days),
    ).order_by(Aggregate.bucket).limit(3)))
    from .services import mark_dirty
    for item in candidates:
        from .measurement_reader import has_hour
        if has_hour(db,item.device_id,item.bucket):
            mark_dirty(db, item.device_id, item.bucket)
        else:
            item.counter_invalid = -1
    db.commit()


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
        from .archive_store import queue_source
        queue_source(db,'call',call.id)
        if call.incident_id:queue_source(db,'incident',call.incident_id)
    for command in db.scalars(
        select(Command).where(Command.status.in_(("queued", "sent", "deferred")), Command.expires_at <= at)
    ):
        command.status = "expired"
        from .archive_store import queue_source
        queue_source(db,'command',command.id)
    db.execute(delete(WebTicket).where(WebTicket.expires_at < at))
    db.commit()


def retention(db):
    """Keep legacy raw TTL behind evidence checks; source-history collection is held."""
    cfg, at = settings(), now()
    raw_before = at - timedelta(days=cfg.raw_days)
    if db.scalar(select(DirtyBucket).where(DirtyBucket.bucket < raw_before).limit(1)):
        return False
    from .archive_retention import purge_verified_raw
    raw_ready=purge_verified_raw(db)
    # Calendar-month cutoff, retaining complete months.
    month = at.year * 12 + at.month - 1 - cfg.aggregate_months
    aggregate_before = at.replace(
        year=month // 12, month=month % 12 + 1, day=1, hour=0, minute=0, second=0, microsecond=0
    )
    db.execute(delete(Aggregate).where(Aggregate.bucket < aggregate_before))
    # The first archive stage holds source histories. Their later collection
    # needs a reference-aware release (including open parent cases and documents).
    # In particular, a 366-day-old call may still belong to an open incident.
    db.commit()
    return raw_ready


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
            "counter_seconds": 0,
            "fault_episodes": 0,
            "quality_ok": True,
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
        current["counter_seconds"] += item.counter_seconds or 0
        current["fault_episodes"] += item.fault_episodes or 0
        current["quality_ok"] = current["quality_ok"] and item.counter_seconds is not None and not (item.counter_invalid or 0) and item.quality_counts.get("measured", 0) >= item.samples and not any(item.quality_counts.get(key) for key in ("simulated", "unknown", "estimated", "time_unknown", "time_skew")) and not item.sources.get("simulator")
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
        sufficient = item["quality_ok"] and item["counter_seconds"] >= 0.9 * (end-start).total_seconds()
        if sufficient and item["fault_episodes"]:
            reasons.append("Bestätigte Störungsbeginne: Servicebedarf prüfen")
        if sufficient and item["max_load_pct"] > 100:
            reasons.append("Lastwert über 100 %: Lastmessung und Kalibrierung prüfen")
        if sufficient and asset.commissioned_year and now().year - asset.commissioned_year >= 20 and item["fault_episodes"]:
            reasons.append("Anlagenalter und bestätigte Störungsbeginne: technische Bestandsaufnahme prüfen")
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
