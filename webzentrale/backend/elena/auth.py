import hashlib
import hmac
from dataclasses import dataclass
from functools import lru_cache
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from .db import get_db, now
from .models import Asset, Device, Membership, ServiceGrant
from .settings import settings

bearer = HTTPBearer(auto_error=False)
GLOBAL_ROLES = {"operator_admin", "dispatcher", "sales"}
TECH_ROLES = {"operator_admin", "dispatcher", "service_manager", "technician"}


def fail(status, message):
    raise HTTPException(status, message)


def digest_token(value):
    return hmac.new(settings().telemetry_pepper.encode(), value.encode(), hashlib.sha256).hexdigest()


@lru_cache(maxsize=4)
def jwks(url):
    return jwt.PyJWKClient(url, cache_keys=True, lifespan=300, timeout=5)


def decode_token(token):
    cfg = settings()
    try:
        algorithm = jwt.get_unverified_header(token).get("alg")
        if algorithm == "HS256" and cfg.environment in {"development", "test"} and cfg.dev_signing_key:
            try:
                return jwt.decode(
                    token,
                    cfg.dev_signing_key,
                    algorithms=["HS256"],
                    audience="elena-dev",
                    issuer="elena-local",
                    leeway=30,
                    options={"require": ["exp", "sub", "iat"]},
                )
            except jwt.PyJWTError:
                fail(401, "Ungültige oder abgelaufene Anmeldung")
        if algorithm != "RS256":
            fail(401, "Nicht erlaubtes Signaturverfahren")
        key = jwks(cfg.oidc_jwks_url or cfg.oidc_issuer + "/protocol/openid-connect/certs").get_signing_key_from_jwt(
            token
        )
        return jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            audience=cfg.oidc_audience,
            issuer=cfg.oidc_issuer,
            leeway=30,
            options={"require": ["exp", "sub", "iat"]},
        )
    except Exception:
        fail(401, "Ungültige oder abgelaufene Anmeldung")


@dataclass
class Actor:
    subject: str
    memberships: list[Membership]

    @property
    def roles(self):
        return {m.role for m in self.memberships}

    @property
    def global_access(self):
        return bool(self.roles & GLOBAL_ROLES)

    @property
    def technical(self):
        return bool(self.roles & TECH_ROLES)

    def require(self, *roles):
        if not self.roles.intersection(roles):
            fail(403, "Keine Berechtigung für diese Aktion")


def actor_for_subject(db, subject):
    members = list(
        db.scalars(
            select(Membership).where(
                Membership.subject == subject, or_(Membership.expires_at.is_(None), Membership.expires_at > now())
            )
        )
    )
    if not members:
        fail(403, "Für dieses Konto ist kein aktiver Anlagenzugriff eingerichtet")
    return Actor(subject, members)


def current_actor(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    if not credentials:
        fail(401, "Anmeldung erforderlich")
    actor = actor_for_subject(db, decode_token(credentials.credentials)["sub"])
    db.commit()  # Release read connection before FastAPI schedules the endpoint thread.
    return actor


def asset_ids(db, actor, technical=False):
    memberships = [m for m in actor.memberships if not technical or m.role in TECH_ROLES]
    global_roles = {"operator_admin", "dispatcher"} if technical else GLOBAL_ROLES
    if any(m.role in global_roles for m in memberships):
        return list(db.scalars(select(Asset.id)))
    customers = [m.customer_id for m in memberships if m.customer_id]
    orgs = [m.service_org_id for m in memberships if m.service_org_id]
    granted = select(ServiceGrant.asset_id).where(
        ServiceGrant.service_org_id.in_(orgs), or_(ServiceGrant.expires_at.is_(None), ServiceGrant.expires_at > now())
    )
    return list(db.scalars(select(Asset.id).where(or_(Asset.customer_id.in_(customers), Asset.id.in_(granted)))))


def require_asset(db, actor, identity, technical=False):
    asset = db.get(Asset, identity)
    if not asset or identity not in asset_ids(db, actor, technical):
        fail(404, "Anlage nicht gefunden")
    return asset


def require_device(db, actor, identity, technical=False):
    device = db.get(Device, identity)
    if not device:
        fail(404, "Gerät nicht gefunden")
    require_asset(db, actor, device.asset_id, technical)
    return device


def internal_auth(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    expected = settings().internal_token
    if not credentials or not expected or not hmac.compare_digest(credentials.credentials, expected):
        fail(401, "Interne Authentifizierung erforderlich")


def device_auth(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    if not credentials or len(credentials.credentials) < 32:
        fail(401, "Geräteauthentifizierung erforderlich")
    device = db.scalar(
        select(Device).where(Device.credential_hash == digest_token(credentials.credentials), Device.enabled)
    )
    if not device:
        fail(401, "Ungültige Geräteidentität")
    db.commit()
    return device
