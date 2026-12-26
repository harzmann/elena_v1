"""Copyright (c) 2026 Jörg Harzmann. Revisioned device records independent of operational state and credentials."""
from datetime import timedelta
from fastapi import APIRouter,Depends
from sqlalchemy import select,update
from sqlalchemy.orm import Session
from . import models as m, schemas as s
from .asset_management import can_manage
from .auth import Actor,asset_ids,current_actor,fail,require_device
from .db import get_db,now
from .services import audit

router=APIRouter(prefix="/api/v1/devices",tags=["Device management"])
ACTIONS=("device.created","device.updated","device.archived","device.restored")


def manager(db,actor,row):
    return can_manage(actor,db.get(m.Asset,row.asset_id))


def payload(db,actor,row,technical_ids=None):
    from .internet_voice import active,slot_of
    result={column.name:getattr(row,column.name) for column in row.__table__.columns if column.name!="credential_hash"}
    technical=technical_ids if technical_ids is not None else set(asset_ids(db,actor,technical=True))
    if row.asset_id not in technical:
        result.pop("p100_id",None);result.pop("sip_endpoint",None)
    manage=manager(db,actor,row)
    if not manage:result.pop("archive_reason",None);result.pop("archived_by",None)
    latest=row.latest or {}
    result["data_interface"]=(latest.get("acquisition") or {}).get("protocol") or {
        "csv":"csv","modbus":"modbus","digital_io":"digital_io"}.get(latest.get("source"))
    result["voice_interfaces"]=[name for name,configured in (("p100",row.p100_id),("sip",row.sip_endpoint)) if configured]
    result.update(can_edit=manage,can_archive=manage,
        voice_online=slot_of(row.sip_endpoint) in active,
        online=bool(row.last_seen and now()-row.last_seen<timedelta(seconds=180)),
        check_overdue=row.check_calls_enabled and now()>row.check_due_at+timedelta(minutes=row.check_grace_minutes))
    return result


def require_manager(db,actor,identity):
    row=require_device(db,actor,identity)
    if not manager(db,actor,row):fail(403,"Keine Geräteadministration für dieses Gerät")
    return row


def store(db,actor,row,revision,values,action,detail):
    changed=db.execute(update(m.Device).where(m.Device.id==row.id,m.Device.revision==revision)
        .values(**values,revision=revision+1,updated_at=now()).execution_options(synchronize_session=False))
    if changed.rowcount!=1:fail(409,"Gerät wurde zwischenzeitlich geändert; aktuellen Stand laden")
    audit(db,actor.subject,action,row.id,db.get(m.Asset,row.asset_id),detail)
    db.commit();db.expire_all()
    return payload(db,actor,db.get(m.Device,row.id))


@router.get("/{identity}")
def detail(identity:str,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    return payload(db,actor,require_device(db,actor,identity))


@router.patch("/{identity}")
def edit(identity:str,data:s.DeviceChange,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_manager(db,actor,identity)
    if data.asset_id!=row.asset_id:fail(422,"Anlagenzuordnung kann nicht verändert werden")
    values=data.model_dump(exclude={"revision","asset_id"},exclude_unset=True)
    fields=[key for key,value in values.items() if getattr(row,key)!=value]
    return store(db,actor,row,data.revision,values,"device.updated",{"fields":fields})


@router.post("/{identity}/archive")
def archive(identity:str,data:s.DeviceArchive,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_manager(db,actor,identity)
    if row.archived_at is not None:fail(409,"Gerät ist bereits archiviert")
    return store(db,actor,row,data.revision,{"archived_at":now(),"archived_by":actor.subject,"archive_reason":data.reason},"device.archived",{"reason":data.reason})


@router.post("/{identity}/restore")
def restore(identity:str,data:s.DeviceArchive,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_manager(db,actor,identity)
    if row.archived_at is None:fail(409,"Gerät ist nicht archiviert")
    return store(db,actor,row,data.revision,{"archived_at":None,"archived_by":"","archive_reason":""},"device.restored",{"reason":data.reason})


@router.get("/{identity}/history")
def history(identity:str,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    row=require_manager(db,actor,identity)
    return [{"at":event.created_at,"subject":event.subject,"action":event.action,"detail":event.detail} for event in
        db.scalars(select(m.Audit).where(m.Audit.asset_id==row.asset_id,m.Audit.target==row.id,m.Audit.action.in_(ACTIONS))
        .order_by(m.Audit.created_at.desc(),m.Audit.id.desc()).limit(50))]
