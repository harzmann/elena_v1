import struct
from datetime import timedelta
from uuid import uuid4
import httpx
import numpy as np
import pytest
from sqlalchemy import select
from elena.api import app
from elena.db import now
from elena.edge import Spool, read_modbus
from elena.models import Membership, ServiceOrganization, ServiceGrant, Incident
from elena.protocol.dsp import ToneStream, Dtmf, encode_alaw, decode_alaw
from elena.protocol.p100 import encode
from elena.protocol.server import Controller, Session
from elena.settings import settings
from .conftest import headers


def tones(text):
    stream = ToneStream()
    stream.queue(text)
    result = []
    while stream.busy:
        result.append(stream.render())
    return np.concatenate(result + [np.zeros(480, dtype=np.int16)])


def test_p100_dtmf_all_symbols_and_noise():
    signal = decode_alaw(encode_alaw(tones("0123456789ABCD*#0011")))
    detector = Dtmf()
    found = []
    for frame in np.array_split(signal, len(signal) // 160):
        found.extend(detector.feed(frame))
    assert "".join(found) == "0123456789ABCD*#0011"
    assert Dtmf().feed(np.random.default_rng(42).normal(0, 2000, 16000)) == []


@pytest.mark.asyncio
async def test_protocol_ack_only_after_persistence(client, db, dataset):
    controller = Controller()
    await controller.backend.aclose()
    controller.backend = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": "Bearer " + settings().internal_token},
    )
    session = Session("ack-call", "device-a", "bridge")
    try:
        await controller.telegram(session, encode(1, "12345678"))
        assert session.approved
        assert db.scalar(select(Incident).where(Incident.device_id == dataset["da"].id))
        rendered = []
        while session.tones.busy:
            rendered.append(session.tones.render())
        detector = Dtmf()
        assert "A" in detector.feed(np.concatenate(rendered + [np.zeros(480, dtype=np.int16)]))
    finally:
        await controller.backend.aclose()
        await controller.ari.aclose()


@pytest.mark.asyncio
async def test_storage_failure_never_generates_positive_tone():
    controller = Controller()
    await controller.backend.aclose()
    controller.backend = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(503)), base_url="http://test"
    )
    session = Session("no-ack", "device-a", "bridge")
    try:
        await controller.telegram(session, encode(1, "12345678"))
        assert not session.approved and not session.tones.busy
    finally:
        await controller.backend.aclose()
        await controller.ari.aclose()


def test_mixed_sales_and_service_roles_do_not_expand_technical_access(client, db, dataset):
    org = ServiceOrganization(name="Scoped service")
    db.add(org)
    db.flush()
    db.add_all(
        [
            Membership(subject="combined", role="sales"),
            Membership(subject="combined", role="technician", service_org_id=org.id),
            ServiceGrant(asset_id=dataset["bb"].id, service_org_id=org.id),
        ]
    )
    incident = Incident(asset_id=dataset["aa"].id, device_id=dataset["da"].id, title="Private A")
    db.add(incident)
    db.commit()
    auth = headers("combined")
    assets = client.get("/api/v1/assets", headers=auth).json()
    assert len(assets) == 2
    assert "rescue_instructions" not in next(a for a in assets if a["id"] == dataset["aa"].id)
    assert client.get("/api/v1/incidents/" + incident.id, headers=auth).status_code == 404
    assert client.get(f"/api/v1/devices/{dataset['da'].id}/commands", headers=auth).status_code == 404
    assert (
        client.post(f"/api/v1/devices/{dataset['da'].id}/commands", headers=auth, json={"kind": "status"}).status_code
        == 404
    )


def test_spool_waits_for_backend_receipt_and_survives_restart(tmp_path):
    path = tmp_path / "spool.db"
    spool = Spool(path)
    payload = {"event_id": str(uuid4()), "metrics": {"trips": 1}}
    spool.enqueue(payload)
    spool.enqueue(payload)
    assert len(spool.pending()) == 1
    spool.sent(payload["event_id"])
    assert len(spool.pending()) == 0
    spool.db.close()
    reopened = Spool(path)
    assert reopened.db.execute("SELECT count(*) FROM outbox").fetchone()[0] == 1
    reopened.receipt(payload["event_id"])
    assert reopened.db.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0
    reopened.db.close()


def test_non_idempotent_command_execution_is_persisted_before_execution(tmp_path):
    spool = Spool(tmp_path / "commands.db")
    identity = str(uuid4())
    spool.command(identity, "executing", "")
    spool.db.close()
    reopened = Spool(tmp_path / "commands.db")
    assert reopened.command(identity) == ("executing", "")
    reopened.command(identity, "rejected", "Ausführung unklar")
    assert reopened.command(identity)[0] == "rejected"
    reopened.db.close()


def test_modbus_forbids_write_functions():
    with pytest.raises(ValueError, match="lesende"):
        read_modbus({"function": 6, "registers": {"load_pct": {"address": 0}}})


def test_secondary_logger_does_not_double_count_usage(client, db, dataset):
    from elena.models import Aggregate, Device

    at = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
    response = client.post(
        "/api/v1/devices", headers=headers(), json={"asset_id": dataset["aa"].id, "name": "Second logger"}
    )
    assert response.status_code == 201 and response.json()["analytics_primary"] is False
    second = db.get(Device, response.json()["id"])
    db.add_all(
        [
            Aggregate(device_id=dataset["da"].id, bucket=at, trips=10),
            Aggregate(device_id=second.id, bucket=at, trips=10),
        ]
    )
    db.commit()
    assert client.get("/api/v1/analytics", headers=headers()).json()["trips"] == 10
    assert client.post(f"/api/v1/devices/{second.id}/analytics-primary", headers=headers()).status_code == 200
    assert client.get("/api/v1/analytics", headers=headers()).json()["trips"] == 10


def test_uint32_sequence_is_supported_in_postgresql(client, dataset, sample):
    sample["sequence"] = 4294967295
    assert (
        client.post(
            "/api/v1/ingest/telemetry", json=sample, headers={"Authorization": "Bearer " + dataset["tokens"][0]}
        ).status_code
        == 200
    )


def test_production_oidc_signature_audience_and_db_authorization(client, db, dataset, monkeypatch):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from types import SimpleNamespace
    import jwt
    import elena.auth as auth

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    cfg = SimpleNamespace(
        environment="production",
        dev_signing_key="",
        oidc_jwks_url="http://private/jwks",
        oidc_issuer="https://pilot.invalid/auth/realms/elena",
        oidc_audience="elena-api",
    )
    monkeypatch.setattr(auth, "settings", lambda: cfg)
    monkeypatch.setattr(
        auth,
        "jwks",
        lambda url: SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key=key.public_key())),
    )
    claims = {
        "sub": "reader",
        "iss": cfg.oidc_issuer,
        "aud": "elena-api",
        "iat": now(),
        "exp": now() + timedelta(minutes=5),
        "realm_access": {"roles": ["operator_admin"]},
    }
    def signed(c):
        return {"Authorization": "Bearer " + jwt.encode(c, key, algorithm="RS256")}
    assert client.get("/api/v1/assets", headers=signed(claims)).status_code == 200
    assert client.get("/api/v1/administration", headers=signed(claims)).status_code == 403
    assert client.get("/api/v1/assets", headers=signed({**claims, "aud": "other-api"})).status_code == 401
    assert client.get("/api/v1/assets", headers=signed({**claims, "iss": "https://other.invalid"})).status_code == 401


def test_modbus_read_validates_mbap_and_decodes_signed_values(monkeypatch):
    class Socket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def sendall(self, request):
            transaction, _, _, unit, function, start, count = struct.unpack("!HHHBBHH", request)
            assert function == 4 and start == 0 and count == 2
            self.reply = struct.pack("!HHHB", transaction, 0, 7, unit) + bytes([4, 4]) + struct.pack("!Hh", 45, -120)

        def recv(self, n):
            result, self.reply = self.reply[:n], self.reply[n:]
            return result

    monkeypatch.setattr("socket.create_connection", lambda *args, **kwargs: Socket())
    assert (
        read_modbus(
            {
                "host": "127.0.0.1",
                "registers": {"load_pct": {"address": 0}, "speed_mm_s": {"address": 1, "type": "int16"}},
            }
        )["speed_mm_s"]
        == -120
    )
