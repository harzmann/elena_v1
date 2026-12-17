"""Prepare and privately verify the Raspberry Pi 1 headless source release.

Copyright (c) 2026 Jörg Harzmann. Publication/deployment gates precede release output.
No prebuilt ARMv7 executable is distributed for an ARMv6 Raspberry Pi.
"""
import base64
import json
import os
import re
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
import zipfile

from provenance_gate import require_provenance, require_artifact

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_support.binary_identity import TEXT, canonical, digest_file, file_inventory, identity


def main():
    require_provenance(ROOT, "publish")
    require_provenance(ROOT, "deploy")
    record = identity(ROOT, "headless", "pi1-headless-source")
    frontend = ROOT / "simulator_headless/frontend"
    runtime = Path(os.environ.get("ELENA_HEADLESS_UI_RUNTIME", str(frontend))).resolve()
    if runtime != frontend.resolve():
        allowed = (Path.home() / ".codex/tmp/elena-headless-ui/frontend").resolve()
        if runtime != allowed:
            raise SystemExit("UI runtime must be the canonical frontend or the managed local directory")
        for path in frontend.rglob("*"):
            if not path.is_file() or {"node_modules", "dist"}.intersection(path.relative_to(frontend).parts):
                continue
            data = path.read_bytes().replace(b"\r\n", b"\n")
            actual = (runtime / path.relative_to(frontend)).read_bytes().replace(b"\r\n", b"\n")
            if data != actual:
                raise SystemExit("Local UI input differs from canonical source: " + str(path.relative_to(frontend)))
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    version = json.loads((frontend / "package.json").read_text(encoding="utf-8"))["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Invalid headless release version")
    destination = output / ("Aufzugssimulator_RPi1_Headless_16_V" + version.replace(".", "_") + ".zip")
    with tempfile.TemporaryDirectory(prefix="elena-headless-package-") as temporary:
        folder = Path(temporary)
        subprocess.run([os.environ.get("ELENA_HEADLESS_NODE", "node"), str(runtime / "node_modules/vite/bin/vite.js"),
                        "build", "--outDir", str(folder / "web"), "--emptyOutDir"], cwd=runtime, check=True)
        source = ROOT / "simulator_headless"
        for path in source.rglob("*"):
            if {"build", "__pycache__", ".pytest_cache", "node_modules", "dist"}.intersection(path.relative_to(source).parts) or not path.is_file():
                continue
            if path.is_symlink():
                raise ValueError("Symbolic build input")
            target = folder / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            data = path.read_bytes()
            if path.suffix in TEXT:
                data = data.replace(b"\r\n", b"\n")
            target.write_bytes(data)
        for name in ["sim.h", "people.h", "people_types.h", "calendar.h"]:
            target = folder / "core" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / "simulator_rp2040/src" / name).read_bytes().replace(b"\r\n", b"\n"))
        for name in ["LICENSE", "COPYRIGHT.md"]:
            shutil.copyfile(ROOT / name, folder / name)
        html = folder / "web/index.html"
        meta = '<meta name="elena-build" content="' + base64.b64encode(canonical(record).encode()).decode() + '">'
        html.write_text(html.read_text(encoding="utf-8").replace("<title>", meta + "<title>", 1), encoding="utf-8")
        js = folder / "web/app.js"
        js.write_text(js.read_text(encoding="utf-8") + "\n// ELENA-ID/1:" + canonical(record) + ":END-ELENA-ID\n", encoding="utf-8")
        manifest = {"schema": 1, "identity": record, "files": file_inventory(folder)}
        (folder / "release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        pending = output / (destination.name + ".pending")
        with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(folder).as_posix())
        # Inspect the complete final archive, not a build intermediate.
        require_artifact(ROOT, "headless", pending, target="pi1-headless-source", phase="build")
        require_artifact(ROOT, "headless", pending, target="pi1-headless-source", phase="deploy")
        pending.replace(destination)
        (output / (destination.name + ".sha256")).write_text(digest_file(destination) + "  " + destination.name + "\n", encoding="ascii")
    print(destination)


if __name__ == "__main__":
    main()
