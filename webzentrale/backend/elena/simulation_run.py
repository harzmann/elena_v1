"""Copyright (c) 2026 Jörg Harzmann. Explicit simulation epochs exclude buffered data from a discarded run."""

from datetime import datetime
from uuid import uuid4
from sqlalchemy import select, func, text
from .db import now
from . import models as m


def previous_run(db, device, data, *, received=None):
    state = db.get(m.MeasurementState, "run:" + device.id)
    if state is None:
        return False
    cutoff = datetime.fromisoformat(state.detail["started_at"])
    if received is not None and received < cutoff:
        return True
    if data.measured_at is not None and data.measured_at < cutoff:
        return True
    maximum = state.detail.get("previous_sequences", {}).get(data.boot_id)
    return maximum is not None and data.sequence <= maximum


def reset_all_movements(db):
    """Explicit maintenance operation; master data and case evidence are preserved."""
    from .services import lock, audit
    from .case_archive import process_sources, capture_window

    if db.scalar(
        select(m.Call.id)
        .where(m.Call.ended_at.is_(None), m.Call.state.in_(("identifying", "waiting", "connecting", "connected")))
        .limit(1)
    ):
        raise ValueError("Active call; reset deferred")
    for _ in range(10):
        if not process_sources(db, limit=20):
            break
    else:
        raise ValueError("Source archive has not finished")
    for window in list(
        db.scalars(select(m.ArchiveWindow).where(~m.ArchiveWindow.verified, m.ArchiveWindow.status != "superseded"))
    ):
        if window.ends_at > now():
            raise ValueError("An evidence window is still collecting")
        capture_window(db, window)
        db.commit()
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SET LOCAL lock_timeout='15s'"))
        db.execute(select(func.pg_advisory_xact_lock(20871123488)))
    devices = list(db.scalars(select(m.Device).order_by(m.Device.id)))
    for device in devices:
        lock(db, "device:" + device.id)
    started = now()
    identity = str(uuid4())
    previous = {device.id: {} for device in devices}
    for device, boot, sequence in db.execute(
        select(m.Telemetry.device_id, m.Telemetry.boot_id, func.max(m.Telemetry.sequence)).group_by(
            m.Telemetry.device_id, m.Telemetry.boot_id
        )
    ):
        previous[device][boot] = sequence
    for row in db.scalars(select(m.MeasurementBoot)):
        previous[row.device_id][row.boot_id] = max(previous[row.device_id].get(row.boot_id, -1), row.high_sequence)
    models = (
        m.MeasurementQueue,
        m.MeasurementReceipt,
        m.MeasurementBlock,
        m.MeasurementBoot,
        m.MeasurementState,
        m.DirtyBucket,
        m.LongTermHour,
        m.Aggregate,
        m.Telemetry,
    )
    counts = {model.__tablename__: int(db.scalar(select(func.count()).select_from(model)) or 0) for model in models}
    if db.bind.dialect.name == "postgresql" and not db.get_bind().get_execution_options().get("schema_translate_map"):
        db.execute(text("TRUNCATE " + ",".join(model.__tablename__ for model in models)))
    else:
        for model in models:
            db.query(model).delete(synchronize_session=False)
    for obj in list(db.identity_map.values()):
        if type(obj) in models:
            db.expunge(obj)
    db.expire_all()
    for device in devices:
        device.latest = {}
        device.latest_at = None
        db.add(
            m.MeasurementState(
                id="run:" + device.id,
                completed=True,
                detail={
                    "run_id": identity,
                    "started_at": started.isoformat(),
                    "previous_sequences": previous[device.id],
                },
            )
        )
    db.add(m.MeasurementState(id="legacy-v1", completed=True, detail={"reset_run_id": identity}))
    result = {
        "run_id": identity,
        "started_at": started.isoformat(),
        "devices": len(devices),
        "removed": counts,
        "case_evidence_preserved": True,
        "identity_hours": 72,
    }
    db.add(m.MeasurementState(id="simulation-run", completed=True, detail=result))
    audit(db, "user_requested_maintenance", "simulation.movements_reset", identity, detail=result)
    db.commit()
    return result
