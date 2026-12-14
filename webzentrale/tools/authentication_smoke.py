"""Disposable real Keycloak MFA/PKCE/signature check on loopback only."""

import argparse
import contextlib
import json
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

import httpx
import jwt

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--frontend",
        required=True,
        help="Local frontend directory with installed Playwright",
    )
    args = parser.parse_args()
    directory = Path(tempfile.mkdtemp(prefix="elena-auth-test-"))
    log = (directory / "test.log").open("w", encoding="utf-8")
    result = {"success": False}
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"

    def compose(*command):
        return subprocess.run(
            ["docker", "compose", "-f", str(directory / "compose.json"), *command],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )

    try:
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "deploy/setup.py"),
                "init",
                "--domain",
                "pilot.example.invalid",
                "--public-ip",
                "127.0.0.1",
                "--directory",
                str(directory),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
        realm_path = directory / "runtime/keycloak/elena-realm.json"
        realm = json.loads(realm_path.read_text())
        realm["clients"][0]["redirectUris"] = [base + "/callback"]
        realm["clients"][0]["webOrigins"] = [base]
        realm_path.write_text(json.dumps(realm))
        password = secrets.token_urlsafe(32)
        config = {
            "name": "elena-auth-" + uuid4().hex[:8],
            "services": {
                "postgres": {
                    "image": "postgres:17.12-bookworm",
                    "environment": {
                        "POSTGRES_USER": "keycloak",
                        "POSTGRES_PASSWORD": password,
                        "POSTGRES_DB": "keycloak",
                    },
                    "tmpfs": ["/var/lib/postgresql/data"],
                    "healthcheck": {
                        "test": ["CMD-SHELL", "pg_isready -U keycloak"],
                        "interval": "2s",
                        "timeout": "2s",
                        "retries": 30,
                    },
                    "mem_limit": "512m",
                },
                "keycloak": {
                    "image": "quay.io/keycloak/keycloak:26.8.2-4",
                    "command": [
                        "start",
                        "--import-realm",
                        "--http-enabled=true",
                        "--http-relative-path=/auth",
                        "--hostname=" + base + "/auth",
                        "--cache=local",
                        "--db=postgres",
                        "--db-pool-initial-size=1",
                        "--db-pool-min-size=1",
                        "--db-pool-max-size=5",
                    ],
                    "environment": {
                        "KC_DB_URL": "jdbc:postgresql://postgres:5432/keycloak",
                        "KC_DB_USERNAME": "keycloak",
                        "KC_DB_PASSWORD": password,
                        "KC_BOOTSTRAP_ADMIN_USERNAME": "bootstrap-test",
                        "KC_BOOTSTRAP_ADMIN_PASSWORD": password,
                        "JAVA_OPTS_KC_HEAP": "-Xms128m -Xmx640m",
                    },
                    "volumes": [
                        str(directory / "runtime/keycloak")
                        + ":/opt/keycloak/data/import:ro"
                    ],
                    "ports": [f"127.0.0.1:{port}:8080"],
                    "depends_on": {"postgres": {"condition": "service_healthy"}},
                    "mem_limit": "1280m",
                },
            },
        }
        (directory / "compose.json").write_text(json.dumps(config))
        compose("up", "-d")
        for _ in range(120):
            try:
                response = httpx.get(
                    base + "/auth/realms/elena/.well-known/openid-configuration",
                    timeout=2,
                )
                if response.status_code == 200:
                    if response.json()["issuer"] != base + "/auth/realms/elena":
                        raise RuntimeError("Discovery issuer does not match the public authentication path")
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError("Keycloak startup failed")
        with httpx.Client(base_url=base, timeout=10) as client:
            response = client.post(
                "/auth/realms/master/protocol/openid-connect/token",
                data={
                    "grant_type": "password",
                    "client_id": "admin-cli",
                    "username": "bootstrap-test",
                    "password": password,
                },
            )
            response.raise_for_status()
            admin = response.json()["access_token"]
            response = client.post(
                "/auth/admin/realms/elena/users",
                headers={"Authorization": "Bearer " + admin},
                json={
                    "username": "pilot-user",
                    "enabled": True,
                    "email": "pilot@example.invalid",
                    "emailVerified": True,
                    "firstName": "Pilot",
                    "lastName": "Test",
                    "credentials": [
                        {"type": "password", "value": password, "temporary": False}
                    ],
                },
            )
            response.raise_for_status()
        output = directory / "auth-result.json"
        (directory / "browser.json").write_text(
            json.dumps({"base": base, "password": password, "output": str(output)})
        )
        frontend = Path(args.frontend)
        shutil.copy(ROOT / "tools/auth_smoke.mjs", frontend / "auth_smoke.mjs")
        subprocess.run(
            ["node", str(frontend / "auth_smoke.mjs"), str(directory / "browser.json")],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=90,
        )
        browser = json.loads(output.read_text())
        token = browser.pop("access_token")
        key = jwt.PyJWKClient(
            base + "/auth/realms/elena/protocol/openid-connect/certs"
        ).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            audience="elena-api",
            issuer=base + "/auth/realms/elena",
            leeway=30,
        )
        result = {
            **browser,
            "success": True,
            "signature_verified": True,
            "audience": "elena-api",
            "issuer_verified": True,
            "subject_present": bool(claims["sub"]),
            "keycloak": "26.8.2-4",
        }
    except Exception as exc:  # noqa: BLE001 - record failure and always tear down the test fixture
        result["error"] = type(exc).__name__ + ": " + str(exc)
        print("Private authentication diagnostics: " + str(directory))
    finally:
        if (directory / "compose.json").exists():
            with contextlib.suppress(Exception):
                compose("logs", "--no-color")
            with contextlib.suppress(Exception):
                compose("down", "--remove-orphans")
        log.close()
        (ROOT / "reports").mkdir(exist_ok=True)
        (ROOT / "reports/authentication.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
