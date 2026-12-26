"""Verify the complete prepared source release before installation or startup.

Copyright (c) 2026 Jörg Harzmann. No private registers are distributed.
"""
import argparse
import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re


def sha(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(data)
    return value.hexdigest()


class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.identities = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("name") == "elena-build":
            self.identities.append(json.loads(base64.b64decode(values["content"], validate=True)))


def native_record(path):
    data = Path(path).read_bytes()
    if data[:4] != b"\x7fELF":
        raise ValueError("Keine fertige Linux-Bibliothek")
    records = re.findall(rb'ELENA-ID/1:(\{[^\x00\r\n]{1,2048}?\}):END-ELENA-ID', data)
    if len(records) != 1:
        raise ValueError("Native Binäridentität fehlt oder ist mehrdeutig")
    return json.loads(records[0])


def verify(root):
    root = Path(root).resolve()
    manifest = json.loads((root / "release-manifest.json").read_text(encoding="utf-8"))
    record = manifest["identity"]
    if record.get("component") != "headless" or record.get("target") not in ("pi1-headless-source", "pi3b-central82"):
        raise ValueError("Falsches Releaseziel")
    required = {"elena-service-ap.service", "elena-service-ap.path", "app.py", "storage.py", "sniffer.py", "service_ap.py", "install.py", "build_native.py", "verify_release.py", "elena-simulator.service",
                "acquisition.py", "protocols/model.py", "protocols/modbus.py", "protocols/bacnet.py", "protocols/canopen.py", "setup_vcan.py", "elena-vcan.service",
                "native/bridge.cpp", "core/sim.h", "core/people.h", "core/people_types.h", "core/calendar.h",
                "web/index.html", "web/app.js", "web/style.css", "LICENSE", "INSTALLATION.md"}
    if not required.issubset(manifest["files"]):
        raise ValueError("Unvollständige Releaseeingaben")
    if record['target']=='pi3b-central82' and not {'voice/central.py','voice/central_core.py','voice/central_bridge.cpp','voice/central_web.py','voice/central_network.py','voice/elena-central.service','frontend/src/Central.jsx'}.issubset(manifest['files']):
        raise ValueError('Unvollstaendige Zentralenfunktionen')
    for name, expected in manifest["files"].items():
        p = PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or "\\" in name:
            raise ValueError("Unsicherer Artefaktpfad")
        path = root / name
        if any(part.is_symlink() for part in [path, *path.parents] if part != root.parent):
            raise ValueError("Symbolische Links sind in Releaseeingaben nicht erlaubt")
        if sha(path) != expected:
            raise ValueError("Dateiprüfsumme stimmt nicht: " + name)
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
              and not {"build", "__pycache__", ".pytest_cache"}.intersection(p.relative_to(root).parts)
              and p.name != "release-manifest.json"}
    if actual != set(manifest["files"]):
        raise ValueError("Unvollständiges oder erweitertes Releasepaket")
    index = Index()
    index.feed((root / "web/index.html").read_text(encoding="utf-8"))
    if index.identities != [record]:
        raise ValueError("HTML-Binäridentität passt nicht")
    js = (root / "web/app.js").read_bytes()
    matches = re.findall(rb'ELENA-ID/1:(\{[^\x00\r\n]{1,2048}?\}):END-ELENA-ID', js)
    if len(matches) != 1 or json.loads(matches[0]) != record:
        raise ValueError("JavaScript-Binäridentität passt nicht")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    value = verify(args.root)
    print("Release geprüft:", value["identity"]["build"], "·", len(value["files"]), "Dateien")
