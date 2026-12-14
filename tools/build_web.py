"""Build and verify the current webbundle without changing or restarting a server."""
import os
import subprocess
import sys
from pathlib import Path
from provenance_gate import require_provenance

ROOT = Path(__file__).absolute().parents[1]


def main():
    require_provenance(ROOT, "publish")
    frontend = ROOT / "webzentrale/frontend"
    output = Path(os.environ.get("ELENA_WEB_OUT", str(frontend / "dist"))).resolve()
    allowed = (output == (frontend / "dist").resolve()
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
