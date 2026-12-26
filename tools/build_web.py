"""Build and verify the current webbundle without changing or restarting a server."""
import os
import hashlib
import subprocess
import sys
from pathlib import Path
from provenance_gate import require_provenance

ROOT = Path(__file__).absolute().parents[1]


def build_frontend():
    frontend = ROOT / "webzentrale/frontend"
    runtime = Path(os.environ.get("ELENA_WEB_RUNTIME", str(frontend))).absolute()
    if runtime == frontend:
        return frontend
    allowed = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ELENA-Webzentrale/frontend"
    if runtime.resolve() != allowed.resolve():
        raise SystemExit("Web runtime must be the managed local ELENA frontend directory.")
    # A local dependency installation avoids Vite's Windows UNC resolver limitation.
    # Every actual build input must still match the canonical source tree exactly.
    sys.path.insert(0, str(ROOT))
    from build_support.binary_identity import source_inventory, TEXT, SKIP
    prefix = "webzentrale/frontend/"
    expected = {item["path"][len(prefix):]: item["sha256"] for item in source_inventory(ROOT, "web")
                if item["path"].startswith(prefix)}
    for name, digest in expected.items():
        data = (runtime / name).read_bytes()
        if Path(name).suffix in TEXT:
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit("Local web build input differs from canonical source: " + name)
    actual = {p.relative_to(runtime).as_posix() for folder in ["src", "public", "tools"]
              for p in (runtime / folder).rglob("*") if p.is_file()
              and not any(part in SKIP for part in p.relative_to(runtime).parts)
              and p.suffix not in {".pyc", ".pyo", ".tsbuildinfo"}}
    if actual != {name for name in expected if name.startswith(("src/", "public/", "tools/"))}:
        raise SystemExit("Local web runtime contains unexpected or missing build inputs.")
    return runtime


def main():
    require_provenance(ROOT, "publish")
    frontend = build_frontend()
    output = Path(os.environ.get("ELENA_WEB_OUT", str(ROOT / "webzentrale/frontend/dist"))).resolve()
    allowed = (output == (ROOT / "webzentrale/frontend/dist").resolve()
               or (output.name in {"web", "dist"}
                   and any(output.is_relative_to(base.resolve()) and output != base.resolve()
                           for base in [ROOT / "output", Path.home() / ".codex/tmp"])))
    if not allowed:
        raise SystemExit("Web output must be a dedicated web/dist directory below project output/ or .codex/tmp, or frontend/dist.")
    environment = dict(os.environ, ELENA_SOURCE_ROOT=str(ROOT), ELENA_BUILD_PYTHON=sys.executable, ELENA_PROVENANCE_REQUIRED="1")
    subprocess.run(["node", str(frontend / "node_modules/typescript/bin/tsc"), "--noEmit", "--incremental", "false"], cwd=frontend, env=environment, check=True)
    command = ["node", str(frontend / "node_modules/vite/bin/vite.js"), "build", "--outDir", str(output), "--emptyOutDir"]
    subprocess.run(command, cwd=frontend, env=environment, check=True)


if __name__ == "__main__":
    main()
