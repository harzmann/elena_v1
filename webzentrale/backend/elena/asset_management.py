"""Copyright (c) 2026 Jörg Harzmann. Revisioned asset metadata and operationally neutral archive flags."""
from fastapi import APIRouter,Depends
from sqlalchemy import select,update
from sqlalchemy.orm import Session
from . import models as m, schemas as s
from .auth import Actor,asset_ids,current_actor,fail,require_asset
from .db import get_db,now
from .services import audit

router=APIRouter(prefix="/api/v1/assets",tags=["Asset management"])


def can_manage(actor,row):
    return "operator_admin" in actor.roles or any(member.role=="customer_admin" and member.customer_id==row.customer_id for member in actor.memberships)


def payload(db,actor,row,technical_ids=None):
    technical=technical_ids if technical_ids is not None else set(asset_ids(db,actor,technical=True))
    result={column.name:getattr(row,column.name) for column in row.__table__.columns}
    if row.id not in technical:
        result.pop("contacts",None);result.pop("rescue_instructions",None)
    manage=can_manage(actor,row)
    if not manage: result.pop("archive_reason",None);result.pop("archived_by",None)
    result.update(can_edit=manage,can_archive=manage,can_edit_rescue=manage and row.id in technical)
    return result


def require_manager(db,actor,identity):
    row=require_asset(db,actor,identity)
    if not can_manage(actor,row): fail(403,"Keine Anlagenadministration für diese Anlage")
    return row


def store(db,actor,row,revision,values,action,detail):
    changed=db.execute(update(m.Asset).where(m.Asset.id==row.id,m.Asset.revision==revision)
        .values(**values,revision=revision+1,updated_at=now()).execution_options(synchronize_session=False))
    if changed.rowcount!=1: fail(409,"Anlage wurde zwischenzeitlich geändert; aktuellen Stand laden")
    audit(db,actor.subject,action,row.id,row,detail)
    db.commit();db.expire_all()
    return payload(db,actor,db.get(m.Asset,row.id))


def edit_asset(db,actor,identity,data):
    row=require_manager(db,actor,identity)
    if data.customer_id!=row.customer_id: fail(422,"Kundenzuordnung kann nicht verändert werden")
    values=data.model_dump(exclude={"revision"},exclude_unset=True)
    technical=set(asset_ids(db,actor,technical=True))
    if row.id not in technical and {"contacts","rescue_instructions"}.intersection(values):
        fail(403,"Befreiungsinformationen erfordern technische Berechtigung")
    fields=[key for key,value in values.items() if getattr(row,key)!=value]
    return store(db,actor,row,data.revision,values,"asset.updated",{"fields":fields})


@router.get("/{identity}")
def detail(identity:str,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    return payload(db,actor,require_asset(db,actor,identity))


@router.patch("/{identity}")
def edit(identity:str,data:s.AssetChange,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    return edit_asset(db,actor,identity,data)


@router.post("/{identity}/archive")
def archive(identity:str,data:s.AssetArchive,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_manager(db,actor,identity)
    if row.archived_at is not None: fail(409,"Anlage ist bereits archiviert")
    return store(db,actor,row,data.revision,{"archived_at":now(),"archived_by":actor.subject,"archive_reason":data.reason},"asset.archived",{"reason":data.reason})


@router.post("/{identity}/restore")
def restore(identity:str,data:s.AssetArchive,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_manager(db,actor,identity)
    if row.archived_at is None: fail(409,"Anlage ist nicht archiviert")
    return store(db,actor,row,data.revision,{"archived_at":None,"archived_by":"","archive_reason":""},"asset.restored",{"reason":data.reason})


@router.get("/{identity}/history")
def history(identity:str,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    require_manager(db,actor,identity)
    return [{"at":row.created_at,"subject":row.subject,"action":row.action,"detail":row.detail} for row in
        db.scalars(select(m.Audit).where(m.Audit.asset_id==identity,m.Audit.action.in_(("asset.created","asset.updated","asset.archived","asset.restored")))
        .order_by(m.Audit.created_at.desc(),m.Audit.id.desc()).limit(50))]
