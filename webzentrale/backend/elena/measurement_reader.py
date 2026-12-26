"""Copyright (c) 2026 Jörg Harzmann. Bounded merged reads across hot rows and verified lossless blocks."""

from datetime import datetime, timedelta
import hashlib
from types import SimpleNamespace
from sqlalchemy import select
from . import models as m
from .archive_store import canonical, telemetry_value
from .measurement_store import read_block

TIME_FIELDS = ("measured_at", "received_at", "effective_at")
MAX_HOUR_BYTES = 32 * 1024 * 1024


def record(value):
    value = dict(value)
    for key in TIME_FIELDS:
        if isinstance(value.get(key), str):
            value[key] = datetime.fromisoformat(value[key])
    return SimpleNamespace(**value)


def order(row):
    return row.effective_at, row.sequence, row.id


def require_scope(db, block, scope):
    if scope is None:
        device = db.get(m.Device, block.device_id)
        asset = db.get(m.Asset, device.asset_id)
        scope = (asset.id, asset.customer_id)
    if (block.asset_id, block.customer_id) != scope:
        raise ValueError("Historical measurement ownership differs")


def interval(db, device, start, end, *, scope=None):
    if end <= start:
        return
    at = start
    while at < end:
        finish = min(end, at.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
        values = {}
        used = 0

        def remember(value):
            nonlocal used
            data = canonical(value)
            previous = values.get(value["id"])
            if previous:
                if previous[1] != data:
                    raise ValueError("Hot row and measurement block differ")
                return
            used += len(data)
            if used > MAX_HOUR_BYTES:
                raise ValueError("Hourly read exceeds bounded working set")
            values[value["id"]] = (record(value), data)

        blocks = db.scalars(
            select(m.MeasurementBlock)
            .where(
                m.MeasurementBlock.device_id == device,
                m.MeasurementBlock.first_effective < finish,
                m.MeasurementBlock.last_effective >= at,
            )
            .order_by(m.MeasurementBlock.first_effective, m.MeasurementBlock.id)
            .execution_options(yield_per=1)
        )
        for block in blocks:
            require_scope(db, block, scope)
            for value in read_block(block):
                if at <= datetime.fromisoformat(value["effective_at"]) < finish:
                    remember(value)
        for row in db.scalars(
            select(m.Telemetry)
            .where(m.Telemetry.device_id == device, m.Telemetry.effective_at >= at, m.Telemetry.effective_at < finish)
            .execution_options(yield_per=100)
        ):
            remember(telemetry_value(row))
        yield from sorted((entry[0] for entry in values.values()), key=order)
        at = finish


def boundary(db, device, at, *, following=False):
    time = m.Telemetry.effective_at
    predicate = time > at if following else time < at
    sort = (
        (time.asc(), m.Telemetry.sequence.asc(), m.Telemetry.id.asc())
        if following
        else (time.desc(), m.Telemetry.sequence.desc(), m.Telemetry.id.desc())
    )
    best = db.scalar(select(m.Telemetry).where(m.Telemetry.device_id == device, predicate).order_by(*sort).limit(1))
    edge = db.get(m.MeasurementState, "edge:" + device)
    if edge and not following:
        value = edge.detail["row"]
        if hashlib.sha256(canonical(value)).hexdigest() != edge.detail["sha256"]:
            raise ValueError("Retained hour boundary checksum differs")
        row = record(value)
        if row.device_id != device:
            raise ValueError("Retained boundary device differs")
        if row.effective_at < at and (best is None or order(row) > order(best)):
            owner = db.get(m.Device, device)
            asset = db.get(m.Asset, owner.asset_id)
            if (edge.detail["asset_id"], edge.detail["customer_id"]) != (asset.id, asset.customer_id):
                raise ValueError("Retained boundary ownership differs")
            best = row
    edge = m.MeasurementBlock.first_effective if following else m.MeasurementBlock.last_effective
    condition = m.MeasurementBlock.last_effective > at if following else m.MeasurementBlock.first_effective < at
    query = (
        select(m.MeasurementBlock)
        .where(m.MeasurementBlock.device_id == device, condition)
        .order_by(edge.asc() if following else edge.desc())
        .execution_options(yield_per=1)
    )
    for block in db.scalars(query):
        if best and (
            (following and block.first_effective > best.effective_at)
            or (not following and block.last_effective < best.effective_at)
        ):
            break
        require_scope(db, block, None)
        for value in read_block(block):
            row = record(value)
            if not ((following and row.effective_at > at) or (not following and row.effective_at < at)):
                continue
            if best is None or (following and order(row) < order(best)) or (not following and order(row) > order(best)):
                best = row
    return best


def has_hour(db, device, bucket):
    return next(interval(db, device, bucket, bucket + timedelta(hours=1)), None) is not None
