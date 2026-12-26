"""Copyright (c) 2026 Jörg Harzmann. Tenant-scoped long-term evidence and service work orders."""

from datetime import datetime, timedelta
import hashlib
import tempfile
from typing import Literal
from urllib.parse import quote
from fastapi import APIRouter, Depends, Query, UploadFile, File
from fastapi.responses import Response, StreamingResponse
from pydantic import Field, model_validator
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session, defer
from starlette.background import BackgroundTask
from . import models as m
from .auth import Actor, asset_ids, current_actor, fail, require_asset, TECH_ROLES
from .db import get_db, now
from .schemas import Strict
from .archive_store import json_value, ensure_case, replace_snapshot, append_event, verify_journal, canonical
from .case_archive import request_window, read_window
from .archive_retention import readiness

router = APIRouter(prefix="/api/v1/archive", tags=["Long-term archive"])


def scoped(db, actor, model, technical=True):
    if technical and not actor.technical:
        fail(403, "Technische Berechtigung erforderlich")
    global_roles = {"operator_admin", "dispatcher"} if technical else {"operator_admin", "dispatcher", "sales"}
    query = select(model)
    if actor.roles & global_roles:
        return query
    customers = {
        member.customer_id
        for member in actor.memberships
        if member.customer_id and (not technical or member.role in TECH_ROLES)
    }
    current_scope = asset_ids(db, actor, technical=technical)
    historical_safe = select(m.Asset.id).where(m.Asset.id.in_(current_scope), m.Asset.customer_id == model.customer_id)
    return query.where(or_(model.customer_id.in_(customers), model.asset_id.in_(historical_safe)))


def require_case(db, actor, identity):
    row = db.scalar(scoped(db, actor, m.ArchiveCase).where(m.ArchiveCase.id == identity))
    if row is None:
        fail(404, "Archivvorgang nicht gefunden")
    return row


def case_data(row):
    return json_value(
        {
            key: getattr(row, key)
            for key in (
                "id",
                "customer_id",
                "asset_id",
                "device_id",
                "kind",
                "title",
                "status",
                "source_kind",
                "source_id",
                "opened_at",
                "closed_at",
                "due_at",
                "revision",
                "event_count",
                "legal_hold",
                "created_by",
                "updated_at",
            )
        }
    )


class ChecklistItem(Strict):
    id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=300)
    result: Literal["pending", "pass", "fail", "na"] = "pending"
    note: str = Field(default="", max_length=2000)


class WorkInput(Strict):
    asset_id: str
    device_id: str | None = None
    kind: Literal["maintenance", "inspection"]
    title: str = Field(min_length=1, max_length=240)
    due_at: datetime | None = None
    checklist: list[ChecklistItem] = Field(default_factory=list, max_length=100)
    note: str = Field(default="", max_length=4000)
    related_case_id: str | None = None

    @model_validator(mode="after")
    def aware(self):
        if self.due_at is not None and (self.due_at.tzinfo is None or self.due_at.utcoffset() is None):
            raise ValueError("Timezone required")
        if len({item.id for item in self.checklist}) != len(self.checklist):
            raise ValueError("Checklist IDs must be unique")
        return self


class WorkChange(Strict):
    revision: int = Field(ge=1)
    status: Literal["open", "in_progress", "closed"]
    checklist: list[ChecklistItem] = Field(default_factory=list, max_length=100)
    reason: str = Field(default="", max_length=4000)
    next_due_at: datetime | None = None

    @model_validator(mode="after")
    def aware(self):
        if self.next_due_at is not None and (self.next_due_at.tzinfo is None or self.next_due_at.utcoffset() is None):
            raise ValueError("Timezone required")
        if len({item.id for item in self.checklist}) != len(self.checklist):
            raise ValueError("Checklist IDs must be unique")
        return self


class ArchiveNote(Strict):
    text: str = Field(min_length=1, max_length=4000)


class HoldChange(Strict):
    hold: bool
    reason: str = Field(min_length=1, max_length=2000)


@router.get("/readiness")
def retention_readiness(actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    return readiness(db)


@router.get("/cases")
def cases(
    q: str = Query(default="", max_length=160),
    kind: str | None = None,
    status: str | None = None,
    customer_id: str | None = None,
    asset_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
):
    query = scoped(db, actor, m.ArchiveCase)
    if q:
        query = query.where(m.ArchiveCase.title.ilike("%" + q + "%"))
    if kind:
        query = query.where(m.ArchiveCase.kind == kind)
    if status:
        query = query.where(m.ArchiveCase.status == status)
    if customer_id:
        query = query.where(m.ArchiveCase.customer_id == customer_id)
    if asset_id:
        query = query.where(m.ArchiveCase.asset_id == asset_id)
    return [
        case_data(row)
        for row in db.scalars(
            query.order_by(m.ArchiveCase.opened_at.desc(), m.ArchiveCase.id).offset(offset).limit(limit)
        )
    ]


@router.post("/cases", status_code=201)
def create_case(data: WorkInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    if not data.title.strip() or any(not item.text.strip() for item in data.checklist):
        fail(422, "Titel und Prüfpunkte dürfen nicht leer sein")
    asset = require_asset(db, actor, data.asset_id, technical=True)
    if data.device_id:
        device = db.get(m.Device, data.device_id)
        if device is None or device.asset_id != asset.id:
            fail(422, "Gerät gehört nicht zur Anlage")
    if data.related_case_id:
        related = require_case(db, actor, data.related_case_id)
        if related.customer_id != asset.customer_id or related.asset_id != asset.id:
            fail(422, "Verknüpfter Vorgang gehört nicht zur Anlage")
    if data.kind == "inspection" and not data.checklist:
        fail(422, "Eine Prüfung benötigt eine Checkliste")
    row = ensure_case(
        db, data.kind, "manual", m.uid(), data.title, now(), asset.id, data.device_id, actor=actor.subject
    )
    row.due_at = data.due_at
    content = {
        **row.snapshot,
        "work": {
            "checklist": [x.model_dump() for x in data.checklist],
            "note": data.note,
            "related_case_id": data.related_case_id,
            "checklist_version": 1,
            "next_due_at": None,
        },
    }
    replace_snapshot(db, row, content, "work.created", actor.subject)
    db.commit()
    return case_data(row)


@router.get("/cases/{identity}")
def case_detail(
    identity: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=250),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
):
    row = require_case(db, actor, identity)
    try:
        verify_journal(db, row)
    except ValueError as exc:
        fail(409, str(exc))
    events = list(
        db.scalars(
            select(m.ArchiveJournal)
            .where(m.ArchiveJournal.case_id == row.id)
            .order_by(m.ArchiveJournal.position)
            .offset(offset)
            .limit(limit)
        )
    )
    windows = list(
        db.scalars(select(m.ArchiveWindow).where(m.ArchiveWindow.case_id == row.id).order_by(m.ArchiveWindow.starts_at))
    )
    documents = list(
        db.scalars(
            select(m.ArchiveDocument).options(defer(m.ArchiveDocument.data)).where(m.ArchiveDocument.case_id == row.id)
        )
    )
    return {
        **case_data(row),
        "snapshot": row.snapshot,
        "integrity_verified": True,
        "events": [
            json_value(
                {
                    key: getattr(e, key)
                    for key in ("id", "position", "action", "actor", "occurred_at", "recorded_at", "detail", "digest")
                }
            )
            for e in events
        ],
        "events_offset": offset,
        "events_more": offset + len(events) < row.event_count,
        "windows": [
            json_value(
                {
                    key: getattr(w, key)
                    for key in (
                        "id",
                        "kind",
                        "device_id",
                        "starts_at",
                        "ends_at",
                        "status",
                        "records",
                        "coverage",
                        "verified",
                        "revision",
                    )
                }
            )
            for w in windows
        ],
        "documents": [
            json_value(
                {
                    key: getattr(d, key)
                    for key in ("id", "name", "content_type", "size", "digest", "author", "created_at")
                }
            )
            for d in documents
        ],
    }


@router.patch("/cases/{identity}")
def update_work(identity: str, data: WorkChange, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    from .services import lock

    lock(db, "archive-case:" + identity)
    row = require_case(db, actor, identity)
    db.refresh(row)
    if row.source_kind != "manual":
        fail(409, "Quellvorgang wird über seine ursprüngliche Bearbeitung geführt")
    if row.revision != data.revision:
        fail(409, "Vorgang wurde zwischenzeitlich geändert")
    if row.status == "closed":
        fail(409, "Abgeschlossene Befunde bleiben erhalten; Ergänzung als Notiz erfassen")
    original = {item["id"]: item["text"] for item in row.snapshot.get("work", {}).get("checklist", [])}
    if original != {item.id: item.text for item in data.checklist}:
        fail(422, "Prüfpunkte des erteilten Auftrags müssen erhalten bleiben")
    if data.status == "closed":
        if not data.reason.strip():
            fail(422, "Abschlussbegründung erforderlich")
        if row.kind == "inspection" and not data.checklist:
            fail(422, "Prüfcheckliste erforderlich")
        if any(x.result == "pending" for x in data.checklist):
            fail(422, "Checkliste ist noch unvollständig")
        if any(x.result == "fail" and not x.note.strip() for x in data.checklist):
            fail(422, "Abweichungen benötigen einen Befund")
    row.status = data.status
    if row.status == "closed":
        row.closed_at = now()
    work = {
        **row.snapshot.get("work", {}),
        "checklist": [x.model_dump() for x in data.checklist],
        "reason": data.reason,
        "next_due_at": data.next_due_at,
        "checklist_version": row.snapshot.get("work", {}).get("checklist_version", 1) + 1,
    }
    replace_snapshot(db, row, {**row.snapshot, "work": work}, "work." + data.status, actor.subject)
    if row.closed_at and row.device_id:
        request_window(db, row, "closure", row.closed_at - timedelta(minutes=5), row.closed_at + timedelta(minutes=5))
    db.commit()
    return case_data(row)


@router.get("/cases/{identity}/export.json")
def export_case(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = require_case(db, actor, identity)
    try:
        verify_journal(db, row)
    except ValueError as exc:
        fail(409, str(exc))
    output = tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode="w+b")
    try:
        output.write(
            b'{"case":'
            + canonical({**case_data(row), "snapshot": row.snapshot, "snapshot_hash": row.snapshot_hash})
            + b',"journal":['
        )
        first = True
        for event in db.scalars(
            select(m.ArchiveJournal)
            .where(m.ArchiveJournal.case_id == identity)
            .order_by(m.ArchiveJournal.position)
            .execution_options(yield_per=100)
        ):
            if not first:
                output.write(b",")
            output.write(canonical({column.name: getattr(event, column.name) for column in event.__table__.columns}))
            first = False
        evidence = list(db.scalars(select(m.ArchiveWindow).where(m.ArchiveWindow.case_id == identity)))
        documents = list(
            db.scalars(
                select(m.ArchiveDocument)
                .options(defer(m.ArchiveDocument.data))
                .where(m.ArchiveDocument.case_id == identity)
            )
        )
        output.write(
            b'],"windows":'
            + canonical([{column.name: getattr(w, column.name) for column in w.__table__.columns} for w in evidence])
        )
        output.write(
            b',"documents":'
            + canonical(
                [
                    {key: getattr(doc, key) for key in ("id", "name", "digest", "size", "content_type")}
                    for doc in documents
                ]
            )
            + b"}"
        )
        output.seek(0)
    except Exception:
        output.close()
        raise

    def chunks():
        while value := output.read(65536):
            yield value

    return StreamingResponse(
        chunks(),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="elena-case-' + identity + '.json"',
            "X-Content-Type-Options": "nosniff",
        },
        background=BackgroundTask(output.close),
    )


@router.post("/cases/{identity}/notes")
def add_note(identity: str, data: ArchiveNote, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = require_case(db, actor, identity)
    if not data.text.strip():
        fail(422, "Notiz darf nicht leer sein")
    append_event(db, row, "archive.note", actor.subject, now(), {"text": data.text}, m.uid())
    db.commit()
    return {"saved": True}


@router.post("/cases/{identity}/hold")
def hold_case(identity: str, data: HoldChange, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = require_case(db, actor, identity)
    row.legal_hold = data.hold
    append_event(db, row, "archive.hold_changed", actor.subject, now(), data.model_dump(), m.uid())
    db.commit()
    return case_data(row)


@router.post("/cases/{identity}/documents", status_code=201)
def add_document(
    identity: str, file: UploadFile = File(...), actor: Actor = Depends(current_actor), db: Session = Depends(get_db)
):
    from .services import lock

    row = require_case(db, actor, identity)
    allowed = {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "text/plain",
        "text/csv",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    if file.content_type not in allowed:
        fail(422, "Dokumenttyp nicht unterstützt")
    data = file.file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        fail(413, "Dokument überschreitet 5 MiB")
    name = (file.filename or "Dokument").replace("\\", "/").split("/")[-1][:200]
    if not name or any(ord(c) < 32 or ord(c) == 127 for c in name):
        fail(422, "Ungültiger Dateiname")
    lock(db, "archive-document-budget")
    if (db.scalar(select(func.sum(m.ArchiveDocument.size))) or 0) + len(data) > 1_000_000_000:
        fail(507, "Dokumentbudget ausgeschöpft")
    doc = m.ArchiveDocument(
        case_id=row.id,
        name=name,
        content_type=file.content_type,
        digest=hashlib.sha256(data).hexdigest(),
        size=len(data),
        data=data,
        author=actor.subject,
    )
    db.add(doc)
    db.flush()
    append_event(
        db,
        row,
        "archive.document_added",
        actor.subject,
        now(),
        {"document_id": doc.id, "name": name, "sha256": doc.digest},
        doc.id,
    )
    db.commit()
    return {"id": doc.id, "name": name, "size": doc.size, "digest": doc.digest}


@router.get("/documents/{identity}")
def document(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = db.get(m.ArchiveDocument, identity)
    if row is None:
        fail(404, "Dokument nicht gefunden")
    require_case(db, actor, row.case_id)
    if hashlib.sha256(row.data).hexdigest() != row.digest:
        fail(409, "Dokumentprüfung fehlgeschlagen")
    return Response(
        bytes(row.data),
        media_type=row.content_type,
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(row.name),
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/windows/{identity}/download")
def evidence_download(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = db.get(m.ArchiveWindow, identity)
    if row is None:
        fail(404, "Nachweis nicht gefunden")
    require_case(db, actor, row.case_id)
    output = tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode="w+b")
    try:
        output.write(
            canonical(
                {
                    "__meta__": {
                        "window_id": row.id,
                        "starts_at": row.starts_at,
                        "ends_at": row.ends_at,
                        "coverage": row.coverage,
                        "records": row.records,
                        "sha256": row.source_hash,
                    }
                }
            )
            + b"\n"
        )
        for value in read_window(db, row):
            output.write(canonical(value) + b"\n")
    except ValueError as exc:
        output.close()
        fail(409, str(exc))
    output.seek(0)

    def chunks():
        while value := output.read(65536):
            yield value

    return StreamingResponse(
        chunks(),
        media_type="application/x-ndjson",
        headers={
            "Content-Disposition": 'attachment; filename="elena-evidence-' + row.id + '.jsonl"',
            "X-Content-Type-Options": "nosniff",
        },
        background=BackgroundTask(output.close),
    )


@router.get("/hours")
def long_term_hours(
    device_id: str,
    start: datetime,
    end: datetime,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=168, ge=1, le=744),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
):
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        fail(422, "Gültiger UTC-Zeitraum erforderlich")
    query = (
        scoped(db, actor, m.LongTermHour, technical=False)
        .where(m.LongTermHour.device_id == device_id, m.LongTermHour.bucket >= start, m.LongTermHour.bucket < end)
        .order_by(m.LongTermHour.bucket)
        .offset(offset)
        .limit(limit)
    )
    return [
        json_value(
            {
                "id": row.id,
                "device_id": row.device_id,
                "bucket": row.bucket,
                "revision": row.revision,
                "rule_version": row.rule_version,
                "source_samples": row.source_samples,
                "verified": row.verified,
                "needs_review": row.needs_review,
                "review_reason": row.review_reason,
                "summary": row.summary,
                "facts_count": row.facts_count,
                "source_hash": row.source_hash,
            }
        )
        for row in db.scalars(query)
    ]


@router.get("/hours/{identity}/facts")
def hour_facts(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    from .long_term import verify_hour

    row = db.scalar(scoped(db, actor, m.LongTermHour, technical=False).where(m.LongTermHour.id == identity))
    if row is None:
        fail(404, "Auswertungsnachweis nicht gefunden")
    try:
        return verify_hour(row)
    except ValueError as exc:
        fail(409, str(exc))
