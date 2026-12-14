"""Linux-side HTTP/WebSocket workload, avoiding desktop port-forwarder artifacts."""

import asyncio
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
import jwt
import websockets


async def main():
    config = json.loads(Path("/results/load-config.json").read_text())
    deadline = time.monotonic() + config["seconds"]
    timings = {"telemetry": [], "portal": [], "backfill": []}
    failures = []

    def auth():
        if config.get("access_token"):
            return {"Authorization": "Bearer " + config["access_token"]}
        at = datetime.now(UTC)
        return {
            "Authorization": "Bearer "
            + jwt.encode(
                {
                    "sub": "operator-a",
                    "iss": "elena-local",
                    "aud": "elena-dev",
                    "iat": at,
                    "exp": at + timedelta(minutes=10),
                },
                config["signing_key"],
                algorithm="HS256",
            )
        }

    async with httpx.AsyncClient(
        base_url=config.get("base_url", "http://api:8000"), timeout=15, trust_env=False
    ) as client:

        async def send(device, sequence, backfill=False):
            at = datetime.now(UTC) - (
                timedelta(minutes=20 - sequence) if backfill else timedelta()
            )
            body = {
                "event_id": str(uuid4()),
                "boot_id": "load-backfill" if backfill else "load-live",
                "sequence": sequence,
                "measured_at": at.isoformat(),
                "source": "simulator",
                "quality": "simulated",
                "metrics": {"trips": sequence, "floor": sequence % 5, "load_pct": 45},
            }
            started = time.monotonic()
            response = await client.post(
                "/api/v1/ingest/telemetry",
                json=body,
                headers={"Authorization": "Bearer " + device["token"]},
            )
            timings["backfill" if backfill else "telemetry"].append(
                time.monotonic() - started
            )
            if response.status_code != 200:
                failures.append({"path": "telemetry", "status": response.status_code})

        async def acquire(device):
            sequence = 0
            while time.monotonic() < deadline:
                sequence += 1
                await send(device, sequence)
                await asyncio.sleep(0.8)

        async def reader():
            ticket = (
                await client.post("/api/v1/events/ticket", headers=auth())
            ).json()["ticket"]
            async with websockets.connect(
                config.get("websocket_base", "ws://api:8000") + "/api/v1/events?ticket=" + ticket, origin=config["origin"]
            ) as ws:
                while time.monotonic() < deadline:
                    await asyncio.wait_for(ws.recv(), 10)
                    for path in ("/devices", "/analytics", "/incidents"):
                        started = time.monotonic()
                        response = await client.get("/api/v1" + path, headers=auth())
                        timings["portal"].append(time.monotonic() - started)
                        if response.status_code != 200:
                            failures.append(
                                {"path": path, "status": response.status_code}
                            )

        async def backlog():
            for device in config["devices"]:
                for sequence in range(10):
                    await send(device, sequence, True)

        async def export():
            await asyncio.sleep(4)
            response = await client.get("/api/v1/analytics/export.pdf", headers=auth())
            if response.status_code != 200 or not response.content.startswith(b"%PDF"):
                failures.append({"path": "pdf", "status": response.status_code})

        await asyncio.gather(
            *(acquire(device) for device in config["devices"]),
            *(reader() for _ in range(5)),
            backlog(),
            export(),
        )
    result = {
        "devices": len(config["devices"]),
        "websocket_readers": 5,
        "duration_seconds": config["seconds"],
        "requests_measured": sum(len(v) for v in timings.values()),
        "failures": failures,
        "client_location": "isolated Linux container",
    }
    for kind, values in timings.items():
        values.sort()
        result[kind] = {
            "requests": len(values),
            "p95_ms": round(
                1000 * values[min(len(values) - 1, int(len(values) * 0.95))], 1
            ),
        }
    result["p95_ms"] = result["portal"]["p95_ms"]
    Path("/results/load-metrics.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
