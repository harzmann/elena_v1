"""Disposable PostgreSQL/Asterisk integration and mixed-load/restore acceptance.

Requires locally built elena-api/asterisk images and the existing pico-notruf-sil
test image. Creates its own Docker Compose project; never touches deployed data.
"""

import argparse
import json
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
import jwt

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--seconds", type=int, default=20)
    args = parser.parse_args()
    directory = Path(tempfile.mkdtemp(prefix="elena-integration-"))
    output = ROOT / "reports"
    output.mkdir(exist_ok=True)
    log = (directory / "run.log").open("w", encoding="utf-8")

    def run(command, **kwargs):
        return subprocess.run(
            command, check=True, stdout=log, stderr=subprocess.STDOUT, **kwargs
        )

    def compose(*command, **kwargs):
        return run(
            ["docker", "compose", "-f", str(directory / "compose.json"), *command],
            **kwargs,
        )

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    project = "elena-accept-" + uuid4().hex[:8]
    ipbase = "172.29." + str(100 + secrets.randbelow(100))
    result = {
        "project": project,
        "started_at": datetime.now(UTC).isoformat(),
        "success": False,
    }
    try:
        run(
            [
                sys.executable,
                str(ROOT / "deploy/setup.py"),
                "init",
                "--domain",
                "pilot.example.invalid",
                "--public-ip",
                ipbase + ".10",
                "--vpn-address",
                ipbase + ".10",
                "--directory",
                str(directory),
            ]
        )
        env = dict(
            line.split("=", 1) for line in (directory / ".env").read_text().splitlines()
        )
        conf = directory / "runtime/asterisk"
        for path in conf.glob("*.conf"):
            path.write_text(
                path.read_text().replace("172.30.88.10", ipbase + ".10"),
                encoding="utf-8",
            )
        for endpoint, last in (
            ("device-a", 20),
            ("device-b", 21),
            ("operator-a", 22),
            ("operator-b", 23),
        ):
            (conf / "devices" / (endpoint + ".conf")).write_text(
                f"[{endpoint}](elena-device)\naors={endpoint}\n[{endpoint}]\ntype=aor\ncontact=sip:zentrale@{ipbase}.{last}:5070\n[{endpoint}-id]\ntype=identify\nendpoint={endpoint}\nmatch={ipbase}.{last}/32\n",
                encoding="utf-8",
            )
        build = directory / "fixture-build"
        build.mkdir()
        shutil.copytree(REPO / "firmware/include", build / "include")
        shutil.copy(REPO / "tests/native_core.cpp", build / "native_core.cpp")
        shutil.copy(ROOT / "tools/voice_fixture.py", build / "voice_fixture.py")
        (build / "Dockerfile").write_text(
            'FROM pico-notruf-sil:0.9.0\nCOPY include /lab/firmware/include\nCOPY native_core.cpp /lab/tests/native_core.cpp\nRUN g++ -std=c++17 -shared -fPIC -O2 -I /lab/firmware/include /lab/tests/native_core.cpp -o /lab/core.so\nCOPY voice_fixture.py /voice_fixture.py\nCMD ["python","/voice_fixture.py"]\n'
        )
        run(["docker", "build", "-t", "elena-voice-fixture:0.1.0", str(build)])
        common = {
            "ELENA_ENVIRONMENT": "test",
            "ELENA_DATABASE_URL": "postgresql+psycopg://elena:test-only@postgres/elena",
            "ELENA_INTERNAL_TOKEN": env["INTERNAL_TOKEN"],
            "ELENA_TELEMETRY_PEPPER": env["TELEMETRY_PEPPER"],
            "ELENA_ARI_PASSWORD": env["ARI_PASSWORD"],
            "ELENA_MEDIA_TOKEN": env["MEDIA_TOKEN"],
            "ELENA_DEV_SIGNING_KEY": env["INTERNAL_TOKEN"],
            "ELENA_PUBLIC_URL": base,
            "ELENA_MQTT_ENABLED": "false",
        }
        services = {
            "postgres": {
                "image": "postgres:17.12-bookworm",
                "environment": {
                    "POSTGRES_USER": "elena",
                    "POSTGRES_PASSWORD": "test-only",
                    "POSTGRES_DB": "elena",
                },
                "tmpfs": ["/var/lib/postgresql/data"],
                "networks": ["test"],
                "healthcheck": {
                    "test": ["CMD-SHELL", "pg_isready -U elena"],
                    "interval": "2s",
                    "timeout": "2s",
                    "retries": 20,
                },
            },
            "restore": {
                "image": "postgres:17.12-bookworm",
                "environment": {
                    "POSTGRES_USER": "elena",
                    "POSTGRES_PASSWORD": "test-only",
                    "POSTGRES_DB": "recovered",
                },
                "tmpfs": ["/var/lib/postgresql/data"],
                "networks": ["test"],
                "healthcheck": {
                    "test": ["CMD-SHELL", "pg_isready -U elena -d recovered"],
                    "interval": "2s",
                    "timeout": "2s",
                    "retries": 20,
                },
            },
            "migrate": {
                "image": "elena-api:0.1.0",
                "environment": common,
                "command": ["alembic", "upgrade", "head"],
                "networks": ["test"],
                "depends_on": {"postgres": {"condition": "service_healthy"}},
            },
            "api": {
                "image": "elena-api:0.1.0",
                "environment": common,
                "command": [
                    "uvicorn",
                    "elena.api:app",
                    "--host",
                    "0.0.0.0",
                    "--port",
                    "8000",
                    "--no-access-log",
                ],
                "ports": [f"127.0.0.1:{port}:8000"],
                "networks": ["test"],
                "depends_on": {
                    "migrate": {"condition": "service_completed_successfully"}
                },
                "mem_limit": "320m",
            },
            "worker": {
                "image": "elena-api:0.1.0",
                "environment": common,
                "command": ["python", "-m", "elena.worker"],
                "networks": ["test"],
                "depends_on": {
                    "migrate": {"condition": "service_completed_successfully"}
                },
                "mem_limit": "256m",
            },
            "protocol": {
                "image": "elena-api:0.1.0",
                "environment": common,
                "command": [
                    "uvicorn",
                    "elena.protocol.server:app",
                    "--host",
                    "0.0.0.0",
                    "--port",
                    "8001",
                    "--no-access-log",
                ],
                "networks": ["test"],
                "depends_on": ["api"],
                "mem_limit": "256m",
            },
            "asterisk": {
                "image": "elena-asterisk:22.12.0",
                "volumes": [str(conf) + ":/etc/asterisk:ro"],
                "networks": {"test": {"ipv4_address": ipbase + ".10"}},
                "mem_limit": "256m",
            },
        }
        results = directory / "results"
        results.mkdir()
        shutil.copy(ROOT / "tools/load_client.py", directory / "load_client.py")
        services["load-client"] = {
            "image": "elena-api:0.1.0",
            "command": ["python", "/load_client.py"],
            "volumes": [
                str(directory / "load_client.py") + ":/load_client.py:ro",
                str(results) + ":/results",
            ],
            "networks": ["test"],
            "profiles": ["load"],
            "mem_limit": "256m",
        }
        for role, last in (
            ("device-a", 20),
            ("device-b", 21),
            ("operator-a", 22),
            ("operator-b", 23),
        ):
            services[role] = {
                "image": "elena-voice-fixture:0.1.0",
                "environment": {"FIXTURE_ROLE": role},
                "volumes": [str(results) + ":/results"],
                "networks": {"test": {"ipv4_address": ipbase + f".{last}"}},
                "profiles": ["fixtures"],
            }
        (directory / "compose.json").write_text(
            json.dumps(
                {
                    "name": project,
                    "services": services,
                    "networks": {
                        "test": {"ipam": {"config": [{"subnet": ipbase + ".0/24"}]}}
                    },
                }
            ),
            encoding="utf-8",
        )
        compose("up", "-d", "api", "worker", "protocol", "asterisk", "restore")
        for _ in range(60):
            try:
                if httpx.get(base + "/health/ready", timeout=2).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError("API did not start")
        seed = """import json,secrets\nfrom datetime import timedelta\nfrom elena.db import factory,now\nfrom elena.models import Customer,Asset,Device,Membership\nfrom elena.auth import digest_token\nresult=[]\nwith factory()() as db:\n for n in range(10):\n  customer=Customer(name=f"Pilot customer {n}");db.add(customer);db.flush()\n  for i in range(3 if n<5 else 2):\n   index=len(result);asset=Asset(customer_id=customer.id,name=f"Asset {index}");db.add(asset);db.flush();token=secrets.token_urlsafe(36)\n   device=Device(asset_id=asset.id,name=f"Device {index}",kind="pico",credential_hash=digest_token(token),check_due_at=now()+timedelta(days=1),p100_id="12345678" if index==0 else "87654321" if index==1 else None,sip_endpoint="device-a" if index==0 else "device-b" if index==1 else None);db.add(device);db.flush();result.append({"id":device.id,"token":token})\n db.add_all([Membership(subject="operator-a",role="operator_admin",sip_endpoint="operator-a"),Membership(subject="operator-b",role="operator_admin",sip_endpoint="operator-b")]);db.commit()\nprint(json.dumps(result))"""
        command = [
            "docker",
            "compose",
            "-f",
            str(directory / "compose.json"),
            "exec",
            "-T",
            "api",
            "python",
            "-",
        ]
        raw = subprocess.run(
            command, input=seed.encode(), stdout=subprocess.PIPE, stderr=log, check=True
        )
        devices = json.loads(raw.stdout)

        def auth(subject):
            at = datetime.now(UTC)
            token = jwt.encode(
                {
                    "sub": subject,
                    "aud": "elena-dev",
                    "iss": "elena-local",
                    "iat": at,
                    "exp": at + timedelta(minutes=30),
                },
                common["ELENA_DEV_SIGNING_KEY"],
                algorithm="HS256",
            )
            return {"Authorization": "Bearer " + token}

        time.sleep(3)
        compose(
            "--profile",
            "fixtures",
            "up",
            "-d",
            "operator-a",
            "operator-b",
            "device-a",
            "device-b",
        )
        calls = []
        for _ in range(30):
            calls = httpx.get(base + "/api/v1/calls", headers=auth("operator-a")).json()
            ready = [
                c for c in calls if c["state"] == "waiting" and c["kind"] == "alarm"
            ]
            if len(ready) == 2:
                break
            time.sleep(0.5)
        else:
            raise RuntimeError(
                "P100 calls not acknowledged; inspect private integration logs"
            )
        for call in ready:
            operator = "operator-a" if call["endpoint"] == "device-a" else "operator-b"
            response = httpx.post(
                base + f"/api/v1/calls/{call['id']}/connect",
                headers=auth(operator),
                json={},
            )
            response.raise_for_status()
        (results / "load-config.json").write_text(
            json.dumps(
                {
                    "devices": devices,
                    "signing_key": common["ELENA_DEV_SIGNING_KEY"],
                    "origin": base,
                    "seconds": args.seconds,
                }
            ),
            encoding="utf-8",
        )
        compose("--profile", "load", "run", "--rm", "load-client")
        result["mixed_load"] = json.loads((results / "load-metrics.json").read_text())
        for _ in range(20):
            if (
                len(
                    [
                        p
                        for p in results.glob("*.json")
                        if p.stem.startswith(("device-", "operator-"))
                    ]
                )
                == 4
            ):
                break
            time.sleep(1)
        result["voice"] = [
            json.loads(path.read_text())
            for path in results.glob("*.json")
            if path.stem.startswith(("device-", "operator-"))
        ]
        if len(result["voice"]) != 4 or not all(v["success"] for v in result["voice"]):
            raise RuntimeError("Two-way voice fixture failed")
        dump = directory / "database.pgdump"
        with dump.open("wb") as handle:
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "-f",
                    str(directory / "compose.json"),
                    "exec",
                    "-T",
                    "postgres",
                    "pg_dump",
                    "-U",
                    "elena",
                    "-Fc",
                    "elena",
                ],
                stdout=handle,
                stderr=log,
                check=True,
            )
        with dump.open("rb") as handle:
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "-f",
                    str(directory / "compose.json"),
                    "exec",
                    "-T",
                    "restore",
                    "pg_restore",
                    "--exit-on-error",
                    "--single-transaction",
                    "--no-owner",
                    "-U",
                    "elena",
                    "-d",
                    "recovered",
                ],
                stdin=handle,
                stdout=log,
                stderr=log,
                check=True,
            )
        query = "SELECT (SELECT count(*) FROM devices),(SELECT count(*) FROM telemetry),(SELECT count(*) FROM incidents)"
        counts = []
        for service, database in (("postgres", "elena"), ("restore", "recovered")):
            counts.append(
                subprocess.check_output(
                    [
                        "docker",
                        "compose",
                        "-f",
                        str(directory / "compose.json"),
                        "exec",
                        "-T",
                        service,
                        "psql",
                        "-At",
                        "-U",
                        "elena",
                        "-d",
                        database,
                        "-c",
                        query,
                    ],
                    stderr=log,
                )
                .decode()
                .strip()
            )
        result["restore"] = {
            "source": counts[0],
            "fresh_instance": counts[1],
            "identical_counts": counts[0] == counts[1],
        }
        result["success"] = (
            counts[0] == counts[1]
            and not result["mixed_load"]["failures"]
            and result["mixed_load"]["p95_ms"] < 2000
        )
        if not result["success"]:
            raise RuntimeError("Acceptance thresholds not met")
    except Exception as exc:  # noqa: BLE001 - record failure and always tear down the test fixture
        import traceback

        log.write(traceback.format_exc())
        log.flush()
        result["error"] = type(exc).__name__ + ": " + str(exc)
        print("Integration failed; private diagnostics: " + str(directory))
    finally:
        if (directory / "compose.json").exists():
            with contextlib.suppress(Exception):
                compose("logs", "--no-color")
            if not args.keep:
                with contextlib.suppress(Exception):
                    compose("down", "--remove-orphans")
        log.close()
        result["finished_at"] = datetime.now(UTC).isoformat()
        (output / "integration.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )
        print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["success"] else 1)


if __name__ == "__main__":
    import contextlib

    main()
