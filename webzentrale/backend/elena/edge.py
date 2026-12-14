"""Site gateway: read-only acquisition, durable outbox and confirmed USB commands.

Run with a private JSON config file. All network traffic is MQTT/mTLS; no inbound
gateway port is opened. Telemetry stays queued until the backend's DB receipt.
"""

import argparse
import json
import logging
import socket
import sqlite3
import struct
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import paho.mqtt.client as mqtt
from .adapters import i2c_sample
from .schemas import Metrics

log = logging.getLogger("elena.edge")


class Spool:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY, payload TEXT NOT NULL, sent REAL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS commands(id TEXT PRIMARY KEY, status TEXT NOT NULL, detail TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);""")
        self.db.commit()

    def enqueue(self, payload):
        with self.lock:
            count = self.db.execute("SELECT count(*) FROM outbox").fetchone()[0]
            if count >= 10000:
                # Refuse further data without hiding loss; acquisition logs the failure.
                raise RuntimeError("Lokaler Datenpuffer voll (10.000 Ereignisse)")
            self.db.execute(
                "INSERT OR IGNORE INTO outbox(id,payload) VALUES (?,?)", (payload["event_id"], json.dumps(payload))
            )
            self.db.commit()

    def pending(self):
        with self.lock:
            return self.db.execute(
                "SELECT id,payload FROM outbox WHERE sent<? ORDER BY rowid LIMIT 20", (time.time() - 30,)
            ).fetchall()

    def sent(self, identity):
        with self.lock:
            self.db.execute("UPDATE outbox SET sent=? WHERE id=?", (time.time(), identity))
            self.db.commit()

    def receipt(self, identity):
        with self.lock:
            self.db.execute("DELETE FROM outbox WHERE id=?", (identity,))
            self.db.commit()

    def command(self, identity, status=None, detail=""):
        with self.lock:
            if status is not None:
                self.db.execute("INSERT OR REPLACE INTO commands VALUES (?,?,?)", (identity, status, detail))
                self.db.commit()
            return self.db.execute("SELECT status,detail FROM commands WHERE id=?", (identity,)).fetchone()


def read_modbus(config):
    """Only FC03/FC04, bounded contiguous register reads, strict MBAP validation."""
    function = config.get("function", 4)
    if function not in (3, 4):
        raise ValueError("Nur lesende Modbus-Funktionen 3 und 4 erlaubt")
    mappings = config["registers"]
    if not mappings or len(mappings) > 20:
        raise ValueError("1 bis 20 Signalzuordnungen erforderlich")
    for spec in mappings.values():
        if spec.get("type", "uint16") not in {"uint16", "int16", "uint32"}:
            raise ValueError("Nicht unterstützter Registertyp")
    start = min(spec["address"] for spec in mappings.values())
    end = max(spec["address"] + (2 if spec.get("type") == "uint32" else 1) for spec in mappings.values())
    if start < 0 or end > 65536 or end - start > 125:
        raise ValueError("Ungültiger Registerbereich")
    transaction = int(time.monotonic_ns()) & 65535
    unit = config.get("unit", 1)
    request = struct.pack("!HHHBBHH", transaction, 0, 6, unit, function, start, end - start)

    def exact(sock, length):
        result = b""
        while len(result) < length:
            chunk = sock.recv(length - len(result))
            if not chunk:
                raise ValueError("Modbus-Verbindung vorzeitig beendet")
            result += chunk
        return result

    with socket.create_connection((config["host"], config.get("port", 502)), timeout=2) as connection:
        connection.sendall(request)
        header = exact(connection, 7)
        received_transaction, protocol, length, received_unit = struct.unpack("!HHHB", header)
        if received_transaction != transaction or protocol != 0 or received_unit != unit or not 2 <= length <= 253:
            raise ValueError("Modbus-Antwort gehört nicht zur Anfrage")
        payload = exact(connection, length - 1)
        if payload[0] != function or payload[1] != 2 * (end - start) or len(payload) != 2 + payload[1]:
            raise ValueError("Ungültige Modbus-Nutzdaten")
    metrics = {}
    for name, spec in mappings.items():
        offset = 2 + 2 * (spec["address"] - start)
        value = struct.unpack_from(
            {"uint16": "!H", "int16": "!h", "uint32": "!I"}[spec.get("type", "uint16")], payload, offset
        )[0]
        value *= spec.get("scale", 1)
        metrics[name] = int(value) if name not in {"load_pct", "door_pct"} else value
    return Metrics.model_validate(metrics).model_dump(exclude_none=True)


class USB:
    def __init__(self, port):
        import serial

        self.serial = serial.Serial(port, 115200, timeout=0.2, write_timeout=2)
        self.counter = 0
        self.lock = threading.Lock()
        time.sleep(1)
        self.serial.reset_input_buffer()

    def request(self, command, **values):
        with self.lock:
            self.counter += 1
            request_id = self.counter
            self.serial.write((json.dumps({"id": request_id, "cmd": command, **values}) + "\n").encode())
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                line = self.serial.readline(16385)
                if len(line) > 16384:
                    raise ValueError("USB-Antwort zu groß")
                try:
                    result = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if result.get("id") == request_id:
                    if not result.get("ok"):
                        raise ValueError(result.get("error", "USB-Auftrag abgelehnt"))
                    return result
            raise TimeoutError("USB-Antwort fehlt")

    def status(self):
        return self.request("status")["status"]


def usb_metrics(status):
    hardware = status.get("hardware", {})
    cabin = status.get("fahrkorb", {})
    values = {
        "state": "Call" if status.get("active_station", -1) >= 0 else "Idle",
        "inputs": hardware.get("inputs"),
        "rssi": status.get("rssi"),
        "audio_ready": cabin.get("audio_ready"),
        "aec_ready": status.get("aec_ready"),
        "log_dropped": hardware.get("log_dropped"),
        "firmware": status.get("version"),
    }
    return Metrics.model_validate(values).model_dump(exclude_none=True)


class Gateway:
    def __init__(self, config):
        self.config = config
        self.spool = Spool(config["spool_file"])
        self.boot, self.sequence = str(uuid4()), 0
        self.usb = USB(config["serial_port"]) if config["source"] == "elena_usb" else None
        self.source_lock = threading.Lock()
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id="edge-" + config["device_id"], protocol=mqtt.MQTTv5
        )
        self.client.tls_set(config["ca"], config["cert"], config["key"])
        self.client.max_queued_messages_set(50)
        self.client.max_inflight_messages_set(10)
        self.client.reconnect_delay_set(1, 30)
        self.topic = "elena/v1/devices/" + config["device_id"]
        self.client.on_connect = self.connected
        self.client.on_message = self.message

    def connected(self, client, userdata, flags, reason, properties):
        if reason == 0:
            client.subscribe([(self.topic + "/commands", 1), (self.topic + "/receipts", 1)])

    def message(self, client, userdata, msg):
        try:
            if len(msg.payload) > 16384:
                raise ValueError("Nachricht zu groß")
            payload = json.loads(msg.payload)
            if msg.topic.endswith("/receipts"):
                if payload.get("accepted"):
                    self.spool.receipt(payload["event_id"])
                return
            self.execute(payload)
        except Exception:
            log.exception("Gateway-Nachricht abgelehnt")

    def result(self, identity, status, detail):
        self.spool.command(identity, status, detail)
        self.client.publish(
            self.topic + "/results", json.dumps({"command_id": identity, "status": status, "detail": detail}), qos=1
        )

    def execute(self, payload):
        identity = payload["command_id"]
        previous = self.spool.command(identity)
        if previous and previous[0] in {"applied", "rejected"}:
            self.result(identity, *previous)
            return
        if previous and previous[0] == "executing":
            self.result(identity, "rejected", "Ausführung nach Unterbrechung unklar; vor erneutem Auftrag prüfen")
            return
        if datetime.fromisoformat(payload["expires_at"]) <= datetime.now(timezone.utc):
            self.result(identity, "rejected", "Auftrag abgelaufen")
            return
        if not self.usb:
            self.result(identity, "rejected", "Dieser lesende Adapter unterstützt keine Fernkonfiguration")
            return
        with self.source_lock:
            try:
                status = self.usb.status()
                if payload["kind"] != "status" and status.get("active_station", -1) >= 0:
                    self.result(identity, "deferred", "Notruf aktiv")
                    return
                self.spool.command(identity, "executing", "")
                if payload["kind"] == "status":
                    self.result(identity, "applied", "Status erfolgreich gelesen")
                elif payload["kind"] == "configure":
                    # Firmware independently validates allowed settings and active-call state.
                    response = self.usb.request("config_set", config=payload["parameters"])
                    self.result(
                        identity,
                        "applied",
                        "Konfiguration gespeichert"
                        + ("; lokaler Neustart erforderlich" if response.get("requires_reboot") else ""),
                    )
                elif payload["kind"] == "test_call":
                    self.usb.request("call", type=3, station=0)
                    self.result(identity, "applied", "Kontrollruf beauftragt; Empfang separat überwachen")
                else:
                    self.result(identity, "rejected", "Nicht unterstützter Auftrag")
            except Exception as exc:
                self.result(identity, "rejected", str(exc)[:500])

    def acquire(self):
        with self.source_lock:
            if self.usb:
                return usb_metrics(self.usb.status()), "elena", "measured"
            if self.config["source"] == "modbus":
                return read_modbus(self.config["modbus"]), "modbus", "measured"
            if self.config["source"] == "i2c":
                from smbus2 import SMBus, i2c_msg

                with SMBus(self.config.get("i2c_bus", 1)) as bus:
                    message = i2c_msg.read(0x42, 32)
                    bus.i2c_rdwr(message)
                    sample = i2c_sample(bytes(message), self.config["device_id"], self.boot, self.sequence)
                return sample.metrics.model_dump(exclude_none=True), "simulator", "simulated"
            raise ValueError("Unbekannte Datenquelle")

    def run(self):
        self.client.connect_async(self.config["mqtt_host"], self.config.get("mqtt_port", 8883), keepalive=30)
        self.client.loop_start()
        previous, last_full = None, 0
        try:
            while True:
                try:
                    metrics, source, quality = self.acquire()
                    at = time.monotonic()
                    if metrics != previous or at - last_full >= 60:
                        self.sequence += 1
                        self.spool.enqueue(
                            {
                                "schema_version": 1,
                                "event_id": str(uuid4()),
                                "boot_id": self.boot,
                                "sequence": self.sequence,
                                "measured_at": datetime.now(timezone.utc).isoformat(),
                                "source": source,
                                "quality": quality,
                                "metrics": metrics,
                            }
                        )
                        previous, last_full = metrics, at
                    if self.client.is_connected():
                        for identity, payload in self.spool.pending():
                            result = self.client.publish(self.topic + "/telemetry", payload, qos=1)
                            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                                self.spool.sent(identity)
                except Exception:
                    log.exception("Datenerfassung oder Übertragung fehlgeschlagen")
                time.sleep(1)
        finally:
            self.client.disconnect()
            self.client.loop_stop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    Gateway(json.loads(Path(args.config).read_text(encoding="utf-8"))).run()


if __name__ == "__main__":
    main()
