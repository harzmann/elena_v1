"""Copyright (c) 2026 Jörg Harzmann. Shared alarm queue, leased operator workplaces and independently verified phone presence."""
import asyncio
import time
from datetime import timedelta
from fastapi import APIRouter,Depends
from sqlalchemy import select,or_,delete,update
from sqlalchemy.orm import Session
from . import models as m,schemas as s,services
from .auth import Actor,current_actor,fail,internal_auth
from .db import get_db,now

router=APIRouter(prefix="/api/v1/operators",tags=["Operator workstations"])
internal_router=APIRouter(prefix="/internal/operators",dependencies=[Depends(internal_auth)])
ROLES=("operator_admin","dispatcher")
PRESENCE_SECONDS=45
_runtime_cache=None
_runtime_until=0


async def protocol(payload):
    from .api import protocol_control
    return await protocol_control(payload)


async def runtime_snapshot(force=False):
    global _runtime_cache,_runtime_until
    if not force and _runtime_cache is not None and time.monotonic()<_runtime_until:return _runtime_cache
    try:
        _runtime_cache=await protocol({"action":"operators"})
        _runtime_cache["known"]=True
    except Exception:
        _runtime_cache={"known":False,"endpoints":{}}
    _runtime_until=time.monotonic()+2
    return _runtime_cache


def operator_member(actor):
    actor.require(*ROLES)
    return next((member for member in actor.memberships if member.role in ROLES and member.sip_endpoint and member.sip_secret),None)


def unique_endpoint(db,actor,endpoint):
    subjects=set(db.scalars(select(m.Membership.subject).where(m.Membership.sip_endpoint==endpoint,m.Membership.role.in_(ROLES),or_(m.Membership.expires_at.is_(None),m.Membership.expires_at>now()))))
    if subjects-{actor.subject}:fail(409,"SIP-Arbeitsplatz ist mehreren Konten zugeordnet; Administration prüfen")


def own_session(db,actor,identity,create=False):
    if create:services.lock(db,"operator-session:"+str(identity))
    row=db.get(m.OperatorSession,str(identity))
    if row and row.subject!=actor.subject:fail(404,"Arbeitsplatz nicht gefunden")
    if row is None:
        if not create:fail(404,"Arbeitsplatz nicht gefunden")
        row=m.OperatorSession(id=str(identity),subject=actor.subject);db.add(row);db.flush()
    return row


def fresh(row):return bool(row.last_seen and now()-row.last_seen<timedelta(seconds=PRESENCE_SECONDS))


def audio_ready(row):
    return row.phone_claimed and row.phone_registered and row.microphone_ready and row.output_ready and row.audio_confirmed and row.audio_issue=="none"


def clear_finished(db,row):
    if row.active_call_id:
        identity=row.active_call_id
        call=db.get(m.Call,identity)
        if call is None or call.ended_at is not None or call.state in ("ended","interrupted"):
            db.execute(update(m.OperatorSession).where(m.OperatorSession.id==row.id,m.OperatorSession.active_call_id==identity).values(active_call_id=None).execution_options(synchronize_session=False))
            db.expire(row,["active_call_id"])


def session_payload(row):
    return {key:getattr(row,key) for key in ("id","mode","phone_claimed","phone_registered","microphone_ready","output_ready","audio_confirmed","audio_issue","active_call_id","last_seen")}


async def expire_unanswered(db,sessions,members,runtime):
    if not runtime["known"]:return
    endpoints={member.subject:member.sip_endpoint for member in members if member.sip_endpoint}
    for row in sessions:
        identity=row.active_call_id
        call=db.get(m.Call,identity) if identity else None
        incident=db.get(m.Incident,call.incident_id) if call and call.incident_id else None
        if not incident or incident.status!="assigned" or incident.assigned_to!=row.subject or call.state!="waiting" or now()-incident.updated_at<timedelta(seconds=60):continue
        endpoint=endpoints.get(row.subject)
        if not endpoint or runtime.get("endpoints",{}).get(endpoint,{}).get("active"):continue
        db.commit()
        try:await protocol({"action":"cancel_offer","call_id":identity,"operator":endpoint})
        except Exception:continue
        services.lock(db,"operator-workplace:"+endpoint);services.lock(db,"incident-state:"+incident.id)
        db.refresh(row);db.refresh(incident);db.refresh(call)
        if row.active_call_id==identity and call.state=="waiting" and incident.status=="assigned" and incident.assigned_to==row.subject and now()-incident.updated_at>=timedelta(seconds=60):
            row.active_call_id=None;incident.assigned_to=None;incident.status="new";incident.updated_at=now()
            services.audit(db,"system","operator.offer_expired",identity,db.get(m.Asset,incident.asset_id) if incident.asset_id else None,{"previous_operator":row.subject})
        db.commit()


@router.post("/incidents/{identity}/takeover")
async def takeover(identity:str,data:s.OperatorTakeover,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    actor.require("operator_admin");db.commit()
    runtime=await runtime_snapshot(force=True)
    if not runtime["known"]:fail(409,"Telefoniezustand ist derzeit nicht bestätigt")
    services.lock(db,"incident-state:"+identity)
    incident=db.get(m.Incident,identity)
    if incident is None or incident.status not in services.ACTIVE:fail(404,"Offener Vorgang nicht gefunden")
    if incident.assigned_to!=data.expected_owner:fail(409,"Vorgangszuordnung wurde inzwischen geändert")
    calls=list(db.scalars(select(m.Call).where(m.Call.incident_id==identity,m.Call.ended_at.is_(None))))
    ids={call.id for call in calls}
    if any(call.state=="connected" for call in calls) or any(ids.intersection(phone.get("active",[])) for phone in runtime.get("endpoints",{}).values()):fail(409,"Aktive Sprachverbindung zuerst geordnet weitergeben")
    for endpoint,phone in runtime.get("endpoints",{}).items():
        for call_id in ids.intersection(phone.get("pending",[])):
            await protocol({"action":"cancel_offer","call_id":call_id,"operator":endpoint})
    db.refresh(incident)
    if incident.assigned_to!=data.expected_owner:fail(409,"Vorgangszuordnung wurde inzwischen geändert")
    for call in calls:
        db.refresh(call)
        if call.state=="connected":fail(409,"Aktive Sprachverbindung zuerst geordnet weitergeben")
    for row in db.scalars(select(m.OperatorSession).where(m.OperatorSession.active_call_id.in_(ids))):row.active_call_id=None
    previous=incident.assigned_to;incident.assigned_to=actor.subject;incident.updated_at=now()
    if incident.status=="new":incident.status="assigned"
    services.audit(db,actor.subject,"operator.incident_takeover",identity,db.get(m.Asset,incident.asset_id) if incident.asset_id else None,{"previous_operator":previous,"reason":data.reason})
    db.commit();return {"incident_id":identity,"assigned_to":actor.subject}


@router.post("/heartbeat")
def heartbeat(data:s.OperatorHeartbeat,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    operator_member(actor)
    row=own_session(db,actor,data.session_id,True)
    if data.sequence<row.heartbeat_sequence:return session_payload(row)
    values=data.model_dump(exclude={"session_id","sequence"})
    for key,value in values.items():setattr(row,key,value)
    row.last_seen=now();row.heartbeat_sequence=data.sequence;clear_finished(db,row)
    db.execute(delete(m.OperatorSession).where(m.OperatorSession.last_seen<now()-timedelta(days=1),m.OperatorSession.active_call_id.is_(None),m.OperatorSession.id!=row.id))
    db.commit();return session_payload(row)


@router.post("/lease")
async def lease(data:s.OperatorLease,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    member=operator_member(actor)
    if not member:fail(409,"Für dieses Konto ist kein persönlicher SIP-Arbeitsplatz eingerichtet")
    endpoint=member.sip_endpoint;db.commit()
    runtime=await runtime_snapshot(force=True)
    if not runtime["known"]:fail(503,"Telefoniezustand ist derzeit nicht bestätigt")
    phone=runtime["endpoints"].get(endpoint,{})
    if phone.get("active") or phone.get("pending"):fail(409,"Arbeitsplatz führt bereits ein Gespräch oder erhält ein Angebot")
    services.lock(db,"operator-workplace:"+endpoint)
    unique_endpoint(db,actor,endpoint)
    row=own_session(db,actor,data.session_id,True)
    others=list(db.scalars(select(m.OperatorSession).where(m.OperatorSession.subject==actor.subject,m.OperatorSession.id!=row.id)))
    for other in others:
        clear_finished(db,other)
        if other.active_call_id:fail(409,"Vorheriges Gesprächsangebot zuerst freigeben")
        if other.phone_claimed and fresh(other) and not data.take_over:
            fail(409,"Telefonarbeitsplatz ist bereits in einem anderen Fenster aktiv")
    for other in others:other.phone_claimed=False;other.mode="pause"
    row.phone_claimed=True;row.last_seen=now()
    services.audit(db,actor.subject,"operator.lease",row.id,detail={"take_over":data.take_over})
    db.commit();return session_payload(row)


@router.post("/release-offer")
async def release_offer(data:s.OperatorAction,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    member=operator_member(actor)
    if not member:fail(409,"Kein persönlicher SIP-Arbeitsplatz eingerichtet")
    row=own_session(db,actor,data.session_id);identity=row.active_call_id;db.commit()
    if not identity:return {"released":True}
    runtime=await runtime_snapshot(force=True)
    phone=runtime.get("endpoints",{}).get(member.sip_endpoint,{})
    if not runtime["known"] or phone.get("active"):fail(409,"Aktives oder unbestätigtes Gespräch kann nicht freigegeben werden")
    await protocol({"action":"cancel_offer","call_id":identity,"operator":member.sip_endpoint})
    services.lock(db,"operator-workplace:"+member.sip_endpoint)
    row=own_session(db,actor,data.session_id)
    db.refresh(row)
    if row.active_call_id!=identity:fail(409,"Gesprächsangebot wurde inzwischen geändert")
    call=db.get(m.Call,identity)
    incident=db.get(m.Incident,call.incident_id) if call and call.incident_id else None
    if incident and incident.assigned_to==actor.subject and incident.status=="assigned":
        services.lock(db,"incident-state:"+incident.id);db.refresh(incident)
        if incident.assigned_to==actor.subject and incident.status=="assigned":incident.assigned_to=None;incident.status="new";incident.updated_at=now()
    row.active_call_id=None
    services.audit(db,actor.subject,"operator.offer_released",identity)
    db.commit();return {"released":True}


@router.post("/disconnect")
async def disconnect(data:s.OperatorAction,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    member=operator_member(actor)
    row=own_session(db,actor,data.session_id);clear_finished(db,row);db.commit()
    runtime=await runtime_snapshot(force=True)
    phone=runtime.get("endpoints",{}).get(member.sip_endpoint if member else "",{})
    services.lock(db,"operator-workplace:"+(member.sip_endpoint if member else actor.subject))
    db.refresh(row);clear_finished(db,row)
    if not runtime["known"] or phone.get("active") or phone.get("pending") or row.active_call_id:
        fail(409,"Laufendes oder unbestätigtes Gespräch zuerst klären")
    row.phone_claimed=False;row.phone_registered=False;row.mode="pause";row.last_seen=now()
    db.commit();return session_payload(row)


@router.post("/queue/{identity}/connect")
async def connect(identity:str,data:s.OperatorAction,actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    member=operator_member(actor)
    if not member:fail(409,"Kein persönlicher SIP-Arbeitsplatz eingerichtet")
    endpoint=member.sip_endpoint;db.commit()
    runtime=await runtime_snapshot()
    phone=runtime.get("endpoints",{}).get(endpoint,{})
    if not runtime["known"] or not phone.get("registered") or phone.get("active") or phone.get("pending"):
        fail(409,"Telefonarbeitsplatz ist nicht erreichbar oder bereits belegt")
    if runtime.get("voice_in_use",0)>=runtime.get("voice_capacity",2):fail(409,"Beide Pilot-Sprachkanäle sind belegt")
    services.lock(db,"operator-workplace:"+endpoint)
    unique_endpoint(db,actor,endpoint)
    row=own_session(db,actor,data.session_id)
    if not fresh(row) or row.mode!="available" or not audio_ready(row):
        fail(409,"Headset prüfen, Telefon verbinden und Verfügbarkeit einschalten")
    for session in db.scalars(select(m.OperatorSession).where(m.OperatorSession.subject==actor.subject)):
        clear_finished(db,session)
        if session.active_call_id:fail(409,"Arbeitsplatz hat bereits ein Gesprächsangebot")
    call=db.get(m.Call,identity)
    if call is None or call.state!="waiting" or call.ended_at is not None or not call.incident_id:fail(409,"Kein wartendes Notrufgespräch vorhanden")
    services.lock(db,"incident-state:"+call.incident_id)
    incident=db.get(m.Incident,call.incident_id);db.refresh(incident)
    if incident.assigned_to and incident.assigned_to!=actor.subject:fail(409,"Vorgang wird bereits von einer anderen Person bearbeitet")
    if incident.status not in services.ACTIVE:fail(409,"Vorgang ist nicht mehr offen")
    if incident.status=="new":incident.status="assigned"
    incident.assigned_to=actor.subject;incident.updated_at=now();row.active_call_id=identity
    services.audit(db,actor.subject,"operator.call_reserved",identity,db.get(m.Asset,incident.asset_id) if incident.asset_id else None)
    db.commit()
    # Reservation survives uncertain HTTP outcomes; release requires confirmed PBX cancellation.
    return await protocol({"action":"connect","call_id":identity,"operator":endpoint})


@router.get("/workspace")
async def workspace(actor:Actor=Depends(current_actor),db:Session=Depends(get_db)):
    operator_member(actor);db.commit()
    runtime=await runtime_snapshot()
    members=list(db.scalars(select(m.Membership).where(m.Membership.role.in_(ROLES),or_(m.Membership.expires_at.is_(None),m.Membership.expires_at>now())).order_by(m.Membership.display_name)))
    grouped={}
    for member in members:
        if member.subject not in grouped or member.sip_endpoint and member.sip_secret:grouped[member.subject]=member
    sessions=list(db.scalars(select(m.OperatorSession)))
    await expire_unanswered(db,sessions,members,runtime)
    for row in sessions:clear_finished(db,row)
    operators=[]
    for subject,member in grouped.items():
        own=[row for row in sessions if row.subject==subject]
        live=[row for row in own if fresh(row)]
        phone=runtime.get("endpoints",{}).get(member.sip_endpoint,{})
        reserved=next((row.active_call_id for row in own if row.active_call_id),None)
        ready=next((row for row in live if row.phone_claimed and audio_ready(row) and row.mode=="available"),None)
        status="offline"
        if phone.get("active"):status="connecting" if "ready" in phone and not phone["ready"] and "external" not in phone["active"] else "talking"
        elif phone.get("pending"):status="offered"
        elif reserved:status="after_call" if any(row.mode=="after_call" for row in live) else "offered"
        elif live:
            if not runtime["known"]:status="unknown"
            elif ready and phone.get("registered"):status="available"
            elif any(row.mode=="after_call" for row in live):status="after_call"
            elif any(row.mode=="available" for row in live):status="not_ready"
            else:status="pause"
        operators.append({"subject":subject,"display_name":member.display_name or subject,"endpoint":member.sip_endpoint,"configured":bool(member.sip_endpoint and member.sip_secret),
            "logged_in":bool(live),"phone_registered":bool(phone.get("registered")) if runtime["known"] else None,
            "status":status,"active_calls":phone.get("active",[]),"pending_calls":phone.get("pending",[]),"reserved_call_id":reserved,
            "audio_ready":any(audio_ready(row) for row in live),"last_seen":max((row.last_seen for row in own),default=None)})
    queue=[]
    for incident in db.scalars(select(m.Incident).where(m.Incident.category.in_(("alarm","identity")),m.Incident.status.in_(services.ACTIVE)).order_by(m.Incident.created_at,m.Incident.id).limit(100)):
        asset=db.get(m.Asset,incident.asset_id) if incident.asset_id else None
        customer=db.get(m.Customer,asset.customer_id) if asset else None
        calls=list(db.scalars(select(m.Call).where(m.Call.incident_id==incident.id,m.Call.ended_at.is_(None),m.Call.state.in_(("identifying","waiting","connecting","connected"))).order_by(m.Call.created_at)))
        call=next((call for call in calls if call.state=="connected"),calls[0] if calls else None)
        queue.append({"id":incident.id,"title":incident.title,"category":incident.category,"status":incident.status,"assigned_to":incident.assigned_to,"created_at":incident.created_at,"updated_at":incident.updated_at,
            "asset_id":incident.asset_id,"asset_name":asset.name if asset else "","customer_name":customer.name if customer else "","address":asset.address if asset else "",
            "call_id":call.id if call else None,"call_state":call.state if call else "ended","call_kind":call.kind if call else None})
    own=[session_payload(row) for row in sessions if row.subject==actor.subject]
    db.commit()
    return {"operators":operators,"queue":queue,"sessions":own,"runtime_known":runtime["known"],"presence_seconds":PRESENCE_SECONDS,"server_time":now(),"voice_capacity":runtime.get("voice_capacity",2),"voice_in_use":runtime.get("voice_in_use",0)}


@internal_router.get("/{endpoint}/available")
def available(endpoint:str,db:Session=Depends(get_db)):
    subjects=list(db.scalars(select(m.Membership.subject).where(m.Membership.sip_endpoint==endpoint,m.Membership.role.in_(ROLES),or_(m.Membership.expires_at.is_(None),m.Membership.expires_at>now()))))
    rows=list(db.scalars(select(m.OperatorSession).where(m.OperatorSession.subject.in_(subjects))))
    return {"available":len(set(subjects))==1 and any(fresh(row) and row.mode=="available" and audio_ready(row) and not row.active_call_id for row in rows)}
