"""Copyright (c) 2026 Jörg Harzmann. Tenant-scoped customer records, revision checks and operationally neutral archiving."""
from datetime import timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, update, or_, and_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import models as m, schemas as s
from .auth import Actor, asset_ids, current_actor, fail
from .db import get_db, now

router = APIRouter(prefix="/api/v1/customers", tags=["Customers"])
INTERNAL = {"operator_admin", "sales"}
ACTIONS = ("customer.created","customer.updated","customer.archived","customer.restored","customer.communication_added")


def visible_query(db, actor):
    query = select(m.Customer)
    if not actor.global_access:
        direct = [member.customer_id for member in actor.memberships if member.customer_id]
        query = query.where(or_(m.Customer.id.in_(direct),m.Customer.id.in_(select(m.Asset.customer_id).where(m.Asset.id.in_(asset_ids(db,actor))))))
    return query


def require_customer(db,actor,identity):
    row=db.scalar(visible_query(db,actor).where(m.Customer.id==identity))
    if row is None: fail(404,"Kunde nicht gefunden oder nicht freigegeben")
    return row


def payload(row,actor,detail=False):
    internal=bool(actor.roles & INTERNAL)
    result={name:getattr(row,name) for name in ("id","name","contact","customer_number","address","phone","email","website","revision","created_at","updated_at","archived_at")}
    result.update(can_edit=internal,can_archive="operator_admin" in actor.roles,can_view_internal=internal)
    direct=any(member.customer_id==row.id for member in actor.memberships)
    if detail and (internal or direct): result["contacts"]=row.contacts
    if detail and internal:
        result.update({name:getattr(row,name) for name in ("billing_address","vat_id","notes","archived_by","archive_reason")})
    return result


def record(db,actor,action,row,detail):
    db.add(m.Audit(subject=actor.subject,action=action,target=row.id,customer_id=row.id,detail=detail))


def save_cas(db,actor,row,revision,values,action,detail):
    try:
        changed=db.execute(update(m.Customer).where(m.Customer.id==row.id,m.Customer.revision==revision)
            .values(**values,revision=revision+1,updated_at=now()).execution_options(synchronize_session=False))
        if changed.rowcount!=1: fail(409,"Kunde wurde zwischenzeitlich geändert; aktuellen Stand laden")
        record(db,actor,action,row,detail)
        db.commit()
    except IntegrityError:
        db.rollback();fail(409,"Kundennummer bereits vergeben")
    db.expire_all()
    return payload(db.get(m.Customer,row.id),actor,True)


@router.get("/{identity}")
def customer(identity:str,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    return payload(require_customer(db,actor,identity),actor,True)


@router.patch("/{identity}")
def edit(identity:str,data:s.CustomerChange,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_customer(db,actor,identity)
    actor.require(*INTERNAL)
    values=data.model_dump(mode="json",exclude={"revision"})
    fields=[key for key,value in values.items() if getattr(row,key)!=value]
    return save_cas(db,actor,row,data.revision,values,"customer.updated",{"fields":fields})


@router.post("/{identity}/archive")
def archive(identity:str,data:s.CustomerArchive,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_customer(db,actor,identity);actor.require("operator_admin")
    if row.archived_at is not None: fail(409,"Kunde ist bereits archiviert")
    return save_cas(db,actor,row,data.revision,{"archived_at":now(),"archived_by":actor.subject,"archive_reason":data.reason},"customer.archived",{"reason":data.reason})


@router.post("/{identity}/restore")
def restore(identity:str,data:s.CustomerArchive,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_customer(db,actor,identity);actor.require("operator_admin")
    if row.archived_at is None: fail(409,"Kunde ist nicht archiviert")
    return save_cas(db,actor,row,data.revision,{"archived_at":None,"archived_by":"","archive_reason":""},"customer.restored",{"reason":data.reason})


@router.get("/{identity}/history")
def history(identity:str,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    require_customer(db,actor,identity);actor.require(*INTERNAL)
    return [{"at":row.created_at,"subject":row.subject,"action":row.action,"detail":row.detail}
            for row in db.scalars(select(m.Audit).where(m.Audit.target==identity,m.Audit.action.in_(ACTIONS)).order_by(m.Audit.created_at.desc(),m.Audit.id.desc()).limit(50))]


def communication_payload(row):
    return {col.name:getattr(row,col.name) for col in row.__table__.columns}


@router.get("/{identity}/communications")
def communications(identity:str,cursor:str|None=Query(default=None,max_length=36),limit:int=Query(default=50,ge=1,le=50),actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    require_customer(db,actor,identity);actor.require(*INTERNAL)
    query=select(m.CustomerCommunication).where(m.CustomerCommunication.customer_id==identity)
    if cursor:
        previous=db.scalar(query.where(m.CustomerCommunication.id==cursor))
        if previous is None: fail(404,"Kommunikationseintrag nicht gefunden")
        query=query.where(or_(m.CustomerCommunication.created_at<previous.created_at,
            and_(m.CustomerCommunication.created_at==previous.created_at,m.CustomerCommunication.id<previous.id)))
    rows=list(db.scalars(query.order_by(m.CustomerCommunication.created_at.desc(),m.CustomerCommunication.id.desc()).limit(limit+1)))
    return {"items":[communication_payload(row) for row in rows[:limit]],"next_cursor":rows[limit-1].id if len(rows)>limit else None}


@router.post("/{identity}/communications",status_code=201)
def add_communication(identity:str,data:s.CustomerCommunicationInput,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    customer=require_customer(db,actor,identity);actor.require(*INTERNAL)
    occurred=data.occurred_at or now()
    if occurred>now()+timedelta(minutes=5): fail(422,"Kommunikationszeitpunkt liegt in der Zukunft")
    contact_id=str(data.contact_id) if data.contact_id else None
    contact=next((c for c in customer.contacts if c["id"]==contact_id),None) if contact_id else None
    if contact_id and contact is None: fail(404,"Ansprechpartner gehört nicht zu diesem Kunden")
    row=m.CustomerCommunication(customer_id=identity,channel=data.channel,direction=data.direction,subject=data.subject,body=data.body,
        contact_id=contact_id,contact_name=contact["name"] if contact else "",occurred_at=occurred,author=actor.subject,
        author_name=next((member.display_name for member in actor.memberships if member.display_name),actor.subject)[:160])
    db.add(row);db.flush()
    record(db,actor,"customer.communication_added",customer,{"communication_id":row.id,"channel":row.channel})
    db.commit()
    return communication_payload(row)
