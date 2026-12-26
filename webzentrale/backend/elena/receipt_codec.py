"""Copyright (c) 2026 Jörg Harzmann. Exact block identity index; Bloom filters are never duplicate proofs."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import struct
import uuid
import zlib
from .archive_store import canonical

VERSION = b"ELENA-R1"
MAX_RECORDS = 1024
MAX_BYTES = 4 * 1024 * 1024
BLOOM_BYTES = 1024
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def micros(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        raise ValueError("Receipt time requires timezone")
    delta = value - EPOCH
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def instant(value):
    return (EPOCH + timedelta(microseconds=value)).isoformat()


def varint(value):
    if value < 0:
        raise ValueError("Negative unsigned receipt value")
    result = bytearray()
    while value > 127:
        result.append((value & 127) | 128)
        value >>= 7
    result.append(value)
    return result


def zigzag(value):
    return value * 2 if value >= 0 else -value * 2 - 1


def bits(key):
    value = hashlib.sha256(key).digest()
    return [int.from_bytes(value[i : i + 2], "little") % (BLOOM_BYTES * 8) for i in range(0, 8, 2)]


def bloom(keys):
    value = bytearray(BLOOM_BYTES)
    for key in keys:
        for bit in bits(key):
            value[bit // 8] |= 1 << (bit % 8)
    return bytes(value)


def maybe(value, key):
    return len(value) == BLOOM_BYTES and all(value[b // 8] & (1 << (b % 8)) for b in bits(key))


def find(keys, key):
    low, high = 0, len(keys) // 16
    while low < high:
        at = (low + high) // 2
        if keys[at * 16 : (at + 1) * 16] < key:
            low = at + 1
        else:
            high = at
    return low if keys[low * 16 : (low + 1) * 16] == key else None


def encode(rows):
    if not 1 <= len(rows) <= MAX_RECORDS:
        raise ValueError("Receipt block size exceeded")
    if len({(r["device_id"], r["boot_id"]) for r in rows}) != 1:
        raise ValueError("Receipt scope differs")
    rows = sorted(rows, key=lambda r: uuid.UUID(r["event_id"]).bytes)
    keys = [uuid.UUID(r["event_id"]).bytes for r in rows]
    if len(set(keys)) != len(keys) or len({r["sequence"] for r in rows}) != len(rows):
        raise ValueError("Duplicate identity inside receipt block")
    qualities = []
    body = bytearray()
    base = min(micros(r["received_at"]) for r in rows)
    for row in rows:
        quality = row["quality"]
        if quality not in qualities:
            qualities.append(quality)
        body.extend(varint(row["sequence"]))
        body.extend(bytes.fromhex(row["digest"]))
        body.extend(varint(qualities.index(quality)))
        body.extend(varint(zigzag(micros(row["received_at"]) - base)))
        body.extend(varint(zigzag(micros(row["effective_at"]) - base)))
    header = canonical({"version": 1, "count": len(rows), "base": base, "quality": qualities})
    payload = VERSION + zlib.compress(struct.pack("<I", len(header)) + header + body, 6)
    joined = b"".join(keys)
    return {
        "event_keys": joined,
        "keys_hash": sha(joined),
        "event_bloom": bloom(keys),
        "bloom_hash": hashlib.sha256(bloom(keys)).digest(),
        "data": payload,
        "data_hash": sha(payload),
    }


def decode(keys, payload, keys_hash, data_hash):
    if sha(keys) != keys_hash or sha(payload) != data_hash:
        raise ValueError("Receipt checksum differs")
    if not payload.startswith(VERSION) or len(payload) > MAX_BYTES:
        raise ValueError("Unknown receipt format")
    decoder = zlib.decompressobj()
    try:
        raw = decoder.decompress(payload[len(VERSION) :], MAX_BYTES + 1)
    except zlib.error as exc:
        raise ValueError("Invalid receipt compression") from exc
    if len(raw) > MAX_BYTES or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("Oversized receipt block")
    if len(raw) < 4:
        raise ValueError("Truncated receipt block")
    size = struct.unpack("<I", raw[:4])[0]
    header = json.loads(raw[4 : 4 + size])
    n = header["count"]
    offset = 4 + size
    if header["version"] != 1 or not 1 <= n <= MAX_RECORDS or len(keys) != 16 * n:
        raise ValueError("Receipt manifest differs")
    if any(keys[i - 16 : i] >= keys[i : i + 16] for i in range(16, len(keys), 16)):
        raise ValueError("Receipt keys are not strictly sorted")

    def integer():
        nonlocal offset
        value = 0
        for shift in range(0, 70, 7):
            if offset >= len(raw):
                raise ValueError("Truncated receipt integer")
            byte = raw[offset]
            offset += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value
        raise ValueError("Oversized receipt integer")

    def signed():
        value = integer()
        return value // 2 if value % 2 == 0 else -(value // 2) - 1

    result = []
    try:
        for i in range(n):
            seq = integer()
            value = raw[offset : offset + 32]
            offset += 32
            if len(value) != 32:
                raise ValueError("Truncated receipt fingerprint")
            quality = header["quality"][integer()]
            result.append(
                {
                    "sequence": seq,
                    "event_id": str(uuid.UUID(bytes=keys[i * 16 : (i + 1) * 16])),
                    "digest": value.hex(),
                    "quality": quality,
                    "received_at": instant(header["base"] + signed()),
                    "effective_at": instant(header["base"] + signed()),
                }
            )
    except (IndexError, TypeError, KeyError, OverflowError) as exc:
        raise ValueError("Invalid receipt content") from exc
    if offset != len(raw):
        raise ValueError("Trailing receipt bytes")
    return result
