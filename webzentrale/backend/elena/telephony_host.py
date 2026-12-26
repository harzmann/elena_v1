"""Copyright (c) 2026 Jörg Harzmann. Isolated, fixed-scope Docker telephony controller.

Only this private service receives the host socket. Never expose its port publicly.
No Docker stop/kill operation is used for Asterisk: graceful shutdown preserves calls.
"""

import json
import os
import re
import threading
import time
from urllib.parse import quote

import httpx
from fastapi import Depends, FastAPI, HTTPException

from .auth import internal_auth
from .telephony_control import RuntimeInput

app = FastAPI(docs_url=None, openapi_url=None, dependencies=[Depends(internal_auth)])
mutex = threading.Lock()
stopping = False


def docker(method, path, data=None):
    with httpx.Client(transport=httpx.HTTPTransport(uds="/var/run/docker.sock"), timeout=10) as client:
        response = client.request(method, "http://docker/" + path, json=data)
        response.raise_for_status()
        return response.json() if response.content else None


def containers():
    project = os.environ.get("ELENA_COMPOSE_PROJECT", "elena-pilot")
    result = {}
    for service in ("asterisk", "turn"):
        filters = json.dumps({"label": [f"com.docker.compose.project={project}", f"com.docker.compose.service={service}"]})
        rows = docker("GET", "containers/json?all=true&filters=" + quote(filters))
        if len(rows) != 1:
            raise HTTPException(503, "Telefoniecontainer fehlen oder sind nicht eindeutig zugeordnet")
        result[service] = docker("GET", "containers/" + rows[0]["Id"] + "/json")
    return result


def command(container, text):
    execution = docker("POST", f"containers/{container['Id']}/exec", {
        "AttachStdout": True, "AttachStderr": True, "Tty": True,
        "Cmd": ["asterisk", "-rx", text],
    })["Id"]
    # TTY avoids Docker's binary multiplex framing for this fixed CLI command.
    with httpx.Client(transport=httpx.HTTPTransport(uds="/var/run/docker.sock"), timeout=10) as client:
        response = client.post(f"http://docker/exec/{execution}/start", json={"Detach": False, "Tty": True})
        response.raise_for_status()
    info = docker("GET", f"exec/{execution}/json")
    if info["Running"] or info["ExitCode"] != 0:
        raise HTTPException(503, "Asterisk-Zustand nicht bestätigt; Ausschalten gesperrt")
    return response.text


def snapshot(rows):
    running = {name: row["State"]["Running"] for name, row in rows.items()}
    active = None
    if running["asterisk"]:
        try:
            output = command(rows["asterisk"], "core show channels count")
            match = re.search(r"(?m)^\s*(\d+) active channels?\s*$", output)
            if match:
                active = int(match[1])
        except (httpx.HTTPError, HTTPException):
            pass
    else:
        active = 0
    state = "running" if all(running.values()) and active is not None else "partial"
    if not any(running.values()):
        state = "off"
    if stopping and running["asterisk"]:
        state = "stopping"
    return {"state": state, "services": running, "active_channels": active,
            "can_stop": active == 0 and state != "stopping"}


def finish_shutdown():
    """Keep TURN available until even a racing call has left Asterisk."""
    global stopping
    while True:
        time.sleep(1)
        with mutex:
            if not stopping:
                return
            try:
                rows = containers()
                if rows["asterisk"]["State"]["Running"]:
                    continue
                if rows["turn"]["State"]["Running"]:
                    docker("POST", f"containers/{rows['turn']['Id']}/stop?t=10")
                stopping = False
                return
            except (httpx.HTTPError, HTTPException):
                # Fail closed: never force Asterisk down, and leave TURN available.
                continue


def operate(data=None):
    global stopping
    with mutex:
        try:
            rows = containers()
            current = snapshot(rows)
            if data is None:
                return current
            if data.enabled:
                if current["state"] == "stopping":
                    raise HTTPException(409, "Telefonie wird noch schonend ausgeschaltet")
                for name in ("turn", "asterisk"):
                    row = rows[name]
                    if not row["State"]["Running"]:
                        docker("POST", f"containers/{row['Id']}/start")
                        docker("POST", f"containers/{row['Id']}/update", {"RestartPolicy": {"Name": "unless-stopped"}})
                stopping = False
            else:
                if current["active_channels"] is None:
                    raise HTTPException(503, "Gesprächsstatus unbekannt; Ausschalten gesperrt")
                if current["active_channels"]:
                    raise HTTPException(409, "Aktive Gespräche; Ausschalten gesperrt")
                row = rows["asterisk"]
                if row["State"]["Running"]:
                    # A call can arrive after the check. Asterisk itself drains it without a forced hangup.
                    docker("POST", f"containers/{row['Id']}/update", {"RestartPolicy": {"Name": "no"}})
                    command(row, "core stop gracefully")
                    stopping = True
                    for _ in range(20):
                        if not docker("GET", f"containers/{row['Id']}/json")["State"]["Running"]:
                            break
                        time.sleep(0.25)
                    else:
                        threading.Thread(target=finish_shutdown, daemon=True).start()
                        return snapshot(containers())
                if rows["turn"]["State"]["Running"]:
                    docker("POST", f"containers/{rows['turn']['Id']}/stop?t=10")
                stopping = False
            return snapshot(containers())
        except httpx.HTTPError:
            raise HTTPException(503, "Telefoniesteuerung fehlgeschlagen; Status erneut prüfen") from None


@app.get("/runtime")
def status():
    return operate()


@app.post("/runtime")
def change(data: RuntimeInput):
    return operate(data)
