"""Read-only adapters for existing Pico V1 CSV and 32-byte I²C snapshots."""

import csv
import io
import struct
from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid5
from .schemas import TelemetryInput


def csv_samples(text, device_id, boot_id):
    reader = csv.DictReader(io.StringIO(text))
    required = {"uptime_ms", "utc_epoch", "seq", "state", "floor", "trips"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError("CSV-Kopf entspricht nicht dem Pico-Aufzugssimulator")
    for index, row in enumerate(reader):
        if index >= 10000:
            raise ValueError("Maximal 10.000 Zeilen je Import")
        if any(row.get(key) in (None, "") for key in required):
            raise ValueError(f"Unvollständige CSV-Zeile {index + 2}")
        epoch = int(row["utc_epoch"])
        metrics = {
            key: int(row[key])
            for key in (
                "floor",
                "target",
                "position_mm",
                "speed_mm_s",
                "door_pct",
                "load_pct",
                "trips",
                "fault",
                "log_dropped",
            )
            if row.get(key) not in (None, "")
        }
        metrics.update(state=row["state"], counter_bits=32)
        # Simulator seq describes state changes, not log records. Use uptime for unique records.
        seq = int(row["uptime_ms"])
        yield TelemetryInput(
            event_id=uuid5(NAMESPACE_URL, f"{device_id}/{boot_id}/{seq}"),
            boot_id=boot_id,
            sequence=seq,
            measured_at=datetime.fromtimestamp(epoch, timezone.utc) if epoch else None,
            source="csv",
            quality="simulated",
            metrics=metrics,
        )


def i2c_sample(packet: bytes, device_id, boot_id, sequence):
    if len(packet) != 32 or packet[:3] != bytes([0xA5, 1, 32]):
        raise ValueError("Ungültiger I²C-V1-Rahmen")
    crc = 0
    for value in packet[:31]:
        crc ^= value
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    if crc != packet[31]:
        raise ValueError("I²C-Prüfsumme ungültig")
    epoch = struct.unpack_from("<I", packet, 10)[0]
    return TelemetryInput(
        event_id=uuid5(NAMESPACE_URL, f"{device_id}/{boot_id}/{sequence}"),
        boot_id=boot_id,
        sequence=sequence,
        measured_at=datetime.fromtimestamp(epoch, timezone.utc) if epoch else None,
        source="simulator",
        quality="simulated",
        metrics={
            "state": str(packet[3]),
            "floor": struct.unpack_from("b", packet, 14)[0],
            "target": packet[15],
            "door_pct": packet[17],
            "load_pct": packet[18],
            "fault": packet[19],
            "position_mm": struct.unpack_from("<H", packet, 20)[0],
            "speed_mm_s": struct.unpack_from("<h", packet, 22)[0],
            "trips": struct.unpack_from("<H", packet, 28)[0],
            "counter_bits": 16,
        },
    )
