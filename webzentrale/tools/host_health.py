"""Small Linux host snapshot; no Docker socket is exposed to the web application."""

import argparse
import json
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    try:
        value = subprocess.run(
            args, cwd=ROOT, capture_output=True, text=True, timeout=15, check=False
        )
        return {
            "ok": value.returncode == 0,
            "output": (value.stdout + value.stderr).strip()[:32768],
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "output": str(exc)[:500]}


def cpu_sample():
    values = [
        int(value)
        for value in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]
    ]
    return sum(values), values[3] + values[4]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--quiet", action="store_true", help="Print only when warnings are present"
    )
    args = parser.parse_args()
    if not Path("/proc/meminfo").exists():
        raise SystemExit("Run this check on the Linux deployment host")
    directory = ROOT / "runtime/health"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "latest.json"
    previous = {}
    if target.exists():
        try:
            previous = json.loads(target.read_text())
        except (OSError, ValueError):
            pass
    at = datetime.now(UTC)
    before = cpu_sample()
    time.sleep(1)
    after = cpu_sample()
    total = max(1, after[0] - before[0])
    cpu = round(100 * (1 - (after[1] - before[1]) / total), 1)
    memory = {
        line.split(":")[0]: int(line.split()[1]) * 1024
        for line in Path("/proc/meminfo").read_text().splitlines()
    }
    disk = shutil.disk_usage(ROOT)
    backup = ROOT / "runtime/backup/last-success"
    backup_age = (
        round(time.time() - backup.stat().st_mtime) if backup.exists() else None
    )
    snapshot = {
        "measured_at": at.isoformat(),
        "cpu_busy_pct": cpu,
        "memory_total_bytes": memory["MemTotal"],
        "memory_available_bytes": memory["MemAvailable"],
        "swap_used_bytes": memory["SwapTotal"] - memory["SwapFree"],
        "disk_free_bytes": disk.free,
        "disk_total_bytes": disk.total,
        "disk_growth_bytes_since_previous": previous.get("disk_free_bytes", disk.free)
        - disk.free,
        "previous_measurement_at": previous.get("measured_at"),
        "backup_age_seconds": backup_age,
        "containers": command("docker", "compose", "ps", "-a", "--format", "json"),
        "container_usage": command(
            "docker", "stats", "--no-stream", "--format", "{{json .}}"
        ),
        "call_quality": command(
            "docker",
            "compose",
            "exec",
            "-T",
            "asterisk",
            "asterisk",
            "-rx",
            "pjsip show channelstats",
        ),
    }
    warnings = []
    if cpu >= 90:
        warnings.append(
            "Host CPU >=90% during one-second sample; inspect sustained load"
        )
    if memory["MemAvailable"] < 512 * 1024**2:
        warnings.append("Less than 512 MiB memory available")
    if disk.free < 9 * 1024**3:
        warnings.append("Disk reserve low; telemetry is deferred below 9 GiB")
    if backup_age is None or backup_age > 900:
        warnings.append("No successful external backup in the last 15 minutes")
    for name in ("containers", "container_usage", "call_quality"):
        if not snapshot[name]["ok"]:
            warnings.append(name + " unavailable")
    snapshot["warnings"] = warnings
    temporary = directory / "latest.tmp"
    temporary.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    temporary.replace(target)
    if warnings or not args.quiet:
        print(json.dumps(snapshot, indent=2))
    raise SystemExit(1 if warnings else 0)


if __name__ == "__main__":
    main()
