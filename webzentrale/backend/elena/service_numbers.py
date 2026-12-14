"""Administrative service routing. A caller number never identifies an elevator."""

import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from . import models as m
from .schemas import Strict
from .auth import current_actor, internal_auth
from .db import get_db, now
from .services import audit, lock

router = APIRouter()


class NumberInput(Strict):
    endpoint: str = Field(pattern=r"^service[0-9]{2}$")
    phone_number: str = Field(pattern=r"^\+?[0-9]{2,20}$")
    name: str = Field(min_length=1, max_length=160)
    operators: list[str] = Field(min_length=1, max_length=5)
    enabled: bool = True


class Incoming(Strict):
    call_id: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9_.:-]+$")
    endpoint: str = Field(pattern=r"^service[0-9]{2}$")
    called_number: str = Field(pattern=r"^[A-Za-z0-9_+.*@-]{1,128}$")
    caller_number: str = Field(default="", max_length=80)


def operators(db):
    return list(
        db.scalars(
            select(m.Membership).where(
                m.Membership.role.in_(("operator_admin", "dispatcher")),
                m.Membership.sip_endpoint != "",
                or_(m.Membership.expires_at.is_(None), m.Membership.expires_at > now()),
            )
        )
    )


@router.get("/api/v1/telephony/service-numbers")
def list_numbers(actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    return {
        "numbers": [
            {c.name: getattr(row, c.name) for c in row.__table__.columns}
            for row in db.scalars(select(m.ServiceNumber).order_by(m.ServiceNumber.name))
        ],
        "operators": [{"endpoint": x.sip_endpoint, "name": x.display_name or x.subject} for x in operators(db)],
    }


@router.post("/api/v1/telephony/service-numbers")
def save_number(data: NumberInput, actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    lock(db, "service-numbers")
    active = {x.sip_endpoint for x in operators(db)}
    if len(set(data.operators)) != len(data.operators) or not set(data.operators) <= active:
        raise HTTPException(422, "Nur aktive persönliche Disponentenplätze auswählen")
    row = db.scalar(
        select(m.ServiceNumber).where(
            m.ServiceNumber.endpoint == data.endpoint, m.ServiceNumber.phone_number == data.phone_number
        )
    )
    if row is None:
        row = m.ServiceNumber(**data.model_dump())
        db.add(row)
    else:
        for key, value in data.model_dump().items():
            setattr(row, key, value)
    db.flush()
    audit(
        db,
        actor.subject,
        "telephony.service_number",
        row.id,
        detail={"number": row.phone_number, "enabled": row.enabled},
    )
    db.commit()
    return {"id": row.id, "configured": True}


@router.post("/internal/service-entry", dependencies=[Depends(internal_auth)])
def incoming(data: Incoming, db: Session = Depends(get_db)):
    # The called service number selects the route; the caller's number remains a label on the call.
    managed = db.scalar(select(m.SipConnection).where(m.SipConnection.endpoint == data.endpoint))
    number = data.called_number
    if managed:
        if not managed.enabled:
            raise HTTPException(404, "SIP-Anschluss deaktiviert")
        c = managed.config
        if c.get("number_mode") == "fixed" or (c.get("default_number") and number in {"s", managed.endpoint, c.get("username"), c.get("contact_user")}):
            number = c["default_number"]
    route = db.scalar(
        select(m.ServiceNumber).where(
            m.ServiceNumber.endpoint == data.endpoint,
            m.ServiceNumber.phone_number == number,
            m.ServiceNumber.enabled,
        )
    )
    if not route:
        raise HTTPException(404, "Servicerufnummer nicht freigegeben")
    lock(db, "call:" + data.call_id)
    row = db.get(m.Call, data.call_id)
    caller = data.caller_number if re.fullmatch(r"[+0-9*#]{1,40}", data.caller_number) else "unterdrückt / unbekannt"
    if row and (row.endpoint != route.endpoint or row.kind != "service" or row.called_number != route.phone_number):
        raise HTTPException(409, "Anrufkennung bereits anders verwendet")
    if row is None:
        row = m.Call(
            id=data.call_id,
            endpoint=route.endpoint,
            kind="service",
            state="waiting",
            caller_number=caller,
            called_number=route.phone_number,
            service_name=route.name,
        )
        db.add(row)
    active = {x.sip_endpoint for x in operators(db)}
    targets = [x for x in route.operators if x in active]
    db.commit()
    return {"operators": targets, "name": route.name, "number": route.phone_number, "caller": caller}
