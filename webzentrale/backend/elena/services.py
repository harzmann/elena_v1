import hashlib
import json
import secrets
import shutil
from datetime import timedelta
from sqlalchemy import select, func, or_, text
from sqlalchemy.exc import IntegrityError
from .auth import digest_token, fail
from .db import now
from .models import Asset, Audit, Call, Command, Customer, Device, DirtyBucket, Incident, Note, Telemetry
from .schemas import TelemetryInput
from .settings import settings
from .protocol.p100 import decode


def lock(db, name):
    """Transaction lock serializes caps, dedup and rollup edits across API/worker processes."""
    if db.bind.dialect.name == "postgresql":
        number = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big", signed=True)
        db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": number})


def audit(db, subject, action, target, asset=None, detail=None):
    db.add(
        Audit(
            subject=subject,
            action=action,
            target=target,
            asset_id=asset.id if asset else None,
            customer_id=asset.customer_id if asset else None,
            detail=detail or {},
        )
    )
    from .archive_store import queue_source
    if action.startswith('incident.') or action=='operator.incident_takeover':queue_source(db,'incident',target)
    elif action.startswith(('p100.','call.')):queue_source(db,'call',target)
    elif action.startswith('command.'):queue_source(db,'command',target)


def create_customer(db, data, subject):
    lock(db, "pilot-caps")
    if db.scalar(select(func.count()).select_from(Customer)) >= settings().max_customers:
        fail(409, "Pilotgrenze: maximal zehn Kunden")
    row = Customer(**data.model_dump(mode="json"))
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        fail(409, "Kundennummer bereits vergeben")
    audit(db, subject, "customer.created", row.id)
    db.commit()
    return row


def create_device(db, data, subject):
    lock(db, "pilot-caps")
    if data.kind == "elena" and data.check_calls_enabled is False:
        fail(422, "ELENA-Notrufgeräte benötigen Kontrollrufüberwachung")
    asset = db.get(Asset, data.asset_id)
    if not asset:
        fail(404, "Anlage nicht gefunden")
    if db.scalar(select(func.count()).select_from(Device)) >= settings().max_devices:
        fail(409, "Pilotgrenze: maximal 25 Geräte")
    from .internet_voice import slot_of, SLOT_COUNT

    cloud = data.voice_connection == "elena_internet"
    if cloud and (data.kind != "elena" or not data.p100_id or data.sip_endpoint):
        fail(422, "ELENA-Internettelefonie benötigt ein ELENA-Gerät mit P100-Kennung und automatischem Endpunkt")
    if not cloud and slot_of(data.sip_endpoint):
        fail(422, "Dieser SIP-Endpunktname ist für ELENA-Internettelefonie reserviert")
    endpoint = data.sip_endpoint
    if cloud:
        used = {slot_of(x) for x in db.scalars(select(Device.sip_endpoint))}
        slot = next((x for x in range(1, SLOT_COUNT + 1) if x not in used), None)
        if slot is None:
            fail(409, "Keine freien ELENA-Sprachplätze")
        endpoint = f"internet{slot:02d}"
    secret = secrets.token_urlsafe(36)
    primary = not bool(
        db.scalar(select(Device.id).where(Device.asset_id == asset.id, Device.analytics_primary).limit(1))
    )
    row = Device(
        **data.model_dump(exclude={"check_calls_enabled", "voice_connection", "sip_endpoint"}),
        sip_endpoint=endpoint,
        check_calls_enabled=data.check_calls_enabled if data.check_calls_enabled is not None else data.kind == "elena",
        credential_hash=digest_token(secret),
        analytics_primary=primary,
        check_due_at=now() + timedelta(minutes=data.check_interval_minutes),
    )
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        fail(409, "P100-Kennung oder SIP-Endpunkt bereits vergeben")
    audit(db, subject, "device.created", row.id, asset)
    db.commit()
    return row, secret


def hour(value):
    return value.replace(minute=0, second=0, microsecond=0)


def mark_dirty(db, device_id, at):
    bucket = hour(at)
    if not db.scalar(select(DirtyBucket).where(DirtyBucket.device_id == device_id, DirtyBucket.bucket == bucket)):
        db.add(DirtyBucket(device_id=device_id, bucket=bucket))
        db.flush()


def ingest(db, device, data: TelemetryInput, received=None):
    received = received or now()
    lock(db, "device:" + device.id)
    db.refresh(device)  # Auth lookup may precede another ingestion transaction's commit.
    from .simulation_run import previous_run
    if previous_run(db,device,data,received=received):
        return {'accepted':True,'duplicate':False,'excluded':True,
                'reason':'previous_simulation_run','quality':['excluded_previous_simulation_run']}
    payload = data.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    existing = db.scalar(
        select(Telemetry).where(
            Telemetry.device_id == device.id,
            or_(
                Telemetry.event_id == str(data.event_id),
                (Telemetry.boot_id == data.boot_id) & (Telemetry.sequence == data.sequence),
            ),
        )
    )
    if existing:
        if existing.digest != digest:
            fail(409, "Ereigniskennung oder Sequenz mit anderem Inhalt wiederverwendet")
        return {"accepted": True, "duplicate": True, "quality": existing.quality}
    from .measurement_store import find_receipt,sequence_seen,boot_anchor,verify_duplicate_storage
    try:
        saved=find_receipt(db,device.id,str(data.event_id),data.boot_id,data.sequence)
        if saved:
            if saved['digest']!=digest:fail(409,"Ereigniskennung oder Sequenz mit anderem Inhalt wiederverwendet")
            verify_duplicate_storage(db,saved)
            return {"accepted":True,"duplicate":True,"quality":saved['quality']}
        if sequence_seen(db,device.id,data.boot_id,data.sequence):
            if data.measured_at and data.measured_at<received-timedelta(days=settings().ingest_max_age_days):
                fail(422,"Messwert liegt außerhalb des Nachlieferungsfensters")
            fail(503,"Dauerhafter Identitätsnachweis fehlt; Meldung lokal behalten")
    except ValueError:
        fail(503,"Identitätsindex kann nicht geprüft werden; Meldung lokal behalten")
    cfg = settings()
    if cfg.environment == "production" and shutil.disk_usage(cfg.disk_path).free < cfg.min_free_bytes + 1024**3:
        fail(507, "Telemetrie wegen knapper Speicherreserve zurückgestellt; lokal weiter puffern")
    quality = [data.quality]
    effective = data.measured_at
    if effective is None:
        effective = received
        quality.append("time_unknown")
    elif effective > received + timedelta(minutes=5):
        effective = received
        quality.append("time_skew")
    elif effective < received - timedelta(days=settings().ingest_max_age_days):
        fail(422, "Messwert liegt außerhalb des Rohdatenfensters")
    if device.kind == "pico" or data.source == "simulator" or data.quality == "simulated":
        quality.append("simulated")
    if received - effective > timedelta(minutes=5):
        quality.append("late")
    previous = db.scalar(
        select(Telemetry)
        .where(Telemetry.device_id == device.id, Telemetry.boot_id == data.boot_id)
        .order_by(Telemetry.sequence.desc())
        .limit(1)
    )
    anchor=boot_anchor(db,device.id,data.boot_id)
    if anchor and (previous is None or anchor['sequence']>previous.sequence):
        from .measurement_reader import record
        previous=record(anchor)
    if previous and data.sequence > previous.sequence + 1:
        quality.append("sequence_gap")
    metrics = data.metrics.model_dump(exclude_none=True)
    metadata = None
    if data.schema_version == 2:
        metadata = {"acquisition": data.acquisition.model_dump(mode="json"),
                    "points": {k: v.model_dump(mode="json") for k, v in data.points.items()},
                    "raw_metrics": dict(metrics)}
        for key, point in data.points.items():
            if point.status != "valid" or data.acquisition.connection != "online":
                metrics.pop(key, None)
        metrics["_v2"] = metadata
    stored=Telemetry(
            device_id=device.id,
            event_id=str(data.event_id),
            boot_id=data.boot_id,
            sequence=data.sequence,
            measured_at=data.measured_at,
            received_at=received,
            effective_at=effective,
            source=data.source,
            quality=sorted(set(quality)),
            payload=metrics,
            digest=digest,
        )
    db.add(stored)
    device.last_seen = max(device.last_seen or received, received)
    if device.latest_at is None or effective > device.latest_at:
        device.latest_at = effective
        device.latest = {
            "metrics": {k: v for k, v in metrics.items() if k != "_v2"},
            "quality": sorted(set(quality)),
            "source": data.source,
            "measured_at": effective.isoformat(),
        }
        if metadata is not None:
            device.latest.update(schema_version=2, acquisition=metadata["acquisition"], points=metadata["points"])
    db.flush()
    from .measurement_store import queue_row
    queue_row(db,stored)
    mark_dirty(db, device.id, effective)
    # A late sample can change the next sample's counter delta, including in the next hour.
    from .measurement_reader import boundary
    following=boundary(db,device.id,effective,following=True)
    if following:
        mark_dirty(db, device.id, following.effective_at)
    from .case_archive import invalidate_windows
    invalidate_windows(db,device.id,effective)
    return {"accepted": True, "duplicate": False, "quality": sorted(set(quality))}


ACTIVE = ("new", "assigned", "speaking", "intervention", "rescued")


def open_incident(db, device, category, title):
    if device:
        lock(db, "incident:" + device.id)
        row = db.scalar(
            select(Incident).where(
                Incident.device_id == device.id, Incident.category == category, Incident.status.in_(ACTIVE)
            )
        )
        if row:
            return row
    row = Incident(
        device_id=device.id if device else None,
        asset_id=device.asset_id if device else None,
        category=category,
        title=title,
    )
    db.add(row)
    db.flush()
    from .case_archive import signal
    signal(db,'incident',row.id,'incident.created',{'category':row.category,'title':row.title},at=row.created_at)
    return row


def receive_p100(db, data):
    try:
        message = decode(data.telegram)
    except ValueError as exc:
        # A rejected identification is still a real attempt. Persist its original
        # telegram/reason without pretending it was a valid control call.
        lock(db,'call:'+data.call_id)
        attempt=db.get(Call,data.call_id)
        device=db.scalar(select(Device).where(Device.sip_endpoint==data.endpoint,Device.enabled))
        if attempt is None:
            attempt=Call(id=data.call_id,endpoint=data.endpoint,device_id=device.id if device else None)
            db.add(attempt);db.flush()
        if attempt.endpoint==data.endpoint:
            audit(db,'protocol','p100.invalid',attempt.id,db.get(Asset,device.asset_id) if device else None,
                  {'telegram':data.telegram,'reason':str(exc),'valid_control':False})
            db.commit()
        fail(422, str(exc))
    lock(db, "call:" + data.call_id)
    call = db.get(Call, data.call_id)
    if call and call.telegram:
        if call.telegram != data.telegram or call.endpoint != data.endpoint:
            fail(409, "Rufsitzung bereits mit anderem Telegramm bestätigt")
        return {"ack": True, "kind": call.kind, "incident_id": call.incident_id, "duplicate": True}
    device = db.scalar(select(Device).where(Device.sip_endpoint == data.endpoint, Device.enabled))
    if not call:
        call = Call(id=data.call_id, endpoint=data.endpoint, device_id=device.id if device else None)
        db.add(call)
    elif call.endpoint != data.endpoint:
        fail(409, "SIP-Endpunkt der Sitzung stimmt nicht überein")
    identified = bool(device and device.p100_id == message["lift_id"])
    if not identified:
        incident = open_incident(db, device, "identity", "Unbekannter oder widersprüchlicher P100-Anrufer")
        call.incident_id, call.state = incident.id, "identifying"
        audit(db,'protocol','p100.identity_rejected',call.id,db.get(Asset,device.asset_id) if device else None,
              {'telegram':data.telegram,'reason':'identity_mismatch','valid_control':False})
        db.commit()
        return {"ack": False, "kind": "unknown", "incident_id": incident.id, "reason": "identity_mismatch"}
    kinds = {1: "alarm", 2: "fault", 3: "check"}
    call.kind = kinds[message["kind"]]
    call.telegram = data.telegram
    if call.kind == "check":
        lock(db, "device:" + device.id)
        db.refresh(device)
        expected_due=device.check_due_at
        device.last_check = now()
        device.check_due_at = device.last_check + timedelta(minutes=device.check_interval_minutes)
        call.state = "completed"
        from .case_archive import signal
        signal(db,'call',call.id,'control.received',{'telegram':data.telegram,'expected_due':expected_due,
            'received_at':device.last_check,'interval_minutes':device.check_interval_minutes,
            'grace_minutes':device.check_grace_minutes,'valid_control':True},at=device.last_check)
        overdue = db.scalar(
            select(Incident).where(
                Incident.device_id == device.id, Incident.category == "check_overdue", Incident.status.in_(ACTIVE)
            )
        )
        if overdue:
            previous = overdue.status
            call.incident_id = overdue.id
            overdue.status, overdue.closed_at, overdue.updated_at = "closed", now(), now()
            overdue.resolution = "Gültiger Kontrollruf empfangen"
            audit(db,"protocol","incident.check_received",overdue.id,db.get(Asset,device.asset_id),
                  {"previous_status":previous,"final_status":"closed","reason":overdue.resolution})
    elif call.kind == "alarm":
        incident = open_incident(db, device, "alarm", "Notruf · " + device.name)
        call.incident_id, call.state = incident.id, "identifying"
    else:
        incident = open_incident(db, device, "fault", "P100-Störung " + message["failure_code"])
        call.incident_id, call.state = incident.id, "completed"
    audit(db, "protocol", "p100." + call.kind, call.id, db.get(Asset, device.asset_id), message)
    # Commit must finish before the protocol process emits a positive tone.
    db.commit()
    return {"ack": True, "kind": call.kind, "incident_id": call.incident_id, "duplicate": False}


TRANSITIONS = {
    "new": {"assigned", "false_alarm"},
    "assigned": {"speaking", "intervention", "rescued", "false_alarm"},
    "speaking": {"intervention", "rescued", "false_alarm"},
    "intervention": {"rescued", "false_alarm"},
    "rescued": {"closed"},
}
CHECK_TRANSITIONS = {
    "new": {"assigned"},
    "assigned": {"intervention", "closed"},
    "speaking": {"intervention", "closed"},
    "intervention": {"closed"},
}


def validate_incident_change(db, row, data, actor):
    lock(db, "incident-state:" + row.id)
    db.refresh(row)
    transitions = CHECK_TRANSITIONS if row.category == "check_overdue" else TRANSITIONS
    if data.status not in transitions.get(row.status, set()):
        fail(409, "Ungültiger Statuswechsel")
    if row.assigned_to and row.assigned_to != actor.subject and "operator_admin" not in actor.roles:
        fail(409, "Vorgang wird bereits von einer anderen Person bearbeitet")
    if data.status in {"closed", "false_alarm", "rescued"} and not data.reason.strip():
        fail(422, "Begründung oder Befreiungsbestätigung erforderlich")


def change_incident(db, row, data, actor):
    validate_incident_change(db, row, data, actor)
    previous = row.status
    row.status, row.updated_at = ("closed" if data.status == "rescued" else data.status), now()
    if data.status == "assigned":
        row.assigned_to = actor.subject
    if data.status == "rescued":
        row.rescued_at = now()
    if data.status in {"closed", "false_alarm", "rescued"}:
        row.closed_at, row.resolution = now(), data.reason
    note = None
    if data.reason:
        note = Note(incident_id=row.id, author=actor.subject, text=data.reason)
        db.add(note)
        db.flush()
    audit(db, actor.subject, "incident." + data.status, row.id, db.get(Asset, row.asset_id) if row.asset_id else None,
          {"previous_status": previous, "final_status": row.status, "note_id": note.id if note else None,
           "category":row.category})
    db.commit()


CONFIG_FIELDS = {
    "p100_id",
    "test_interval_min",
    "tone_ms",
    "gap_ms",
    "max_call_s",
    "mic_gain",
    "speaker_gain",
    "duplex_mode",
    "aec_enabled",
    "aec_ref_lead_ms",
    "sip_profile",
}


def command(db, device, data, subject):
    if data.kind == "configure":
        values = data.parameters
        if not values or set(values) - CONFIG_FIELDS:
            fail(422, "Nicht erlaubter Konfigurationsparameter")
        bounds = {
            "test_interval_min": (1, 1440),
            "tone_ms": (60, 140),
            "gap_ms": (60, 140),
            "max_call_s": (15, 600),
            "mic_gain": (0.1, 16),
            "speaker_gain": (0, 1),
            "aec_ref_lead_ms": (0, 80),
        }
        for key, value in values.items():
            if key in bounds and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not bounds[key][0] <= value <= bounds[key][1]
            ):
                fail(422, "Parameter außerhalb des erlaubten Bereichs: " + key)
        for key in ("tone_ms", "gap_ms"):
            if key in values and values[key] % 10:
                fail(422, "DTMF-Zeiten müssen Vielfache von 10 ms sein")
        if "aec_ref_lead_ms" in values and values["aec_ref_lead_ms"] % 20:
            fail(422, "AEC-Zeit muss ein Vielfaches von 20 ms sein")
        if "aec_enabled" in values and type(values["aec_enabled"]) is not bool:
            fail(422, "aec_enabled benötigt einen booleschen Wert")
        if "duplex_mode" in values and values["duplex_mode"] not in {"half", "full"}:
            fail(422, "Ungültiger Duplexmodus")
        if "sip_profile" in values and values["sip_profile"] not in {"lab_v09", "standard_vpn"}:
            fail(422, "Ungültiges SIP-Profil")
        if "p100_id" in values and (
            not isinstance(values["p100_id"], str)
            or len(values["p100_id"]) != 8
            or not values["p100_id"].isascii()
            or not values["p100_id"].isdigit()
        ):
            fail(422, "P100-Kennung benötigt acht Dezimalziffern")
        if "p100_id" in values and values["p100_id"] != device.p100_id:
            fail(422, "P100-Identität wird im Pilot lokal provisioniert")
    elif data.parameters:
        fail(422, "Dieser Auftrag erlaubt keine Parameter")
    row = Command(
        device_id=device.id,
        author=subject,
        kind=data.kind,
        payload=data.parameters,
        expires_at=now() + timedelta(seconds=data.ttl_seconds),
    )
    db.add(row)
    db.flush()
    audit(db, subject, "command.queued", row.id, db.get(Asset, device.asset_id), {"kind": data.kind})
    db.commit()
    return row
