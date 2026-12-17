"""Copyright (c) 2026 Jörg Harzmann. Stable acquisition clocks for new observations.

A stamp belongs to a received frame/read, never to serialization of its fields.
Wall-clock corrections must not rewrite a cached stamp; ages use monotonic time.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
import time


@dataclass(frozen=True)
class Stamp:
    monotonic_ns: int
    utc: str | None


def capture(valid=True):
    mono = time.monotonic_ns()
    return Stamp(mono, datetime.now(timezone.utc).isoformat() if valid else None)


def age_ms(stamp, now_ns):
    if stamp is None:
        return 4294967295
    # Exact nearest-even milliseconds, preserving the previous age convention
    # without converting a large monotonic clock to a float.
    elapsed = max(0, now_ns - stamp.monotonic_ns)
    whole, remainder = divmod(elapsed, 1_000_000)
    whole += remainder > 500_000 or (remainder == 500_000 and whole % 2 == 1)
    return min(4294967295, whole)
