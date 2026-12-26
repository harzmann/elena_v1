import asyncio
import base64
import csv
import contextlib
from contextlib import asynccontextmanager
import hashlib
import hmac
import io
import secrets
import shutil
import time
from collections import defaultdict, deque
from datetime import timedelta
from typing import Literal
from xml.sax.saxutils import escape
import httpx
import jwt
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Query, Header, WebSocket, WebSocketDisconnect, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response
from pydantic import AwareDatetime
from sqlalchemy import select, func, or_, text, delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import models as m, schemas as s, services
from .adapters import csv_samples, i2c_sample
from .analytics import report
from .auth import (
    Actor,
    actor_for_subject,
    asset_ids,
    current_actor,
    device_auth,
    fail,
    internal_auth,
    require_asset,
    require_device,
)
from .db import factory, get_db, now
from .settings import settings
from .internet_voice import router as internet_voice_router
from .service_numbers import router as service_numbers_router
from .sip_connections import router as sip_connections_router, runtime as sip_runtime
from .logging_utils import protect_websocket_logs
from .user_preferences import router as preferences_router, language_for, store_language
from .sales_api import router as sales_router
from .customers import router as customers_router, visible_query as customer_query, payload as customer_payload
from .asset_management import router as asset_management_router, payload as asset_payload, edit_asset as update_asset_metadata
from .device_management import router as device_management_router, payload as device_payload
from .operators import router as operators_router, internal_router as operator_internal_router
from .archive_api import router as archive_router
from .telephony_control import router as telephony_control_router

protect_websocket_logs()


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(sip_runtime.watch()) if settings().sip_management_enabled else None
    yield
    if task:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title="ELENA Webzentrale",
    version="0.24.3",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


@app.middleware("http")
async def telemetry_arrival(request: Request, call_next):
    """Copyright (c) 2026 Jörg Harzmann. One server arrival clock per immutable batch."""
    if request.method == 'POST' and request.url.path in {'/api/v1/ingest/telemetry', '/api/v1/ingest/telemetry/batch'}:
        # Capture before body validation/auth/processing. Retries keep the first
        # persisted receipt through existing duplicate checks, never overwrite it.
        request.state.telemetry_received_at = now()
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    if request.url.path.startswith("/api/v1/telephony/sip-connections"):
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=422,
            content={"detail": [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]},
        )
    return await request_validation_exception_handler(request, exc)


app.include_router(internet_voice_router)

app.include_router(service_numbers_router)
app.include_router(sip_connections_router)
app.include_router(preferences_router)
app.include_router(sales_router)
app.include_router(customers_router)
app.include_router(asset_management_router)
app.include_router(device_management_router)
app.include_router(operators_router)
app.include_router(operator_internal_router)
app.include_router(archive_router)
app.include_router(telephony_control_router)
API = "/api/v1"
login_attempts = defaultdict(deque)


def public(row):
    excluded = {"credential_hash", "sip_secret"}
    if isinstance(row,m.Device): excluded.update({"archived_by","archive_reason"})
    return {col.name: getattr(row, col.name) for col in row.__table__.columns if col.name not in excluded}


def incident_query(db, actor):
    if not actor.technical:
        fail(403, "Einsatzinformationen erfordern technische Berechtigung")
    ids = asset_ids(db, actor, technical=True)
    scope = m.Incident.asset_id.in_(ids)
    if actor.roles & {"operator_admin", "dispatcher"}:
        scope = or_(scope, m.Incident.asset_id.is_(None))
    return select(m.Incident).where(scope)


def require_incident(db, actor, identity):
    row = db.scalar(incident_query(db, actor).where(m.Incident.id == identity))
    if not row:
        fail(404, "Vorgang nicht gefunden")
    return row


@app.exception_handler(IntegrityError)
async def integrity_error(request, exc):
    from fastapi.responses import JSONResponse

    return JSONResponse(status_code=409, content={"detail": "Konflikt mit vorhandenen Datensätzen"})


@app.get("/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
def ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.get(API + "/public/config")
def config():
    cfg = settings()
    return {
        "pilot": True,
        "max_customers": cfg.max_customers,
        "max_devices": cfg.max_devices,
        "max_voice_calls": cfg.max_voice_calls,
        "issuer": cfg.oidc_issuer,
        "client_id": cfg.oidc_client_id,
        "dev_auth": cfg.environment == "development" and bool(cfg.dev_password),
        "websocket_url": "/api/v1/events",
    }


@app.post(API + "/auth/dev")
def dev_login(data: s.DevLogin):
    cfg = settings()
    if cfg.environment != "development" or not cfg.dev_password or len(cfg.dev_signing_key) < 32:
        fail(404, "Nicht verfügbar")
    attempts = login_attempts["dev"]
    at = time.monotonic()
    while attempts and at - attempts[0] > 60:
        attempts.popleft()
    if len(attempts) >= 5:
        fail(429, "Zu viele Anmeldeversuche; eine Minute warten")
    attempts.append(at)
    if not hmac.compare_digest(data.password, cfg.dev_password):
        fail(401, "Ungültiges Entwicklungspasswort")
    return {
        "access_token": jwt.encode(
            {
                "sub": "pilot-admin",
                "iss": "elena-local",
                "aud": "elena-dev",
                "iat": now(),
                "exp": now() + timedelta(hours=2),
            },
            cfg.dev_signing_key,
            algorithm="HS256",
        )
    }


@app.get(API + "/me")
def me(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    return {
        "subject": actor.subject,
        "roles": sorted(actor.roles),
        "asset_ids": asset_ids(db, actor),
        "display_name": next((x.display_name for x in actor.memberships if x.display_name), actor.subject),
        "language": language_for(db, actor.subject),
    }


@app.get(API + "/customers")
def customers(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    return [customer_payload(row,actor) for row in db.scalars(customer_query(db,actor).order_by(m.Customer.name))]


@app.post(API + "/customers", status_code=201)
def add_customer(data: s.CustomerInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    return customer_payload(services.create_customer(db, data, actor.subject),actor,True)


@app.get(API + "/assets")
def assets(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    result = []
    technical_ids = set(asset_ids(db, actor, technical=True))
    for row in db.scalars(select(m.Asset).where(m.Asset.id.in_(asset_ids(db, actor))).order_by(m.Asset.name)):
        item = asset_payload(db,actor,row,technical_ids)
        result.append(item)
    return result


@app.post(API + "/assets", status_code=201)
def add_asset(data: s.AssetInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "customer_admin")
    if "operator_admin" not in actor.roles and data.customer_id not in {
        x.customer_id for x in actor.memberships if x.role == "customer_admin"
    }:
        fail(403, "Keine Kundenadministration für diesen Kunden")
    customer_row = db.scalar(select(m.Customer).where(m.Customer.id == data.customer_id).with_for_update())
    if not customer_row:
        fail(404, "Kunde nicht gefunden")
    if customer_row.archived_at is not None:
        fail(409, "Für neue Anlagen den archivierten Kunden zuerst wiederherstellen")
    row = m.Asset(**data.model_dump())
    db.add(row)
    db.flush()
    services.audit(db, actor.subject, "asset.created", row.id, row)
    db.commit()
    return asset_payload(db,actor,row)


@app.put(API + "/assets/{identity}")
def edit_asset(identity: str, data: s.AssetChange, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    return update_asset_metadata(db,actor,identity,data)


@app.get(API + "/devices")
def devices(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    result = []
    technical_ids = set(asset_ids(db, actor, technical=True))
    for row in db.scalars(select(m.Device).where(m.Device.asset_id.in_(asset_ids(db, actor))).order_by(m.Device.name)):
        value = device_payload(db,actor,row,technical_ids)
        result.append(value)
    return result


@app.post(API + "/devices", status_code=201)
def add_device(data: s.DeviceInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    require_asset(db, actor, data.asset_id)
    row, secret = services.create_device(db, data, actor.subject)
    return {**public(row), "device_token_once": secret}


@app.post(API + "/devices/{identity}/internet-voice")
def enable_internet_voice(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = require_device(db, actor, identity)
    from .internet_voice import slot_of, SLOT_COUNT

    services.lock(db, "pilot-caps")
    if row.kind != "elena" or not row.p100_id:
        fail(422, "Nur ELENA-Geräte mit achtstelliger P100-Kennung unterstützen Internettelefonie")
    if slot_of(row.sip_endpoint):
        return public(row)
    if db.scalar(select(m.Call.id).where(m.Call.device_id == row.id, m.Call.ended_at.is_(None))):
        fail(409, "Laufendes Gespräch zuerst beenden")
    used = {slot_of(x) for x in db.scalars(select(m.Device.sip_endpoint))}
    slot = next((x for x in range(1, SLOT_COUNT + 1) if x not in used), None)
    if slot is None:
        fail(409, "Keine freien ELENA-Sprachplätze")
    row.sip_endpoint = f"internet{slot:02d}"
    services.audit(db, actor.subject, "device.internet_voice_enabled", row.id, db.get(m.Asset, row.asset_id))
    db.commit()
    return public(row)


@app.post(API + "/devices/{identity}/rotate-token")
def rotate_token(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = require_device(db, actor, identity)
    token = secrets.token_urlsafe(36)
    row.credential_hash = services.digest_token(token)
    services.audit(db, actor.subject, "device.credential_rotated", row.id, db.get(m.Asset, row.asset_id))
    db.commit()
    return {"device_token_once": token}


@app.post(API + "/ingest/telemetry")
def telemetry(
    data: s.TelemetryEnvelope,
    request: Request,
    device: m.Device = Depends(device_auth),
    db: Session = Depends(get_db),
    expected_device: str | None = Header(default=None, alias="X-ELENA-Device-Id"),
):
    if expected_device is not None and expected_device != device.id:
        fail(403, "Gerätezugang gehört nicht zur eingerichteten Geräte-ID")
    result = services.ingest(db, device, data, received=request.state.telemetry_received_at)
    db.commit()
    return result


@app.get(API + "/ingest/capabilities")
def ingest_capabilities(device: m.Device = Depends(device_auth)):
    return {"telemetry_versions": [1, 2], "device_id": device.id,
            "telemetry_batch": {"max_records": 64, "path": API + "/ingest/telemetry/batch"}}


@app.post(API + "/ingest/telemetry/batch")
def telemetry_batch(
    data: s.TelemetryBatch,
    request: Request,
    device: m.Device = Depends(device_auth),
    db: Session = Depends(get_db),
    expected_device: str | None = Header(default=None, alias="X-ELENA-Device-Id"),
):
    """Copyright (c) 2026 Jörg Harzmann. Atomic durable batch acknowledgement."""
    if expected_device is not None and expected_device != device.id:
        fail(403, "Gerätezugang gehört nicht zur eingerichteten Geräte-ID")
    # Never acknowledge a prefix of a failed transaction. Retried immutable events
    # use the same deduplication and conflict checks as the single-record API.
    results = [services.ingest(db, device, sample, received=request.state.telemetry_received_at) for sample in data.samples]
    db.commit()
    return {"accepted": True, "device_id": device.id,
            "event_ids": [str(sample.event_id) for sample in data.samples],
            "duplicates": sum(result["duplicate"] for result in results),
            "excluded_previous_run":sum(bool(result.get('excluded')) for result in results)}


@app.get(API + "/ingest/identity")
def ingest_identity(device: m.Device = Depends(device_auth)):
    return {"device_id": device.id, "name": device.name, "kind": device.kind}


@app.patch(API + "/devices/{identity}/check-monitoring")
def check_monitoring(
    identity: str, data: s.CheckMonitoringInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)
):
    actor.require("operator_admin")
    device = require_device(db, actor, identity)
    if device.kind == "elena" and not data.enabled:
        fail(422, "ELENA-Notrufgeräte benötigen Kontrollrufüberwachung")
    if data.enabled and not device.check_calls_enabled:
        device.check_due_at = (device.last_check or now()) + timedelta(minutes=device.check_interval_minutes)
    device.check_calls_enabled = data.enabled
    if not data.enabled:
        for incident in db.scalars(
            select(m.Incident).where(
                m.Incident.device_id == identity,
                m.Incident.category == "check_overdue",
                m.Incident.status.in_(services.ACTIVE),
            )
        ):
            incident.status = "closed"
            incident.closed_at = incident.updated_at = now()
            incident.resolution = "Kontrollrufüberwachung durch Administration deaktiviert; kein Kontrollruf empfangen"
            from .archive_store import queue_source
            queue_source(db,'incident',incident.id)
    services.audit(
        db,
        actor.subject,
        "device.check_monitoring",
        identity,
        db.get(m.Asset, device.asset_id),
        {"enabled": data.enabled},
    )
    db.commit()
    return public(device)


@app.post(API + "/ingest/command-result")
def command_result(data: s.CommandResult, device: m.Device = Depends(device_auth), db: Session = Depends(get_db)):
    return save_command_result(db, device.id, data)


def save_command_result(db, device_id, data):
    row = db.get(m.Command, str(data.command_id))
    if not row or row.device_id != device_id:
        fail(404, "Auftrag nicht gefunden")
    if row.expires_at <= now():
        fail(409, "Auftrag abgelaufen")
    if row.status in {"applied", "rejected"}:
        if row.status != data.status or (row.result or {}).get("detail") != data.detail:
            fail(409, "Auftrag bereits anders abgeschlossen")
        return {"accepted": True, "duplicate": True}
    row.status, row.result = data.status, {"detail": data.detail}
    services.audit(
        db,
        "device:" + device_id,
        "command." + data.status,
        row.id,
        db.get(m.Asset, db.get(m.Device, device_id).asset_id),
    )
    db.commit()
    return {"accepted": True}


@app.post(API + "/devices/{identity}/import/csv")
async def import_csv(
    identity: str,
    boot_id: str = Query(min_length=1, max_length=64),
    file: UploadFile = File(),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
):
    actor.require("operator_admin", "service_manager", "technician")
    device = require_device(db, actor, identity, technical=True)
    data = await file.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        fail(413, "Maximal 2 MiB pro Import")
    try:
        samples = list(csv_samples(data.decode("utf-8-sig"), identity, boot_id))
    except (ValueError, KeyError, UnicodeError) as exc:
        fail(422, str(exc))
    accepted = duplicate = excluded = 0
    for sample in samples:
        result = services.ingest(db, device, sample)
        duplicate += result["duplicate"]
        excluded += bool(result.get('excluded'))
        accepted += not result["duplicate"] and not result.get('excluded')
    services.audit(
        db, actor.subject, "csv.imported", identity, db.get(m.Asset, device.asset_id), {"rows": len(samples)}
    )
    db.commit()
    return {"accepted": accepted, "duplicates": duplicate,"excluded_previous_run":excluded}


@app.post(API + "/ingest/i2c")
def import_i2c(
    packet_hex: str = Query(max_length=64),
    boot_id: str = Query(max_length=64),
    sequence: int = Query(ge=0, le=4294967295),
    device: m.Device = Depends(device_auth),
    db: Session = Depends(get_db),
):
    try:
        sample = i2c_sample(bytes.fromhex(packet_hex), device.id, boot_id, sequence)
    except ValueError as exc:
        fail(422, str(exc))
    result = services.ingest(db, device, sample)
    db.commit()
    return result


@app.get(API + "/incidents")
def incidents(include_closed: bool = False, closed_only: bool = False, emergency_only: bool = False, queue_only: bool = False,
              offset: int = Query(default=0,ge=0), limit: int = Query(default=250,ge=1,le=250),
              q: str = Query(default="",max_length=200), customer_id: str | None = None,
              category: Literal["alarm","identity","check_overdue","fault"] | None = None,
              actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    query = incident_query(db, actor)
    if category:
        query=query.where(m.Incident.category==category)
    if customer_id:
        query=query.where(m.Incident.asset_id.in_(select(m.Asset.id).where(m.Asset.customer_id==customer_id)))
    if q.strip():
        needle=q.strip().lower()
        query=query.where(or_(func.lower(m.Incident.title).contains(needle,autoescape=True),
            m.Incident.asset_id.in_(select(m.Asset.id).where(or_(func.lower(m.Asset.name).contains(needle,autoescape=True),func.lower(m.Asset.address).contains(needle,autoescape=True)))),
            m.Incident.device_id.in_(select(m.Device.id).where(or_(func.lower(m.Device.name).contains(needle,autoescape=True),func.lower(m.Device.p100_id).contains(needle,autoescape=True))))))
    if emergency_only:
        query=query.where(m.Incident.category.in_(("alarm","identity")))
    if queue_only:
        query=query.where(or_(m.Incident.assigned_to.is_(None),m.Incident.id.in_(select(m.Call.incident_id).where(
            m.Call.ended_at.is_(None),m.Call.state.in_(("identifying","waiting","connecting"))))))
    if closed_only:
        query=query.where(m.Incident.status.not_in(services.ACTIVE))
    elif not include_closed:
        query = query.where(m.Incident.status.in_(services.ACTIVE))
    return [public(x) for x in db.scalars(query.order_by(m.Incident.created_at if queue_only else m.Incident.created_at.desc(),m.Incident.id).offset(offset).limit(limit))]


@app.get(API + "/incidents/{identity}")
def incident_detail(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = require_incident(db, actor, identity)
    from .incident_history import history
    notes=list(db.scalars(select(m.Note).where(m.Note.incident_id == identity).order_by(m.Note.created_at)))
    return {
        **public(row),
        "notes": [public(note) for note in notes],
        "history": history(db,identity,notes),
        "calls": [public(x) for x in db.scalars(select(m.Call).where(m.Call.incident_id == identity))],
    }


@app.post(API + "/incidents/{identity}/status")
async def change_status(
    identity: str, data: s.IncidentChange, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)
):
    actor.require("operator_admin", "dispatcher", "service_manager", "technician")
    row = require_incident(db, actor, identity)
    if data.status=="speaking":
        fail(409,"Der Gesprächszustand wird durch die tatsächliche Telefonieverbindung gesetzt")
    if data.status in {"rescued", "false_alarm", "closed"}:
        services.validate_incident_change(db, row, data, actor)
        active = list(db.scalars(select(m.Call.id).where(
            m.Call.incident_id == identity, m.Call.ended_at.is_(None),
            m.Call.state.in_(("identifying", "waiting", "connecting", "connected")),
        )))
        db.commit()  # The protocol service persists call end through a separate DB connection.
        for call_id in active:
            await protocol_control({"action": "hangup", "call_id": call_id})
            services.audit(db, actor.subject, "call.hangup", call_id,
                           detail={"incident_id": identity, "reason": "incident." + data.status})
            db.commit()
    services.change_incident(db, row, data, actor)
    return public(row)


@app.post(API + "/incidents/{identity}/notes", status_code=201)
def add_note(identity: str, data: s.NoteInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    incident = require_incident(db, actor, identity)
    row = m.Note(incident_id=identity, author=actor.subject, text=data.text)
    db.add(row)
    db.flush()
    services.audit(
        db, actor.subject, "incident.note", identity, db.get(m.Asset, incident.asset_id) if incident.asset_id else None,
        {"note_id":row.id}
    )
    db.commit()
    return public(row)


@app.get(API + "/calls")
def calls(kind: Literal["alarm","check","fault","service","outgoing","unknown"] | None = None,
          q: str = Query(default="",max_length=200), customer_id: str | None = None,
          offset: int = Query(default=0,ge=0),limit: int = Query(default=250,ge=1,le=250),
          actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "dispatcher", "service_manager", "technician")
    query = select(m.Call)
    if not actor.roles & {"operator_admin", "dispatcher"}:
        query = query.where(
            m.Call.device_id.in_(select(m.Device.id).where(m.Device.asset_id.in_(asset_ids(db, actor, technical=True))))
        )
    if kind:query=query.where(m.Call.kind==kind)
    if customer_id:
        query=query.where(m.Call.device_id.in_(select(m.Device.id).join(m.Asset).where(m.Asset.customer_id==customer_id)))
    if q.strip():
        needle=q.strip().lower()
        query=query.where(or_(func.lower(m.Call.id).contains(needle,autoescape=True),
            m.Call.device_id.in_(select(m.Device.id).join(m.Asset).where(or_(func.lower(m.Device.name).contains(needle,autoescape=True),func.lower(m.Device.p100_id).contains(needle,autoescape=True),func.lower(m.Asset.name).contains(needle,autoescape=True),func.lower(m.Asset.address).contains(needle,autoescape=True))))))
    return [public(x) for x in db.scalars(query.order_by(m.Call.created_at.desc(),m.Call.id).offset(offset).limit(limit))]


async def protocol_control(payload):
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                "http://protocol:8001/control",
                json=payload,
                headers={"Authorization": "Bearer " + settings().internal_token},
            )
            if response.status_code >= 400:
                fail(503, "Telefonieaktion fehlgeschlagen: " + response.json().get("detail", "unbekannt"))
            return response.json()
    except httpx.HTTPError:
        fail(503, "Telefoniedienst nicht erreichbar")


@app.get(API + "/telephony/profile")
def telephony_profile(actor: Actor = Depends(current_actor)):
    actor.require("operator_admin", "dispatcher")
    member = next((x for x in actor.memberships if x.sip_endpoint and x.sip_secret), None)
    cfg = settings()
    if not member or not cfg.telephony_domain:
        return {"configured": False}
    ice = []
    if cfg.turn_url and cfg.turn_secret:
        username = f"{int(time.time()) + 3600}:{member.sip_endpoint}"
        credential = base64.b64encode(
            hmac.new(cfg.turn_secret.encode(), username.encode(), hashlib.sha1).digest()
        ).decode()
        ice.append({"urls": [cfg.turn_url], "username": username, "credential": credential})
    return {
        "configured": True,
        "uri": f"sip:{member.sip_endpoint}@{cfg.telephony_domain}",
        "username": member.sip_endpoint,
        "password": member.sip_secret,
        "websocket": f"wss://{cfg.telephony_domain}/sip",
        "ice_servers": ice,
    }


@app.get(API + "/telephony/incoming")
async def incoming_phone(actor: Actor = Depends(current_actor),db:Session=Depends(get_db)):
    actor.require("operator_admin", "dispatcher")
    member = next((x for x in actor.memberships if x.sip_endpoint), None)
    if not member:
        fail(409, "Kein persönlicher SIP-Arbeitsplatz eingerichtet")
    result=await protocol_control({"action": "incoming", "operator": member.sip_endpoint})
    call=db.get(m.Call,result.get("call_id")) if result.get("call_id") else None
    device=db.get(m.Device,call.device_id) if call and call.device_id else None
    asset=db.get(m.Asset,device.asset_id) if device else None
    customer=db.get(m.Customer,asset.customer_id) if asset else None
    result.update(incident_id=call.incident_id if call else None,asset_name=asset.name if asset else "",customer_name=customer.name if customer else "",address=asset.address if asset else "")
    return result


@app.post(API + "/calls/{identity}/{action}")
async def control_call(
    identity: str, action: str, target: str = "", actor: Actor = Depends(current_actor), db: Session = Depends(get_db)
):
    actor.require("operator_admin", "dispatcher")
    if action not in {"connect", "hangup", "transfer", "conference", "media-ready", "media-lost"}:
        fail(404, "Aktion nicht gefunden")
    row = db.get(m.Call, identity)
    if not row:
        fail(404, "Anruf nicht gefunden")
    member = next((x for x in actor.memberships if x.sip_endpoint), None)
    if not member:
        fail(409, "Kein persönlicher SIP-Arbeitsplatz eingerichtet")
    if action=="connect":
        workplace=db.scalar(select(m.OperatorSession).where(m.OperatorSession.subject==actor.subject,m.OperatorSession.phone_claimed).order_by(m.OperatorSession.last_seen.desc()))
        if workplace:
            from .operators import connect as workplace_connect
            return await workplace_connect(identity,s.OperatorAction(session_id=workplace.id),actor,db)
        if db.scalar(select(m.OperatorSession.id).where(m.OperatorSession.subject==actor.subject).limit(1)):
            fail(409,"Headset prüfen, Telefon verbinden und Verfügbarkeit einschalten")
    if row.incident_id:
        incident = require_incident(db, actor, row.incident_id)
        if incident.status == "new" and action == "connect":
            services.change_incident(db, incident, s.IncidentChange(status="assigned"), actor)
        elif incident.assigned_to != actor.subject and "operator_admin" not in actor.roles:
            fail(409, "Vorgang wird bereits bearbeitet")
    if action in {"transfer", "conference"}:
        if not db.scalar(
            select(m.Membership).where(
                m.Membership.sip_endpoint == target,
                m.Membership.role.in_(("operator_admin", "dispatcher")),
                or_(m.Membership.expires_at.is_(None), m.Membership.expires_at > now()),
            )
        ):
            fail(422, "Ziel ist kein aktiver Disponentenplatz")
    db.commit()  # Never hold a DB connection while awaiting the protocol service.
    result = await protocol_control(
        {"action": action, "call_id": identity, "operator": member.sip_endpoint, "target": target}
    )
    services.audit(db, actor.subject, "call." + action, identity)
    db.commit()
    return result


@app.post(API + "/devices/{identity}/callback")
async def callback(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "dispatcher")
    device = require_device(db, actor, identity, technical=True)
    member = next((x for x in actor.memberships if x.sip_endpoint), None)
    if not device.sip_endpoint or not member:
        fail(409, "Gerät oder Arbeitsplatz besitzt keinen SIP-Endpunkt")
    db.commit()
    result = await protocol_control(
        {"action": "callback", "endpoint": device.sip_endpoint, "operator": member.sip_endpoint}
    )
    services.audit(db, actor.subject, "call.callback", identity, db.get(m.Asset, device.asset_id))
    db.commit()
    return result


@app.get(API + "/devices/{identity}/commands")
def commands(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "dispatcher", "service_manager", "technician")
    require_device(db, actor, identity, technical=True)
    return [
        public(x)
        for x in db.scalars(
            select(m.Command).where(m.Command.device_id == identity).order_by(m.Command.created_at.desc()).limit(100)
        )
    ]


@app.post(API + "/devices/{identity}/commands", status_code=201)
def add_command(
    identity: str, data: s.CommandInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)
):
    if data.kind == "configure":
        actor.require("operator_admin", "service_manager", "technician")
    else:
        actor.require("operator_admin", "dispatcher", "service_manager", "technician")
    device = require_device(db, actor, identity, technical=True)
    return public(services.command(db, device, data, actor.subject))


@app.post(API + "/devices/{identity}/analytics-primary")
def select_analytics_source(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    services.lock(db, "pilot-caps")
    device = require_device(db, actor, identity, technical=True)
    if not device.enabled:
        fail(409, "Deaktiviertes Gerät kann keine Auswertungsquelle sein")
    db.execute(update(m.Device).where(m.Device.asset_id == device.asset_id).values(analytics_primary=False))
    db.flush()
    device.analytics_primary = True
    services.audit(db, actor.subject, "analytics.source_selected", device.id, db.get(m.Asset, device.asset_id))
    db.commit()
    return public(device)


def date_range(start, end):
    end = end or now()
    start = start or end - timedelta(days=7)
    if end <= start or end - start > timedelta(days=732):
        fail(422, "Berichtszeitraum muss zwischen einer Sekunde und 24 Monaten liegen")
    return start.replace(minute=0, second=0, microsecond=0), end


def make_report(db, actor, start, end, customer_id, asset_id=None):
    ids = asset_ids(db, actor)
    if asset_id:
        if asset_id not in ids:
            fail(404, "Anlage nicht gefunden")
        ids = [asset_id]
    if customer_id:
        ids = list(db.scalars(select(m.Asset.id).where(m.Asset.id.in_(ids), m.Asset.customer_id == customer_id)))
    return report(db, ids, *date_range(start, end))


@app.get(API + "/analytics")
def analytics(
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    customer_id: str | None = None,
    asset_id: str | None = None,
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
):
    return make_report(db, actor, start, end, customer_id, asset_id)


@app.get(API + "/analytics/export.{extension}")
def export(
    extension: str,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    customer_id: str | None = None,
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
):
    data = make_report(db, actor, start, end, customer_id)
    if extension == "csv":
        output = io.StringIO(newline="")
        fields = [
            "asset_id",
            "name",
            "trips",
            "samples",
            "fault_samples",
            "average_load_pct",
            "max_load_pct",
            "coverage_pct",
        ]
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for item in data["assets"]:
            # Prevent spreadsheet formula injection from customer-controlled names.
            writer.writerow(
                {
                    k: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v
                    for k, v in item.items()
                }
            )
        content, media = ("\ufeff" + output.getvalue()).encode(), "text/csv; charset=utf-8"
    elif extension == "pdf":
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from zoneinfo import ZoneInfo

        output = io.BytesIO()
        styles = getSampleStyleSheet()
        story = [
            Paragraph("ELENA · Nutzungsbericht", styles["Title"]),
            Paragraph(
                escape(
                    f"{data['start'].astimezone(ZoneInfo('Europe/Berlin')):%d.%m.%Y %H:%M} bis "
                    f"{data['end'].astimezone(ZoneInfo('Europe/Berlin')):%d.%m.%Y %H:%M} (Europe/Berlin)"
                ),
                styles["Normal"],
            ),
            Spacer(1, 16),
        ]
        rows = [["Anlage", "Fahrten", "Last Ø [%]", "Abdeckung"]]
        for item in data["assets"]:
            rows.append(
                [
                    Paragraph(escape(item["name"]), styles["Normal"]),
                    f"{item['trips']:,}".replace(",", "."),
                    str(item["average_load_pct"]).replace(".", ",") if item["average_load_pct"] is not None else "-",
                    str(item["coverage_pct"]).replace(".", ",") + " %",
                ]
            )
        table = Table(rows, colWidths=[230, 65, 65, 90], repeatRows=1)
        table.setStyle(
            TableStyle(
                [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8f4f1")), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]
            )
        )
        story += [table, Spacer(1, 18)]
        story += [Paragraph(escape(x), styles["Normal"]) for x in data["limitations"]]
        labels = {
            "elena": "ELENA",
            "simulator": "Aufzugssimulator",
            "csv": "CSV-Import",
            "modbus": "Modbus",
            "measured": "Gemessen",
            "simulated": "Simulation",
            "late": "Nachgeliefert",
            "estimated": "Geschätzt",
            "unknown": "Unbekannt",
            "time_unknown": "Uhrzeit unbekannt",
            "time_skew": "Zeitabweichung",
            "sequence_gap": "Sequenzlücke",
        }
        for title, values in (("Quellen", data["sources"]), ("Datenqualität", data["quality"])):
            story.append(
                Paragraph(
                    escape(
                        title
                        + ": "
                        + ", ".join(
                            f"{labels.get(key, key)} ({value:,})".replace(",", ".") for key, value in values.items()
                        )
                    ),
                    styles["Normal"],
                )
            )
        story.append(
            Paragraph(
                "Datenabdeckung bezeichnet beobachtete Messintervalle, keine zugesicherte Anlagenverfügbarkeit.",
                styles["Normal"],
            )
        )

        def footer(canvas, document):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.drawString(72, 35, "ELENA Pilot - Keine Personenzählung")
            canvas.drawRightString(520, 35, f"Seite {document.page}")
            canvas.restoreState()

        SimpleDocTemplate(output).build(story, onFirstPage=footer, onLaterPages=footer)
        content, media = output.getvalue(), "application/pdf"
    else:
        fail(404, "Exportformat nicht verfügbar")
    services.audit(db, actor.subject, "report.export", extension)
    db.commit()
    return Response(
        content,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="elena-bericht.{extension}"',
            "Cache-Control": "no-store",
        },
    )


@app.get(API + "/administration")
def administration(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    languages = dict(db.execute(select(m.UserPreference.subject, m.UserPreference.language)).all())
    return {
        "memberships": [{**public(x), "language": languages.get(x.subject, "de")} for x in db.scalars(select(m.Membership))],
        "service_organizations": [public(x) for x in db.scalars(select(m.ServiceOrganization))],
        "grants": [public(x) for x in db.scalars(select(m.ServiceGrant))],
    }


@app.post(API + "/memberships", status_code=201)
def add_membership(data: s.MemberInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    customer_role = data.role.startswith("customer_")
    service_role = data.role in {"service_manager", "technician"}
    if customer_role != bool(data.customer_id) or service_role != bool(data.service_org_id):
        fail(422, "Rolle benötigt eine passende Kunden- oder Serviceorganisation")
    row = m.Membership(**data.model_dump(exclude={"language"}))
    db.add(row)
    if data.language is not None:
        store_language(db, data.subject, data.language)
    services.audit(db, actor.subject, "membership.created", data.subject)
    db.commit()
    return public(row)


@app.delete(API + "/memberships/{identity}", status_code=204)
def remove_membership(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = db.get(m.Membership, identity)
    if not row:
        fail(404, "Mitgliedschaft nicht gefunden")
    if row.subject == actor.subject:
        fail(409, "Eigene Mitgliedschaft kann hier nicht entfernt werden")
    services.audit(db, actor.subject, "membership.revoked", row.subject)
    db.delete(row)
    db.commit()


@app.post(API + "/service-organizations", status_code=201)
def add_service_org(data: s.CustomerInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = m.ServiceOrganization(name=data.name)
    db.add(row)
    db.commit()
    return public(row)


@app.post(API + "/service-grants", status_code=201)
def add_grant(data: s.GrantInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    asset = require_asset(db, actor, data.asset_id)
    row = db.scalar(
        select(m.ServiceGrant).where(
            m.ServiceGrant.asset_id == data.asset_id, m.ServiceGrant.service_org_id == data.service_org_id
        )
    )
    if row:
        row.expires_at = data.expires_at
    else:
        row = m.ServiceGrant(**data.model_dump())
        db.add(row)
    services.audit(db, actor.subject, "service.access_granted", data.service_org_id, asset)
    db.commit()
    return public(row)


@app.delete(API + "/service-grants/{identity}", status_code=204)
def revoke_grant(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = db.get(m.ServiceGrant, identity)
    if not row:
        fail(404, "Freigabe nicht gefunden")
    services.audit(db, actor.subject, "service.access_revoked", row.service_org_id, db.get(m.Asset, row.asset_id))
    db.delete(row)
    db.commit()


@app.get(API + "/audit")
def audit_log(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    return [public(x) for x in db.scalars(select(m.Audit).order_by(m.Audit.created_at.desc()).limit(200))]


@app.get(API + "/operations")
def operations(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    usage = shutil.disk_usage(settings().disk_path)
    return {
        "disk_free_bytes": usage.free,
        "disk_total_bytes": usage.total,
        "disk_warning": usage.free < settings().min_free_bytes + 1024**3,
        "raw_days": settings().raw_days,
        "aggregate_months": settings().aggregate_months,
        "pending_rollups": db.scalar(select(func.count()).select_from(m.DirtyBucket)),
        "customers": db.scalar(select(func.count()).select_from(m.Customer)),
        "devices": db.scalar(select(func.count()).select_from(m.Device)),
        "pilot": True,
    }


@app.post(API + "/events/ticket")
def event_ticket(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    token = secrets.token_urlsafe(32)
    db.add(
        m.WebTicket(
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            subject=actor.subject,
            expires_at=now() + timedelta(seconds=30),
        )
    )
    db.commit()
    return {"ticket": token}


def consume_ticket(ticket):
    with factory()() as db:
        row = db.scalar(
            delete(m.WebTicket)
            .where(
                m.WebTicket.token_hash == hashlib.sha256(ticket.encode()).hexdigest(), m.WebTicket.expires_at > now()
            )
            .returning(m.WebTicket)
        )
        if row is None:
            return None
        subject = row.subject
        db.commit()
        return subject


def event_snapshot(subject):
    with factory()() as db:
        # Entire synchronous transaction runs outside the event loop, including pool waits.
        actor = actor_for_subject(db, subject)
        ids = asset_ids(db, actor)
        snapshot = {
            "type": "snapshot",
            "at": now(),
            "devices": [
                {"id": x.id, "asset_id": x.asset_id, "last_seen": x.last_seen, "latest": x.latest}
                for x in db.scalars(select(m.Device).where(m.Device.asset_id.in_(ids)))
            ],
        }
        if actor.technical:
            snapshot["incidents"] = [
                public(x)
                for x in db.scalars(incident_query(db, actor).where(m.Incident.status.in_(services.ACTIVE)).limit(100))
            ]
        return jsonable_encoder(snapshot)


@app.websocket(API + "/events")
async def events(websocket: WebSocket, ticket: str = ""):
    cfg = settings()
    if websocket.headers.get("origin") != (cfg.ws_origin or cfg.public_url):
        await websocket.close(code=1008)
        return
    subject = await asyncio.to_thread(consume_ticket, ticket)
    if subject is None:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        while True:
            snapshot = await asyncio.to_thread(event_snapshot, subject)
            await asyncio.wait_for(websocket.send_json(snapshot), timeout=5)
            await asyncio.sleep(2)
    except (WebSocketDisconnect, RuntimeError, asyncio.TimeoutError):
        pass
    except HTTPException:
        await websocket.close(code=1008)


@app.post("/internal/p100", dependencies=[Depends(internal_auth)])
def p100(data: s.P100Input, db: Session = Depends(get_db)):
    return services.receive_p100(db, data)


@app.post("/internal/calls", dependencies=[Depends(internal_auth)])
async def internal_call(data: s.CallEvent, db: Session = Depends(get_db)):
    services.lock(db, "call:" + data.call_id)
    row = db.get(m.Call, data.call_id)
    previous_state=row.state if row else None
    was_connected = row is not None and row.state == "connected"
    if row is None:
        device = db.scalar(select(m.Device).where(m.Device.sip_endpoint == data.endpoint, m.Device.enabled))
        row = m.Call(
            id=data.call_id,
            device_id=device.id if device else None,
            endpoint=data.endpoint,
            kind="outgoing" if data.outgoing else "unknown",
            state=data.state,
        )
        db.add(row)
    elif row.endpoint != data.endpoint:
        fail(409, "Sitzung gehört zu anderem Endpunkt")
    elif row.ended_at is not None:
        return public(row)  # Delayed bridge events must never revive an ended call.
    else:
        row.state = data.state
    if data.state == "connected" and data.operator_endpoint and row.incident_id:
        member = db.scalar(
            select(m.Membership).where(
                m.Membership.sip_endpoint == data.operator_endpoint,
                m.Membership.role.in_(("operator_admin", "dispatcher")),
                or_(m.Membership.expires_at.is_(None), m.Membership.expires_at > now()),
            )
        )
        incident = db.get(m.Incident, row.incident_id)
        if member and incident and incident.status in {"new", "assigned", "speaking"}:
            incident.assigned_to, incident.status, incident.updated_at = member.subject, "speaking", now()
    elif row.incident_id:
        services.lock(db,"incident-state:"+row.incident_id)
        incident=db.get(m.Incident,row.incident_id)
        another=db.scalar(select(m.Call.id).where(m.Call.incident_id==row.incident_id,m.Call.id!=row.id,
                         m.Call.ended_at.is_(None),m.Call.state=="connected").limit(1))
        if incident and incident.status=="speaking" and not another:
            incident.status="assigned";incident.updated_at=now()
        if incident and was_connected and data.state in {"ended","interrupted"}:
            services.audit(db,"protocol","incident.call_ended",incident.id,
                           detail={"call_id":row.id,"reason":"Sprachverbindung beendet; Vorgang bleibt bis zum Abschluss offen."})
    if data.state in {"ended", "interrupted"}:
        row.ended_at = now()
        if not row.telegram and not data.outgoing and row.kind != "service":
            device = db.get(m.Device, row.device_id) if row.device_id else None
            incident = services.open_incident(db, device, "identity", "Anruf ohne gültige P100-Identifikation")
            row.incident_id = incident.id
    from .case_archive import signal
    from .archive_store import queue_source
    if previous_state!=row.state:
        signal(db,'call',row.id,'call.'+row.state,{'previous_state':previous_state,'state':row.state,
            'operator_endpoint':data.operator_endpoint,'incident_id':row.incident_id})
    queue_source(db,'call',row.id)
    if row.incident_id:queue_source(db,'incident',row.incident_id)
    db.commit()
    return public(row)
