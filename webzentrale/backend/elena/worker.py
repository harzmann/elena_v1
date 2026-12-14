"""Bounded MQTT ingestion, command delivery, rollups and retention (one instance)."""

import json
import logging
import signal
import time
from datetime import timedelta
import paho.mqtt.client as mqtt
from fastapi import HTTPException
from sqlalchemy import select
from pydantic import ValidationError
from .api import save_command_result
from .analytics import maintenance, process_dirty, retention
from .db import factory, now
from .models import Call, Command, Device
from .schemas import CommandResult, TelemetryInput
from .services import ingest
from .settings import settings

log = logging.getLogger("elena.worker")


def make_client():
    cfg = settings()
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2, client_id="elena-ingest-worker", protocol=mqtt.MQTTv5, manual_ack=True
    )
    client.tls_set(ca_certs=cfg.mqtt_ca, certfile=cfg.mqtt_cert, keyfile=cfg.mqtt_key)
    client.max_queued_messages_set(100)
    client.max_inflight_messages_set(10)
    client.reconnect_delay_set(1, 30)
    client.user_data_set({"retry": False})

    def connected(client, userdata, flags, reason, properties):
        if reason == 0:
            client.subscribe([("elena/v1/devices/+/telemetry", 1), ("elena/v1/devices/+/results", 1)])
        else:
            log.error("MQTT connection refused")

    def message(client, userdata, msg):
        parts = msg.topic.split("/")
        try:
            if len(parts) != 5 or len(msg.payload) > 16384:
                raise ValueError("Invalid envelope")
            with factory()() as db:
                device = db.get(Device, parts[3])
                if not device or not device.enabled:
                    raise ValueError("Unknown device")
                payload = json.loads(msg.payload)
                if parts[4] == "telemetry":
                    result = ingest(db, device, TelemetryInput.model_validate(payload))
                    db.commit()
                    # End-to-end receipt lets the gateway retain data until durable DB storage.
                    client.publish(
                        f"elena/v1/devices/{device.id}/receipts",
                        json.dumps({"event_id": payload["event_id"], **result}),
                        qos=1,
                    )
                else:
                    save_command_result(db, device.id, CommandResult.model_validate(payload))
            # MQTT acknowledgment only after the database transaction has committed.
            client.ack(msg.mid, msg.qos)
        except HTTPException as exc:
            if exc.status_code >= 500 or exc.status_code == 429:
                log.warning("MQTT telemetry deferred; keeping data in gateway outbox")
                userdata["retry"] = True
                return
            log.warning("Rejected invalid MQTT message on device topic")
            client.ack(msg.mid, msg.qos)
        except (ValueError, ValidationError):
            log.warning("Rejected invalid MQTT message on device topic")
            client.ack(msg.mid, msg.qos)
        except Exception:
            log.exception("MQTT persistence failed; reconnecting for redelivery")
            userdata["retry"] = True

    client.on_connect, client.on_message = connected, message
    return client


def deliver_commands(db, client):
    at = now()
    pending = db.scalars(
        select(Command)
        .where(Command.status.in_(("queued", "sent", "deferred")), Command.expires_at > at)
        .order_by(Command.created_at)
        .limit(25)
    )
    for row in pending:
        if row.sent_at and at - row.sent_at < timedelta(seconds=30):
            continue
        device = db.get(Device, row.device_id)
        if not device or not device.enabled:
            continue
        if row.kind != "status" and db.scalar(
            select(Call.id)
            .where(Call.device_id == row.device_id, Call.state.in_(("identifying", "waiting", "connected")))
            .limit(1)
        ):
            row.status = "deferred"
            continue
        message = {
            "schema_version": 1,
            "command_id": row.id,
            "kind": row.kind,
            "parameters": row.payload,
            "expires_at": row.expires_at.isoformat(),
        }
        info = client.publish(f"elena/v1/devices/{row.device_id}/commands", json.dumps(message), qos=1, retain=False)
        if info.rc == mqtt.MQTT_ERR_SUCCESS:
            row.status, row.sent_at = "sent", at
    db.commit()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    cfg = settings()
    client = make_client() if cfg.mqtt_enabled else None
    if client:
        client.connect_async(cfg.mqtt_host, cfg.mqtt_port, keepalive=30)
        client.loop_start()
    last_maintenance = last_retention = 0
    try:
        while running:
            try:
                if client and client.user_data_get()["retry"]:
                    client.user_data_get()["retry"] = False
                    client.reconnect()
                with factory()() as db:
                    process_dirty(db)
                    if client and client.is_connected():
                        deliver_commands(db, client)
                    if time.monotonic() - last_maintenance > 30:
                        maintenance(db)
                        last_maintenance = time.monotonic()
                    if time.monotonic() - last_retention > 3600:
                        retention(db)
                        last_retention = time.monotonic()
            except Exception:
                log.exception("Worker iteration failed")
            time.sleep(2)
    finally:
        if client:
            client.disconnect()
            client.loop_stop()


if __name__ == "__main__":
    main()
