"""Copyright (c) 2026 Jörg Harzmann. User-scoped ELENA UI preferences."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import models as m, schemas as s, services
from .auth import Actor, current_actor, fail
from .db import get_db, now

router = APIRouter(prefix="/api/v1")


def language_for(db, subject):
    value = db.scalar(select(m.UserPreference.language).where(m.UserPreference.subject == subject))
    return value if value in {"de", "en"} else "de"


def store_language(db, subject, language):
    # One preference belongs to the identity, regardless of its number of memberships.
    if db.get_bind().dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    statement = insert(m.UserPreference).values(subject=subject, language=language, updated_at=now())
    db.execute(statement.on_conflict_do_update(
        index_elements=["subject"], set_={"language": language, "updated_at": now()},
    ))


@router.patch("/me/preferences")
def own_language(data: s.LanguagePreference, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    store_language(db, actor.subject, data.language)
    services.audit(db, actor.subject, "user.language_changed", actor.subject, detail={"language": data.language})
    db.commit()
    return {"language": data.language}


@router.patch("/administration/users/{subject}/preferences")
def preset_language(subject: str, data: s.LanguagePreference, actor: Actor = Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    if not db.scalar(select(m.Membership.id).where(m.Membership.subject == subject).limit(1)):
        fail(404, "Benutzer nicht gefunden")
    store_language(db, subject, data.language)
    services.audit(db, actor.subject, "user.language_preset", subject, detail={"language": data.language})
    db.commit()
    return {"subject": subject, "language": data.language}
