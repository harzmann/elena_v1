from datetime import timedelta
from pathlib import Path
import importlib.util
import pytest
from sqlalchemy import select
from elena.models import Membership, Call, Incident
from elena.settings import settings
from elena.db import now
from .conftest import headers


@pytest.fixture
def route(client, db, dataset):
    db.add(
        Membership(
            subject="service-operator", role="dispatcher", display_name="Service", sip_endpoint="operator-service"
        )
    )
    db.commit()
    payload = {
        "endpoint": "service01",
        "phone_number": "+49301234567",
        "name": "Service",
        "operators": ["operator-service"],
    }
    response = client.post("/api/v1/telephony/service-numbers", headers=headers(), json=payload)
    assert response.status_code == 200, response.text
    return payload


def test_service_numbers_are_admin_only(client, dataset):
    assert client.get("/api/v1/telephony/service-numbers", headers=headers("reader")).status_code == 403
    assert client.get("/api/v1/telephony/service-numbers", headers=headers("dispatcher")).status_code == 403


def test_route_and_incoming_call_do_not_claim_an_elevator(client, db, route):
    internal = {"Authorization": "Bearer " + settings().internal_token}
    incoming = {
        "call_id": "service-call-1",
        "endpoint": "service01",
        "called_number": route["phone_number"],
        "caller_number": "+491701234567",
    }
    response = client.post("/internal/service-entry", headers=internal, json=incoming)
    assert response.status_code == 200 and response.json()["operators"] == route["operators"]
    call = db.get(Call, "service-call-1")
    assert call.kind == "service" and call.device_id is None and call.incident_id is None
    assert call.caller_number == incoming["caller_number"] and call.called_number == route["phone_number"]
    response = client.post(
        "/internal/calls",
        headers=internal,
        json={"call_id": "service-call-1", "endpoint": "service01", "state": "ended"},
    )
    assert response.status_code == 200 and not db.scalar(select(Incident).where(Incident.category == "identity"))
    assert (
        client.post(
            "/internal/service-entry", headers=internal, json={**incoming, "called_number": "+499999999"}
        ).status_code
        == 404
    )
    assert client.get("/api/v1/calls", headers=headers("reader")).status_code == 403


def test_inactive_operators_and_caller_text_are_not_trusted(client, db, route):
    bad = {**route, "operators": ["not-a-member"]}
    assert client.post("/api/v1/telephony/service-numbers", headers=headers(), json=bad).status_code == 422
    internal = {"Authorization": "Bearer " + settings().internal_token}
    response = client.post(
        "/internal/service-entry",
        headers=internal,
        json={
            "call_id": "service-call-2",
            "endpoint": "service01",
            "called_number": route["phone_number"],
            "caller_number": "<script>caller</script>",
        },
    )
    assert response.status_code == 200 and response.json()["caller"] == "unterdrückt / unbekannt"
    member = db.scalar(select(Membership).where(Membership.subject == "service-operator"))
    member.expires_at = now() - timedelta(seconds=1)
    db.commit()
    response = client.post(
        "/internal/service-entry",
        headers=internal,
        json={"call_id": "service-call-3", "endpoint": "service01", "called_number": route["phone_number"]},
    )
    assert response.json()["operators"] == []


def test_provider_generator_rejects_configuration_injection():
    path = Path(__file__).resolve().parents[2] / "deploy/service_trunk.py"
    spec = importlib.util.spec_from_file_location("service_trunk", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = {
        "endpoint": "service01",
        "registrar": "sip.example.org",
        "domain": "sip.example.org",
        "public_ip": "203.0.113.1",
        "incoming_cidrs": ["198.51.100.0/24"],
        "username": "user",
        "password": "secret;123",
    }
    content = module.render(data)
    assert "password=secret\\;123" in content
    assert "server_uri=sip:sip.example.org:5061\\;transport=tls" in content
    with pytest.raises(ValueError):
        module.render({**data, "registrar": "sip.example.org\n[evil]"})
    with pytest.raises(ValueError):
        module.render({**data, "incoming_cidrs": []})


@pytest.mark.asyncio
async def test_stasis_end_releases_call_and_operator_capacity():
    from elena.protocol.server import Controller, Session

    controller = Controller()
    changes = []

    async def request(*args, **kwargs):
        return {}

    async def persist(path, payload):
        changes.append(payload)
        return {}

    controller.request = request
    controller.persist = persist
    session = Session("ended-call", "internet01", "bridge", approved=True, kind="alarm", operators={"operator-leg"})
    controller.sessions[session.channel] = session
    try:
        await controller.handle({"type": "StasisEnd", "channel": {"id": session.channel}})
        assert not controller.sessions and session.closing
        assert changes[-1]["state"] == "ended"
    finally:
        await controller.ari.aclose()
        await controller.backend.aclose()
