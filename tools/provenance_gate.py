"""Local mandatory preflight for ELENA publication and deployment tools."""
import json
import subprocess
import sys
from pathlib import Path


def require_provenance(root, mode):
    configuration = Path.home() / ".codex/private/elena-provenance/current.json"
    if not configuration.is_file():
        raise SystemExit("ELENA provenance gate: private configuration missing; action stopped.")
    private = Path(json.loads(configuration.read_text(encoding="utf-8"))["directory"])
    guard = private / "guard.py"
    if not guard.is_file():
        raise SystemExit("ELENA provenance gate: private checker missing; action stopped.")
    subprocess.run([sys.executable, str(guard), "--root", str(root), "--mode", mode], check=True)


def require_artifact(root, kind, artifact, *, target=None, image=None, phase="build"):
    configuration = Path.home() / ".codex/private/elena-provenance/current.json"
    private = Path(json.loads(configuration.read_text(encoding="utf-8"))["directory"])
    command = [sys.executable, str(private / "artifact_guard.py"), "--root", str(root),
               "--kind", kind, "--artifact", str(artifact), "--phase", phase]
    if target:
        command += ["--target", target]
    if image:
        command += ["--image", image]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        raise subprocess.CalledProcessError(result.returncode, command, result.stdout, result.stderr)
    print(result.stdout, end="")
    event = json.loads(result.stdout)["private_event"]
    return json.loads((private / "events" / event / "event.json").read_text(encoding="utf-8"))["artifact"]


def verify_published_web(root, base_url, artifact):
    """Match every served web file against the locally verified Docker artifact."""
    import hashlib
    import urllib.parse
    import urllib.request
    from pathlib import PurePosixPath
    sys.path.insert(0, str(root))
    from build_support.binary_identity import identity
    if artifact["identity"] != identity(root, "web", "web-production"):
        raise RuntimeError("Published web check has no current local artifact identity")
    for name, expected in artifact["files"].items():
        if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
            raise RuntimeError("Unsafe public artifact path")
        url = base_url.rstrip("/") + "/" + urllib.parse.quote(name, safe="/")
        with urllib.request.urlopen(url, timeout=15) as response:
            actual = hashlib.file_digest(response, "sha256").hexdigest()
        if actual != expected:
            raise RuntimeError("Published web artifact mismatch: " + name)
