"""Copyright (c) 2026 Jörg Harzmann. Explicit action/note links preserve trustworthy legacy incident history."""
from sqlalchemy import select
from . import models as m


def history(db, identity, notes):
    events=list(db.scalars(select(m.Audit).where(m.Audit.target==identity,
        m.Audit.action.in_(["incident."+value for value in ("assigned","speaking","intervention","rescued","false_alarm","closed","note","call_ended","check_received")]+["operator.incident_takeover"])).order_by(m.Audit.created_at,m.Audit.id)))
    subjects={note.author for note in notes}|{event.subject for event in events}
    names={"protocol":"Telefoniedienst"}
    for member in db.scalars(select(m.Membership).where(m.Membership.subject.in_(subjects)).order_by(m.Membership.id)):
        if member.display_name:names[member.subject]=member.display_name
    by_id={note.id:note for note in notes};linked=set();rows=[]
    for event in events:
        note=by_id.get((event.detail or {}).get("note_id"))
        if note and note.author!=event.subject:note=None
        if event.action=="incident.note" and not note:continue
        if note:linked.add(note.id)
        rows.append({"id":"audit:"+event.id,"action":event.action.removeprefix("incident."),
            "created_at":event.created_at,"author":event.subject,"author_name":names.get(event.subject,event.subject),
            "text":note.text if note else (event.detail or {}).get("reason","")})
    # Older audit records do not identify their note. Keep both records; never infer an action from a nearby timestamp.
    rows.extend({"id":"note:"+note.id,"action":"note","created_at":note.created_at,"author":note.author,
        "author_name":names.get(note.author,note.author),"text":note.text} for note in notes if note.id not in linked)
    return sorted(rows,key=lambda row:(row["created_at"],row["id"]))
