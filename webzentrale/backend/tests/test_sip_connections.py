import json
import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select
from elena import models as m
from elena import sip_connections as sip
from elena.settings import settings
from .conftest import headers


@pytest.fixture
def management(monkeypatch, tmp_path):
    cfg = settings()
    monkeypatch.setattr(cfg, "sip_secret_key", Fernet.generate_key().decode())
    monkeypatch.setattr(cfg, "sip_config_directory", str(tmp_path))
    monkeypatch.setattr(cfg, "sip_public_address", "198.51.100.10")
    return tmp_path


def data(**kw):
    return {
        "name": "Cloud Anschluss",
        "registrar": "pbx.example.test",
        "username": "elena30",
        "password": "private-password-abc;with-semi",
        "incoming_cidrs": ["203.0.113.8/32"],
        **kw,
    }


def create(client, **kw):
    response = client.post("/api/v1/telephony/sip-connections", headers=headers(), json=data(**kw))
    assert response.status_code == 200, response.text
    return response.json()


def test_administrator_only(client, dataset, management):
    for who in ("reader", "dispatcher", "sales", "customer-admin"):
        h = headers(who)
        assert client.get("/api/v1/telephony/sip-connections", headers=h).status_code == 403
        assert client.post("/api/v1/telephony/sip-connections", headers=h, json=data()).status_code == 403
    assert client.get("/api/v1/telephony/sip-connections").status_code == 401


def test_secrets_encrypted_not_returned_and_blank_retained(client, db, dataset, management):
    saved = create(client)
    row = db.get(m.SipConnection, saved["id"])
    assert saved["password_set"] and "password" not in saved
    assert data()["password"] not in row.encrypted_secrets
    assert sip.decrypt(row)["password"] == data()["password"]
    edited = data(password="", name="Be.IP Anschluss", pbx_type="inhouse")
    r = client.put("/api/v1/telephony/sip-connections/" + row.id, headers=headers(), json=edited)
    assert r.status_code == 200
    db.expire_all()
    assert sip.decrypt(db.get(m.SipConnection, row.id))["password"] == data()["password"]
    listing = client.get("/api/v1/telephony/sip-connections", headers=headers())
    assert data()["password"] not in listing.text and '"password":' not in listing.text
    assert all(data()["password"] not in json.dumps(a.detail) for a in db.scalars(select(m.Audit)))


@pytest.mark.parametrize(
    "changes",
    [
        {"registrar": "host\n[evil]"},
        {"username": "user;secret=x"},
        {"incoming_cidrs": ["0.0.0.0/0"]},
        {"incoming_cidrs": ["example.test"]},
        {"number_mode": "fixed"},
        {"password": "secret\r\nnext"},
        {"password": "a" * 300},
        {"codecs": ["opus"]},
        {"transport": "websocket"},
    ],
)
def test_bad_configuration_does_not_echo_password(client, dataset, management, changes):
    payload = data(**changes)
    r = client.post("/api/v1/telephony/sip-connections", headers=headers(), json=payload)
    assert r.status_code == 422, r.text
    assert payload["password"] not in r.text
    assert '"input"' not in r.text


def test_tls_files_validated_without_returning_pem(client, dataset, management):
    r = client.post("/api/v1/telephony/sip-connections", headers=headers(), json=data(tls_ca="not-a-certificate"))
    assert r.status_code == 422 and "not-a-certificate" not in r.text


def test_endpoint_allocation_preserves_existing_service_routes(client, db, dataset, management):
    db.add(m.ServiceNumber(endpoint="service01", phone_number="+4930123456", name="Legacy", operators=["operator01"]))
    db.commit()
    assert create(client)["endpoint"] == "service02"


def test_activation_applies_files_and_deactivation_removes_credentials(client, db, dataset, management, monkeypatch):
    saved = create(client)
    monkeypatch.setattr(settings(), "sip_management_enabled", True)
    calls = []

    async def ari(method, path):
        calls.append((method, path))
        return [] if path == "channels" else {}

    async def registrations(self):
        return {saved["endpoint"] + "-registration": {"state": "registered", "next_registration_seconds": 120}}

    monkeypatch.setattr(sip.runtime, "ari", ari)
    monkeypatch.setattr(sip.Ami, "registrations", registrations)
    path = "/api/v1/telephony/sip-connections/" + saved["id"]
    result = client.post(path + "/activation", headers=headers(), json={"enabled": True})
    assert result.status_code == 200, result.text
    assert result.json()["status"]["state"] == "registered"
    conf = management / (saved["endpoint"] + ".conf")
    assert "private-password-abc\\;with-semi" in conf.read_text()
    assert "verify_server=yes" in conf.read_text() and "allow_reload=yes" in conf.read_text()
    assert any(p.endswith("res_pjsip_outbound_registration.so") for _, p in calls)
    r = client.post(path + "/activation", headers=headers(), json={"enabled": False})
    assert r.status_code == 200 and r.json()["status"]["state"] == "disabled"
    assert "password=" not in conf.read_text()


def test_failed_apply_restores_previous_config_and_reports_failure(client, dataset, management, monkeypatch):
    saved = create(client)
    old = management / (saved["endpoint"] + ".conf")
    old.write_text("; previous known-good configuration\n")
    monkeypatch.setattr(settings(), "sip_management_enabled", True)

    async def ari(method, path):
        return []

    async def fail():
        raise ConnectionError("sensitive backend details must not escape")

    monkeypatch.setattr(sip.runtime, "ari", ari)
    monkeypatch.setattr(sip.runtime, "reload", fail)

    async def unavailable(force=False):
        return {}, False

    monkeypatch.setattr(sip.runtime, "statuses", unavailable)
    r = client.post(
        "/api/v1/telephony/sip-connections/" + saved["id"] + "/activation", headers=headers(), json={"enabled": True}
    )
    assert r.status_code == 200 and r.json()["status"]["state"] == "error"
    assert old.read_text() == "; previous known-good configuration\n"
    assert "sensitive" not in r.text


def test_active_call_defers_configuration(client, dataset, management, monkeypatch):
    saved = create(client)
    monkeypatch.setattr(settings(), "sip_management_enabled", True)

    async def ari(method, path):
        return [{"name": "PJSIP/" + saved["endpoint"] + "-12345678"}]

    async def unavailable(force=False):
        return {}, False

    monkeypatch.setattr(sip.runtime, "ari", ari)
    monkeypatch.setattr(sip.runtime, "statuses", unavailable)
    r = client.post(
        "/api/v1/telephony/sip-connections/" + saved["id"] + "/activation", headers=headers(), json={"enabled": True}
    )
    assert r.status_code == 200 and r.json()["apply_state"] == "waiting"
    assert not list(management.glob("*.conf"))


def test_incoming_fixed_number_and_disabled_gate(client, db, dataset, management):
    saved = create(client, number_mode="fixed", default_number="+4930123456")
    row = db.get(m.SipConnection, saved["id"])
    row.enabled = True
    db.add(m.Membership(subject="service-op", role="dispatcher", sip_endpoint="operator01"))
    db.add(m.ServiceNumber(endpoint=row.endpoint, phone_number="+4930123456", name="Service", operators=["operator01"]))
    db.commit()
    payload = {
        "call_id": "service-call-1",
        "endpoint": row.endpoint,
        "called_number": "elena30",
        "caller_number": "+49170123456",
    }
    h = {"Authorization": "Bearer " + settings().internal_token}
    result = client.post("/internal/service-entry", headers=h, json=payload)
    assert result.status_code == 200 and result.json()["number"] == "+4930123456"
    row.enabled = False
    db.commit()
    payload["call_id"] = "service-call-2"
    assert client.post("/internal/service-entry", headers=h, json=payload).status_code == 404


def test_ip_trunks_require_distinct_source_networks(client, db, dataset, management, monkeypatch):
    first = create(client, registration=False, username="", password="")
    row = db.get(m.SipConnection, first["id"])
    row.enabled = True
    db.commit()
    second = create(client, name="Second IP trunk", registration=False, username="", password="")
    monkeypatch.setattr(settings(), "sip_management_enabled", True)
    r = client.post(
        "/api/v1/telephony/sip-connections/" + second["id"] + "/activation", headers=headers(), json={"enabled": True}
    )
    assert r.status_code == 409
    assert "Quellnetze" in r.json()["detail"]


def test_active_ip_trunk_edit_cannot_introduce_overlap(client, db, dataset, management):
    first = create(client, registration=False, username="", password="")
    second = create(client, registration=False, username="", password="", incoming_cidrs=["198.51.100.8/32"])
    for entry in (first, second):
        db.get(m.SipConnection, entry["id"]).enabled = True
    db.commit()
    r = client.put(
        "/api/v1/telephony/sip-connections/" + second["id"],
        headers=headers(),
        json=data(registration=False, username="", password=""),
    )
    assert r.status_code == 409
    db.expire_all()
    assert db.get(m.SipConnection, second["id"]).config["incoming_cidrs"] == ["198.51.100.8/32"]
