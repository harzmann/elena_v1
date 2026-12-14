"""Read-only Debian 11/FLEETON preflight; run as root, supports Python 3.9.

Only the private inventory file is written. No services or packages are changed.
Database queries read schema metadata, never customer rows or credentials.
"""

import grp
import json
import os
import platform
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

APPS = (Path("/home/pi/dlt/www/dlc"), Path("/home/pi/dlt/www/dlc_cust"))


def command(*args):
    try:
        value = subprocess.run(
            args, capture_output=True, text=True, timeout=30, check=False
        )
        return {
            "ok": value.returncode == 0,
            "output": (value.stdout + value.stderr).strip()[:32768],
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "output": str(exc)[:500]}


def main():
    if os.geteuid() != 0:
        raise SystemExit("Run once in the existing root session")
    output = Path("/var/lib/elena-migration")
    if output.is_symlink() or (output.exists() and output.stat().st_uid != 0):
        raise SystemExit("Unexpected inventory directory owner")
    output.mkdir(mode=0o750, exist_ok=True)
    group = grp.getgrnam("elena").gr_gid
    os.chown(output, 0, group)
    output.chmod(0o750)
    disk = shutil.disk_usage("/")
    result = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),  # noqa: UP017 - Debian 11 uses Python 3.9
        "os_release": Path("/etc/os-release").read_text(),
        "kernel": platform.release(),
        "cpus": os.cpu_count(),
        "disk_free_bytes": disk.free,
        "memory": Path("/proc/meminfo").read_text(),
        "packages": command(
            "dpkg-query",
            "-W",
            "-f=${Package} ${Version}\n",
            "nginx",
            "mariadb-server",
            "python3",
            "python3-venv",
            "certbot",
            "openssl",
            "openssh-server",
        ),
        "services": command(
            "systemctl",
            "list-units",
            "--type=service",
            "--state=running",
            "--no-pager",
            "--plain",
        ),
        "dlc_unit": command(
            "systemctl",
            "show",
            "dlc",
            "-p",
            "WorkingDirectory",
            "-p",
            "User",
            "-p",
            "Group",
            "-p",
            "FragmentPath",
            "-p",
            "ExecStart",
        ),
        "listeners": command("ss", "-lntu"),
        "disk_usage": command(
            "du",
            "-sk",
            "/home/pi/dlt/www/dlc",
            "/home/pi/dlt/www/dlc_cust",
            "/var/www/crm",
            "/var/lib/mysql",
            "/etc/letsencrypt",
        ),
        "database_sizes": command(
            "mysql",
            "--protocol=socket",
            "--user=root",
            "--connect-timeout=5",
            "--batch",
            "--skip-column-names",
            "-e",
            "SELECT table_schema, COUNT(*), COALESCE(SUM(data_length+index_length),0) FROM information_schema.tables WHERE table_schema NOT IN ('information_schema','performance_schema','mysql','sys') GROUP BY table_schema",
        ),
        "database_engines": command(
            "mysql",
            "--protocol=socket",
            "--user=root",
            "--connect-timeout=5",
            "--batch",
            "--skip-column-names",
            "-e",
            "SELECT table_schema, COALESCE(engine,'VIEW'),COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN ('information_schema','performance_schema','mysql','sys') GROUP BY table_schema,engine",
        ),
        "restic": command("which", "restic"),
        "applications": {},
    }
    for app in APPS:
        result["applications"][str(app)] = {
            "packages": command(
                str(app / "dlcenv/bin/python"),
                "-m",
                "pip",
                "list",
                "--format=json",
                "--disable-pip-version-check",
            ),
            "ini_present": (app / "dlc.ini").exists(),
        }
    with tempfile.NamedTemporaryFile(
        "w", dir=output, delete=False, encoding="utf-8"
    ) as handle:
        temporary = Path(handle.name)
        json.dump(result, handle, indent=2)
    os.chown(temporary, 0, group)
    temporary.chmod(0o640)
    temporary.replace(output / "inventory.json")
    database_ok = result["database_sizes"]["ok"] and result["database_engines"]["ok"]
    print(
        json.dumps(
            {
                "inventory": str(output / "inventory.json"),
                "database_metadata_complete": database_ok,
                "services_changed": False,
            }
        )
    )
    raise SystemExit(0 if database_ok else 1)


if __name__ == "__main__":
    main()
