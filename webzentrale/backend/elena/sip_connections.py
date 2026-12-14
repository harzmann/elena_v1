"""Administrator-managed SIP accounts, encrypted at rest and applied to Asterisk."""

import asyncio
import contextlib
import ipaddress
import json
import os
import re
import time
from pathlib import Path
from uuid import uuid4
import httpx
from cryptography import x509
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import serialization
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, SecretStr, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import models as m
from .auth import current_actor
from .db import factory, get_db, now
from .schemas import Strict
from .services import audit, lock
from .settings import settings

router = APIRouter(prefix="/api/v1/telephony/sip-connections")
SECRET_FIELDS = ("password", "tls_ca", "tls_client_cert", "tls_client_key", "tls_key_password")
HOST = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?")
USER = re.compile(r"[A-Za-z0-9_+@.-]{1,128}")


def host(value):
    if not HOST.fullmatch(value) or ".." in value:
        raise ValueError("Servernamen ohne Protokoll, Pfad oder Port eingeben")
    return value.lower()


class ConnectionInput(Strict):
    name: str = Field(min_length=1, max_length=160)
    pbx_type: str = Field(default="cloud", pattern="^(cloud|inhouse)$")
    registration: bool = True
    registrar: str = Field(min_length=1, max_length=253)
    server_port: int = Field(default=5061, ge=1, le=65535)
    domain: str = Field(default="", max_length=253)
    username: str = Field(default="", max_length=128)
    auth_username: str = Field(default="", max_length=128)
    auth_realm: str = Field(default="", max_length=253)
    password: SecretStr | None = Field(default=None, max_length=256)
    transport: str = Field(default="tls", pattern="^(udp|tcp|tls)$")
    outbound_proxy: str = Field(default="", max_length=253)
    proxy_port: int = Field(default=5061, ge=1, le=65535)
    contact_user: str = Field(default="", max_length=128)
    from_user: str = Field(default="", max_length=128)
    from_domain: str = Field(default="", max_length=253)
    incoming_cidrs: list[str] = Field(min_length=1, max_length=32)
    codecs: list[str] = Field(default_factory=lambda: ["alaw", "ulaw"], min_length=1, max_length=2)
    srtp: bool = False
    expiration: int = Field(default=300, ge=60, le=86400)
    number_mode: str = Field(default="request_uri", pattern="^(request_uri|fixed)$")
    default_number: str = Field(default="", max_length=32)
    tls_ca: SecretStr | None = Field(default=None, max_length=65536)
    tls_client_cert: SecretStr | None = Field(default=None, max_length=65536)
    tls_client_key: SecretStr | None = Field(default=None, max_length=32768)
    tls_key_password: SecretStr | None = Field(default=None, max_length=256)
    clear_secrets: list[str] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def validate_values(self):
        self.registrar = host(self.registrar)
        for field in ("domain", "outbound_proxy", "from_domain"):
            if getattr(self, field):
                setattr(self, field, host(getattr(self, field)))
        for field in ("username", "auth_username", "contact_user", "from_user"):
            value = getattr(self, field)
            if value and not USER.fullmatch(value):
                raise ValueError("Ungültige SIP-Benutzerkennung")
        if self.auth_realm and not re.fullmatch(r"[A-Za-z0-9_.@*-]{1,253}", self.auth_realm):
            raise ValueError("Ungültiger Authentifizierungs-Realm")
        if self.registration and not self.username:
            raise ValueError("Eine Registrierung benötigt einen SIP-Benutzernamen")
        self.incoming_cidrs = list(
            dict.fromkeys(str(ipaddress.IPv4Network(x.strip(), strict=False)) for x in self.incoming_cidrs)
        )
        if any(ipaddress.ip_network(x).prefixlen == 0 for x in self.incoming_cidrs):
            raise ValueError("Eingehende IP-Netze müssen auf die TK beziehungsweise den Anbieter begrenzt sein")
        if len(set(self.codecs)) != len(self.codecs) or set(self.codecs) - {"alaw", "ulaw"}:
            raise ValueError("Unterstützte Codecs: alaw und ulaw")
        if self.default_number and not re.fullmatch(r"\+?[0-9]{2,20}", self.default_number):
            raise ValueError("Servicerufnummer mit optionalem + und Ziffern eingeben")
        if self.number_mode == "fixed" and not self.default_number:
            raise ValueError("Für eine feste Rufzuordnung ist die Servicerufnummer erforderlich")
        if set(self.clear_secrets) - set(SECRET_FIELDS):
            raise ValueError("Unbekannte Zugangsdaten-Auswahl")
        for field in ("password", "tls_key_password"):
            value = getattr(self, field)
            if value and any(ord(c) < 32 or ord(c) == 127 for c in value.get_secret_value()):
                raise ValueError("Passwörter dürfen keine Steuerzeichen enthalten")
        return self


def cipher():
    try:
        return Fernet(settings().sip_secret_key.encode())
    except (ValueError, TypeError):
        raise HTTPException(503, "Die geschützte SIP-Zugangsdatenverwaltung ist serverseitig nicht eingerichtet")


def decrypt(row):
    try:
        return json.loads(cipher().decrypt(row.encrypted_secrets.encode())) if row.encrypted_secrets else {}
    except (InvalidToken, ValueError):
        raise HTTPException(503, "SIP-Zugangsdaten können mit dem Betriebsschlüssel nicht gelesen werden")


def merge_secrets(data, previous):
    result = dict(previous)
    for key in data.clear_secrets:
        result.pop(key, None)
    for key in SECRET_FIELDS:
        value = getattr(data, key)
        if value and value.get_secret_value():
            result[key] = value.get_secret_value()
    if data.registration and not result.get("password"):
        raise HTTPException(422, "Ein SIP-Passwort ist für die Registrierung erforderlich")
    try:
        if result.get("tls_ca"):
            if not x509.load_pem_x509_certificates(result["tls_ca"].encode()):
                raise ValueError()
        if bool(result.get("tls_client_cert")) != bool(result.get("tls_client_key")):
            raise ValueError()
        if result.get("tls_client_cert"):
            cert = x509.load_pem_x509_certificate(result["tls_client_cert"].encode())
            key = serialization.load_pem_private_key(
                result["tls_client_key"].encode(), password=result.get("tls_key_password", "").encode() or None
            )
            options = (serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
            if cert.public_key().public_bytes(*options) != key.public_key().public_bytes(*options):
                raise ValueError()
    except (ValueError, TypeError):
        raise HTTPException(
            422, "TLS-Dateien prüfen: gültiges PEM, zusammengehöriges Zertifikat/Schlüssel und Schlüsselpasswort"
        )
    return result


def public(row):
    flags = decrypt(row)
    return {
        "id": row.id,
        "endpoint": row.endpoint,
        "name": row.name,
        **row.config,
        "enabled": row.enabled,
        "revision": row.revision,
        "applied_revision": row.applied_revision,
        "apply_state": row.apply_state,
        "apply_error": row.apply_error,
        "updated_at": row.updated_at,
        "local_port": 15059 + int(row.endpoint[-2:]),
        **{key + "_set": bool(flags.get(key)) for key in SECRET_FIELDS},
    }


def escaped(value):
    return value.replace("\\", "\\\\").replace(";", r"\;")


def render(row):
    c, secret, e = row.config, decrypt(row), row.endpoint
    port = 15059 + int(e[-2:])
    transport, proto = e + "-transport", c["transport"]
    auth_id = f"{e}-auth-r{row.revision}"
    address = str(ipaddress.IPv4Address(settings().sip_public_address))
    base = "/etc/asterisk/portal/" + e
    config = [
        f"[{transport}]\ntype=transport\nprotocol={proto}\nbind=0.0.0.0:{port}\nallow_reload=yes\n"
        f"external_signaling_address={address}\nexternal_signaling_port={port}\nexternal_media_address={address}\n"
        "local_net=172.30.88.0/24\n"
    ]
    if proto == "tls":
        config += [
            "verify_server=yes\nmethod=tlsv1_2\nca_list_file="
            + (base + "-ca.pem" if secret.get("tls_ca") else "/etc/ssl/certs/ca-certificates.crt")
            + "\n"
        ]
        if secret.get("tls_client_cert"):
            config += [f"cert_file={base}-cert.pem\npriv_key_file={base}-key.pem\n"]
            if secret.get("tls_key_password"):
                config += ["password=" + escaped(secret["tls_key_password"]) + "\n"]
    domain = c["domain"] or c["registrar"]
    proxy = f"sip:{c['outbound_proxy']}:{c['proxy_port']}\\;transport={proto}" if c["outbound_proxy"] else ""
    if secret.get("password"):
        config += [
            f"[{auth_id}]\ntype=auth\nauth_type=userpass\nusername={c['auth_username'] or c['username']}\n"
            f"password={escaped(secret['password'])}\nrealm={c['auth_realm'] or '*'}\n"
        ]
    if c["registration"]:
        config += [
            f"[{e}-registration]\ntype=registration\ntransport={transport}\noutbound_auth={auth_id}\n"
            f"server_uri=sip:{c['registrar']}:{c['server_port']}\\;transport={proto}\n"
            f"client_uri=sip:{c['username']}@{domain}\\;transport={proto}\n"
            f"contact_user={c['contact_user'] or e}\nexpiration={c['expiration']}\n"
            "retry_interval=30\nforbidden_retry_interval=60\nfatal_retry_interval=60\nmax_retries=10000\nmax_random_initial_delay=0\n"
            f"line=yes\nendpoint={e}\n"
        ]
        if proxy:
            config += [f"outbound_proxy={proxy}\n"]
    config += [
        f"[{e}-aor]\ntype=aor\ncontact=sip:{c['registrar']}:{c['server_port']}\\;transport={proto}\n"
        f"qualify_frequency=30\n[{e}]\ntype=endpoint\ntransport={transport}\ncontext=from-portal-service\n"
        f"aors={e}-aor\nidentify_by=ip\ndisallow=all\nallow={','.join(c['codecs'])}\n"
        "direct_media=no\nrtp_symmetric=yes\nforce_rport=yes\nrewrite_contact=yes\ndtmf_mode=rfc4733\n"
        f"media_address={address}\nmedia_encryption={'sdes' if c['srtp'] else 'no'}\n"
    ]
    for field in ("from_user", "from_domain"):
        if c[field]:
            config += [f"{field}={c[field]}\n"]
    if secret.get("password"):
        config += [f"outbound_auth={auth_id}\n"]
    if proxy:
        config += [f"outbound_proxy={proxy}\n"]
    config += [f"[{e}-identify]\ntype=identify\nendpoint={e}\nmatch={','.join(c['incoming_cidrs'])}\n"]
    files = {f"{e}.conf": "".join(config)}
    for field, suffix in (("tls_ca", "ca"), ("tls_client_cert", "cert"), ("tls_client_key", "key")):
        if secret.get(field):
            files[f"{e}-{suffix}.pem"] = secret[field]
    return files


class Ami:
    """One bounded read-only AMI query; AuthDetail is deliberately discarded."""

    async def registrations(self):
        cfg = settings()
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(cfg.sip_ami_host, cfg.sip_ami_port, limit=65536), 4
        )

        async def message():
            values = {}
            for _ in range(256):
                line = await asyncio.wait_for(reader.readline(), 4)
                if not line:
                    raise ConnectionError("AMI disconnected")
                line = line.decode(errors="replace").rstrip("\r\n")
                if not line:
                    if values:
                        return values
                    continue
                if ": " in line:
                    key, value = line.split(": ", 1)
                    values[key] = value
            raise ConnectionError("AMI message limit")

        def send(**values):
            writer.write(("\r\n".join(k + ": " + str(v) for k, v in values.items()) + "\r\n\r\n").encode())

        try:
            send(Action="Login", Username=cfg.sip_ami_user, Secret=cfg.sip_ami_password, Events="off")
            if (await message()).get("Response") != "Success":
                raise ConnectionError("AMI login unavailable")
            identity = uuid4().hex
            send(Action="PJSIPShowRegistrationsOutbound", ActionID=identity)
            result = {}
            for _ in range(300):
                event = await message()
                if event.get("ActionID") != identity:
                    continue
                if event.get("Response") == "Error":
                    raise ConnectionError("AMI registration query unavailable")
                if event.get("Event") == "OutboundRegistrationDetail":
                    name = event.get("ObjectName", "")
                    if re.fullmatch(r"service[0-9]{2}-registration", name):
                        status = event.get("Status", "Unknown")
                        result[name] = {
                            "state": {
                                "Registered": "registered",
                                "Unregistered": "unregistered",
                                "Rejected": "rejected",
                            }.get(status, "unknown"),
                            "next_registration_seconds": int(event.get("NextReg", "0")),
                        }
                if event.get("Event") == "OutboundRegistrationDetailComplete":
                    return result
            raise ConnectionError("AMI event limit")
        finally:
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()


class Runtime:
    def __init__(self):
        self.guard = asyncio.Lock()
        self.status_at = 0.0
        self.cached = {}

    async def ari(self, method, path):
        c = settings()
        async with httpx.AsyncClient(base_url=c.ari_url + "/", auth=(c.ari_user, c.ari_password), timeout=5) as client:
            response = await client.request(method, path)
            response.raise_for_status()
            return response.json() if response.content else None

    async def reload(self):
        for module in ("res_pjsip.so", "res_pjsip_endpoint_identifier_ip.so", "res_pjsip_outbound_registration.so"):
            await self.ari("PUT", "asterisk/modules/" + module)

    def write(self, name, content):
        directory = Path(settings().sip_config_directory)
        temp = directory / ("." + name + ".tmp")
        fd = os.open(temp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temp, 0o640)
            os.replace(temp, directory / name)
        finally:
            with contextlib.suppress(FileNotFoundError):
                temp.unlink()

    async def apply(self, identity):
        if not settings().sip_management_enabled:
            raise HTTPException(503, "SIP-Anschlussverwaltung ist auf diesem Server noch nicht eingerichtet")
        async with self.guard:
            with factory()() as db:
                row = db.get(m.SipConnection, identity)
                if not row:
                    return
                version = row.revision
                try:
                    directory = Path(settings().sip_config_directory)
                    if not directory.is_dir():
                        raise OSError("SIP directory missing")
                    active = await self.ari("GET", "channels")
                    if any(x.get("name", "").startswith("PJSIP/" + row.endpoint + "-") for x in active):
                        row.apply_state, row.apply_error = (
                            "waiting",
                            "Übernahme wartet auf das Ende des laufenden Gesprächs",
                        )
                        db.commit()
                        return
                    files = (
                        render(row) if row.enabled else {row.endpoint + ".conf": "; Anschluss im Portal deaktiviert\n"}
                    )
                    previous = {
                        p.name: p.read_text(encoding="utf-8") for p in directory.glob(row.endpoint + "*") if p.is_file()
                    }
                    for name, content in files.items():
                        self.write(name, content)
                    try:
                        await self.reload()
                        if row.enabled:
                            await self.ari("GET", "endpoints/PJSIP/" + row.endpoint)
                            if row.config["registration"]:
                                if row.endpoint + "-registration" not in await Ami().registrations():
                                    raise ConnectionError("Registration configuration not loaded")
                    except Exception:
                        for name in files:
                            if name not in previous:
                                (directory / name).unlink(missing_ok=True)
                        for name, content in previous.items():
                            self.write(name, content)
                        with contextlib.suppress(Exception):
                            await self.reload()
                        raise
                    # Retain no obsolete certificate or key files.
                    for name in previous.keys() - files.keys():
                        (directory / name).unlink(missing_ok=True)
                    db.refresh(row)
                    row.applied_revision = version
                    row.apply_state = "active" if row.enabled else "disabled"
                    row.apply_error = ""
                except HTTPException:
                    row.apply_state, row.apply_error = (
                        "error",
                        "Geschützte Zugangsdaten prüfen; Anschluss nicht übernommen",
                    )
                except Exception:
                    row.apply_state, row.apply_error = (
                        "error",
                        "Asterisk-Übernahme fehlgeschlagen; bisherigen Anschlussstand beibehalten",
                    )
                db.commit()
            self.status_at = 0

    async def statuses(self, force=False):
        if not settings().sip_management_enabled:
            return {}, False
        if not force and time.monotonic() - self.status_at < 3:
            return self.cached, True
        try:
            self.cached = await asyncio.wait_for(Ami().registrations(), 8)
            self.status_at = time.monotonic()
            return self.cached, True
        except Exception:
            return {}, False

    async def watch(self):
        # Reconcile after process/Asterisk restarts and retry deferred or failed changes.
        first = True
        while True:
            try:
                with factory()() as db:
                    identities = [
                        x.id
                        for x in db.scalars(select(m.SipConnection))
                        if first or x.revision != x.applied_revision or x.apply_state in {"error", "waiting"}
                    ]
                for identity in identities:
                    await self.apply(identity)
                first = False
            except asyncio.CancelledError:
                raise
            except Exception:
                pass  # The status endpoint reports unavailable; never log configuration or secrets.
            await asyncio.sleep(10)


runtime = Runtime()


def connection(db, identity):
    row = db.get(m.SipConnection, identity)
    if row is None:
        raise HTTPException(404, "SIP-Anschluss nicht gefunden")
    return row


def snapshot(row, states, available):
    result = public(row)
    if not row.enabled:
        state = "disabled" if row.applied_revision == row.revision else "pending"
    elif row.applied_revision != row.revision or row.apply_state == "error":
        state = "error" if row.apply_state == "error" else "pending"
    elif not available:
        state = "unavailable"
    elif not row.config["registration"]:
        state = "no_registration"
    else:
        state = states.get(row.endpoint + "-registration", {}).get("state", "not_loaded")
    result["status"] = {
        "state": state,
        "checked_at": now(),
        "next_registration_seconds": states.get(row.endpoint + "-registration", {}).get("next_registration_seconds"),
    }
    return result


@router.get("")
async def listing(actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    rows = list(db.scalars(select(m.SipConnection).order_by(m.SipConnection.name)))
    states, available = await runtime.statuses()
    return {
        "connections": [snapshot(x, states, available) for x in rows],
        "management_ready": settings().sip_management_enabled,
        "status_available": available,
        "public_address": settings().sip_public_address,
    }


def require_distinct_sources(db, identity, config):
    own = [ipaddress.ip_network(x) for x in config["incoming_cidrs"]]
    for other in db.scalars(select(m.SipConnection).where(m.SipConnection.enabled, m.SipConnection.id != identity)):
        if not config["registration"] or not other.config["registration"]:
            if any(a.overlaps(ipaddress.ip_network(b)) for a in own for b in other.config["incoming_cidrs"]):
                raise HTTPException(
                    409,
                    "IP-Anschlüsse benötigen eindeutig getrennte Quellnetze; Überschneidung mit einem aktiven Anschluss",
                )


def save(data, row, actor, db):
    if row and row.enabled:
        require_distinct_sources(db, row.id, data.model_dump())
    previous = decrypt(row) if row else {}
    secret = merge_secrets(data, previous)
    if row is None:
        used = set(db.scalars(select(m.SipConnection.endpoint))) | set(db.scalars(select(m.ServiceNumber.endpoint)))
        endpoint = next((f"service{x:02d}" for x in range(1, 26) if f"service{x:02d}" not in used), None)
        if not endpoint:
            raise HTTPException(409, "Alle 25 SIP-Anschlussplätze sind belegt")
        row = m.SipConnection(endpoint=endpoint, enabled=False, revision=0)
        db.add(row)
    row.name = data.name
    row.config = data.model_dump(exclude={"name", "clear_secrets", *SECRET_FIELDS})
    row.encrypted_secrets = cipher().encrypt(json.dumps(secret).encode()).decode()
    row.revision += 1
    row.updated_at = now()
    row.apply_state, row.apply_error = "pending", ""
    db.flush()
    audit(db, actor.subject, "telephony.sip_save", row.id, detail={"endpoint": row.endpoint, "revision": row.revision})
    db.commit()
    return public(row)


@router.post("")
def create(data: ConnectionInput, actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    lock(db, "sip-connections")
    return save(data, None, actor, db)


@router.put("/{identity}")
def update(identity: str, data: ConnectionInput, actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    lock(db, "sip-connections")
    return save(data, connection(db, identity), actor, db)


class Activation(Strict):
    enabled: bool


@router.post("/{identity}/activation")
async def activate(identity: str, data: Activation, actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    if not settings().sip_management_enabled:
        raise HTTPException(503, "Die SIP-Verbindung kann erst nach Einrichtung des Serverdienstes aktiviert werden")
    lock(db, "sip-connections")
    row = connection(db, identity)
    if data.enabled:
        require_distinct_sources(db, row.id, row.config)
    row.enabled, row.apply_state, row.apply_error = data.enabled, "pending", ""
    row.revision += 1
    row.updated_at = now()
    audit(db, actor.subject, "telephony.sip_activation", row.id, detail={"enabled": row.enabled})
    db.commit()
    await runtime.apply(identity)
    db.expire_all()
    states, available = await runtime.statuses(force=True)
    return snapshot(connection(db, identity), states, available)


@router.post("/{identity}/check")
async def check(identity: str, actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    row = connection(db, identity)
    if row.revision != row.applied_revision:
        await runtime.apply(identity)
        db.expire_all()
        row = connection(db, identity)
    states, available = await runtime.statuses(force=True)
    return snapshot(row, states, available)
