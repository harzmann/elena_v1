"""Copyright (c) 2026 Jörg Harzmann. Preserve deployment-specific configuration."""
import copy
from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).absolute().parents[1] / "tools"))
from deploy_voice_isolation26 import API, WEB, new_compose, protocol_command


def topology(depends):
    shared = {"ELENA_INTERNAL_TOKEN": "${INTERNAL_TOKEN}", "ELENA_DATABASE_URL": "${DATABASE}"}
    return {"services": {
        "api": {"image": "elena-api:old", "environment": dict(shared), "networks": {"private": {"ipv4_address": "172.30.88.20", "aliases": ["api-alias"]}}},
        "protocol": {"image": "elena-api:old", "environment": shared, "networks": ["private"], "command": ["uvicorn", "elena.protocol.server:app", "--port", "8001", "--timeout-graceful-shutdown", "13"]},
        "worker": {"image": "elena-api:old", "environment": shared, "networks": ["private"]},
        "caddy": {"image": "elena-web:old", "depends_on": depends},
    }}


@pytest.mark.parametrize("depends", [["api", "keycloak"], {"api": {"condition": "service_started"}, "protocol": {"condition": "service_healthy"}}])
def test_role_addresses_do_not_mutate_shared_environment_or_weaken_health(depends):
    current = topology(copy.deepcopy(depends))
    updated = new_compose(current)["services"]
    assert updated["api"]["networks"]["private"] == {"ipv4_address": "172.30.88.19", "aliases": ["api-alias"]}
    assert updated["protocol"]["networks"]["private"]["ipv4_address"] == "172.30.88.20"
    assert updated["protocol"]["environment"]["ELENA_DATABASE_POOL_SIZE"] == "1"
    assert "ELENA_DATABASE_POOL_SIZE" not in updated["worker"]["environment"]
    assert updated["worker"]["environment"]["ELENA_INTERNAL_TOKEN"] == "${INTERNAL_TOKEN}"
    assert updated["api"]["image"] == updated["protocol"]["image"] == API
    assert updated["worker"]["image"] == "elena-api:old"
    assert updated["caddy"]["image"] == WEB
    if isinstance(depends, dict):
        assert updated["caddy"]["depends_on"]["protocol"] == {"condition": "service_healthy"}
    else:
        assert updated["caddy"]["depends_on"] == ["api", "keycloak", "protocol"]
    command = updated["protocol"]["command"]
    assert command[command.index("--timeout-graceful-shutdown") + 1] == "13"
    assert command[command.index("--port") + 1] == "8001"


def test_protocol_settings_are_replaced_without_losing_other_flags():
    command = protocol_command(["uvicorn", "elena.protocol.server:app", "--workers", "3", "--no-proxy-headers", "--ws-max-size", "99999", "--no-access-log"])
    assert command.count("--workers") == 1 and command[command.index("--workers") + 1] == "1"
    assert "--no-proxy-headers" not in command and "--no-access-log" in command
    assert command[command.index("--ws-max-size") + 1] == "9000"
    with pytest.raises(AssertionError):
        protocol_command(["sh", "-c", "custom protocol wrapper"])
