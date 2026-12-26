"""Copyright (c) 2026 Jörg Harzmann. Scoped sales workflow and reproducible customer reports."""
from datetime import date, datetime
import hashlib
from typing import Literal
from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response
from pydantic import Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session, defer
from . import models as m
from .auth import Actor, asset_ids, current_actor, fail, require_asset
from .db import get_db, now
from .schemas import Strict
from .services import audit
from .sales_analysis import analyse

router = APIRouter(prefix="/api/v1/sales", tags=["Sales insights"])
STATES = {"review": {"confirmed", "dismissed"}, "confirmed": {"review", "offer", "implemented", "dismissed"},
          "offer": {"review", "confirmed", "implemented", "dismissed"}, "implemented": {"review"}, "dismissed": {"review"}}


class WindowInput(Strict):
    unit: Literal["week", "day", "hour", "year"] = "week"
    hour_end: datetime | None = None
    weeks: Literal[1, 4, 12] = 4
    end: date | None = None
    month: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")

    @model_validator(mode="after")
    def exclusive(self):
        if self.month and self.end: raise ValueError("Month and end are mutually exclusive")
        if self.month and self.unit != "week": raise ValueError("Month requires week mode")
        if self.hour_end and self.unit != "hour": raise ValueError("Hour end requires hour mode")
        if self.unit == "hour" and self.end: raise ValueError("Hour mode uses hour end")
        return self


class OpportunityInput(WindowInput):
    asset_id: str
    kind: Literal["data_review", "usage_review", "load_review", "service_review", "condition_review", "maintenance_window", "energy_review"]
    evidence_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class OpportunityChange(Strict):
    revision: int = Field(ge=1)
    status: Literal["review", "confirmed", "offer", "implemented", "dismissed"]
    owner: str = Field(default="", max_length=200)
    next_step: str = Field(default="", max_length=2000)
    follow_up: date | None = None
    comment: str = Field(default="", max_length=4000)


class ReportInput(WindowInput):
    customer_id: str
    language: Literal["de", "en"] = "de"


def opportunity_data(row):
    return {key: getattr(row, key) for key in ("id", "asset_id", "kind", "status", "owner", "next_step", "follow_up", "comment", "evidence", "revision", "created_at", "updated_at")}


@router.get("/insights")
def insights(weeks: int = Query(default=4, ge=1, le=12), end: date | None = None, customer_id: str | None = None,
             unit: Literal["week", "day", "hour", "year"] = "week", hour_end: datetime | None = None,
             actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    return analyse(db, actor, weeks=weeks, end=end, customer_id=customer_id, unit=unit, hour_end=hour_end)


@router.get("/opportunities")
def opportunities(customer_id: str | None = None, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "sales")
    ids = asset_ids(db, actor)
    if customer_id:
        ids = list(db.scalars(select(m.Asset.id).where(m.Asset.id.in_(ids), m.Asset.customer_id == customer_id)))
    return [opportunity_data(row) for row in db.scalars(select(m.SalesOpportunity).where(m.SalesOpportunity.asset_id.in_(ids)).order_by(m.SalesOpportunity.updated_at.desc()))]


@router.post("/opportunities", status_code=201)
def create_opportunity(data: OpportunityInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "sales")
    asset = require_asset(db, actor, data.asset_id)
    existing = db.scalar(select(m.SalesOpportunity).where(m.SalesOpportunity.asset_id == asset.id, m.SalesOpportunity.kind == data.kind))
    if existing: fail(409, "Potenzial wird bereits bearbeitet")
    result = analyse(db, actor, asset_id=asset.id, weeks=data.weeks, end=data.end, month=data.month, unit=data.unit, hour_end=data.hour_end)
    value = result["assets"][0]
    rec = next((item for item in value["recommendations"] if item["kind"] == data.kind), None)
    if not rec or value["evidence_hash"] != data.evidence_hash:
        fail(409, "Datenbasis geändert; Auswertung aktualisieren")
    evidence = jsonable_encoder({"rule_version": result["rule_version"], "window": result["window"], "generated_at": result["generated_at"], "asset": value, "recommendation": rec})
    from .user_preferences import language_for
    from .sales_words import tr
    row = m.SalesOpportunity(asset_id=asset.id, kind=data.kind, next_step=tr(rec["next_step"], language_for(db, actor.subject)), evidence=evidence)
    db.add(row)
    db.flush()
    audit(db, actor.subject, "sales.opportunity_created", row.id, asset, detail={"status": "review", "kind": data.kind, "evidence_hash": data.evidence_hash})
    db.commit()
    return opportunity_data(row)


@router.get("/opportunities/{identity}")
def opportunity(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "sales")
    row = db.get(m.SalesOpportunity, identity)
    if not row: fail(404, "Potenzial nicht gefunden")
    require_asset(db, actor, row.asset_id)
    result = opportunity_data(row)
    result["history"] = [{"at": entry.created_at, "subject": entry.subject, "action": entry.action, "detail": entry.detail}
                         for entry in db.scalars(select(m.Audit).where(m.Audit.target == identity, m.Audit.asset_id == row.asset_id,
                             m.Audit.action.in_(("sales.opportunity_created", "sales.opportunity_updated"))).order_by(m.Audit.created_at))]
    return result


@router.patch("/opportunities/{identity}")
def change_opportunity(identity: str, data: OpportunityChange, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin", "sales")
    row = db.get(m.SalesOpportunity, identity)
    if not row: fail(404, "Potenzial nicht gefunden")
    asset = require_asset(db, actor, row.asset_id)
    if row.revision != data.revision: fail(409, "Potenzial wurde zwischenzeitlich geändert; neu laden")
    if data.status != row.status and data.status not in STATES[row.status]: fail(422, "Statuswechsel nicht erlaubt")
    if data.status in ("implemented", "dismissed") and not data.comment.strip(): fail(422, "Abschluss benötigt eine Begründung")
    if data.status in ("confirmed", "offer") and (not data.owner.strip() or not data.next_step.strip()):
        fail(422, "Verantwortlicher und nächster Schritt sind erforderlich")
    values = data.model_dump(exclude={"revision"})
    values["follow_up"] = data.follow_up.isoformat() if data.follow_up else None
    before = {key: getattr(row, key) for key in values}
    changed = db.execute(update(m.SalesOpportunity).where(m.SalesOpportunity.id == identity, m.SalesOpportunity.revision == data.revision)
        .values(**values, revision=data.revision+1, updated_at=now()).execution_options(synchronize_session=False))
    if changed.rowcount != 1: fail(409, "Potenzial wurde zwischenzeitlich geändert; neu laden")
    audit(db, actor.subject, "sales.opportunity_updated", identity, asset, detail={"before": before, "after": values, "revision": data.revision+1})
    db.commit()
    db.refresh(row)
    return opportunity_data(row)


def accessible_report(db, actor, identity):
    row = db.get(m.CustomerReport, identity)
    if not row: fail(404, "Kundenbericht nicht gefunden")
    visible = set(asset_ids(db, actor))
    if not row.snapshot["assets"] or not all(item["asset_id"] in visible for item in row.snapshot["assets"]):
        fail(404, "Kundenbericht nicht gefunden")
    return row


def report_meta(row):
    return {"id": row.id, "customer_id": row.customer_id, "language": row.language, "created_at": row.created_at,
            "window": row.snapshot["window"], "rule_version": row.snapshot["rule_version"]}


@router.get("/reports")
def reports(customer_id: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    visible = set(asset_ids(db, actor))
    return [report_meta(row) for row in db.scalars(select(m.CustomerReport).options(defer(m.CustomerReport.pdf), defer(m.CustomerReport.csv)).where(m.CustomerReport.customer_id == customer_id)
        .order_by(m.CustomerReport.created_at.desc()).limit(100))
        if row.snapshot["assets"] and all(item["asset_id"] in visible for item in row.snapshot["assets"])]


@router.post("/reports", status_code=201)
def create_report(data: ReportInput, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    from .sales_report import render_pdf, render_csv
    result = analyse(db, actor, customer_id=data.customer_id, weeks=data.weeks, end=data.end, month=data.month, unit=data.unit, hour_end=data.hour_end)
    # Customer output deliberately contains no internal sales notes, owners or incident/call contents.
    row = m.CustomerReport(id=m.uid(), created_at=now(), customer_id=data.customer_id, author=actor.subject, language=data.language, snapshot=jsonable_encoder(result))
    meta = jsonable_encoder(report_meta(row))
    db.commit()  # Render without retaining a read transaction or pool connection.
    row.pdf = render_pdf(row.snapshot, data.language, meta)
    row.csv = render_csv(row.snapshot, data.language, meta)
    db.add(row)
    db.flush()
    audit(db, actor.subject, "sales.customer_report_created", row.id, detail={"customer_id": data.customer_id, "language": data.language})
    db.commit()
    return report_meta(row)


@router.get("/reports/{identity}")
def report_snapshot(identity: str, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = accessible_report(db, actor, identity)
    return {**report_meta(row), "snapshot": row.snapshot}


@router.get("/reports/{identity}/export.{extension}")
def export_report(identity: str, extension: Literal["pdf", "csv"], actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    row = accessible_report(db, actor, identity)
    content = row.pdf if extension == "pdf" else row.csv
    db.commit()
    return Response(content, media_type="application/pdf" if extension == "pdf" else "text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="elena-customer-report-{identity}.{extension}"', "Cache-Control": "no-store", "X-Content-SHA256": hashlib.sha256(content).hexdigest()})
