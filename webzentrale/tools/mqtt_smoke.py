"""Disposable mutual-TLS and per-device MQTT ACL acceptance."""

import importlib.util
import json
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from uuid import uuid4

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[1]


def main():
    directory = Path(tempfile.mkdtemp(prefix="elena-mqtt-test-"))
    result = {"success": False}
    log = (directory / "test.log").open("w", encoding="utf-8")
    clients = []
    name = "elena-mqtt-" + uuid4().hex[:8]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    try:
        spec = importlib.util.spec_from_file_location(
            "elena_setup", ROOT / "deploy/setup.py"
        )
        setup = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(setup)
        ca, key = setup.certificate(directory, "ca", "Ephemeral MQTT Test CA")
        (directory / "certs").mkdir(exist_ok=True)
        (directory / "certs/ca.crt").write_bytes(
            (directory / "pki/ca.crt").read_bytes()
        )
        setup.certificate(directory, "mqtt", "localhost", ca, key, True, "localhost")
        setup.certificate(directory, "worker", "elena-ingest-worker", ca, key)
        first, second = str(uuid4()), str(uuid4())
        setup.certificate(directory, "device", first, ca, key)
        config = (
            (ROOT / "deploy/mosquitto.conf")
            .read_text()
            .replace("persistence true", "persistence false")
        )
        (directory / "mosquitto.conf").write_text(config)
        (directory / "acl").write_bytes((ROOT / "deploy/mqtt.acl").read_bytes())
        subprocess.run(
            [
                "docker",
                "run",
                "-d",
                "--name",
                name,
                "--user",
                "1883:0",
                "-p",
                f"127.0.0.1:{port}:8883",
                "-v",
                str(directory / "certs") + ":/certs:ro",
                "-v",
                str(directory / "mosquitto.conf")
                + ":/mosquitto/config/mosquitto.conf:ro",
                "-v",
                str(directory / "acl") + ":/mosquitto/config/acl:ro",
                "eclipse-mosquitto:2.0.22",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    except Exception as exc:  # noqa: BLE001 - record failure and always tear down the test fixture
        result["error"] = type(exc).__name__ + ": " + str(exc)
    else:
        try:
            messages = []

            def client(label, certificate):
                obj = mqtt.Client(
                    mqtt.CallbackAPIVersion.VERSION2,
                    client_id=label,
                    protocol=mqtt.MQTTv5,
                )
                obj.tls_set(
                    str(directory / "certs/ca.crt"),
                    str(directory / f"certs/{certificate}.crt"),
                    str(directory / f"certs/{certificate}.key"),
                )
                ready = threading.Event()
                obj.on_connect = lambda c, u, f, r, p: ready.set() if r == 0 else None
                obj.on_message = lambda c, u, m: messages.append(
                    (label, m.topic, m.payload.decode())
                )
                for _ in range(20):
                    try:
                        obj.connect("localhost", port)
                        break
                    except OSError:
                        time.sleep(0.2)
                obj.loop_start()
                clients.append(obj)
                if not ready.wait(5):
                    raise RuntimeError("mTLS connection refused")
                return obj

            worker = client("worker", "worker")
            device = client("device", "device")
            worker.subscribe("elena/v1/devices/+/telemetry", qos=1)
            device.subscribe(f"elena/v1/devices/{first}/commands", qos=1)
            time.sleep(0.3)
            device.publish(
                f"elena/v1/devices/{first}/telemetry", "allowed", qos=1
            ).wait_for_publish(3)
            device.publish(
                f"elena/v1/devices/{second}/telemetry", "forbidden", qos=1
            ).wait_for_publish(3)
            worker.publish(
                f"elena/v1/devices/{first}/commands", "command", qos=1
            ).wait_for_publish(3)
            time.sleep(0.5)
            allowed = any(item[2] == "allowed" for item in messages)
            denied = not any(item[2] == "forbidden" for item in messages)
            command = any(
                item[0] == "device" and item[2] == "command" for item in messages
            )
            result = {
                "success": allowed and denied and command,
                "mutual_tls": allowed,
                "cross_device_publish_denied": denied,
                "worker_command_received": command,
            }
        except Exception as exc:  # noqa: BLE001 - record failure and always tear down the test fixture
            result["error"] = type(exc).__name__ + ": " + str(exc)
    finally:
        for obj in clients:
            obj.disconnect()
            obj.loop_stop()
        subprocess.run(
            ["docker", "logs", name], stdout=log, stderr=subprocess.STDOUT, check=False
        )
        subprocess.run(
            ["docker", "rm", "-f", name],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
        log.close()
        (ROOT / "reports").mkdir(exist_ok=True)
        (ROOT / "reports/mqtt.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
