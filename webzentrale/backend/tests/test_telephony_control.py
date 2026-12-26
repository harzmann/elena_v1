"""Runtime control tests use a fake Docker host; never touch a live PBX."""
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from .conftest import headers
from elena import telephony_control as api
from elena import telephony_host as host


@pytest.fixture
def fake_host(monkeypatch):
    state = {"asterisk": True, "turn": True, "channels": 0, "unknown": False, "race": False, "calls": []}
    monkeypatch.setattr(host, "stopping", False)

    def rows():
        return {name: {"Id": name, "State": {"Running": state[name]}} for name in ("asterisk", "turn")}

    def command(row, text):
        state["calls"].append(text)
        if text == "core show channels count":
            return "unavailable" if state["unknown"] else f"{state['channels']} active channels\n0 active calls\n"
        assert text == "core stop gracefully"
        if not state["race"]:
            state["asterisk"] = False
        return ""

    def docker(method, path, data=None):
        state["calls"].append((method, path, data))
        name = path.split("/")[1]
        if path.endswith("/json"):
            return rows()[name]
        if path.endswith("/start"):
            state[name] = True
        if "/stop?" in path:
            assert name == "turn" and not state["asterisk"]
            state[name] = False

    monkeypatch.setattr(host, "containers", rows)
    monkeypatch.setattr(host, "command", command)
    monkeypatch.setattr(host, "docker", docker)
    return state


@pytest.mark.parametrize("channels", [1, 2, 8])
def test_active_calls_block_all_shutdown_mutations(fake_host, channels):
    fake_host["channels"] = channels
    assert host.operate()["can_stop"] is False
    with pytest.raises(HTTPException) as error:
        host.operate(api.RuntimeInput(enabled=False))
    assert error.value.status_code == 409
    assert all(isinstance(call, str) for call in fake_host["calls"])


def test_unknown_channels_block_shutdown(fake_host):
    fake_host["unknown"] = True
    with pytest.raises(HTTPException) as error:
        host.operate(api.RuntimeInput(enabled=False))
    assert error.value.status_code == 503
    assert fake_host["asterisk"] and fake_host["turn"]


def test_stop_is_graceful_and_turn_stops_last(fake_host):
    assert host.operate(api.RuntimeInput(enabled=False))["state"] == "off"
    calls = fake_host["calls"]
    assert calls.index("core stop gracefully") < calls.index(("POST", "containers/turn/stop?t=10", None))
    assert ("POST", "containers/asterisk/update", {"RestartPolicy": {"Name": "no"}}) in calls
    assert host.operate(api.RuntimeInput(enabled=False))["state"] == "off"


def test_start_is_idempotent_and_repairs_partial_service(fake_host):
    assert host.operate(api.RuntimeInput(enabled=True))["state"] == "running"
    assert all(isinstance(call, str) for call in fake_host["calls"])
    fake_host["turn"] = False
    fake_host["channels"] = 2
    assert host.operate(api.RuntimeInput(enabled=True))["state"] == "running"
    assert ("POST", "containers/turn/start", None) in fake_host["calls"]
    assert ("POST", "containers/asterisk/start", None) not in fake_host["calls"]


def test_racing_call_keeps_turn_and_never_forces_asterisk(fake_host, monkeypatch):
    fake_host["race"] = True
    monkeypatch.setattr(host.time, "sleep", lambda seconds: None)
    jobs = []

    class Thread:
        def __init__(self, target, daemon):
            jobs.append(target)

        def start(self):
            pass

    monkeypatch.setattr(host.threading, "Thread", Thread)
    assert host.operate(api.RuntimeInput(enabled=False))["state"] == "stopping"
    assert fake_host["turn"] and fake_host["asterisk"]
    with pytest.raises(HTTPException):
        host.operate(api.RuntimeInput(enabled=True))
    fake_host["asterisk"] = False  # The call ends; Asterisk completes its own shutdown.
    jobs[0]()
    assert not fake_host["turn"]


@pytest.mark.parametrize("subject", ["dispatcher", "reader", "customer-admin", "sales"])
def test_runtime_is_admin_only(client, dataset, monkeypatch, subject):
    async def forbidden(*args):
        pytest.fail("Unauthorized request reached host controller")
    monkeypatch.setattr(api, "controller", forbidden)
    assert client.get("/api/v1/telephony/runtime", headers=headers(subject)).status_code == 403
    assert client.post("/api/v1/telephony/runtime", headers=headers(subject), json={"enabled": False}).status_code == 403


def test_runtime_authentication_and_admin_proxy(client, dataset, monkeypatch):
    seen = []

    async def controller(method, data=None):
        seen.append((method, data))
        return {"state": "running", "services": {"asterisk": True, "turn": True}, "active_channels": 0, "can_stop": True}

    monkeypatch.setattr(api, "controller", controller)
    assert client.get("/api/v1/telephony/runtime").status_code == 401
    assert client.get("/api/v1/telephony/runtime", headers=headers()).status_code == 200
    assert client.post("/api/v1/telephony/runtime", headers=headers(), json={"enabled": True}).status_code == 200
    assert seen == [("GET", None), ("POST", {"enabled": True})]


def test_private_host_requires_internal_auth():
    with TestClient(host.app) as client:
        assert client.get("/runtime").status_code == 401
        assert client.post("/runtime", json={"enabled": False}).status_code == 401


def test_standalone_management_has_only_the_admin_runtime_routes():
    paths = set(api.management_app.openapi()["paths"])
    assert paths == {"/api/v1/telephony/runtime"}
    with TestClient(api.management_app) as client:
        assert client.get("/api/v1/telephony/runtime").status_code == 401
        assert client.post("/api/v1/telephony/runtime", json={"enabled": False}).status_code == 401


def test_compact_service_protects_admin_and_internal_routes():
    from elena.telephony_service import app
    with TestClient(app) as client:
        assert client.get("/api/v1/telephony/runtime").status_code == 401
        assert client.post("/api/v1/telephony/runtime", json={"enabled": False}).status_code == 401
        assert client.get("/internal-control/runtime").status_code == 401
        assert client.post("/internal-control/runtime", json={"enabled": False}).status_code == 401
        assert client.get("/api/v1/devices").status_code == 404
