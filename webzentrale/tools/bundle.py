"""Create a portable release without private deployment material by default."""

import argparse
import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "runtime",
    "reports",
    "releases",
    "test-results",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--images",
        action="store_true",
        help="Include the three locally built application images",
    )
    parser.add_argument(
        "--with-private",
        action="store_true",
        help="Include private live configuration; transfer only via a secure channel",
    )
    parser.add_argument(
        "--firmware",
        action="store_true",
        help="Include firmware sources and three built factory images",
    )
    args = parser.parse_args()
    target = Path(args.output).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    inventory = {}

    def add(archive, path, name=None):
        name = name or path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        inventory[name] = hashlib.sha256(data).hexdigest()
        info = tarfile.TarInfo("elena-pilot/" + name)
        info.size = len(data)
        info.mode = 0o755 if name.endswith(".sh") else 0o644
        if args.with_private and name == ".env":
            info.mode = 0o600
        elif (
            args.with_private
            and name.startswith("runtime/")
            and not name.endswith(".crt")
        ):
            info.mode = 0o640
        archive.addfile(info, io.BytesIO(data))

    with tempfile.TemporaryDirectory(prefix="elena-release-") as temporary:
        images = Path(temporary) / "images.tar"
        if args.images:
            subprocess.run(
                [
                    "docker",
                    "save",
                    "-o",
                    str(images),
                    "elena-api:0.1.0",
                    "elena-asterisk:22.12.0",
                    "elena-web:0.1.0",
                ],
                check=True,
            )
        with tarfile.open(target, "w:gz", compresslevel=5) as archive:
            for directory, children, names in os.walk(ROOT):
                children[:] = sorted(
                    name
                    for name in children
                    if name not in SKIP and not name.endswith(".egg-info")
                )
                for name in sorted(names):
                    path = Path(directory) / name
                    if (
                        path.resolve() == target
                        or path.name.startswith(".env")
                        or path.suffix in {".db", ".pyc", ".tsbuildinfo"}
                    ):
                        continue
                    add(archive, path)
            add(archive, ROOT.parent / "LICENSE", "LICENSE")
            if args.firmware:
                firmware = ROOT.parent / "firmware"
                for directory in ("boards", "include", "src"):
                    for path in sorted((firmware / directory).rglob("*")):
                        if path.is_file():
                            add(
                                archive,
                                path,
                                "firmware-source/"
                                + path.relative_to(firmware).as_posix(),
                            )
                for name in ("platformio.ini", "partitions.csv"):
                    add(archive, firmware / name, "firmware-source/" + name)
                for name in ("zentrale_43b", "fahrkorb_132", "maschinenraum_132"):
                    add(
                        archive,
                        firmware / ".pio/build" / name / "firmware.factory.bin",
                        "firmware-images/" + name + ".factory.bin",
                    )
            if args.with_private:
                if not (ROOT / ".env").exists():
                    raise SystemExit("No private .env configured")
                add(archive, ROOT / ".env")
                for directory in ("certs", "asterisk", "keycloak", "operator-secrets"):
                    for path in sorted((ROOT / "runtime" / directory).rglob("*")):
                        if path.is_file():
                            add(archive, path)
                add(archive, ROOT / "runtime/turnserver.conf")
            if args.images:
                with images.open("rb") as handle:
                    inventory["images.tar"] = hashlib.file_digest(
                        handle, "sha256"
                    ).hexdigest()
                archive.add(images, arcname="elena-pilot/images.tar")
            manifest = json.dumps(
                {
                    "version": "0.1.0",
                    "contains_private_configuration": args.with_private,
                    "files": inventory,
                },
                indent=2,
            ).encode()
            info = tarfile.TarInfo("elena-pilot/SHA256SUMS.json")
            info.size = len(manifest)
            info.mode = 0o644
            archive.addfile(info, io.BytesIO(manifest))
    print(
        json.dumps(
            {
                "archive": str(target),
                "bytes": target.stat().st_size,
                "sha256": hashlib.file_digest(target.open("rb"), "sha256").hexdigest(),
                "private": args.with_private,
            }
        )
    )


if __name__ == "__main__":
    main()
