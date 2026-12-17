"""Deterministic build identities and checks of finished firmware/PE/web artifacts."""
import base64
import hashlib
import json
import re
import struct
import tarfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

PREFIX = "ELENA-ID/1:"
SUFFIX = ":END-ELENA-ID"
RESOURCE_ID = 4242
SKIP = {".git", ".pio", ".venv", "node_modules", "__pycache__", "dist", "build", ".pytest_cache", ".ruff_cache"}
TEXT = {".py", ".h", ".c", ".cpp", ".ini", ".json", ".ts", ".tsx", ".mjs", ".js", ".html", ".css", ".txt", ".md", ".svg", ".csv", ".lock"}
COMMON = ["build_identity.json", "build_support/__init__.py", "build_support/binary_identity.py", "build_support/identity.mjs", "build_support/pe_identity.py"]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def digest_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source_inventory(root, component):
    root = Path(root)
    names = set(COMMON)
    directories = {"firmware": ["firmware/include", "firmware/src", "firmware/boards", "firmware/scripts", "simulator_rp2040/src", "simulator_rp2040/vendor", "simulator_rp2040/assets"],
                   "windows": ["pc", "simulator_rp2040/tools/windows_config", "simulator_rp2040/tools/windows_rtcsync", "simulator_rp2040/tools/windows_shared", "simulator_rp2040/assets"], "web": ["webzentrale/frontend/src", "webzentrale/frontend/public", "webzentrale/frontend/tools"],
                   "headless": ["simulator_headless"]}[component]
    explicit = {
        "firmware": ["firmware/platformio.ini", "firmware/partitions.csv", "tools/build_firmware_v11.py", "tools/provenance_gate.py", "tools/verify_build_artifacts.py", "simulator_rp2040/CMakeLists.txt", "simulator_rp2040/dependencies.lock.json", "simulator_rp2040/tools/build_pico2w.py", "simulator_rp2040/tools/build_branding.py"],
        "windows": ["tools/build_windows_v11.py", "tools/provenance_gate.py", "tools/verify_build_artifacts.py", "simulator_rp2040/tools/build_config.py", "simulator_rp2040/tools/build_rtcsync.py"],
        "web": ["webzentrale/frontend/index.html", "webzentrale/frontend/package.json", "webzentrale/frontend/package-lock.json",
                "webzentrale/frontend/tsconfig.json", "webzentrale/frontend/vite.config.ts"],
        "headless": ["tools/build_headless.py", "tools/provenance_gate.py", "tools/verify_build_artifacts.py",
                     "simulator_rp2040/src/sim.h", "simulator_rp2040/src/people.h", "simulator_rp2040/src/people_types.h",
                     "simulator_rp2040/src/calendar.h", "LICENSE", "COPYRIGHT.md"],
    }[component]
    names.update(explicit)
    for directory in directories:
        for path in (root / directory).rglob("*"):
            relative = path.relative_to(root)
            if any(part in SKIP for part in relative.parts) or path.name.startswith(".env"):
                continue
            if path.is_file() and path.suffix not in {".pyc", ".pyo", ".tsbuildinfo"}:
                if path.is_symlink():
                    raise ValueError("Build inputs must not be symbolic links: " + str(relative))
                names.add(relative.as_posix())
    inventory = []
    for name in sorted(names):
        data = (root / name).read_bytes()
        if Path(name).suffix in TEXT:
            data = data.replace(b"\r\n", b"\n")
        inventory.append({"path": name, "sha256": digest(data)})
    return inventory


def identity(root, component, target):
    config = json.loads((Path(root) / "build_identity.json").read_text(encoding="utf-8"))
    result = {"schema": 1, "origin": config["origin"], "component": component,
              "component_id": config["components"][component], "target": target,
              "source": digest(canonical(source_inventory(root, component)).encode())}
    result["build"] = digest(canonical(result).encode())
    return result


def wrapped(record):
    return PREFIX + canonical(record) + SUFFIX


def extract(data):
    pattern = re.escape(PREFIX.encode()) + rb"(\{[^\x00\r\n]{1,2048}?\})" + re.escape(SUFFIX.encode())
    return [json.loads(match.group(1)) for match in re.finditer(pattern, data)]


def require_record(actual, expected):
    if actual != expected:
        raise ValueError("Artifact identity does not match the current source, component or target")


def firmware_record(data):
    # ESP32 extended image header, flash segments, XOR checksum and appended SHA-256.
    if len(data) < 24 or data[0] != 0xE9 or not 1 <= data[1] <= 16:
        raise ValueError("Not an ESP32 application image")
    offset, checksum, segments = 24, 0xEF, []
    for _ in range(data[1]):
        if offset + 8 > len(data):
            raise ValueError("Truncated ESP segment header")
        address, size = struct.unpack_from("<II", data, offset)
        offset += 8
        if offset + size > len(data):
            raise ValueError("Truncated ESP segment")
        segment = data[offset:offset + size]
        for byte in segment:
            checksum ^= byte
        segments.append((address, segment))
        offset += size
    checksum_at = (offset // 16) * 16 + 15
    if checksum_at >= len(data) or data[checksum_at] != checksum:
        raise ValueError("ESP image checksum mismatch")
    if data[23] != 1 or len(data) < checksum_at + 33:
        raise ValueError("ESP image has no complete SHA-256 trailer")
    if hashlib.sha256(data[:checksum_at + 1]).digest() != data[checksum_at + 1:checksum_at + 33]:
        raise ValueError("ESP image SHA-256 mismatch")
    records = [record for _address, segment in segments for record in extract(segment)]
    if len(records) != 1:
        raise ValueError("Expected one identity inside the loaded ESP segments")
    return records[0]


def windows_record(path):
    import pefile
    with pefile.PE(str(path)) as pe:
        matches = []
        resources = getattr(pe, "DIRECTORY_ENTRY_RESOURCE", None)
        if resources is None:
            raise ValueError("PE executable has no resource directory")
        for kind in resources.entries:
            if kind.id != 10:
                continue
            for entry in kind.directory.entries:
                if entry.id == RESOURCE_ID:
                    for language in entry.directory.entries:
                        item = language.data.struct
                        matches.extend(extract(pe.get_data(item.OffsetToData, item.Size)))
        if len(matches) != 1:
            raise ValueError("Expected one ELENA identity in the PE RCDATA resource")
        return matches[0]


def pico_record(artifact):
    """Verify the final flash BIN and its SDK-generated RP2350 UF2 counterpart."""
    data = artifact.read_bytes()
    records = [r for r in extract(data) if r.get("component") == "firmware" and r.get("target") == "pico2_w"]
    if len(records) != 1:
        raise ValueError("Expected one retained Pico firmware identity in final BIN")
    uf2 = artifact.with_suffix(".uf2")
    raw = uf2.read_bytes()
    if not raw or len(raw) % 512:
        raise ValueError("Truncated Pico UF2")
    chunks = {};families = {}
    for at in range(0, len(raw), 512):
        block = raw[at:at+512]
        magic1, magic2, flags, address, size, number, total, family = struct.unpack_from("<8I", block)
        if (magic1, magic2, struct.unpack_from("<I", block, 508)[0]) != (0x0a324655, 0x9e5d5157, 0x0ab16f30):
            raise ValueError("Invalid UF2 block")
        if family not in {0xe48bff59, 0xe48bff57}:
            raise ValueError("Unexpected UF2 target family")
        declared, numbers = families.setdefault(family, (total, set()))
        if total != declared or number in numbers:
            raise ValueError("UF2 block count/order mismatch")
        numbers.add(number)
        if family == 0xe48bff59:
            if not flags & 0x2000 or size != 256 or address in chunks:
                raise ValueError("Invalid or duplicated RP2350 UF2 payload")
            chunks[address] = block[32:288]
    # SDK/picotool prepends one RP2350 boot-ROM workaround block in the
    # absolute family; it deliberately declares two blocks but emits only #0.
    if families.get(0xe48bff59, (0, set()))[1] != set(range(families.get(0xe48bff59, (0, set()))[0])):
        raise ValueError("Incomplete RP2350 UF2 family")
    if 0xe48bff57 in families and families[0xe48bff57] != (2, {0}):
        raise ValueError("Invalid SDK workaround UF2 block")
    loaded = b"".join(chunks.get(0x10000000+i*256, b"") for i in range((len(data)+255)//256))
    if len(chunks) != (len(data)+255)//256 or loaded[:len(data)] != data:
        raise ValueError("Final UF2 does not reconstruct the complete final BIN")
    return records[0], {artifact.name: digest(data), uf2.name: digest(raw)}


def file_inventory(directory, exclude=()):
    directory = Path(directory)
    result = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("Artifact trees must not contain symbolic links")
        if path.is_file():
            name = path.relative_to(directory).as_posix()
            if name not in exclude:
                result[name] = digest_file(path)
    return result


class WebIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.identities, self.scripts = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("name") == "elena-build":
            self.identities.append(json.loads(base64.b64decode(attrs["content"], validate=True)))
        if tag == "script" and attrs.get("type") == "module" and attrs.get("src"):
            self.scripts.append(attrs["src"])


def verify_web_files(files, expected):
    manifest = json.loads(files["build-identity.json"])
    require_record(manifest["identity"], expected)
    actual = {name: digest(data) for name, data in files.items() if name != "build-identity.json"}
    if actual != manifest["files"]:
        raise ValueError("Webbundle inventory/hash mismatch")
    index = WebIndex()
    index.feed(files["index.html"].decode("utf-8"))
    if index.identities != [expected] or not index.scripts:
        raise ValueError("Web index identity or entry script missing")
    entries = []
    for url in index.scripts:
        parsed = urlsplit(url)
        name = unquote(parsed.path).lstrip("/")
        if parsed.netloc or parsed.scheme or ".." in PurePosixPath(name).parts:
            raise ValueError("Web entry must be a local bundle file")
        if extract(files[name]) != [expected]:
            raise ValueError("Entry JavaScript has no matching retained build identity")
        entries.append(name)
    return {"identity": expected, "files": {**actual, "build-identity.json": digest(files["build-identity.json"])}, "entries": entries}


def verify(root, component, artifact, target=None):
    artifact = Path(artifact)
    if component == "headless":
        return verify_headless(root, artifact, target)
    target = target or {"windows": "windows-x64", "web": "web-production"}.get(component)
    if not target:
        raise ValueError("Firmware verification requires an explicit build target")
    expected = identity(root, component, target)
    if component == "firmware":
        if target == "pico2_w":
            actual, files = pico_record(artifact)
        else:
            actual, files = firmware_record(artifact.read_bytes()), {artifact.name: digest(artifact.read_bytes())}
        require_record(actual, expected)
        return {"identity": expected, "files": files}
    if component == "windows":
        require_record(windows_record(artifact), expected)
        files = {artifact.name: digest_file(artifact)} if target in {"pico-config-windows", "pico-rtcsync-windows"} else file_inventory(artifact.parent)
        return {"identity": expected, "files": files, "executable": artifact.name}
    files = {path.relative_to(artifact).as_posix(): path.read_bytes() for path in artifact.rglob("*") if path.is_file()}
    if any(path.is_symlink() for path in artifact.rglob("*")):
        raise ValueError("Web artifacts must not contain symbolic links")
    return verify_web_files(files, expected)


def verify_headless(root, artifact, target=None):
    """Verify the final prepared Linux source ZIP, including native build inputs and UI."""
    import importlib.util
    import tempfile
    import zipfile
    expected = identity(root, "headless", target or "pi1-headless-source")
    spec = importlib.util.spec_from_file_location("elena_headless_release_checker", Path(root) / "simulator_headless/verify_release.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    with tempfile.TemporaryDirectory(prefix="elena-headless-verify-") as temporary:
        folder = Path(temporary)
        with zipfile.ZipFile(artifact) as archive:
            names = set()
            total = 0
            for entry in archive.infolist():
                path = PurePosixPath(entry.filename)
                total += entry.file_size
                if (entry.is_dir() or path.is_absolute() or ".." in path.parts or "\\" in entry.filename
                        or entry.filename in names or (entry.external_attr >> 16) & 0o170000 == 0o120000
                        or total > 64 * 1024**2):
                    raise ValueError("Unsafe/oversized headless archive entry")
                names.add(entry.filename)
                destination = folder / entry.filename
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(archive.read(entry))
        manifest = checker.verify(folder)
        require_record(manifest["identity"], expected)
        # A self-consistent manifest must still contain the exact current sources.
        sources = {item["path"][len("simulator_headless/"):]: Path(root) / item["path"]
                   for item in source_inventory(root, "headless") if item["path"].startswith("simulator_headless/")}
        for name in ["sim.h", "people.h", "people_types.h", "calendar.h"]:
            sources["core/" + name] = Path(root) / "simulator_rp2040/src" / name
        # Headless maintains its own dependency notices as a canonical module input.
        for name in ["LICENSE", "COPYRIGHT.md"]:
            sources[name] = Path(root) / name
        if set(manifest["files"]) != set(sources) | {"web/index.html", "web/app.js", "web/style.css"}:
            raise ValueError("Headless release payload does not contain the complete canonical inputs")
        for name, path in sources.items():
            if (folder / name).read_bytes().replace(b"\r\n", b"\n") != path.read_bytes().replace(b"\r\n", b"\n"):
                raise ValueError("Headless packaged source differs from current input: " + name)
        files = file_inventory(folder)
        files["@archive"] = digest_file(artifact)
        return {"identity": expected, "files": files, "format": "linux-source-release"}


def verify_web_image(root, archive, image):
    # Read only /srv from the explicitly selected Docker-save image. Never extract paths.
    files = {}
    with tarfile.open(archive, "r:*") as outer:
        manifests = json.load(outer.extractfile("manifest.json"))
        selected = [item for item in manifests if image in item.get("RepoTags", [])]
        if len(selected) != 1:
            raise ValueError("Exactly one explicitly named web image must be in the archive")
        for layer in selected[0]["Layers"]:
            additions, removals, opaque = {}, [], []
            with tarfile.open(fileobj=outer.extractfile(layer), mode="r|*") as contents:
                for member in contents:
                    parts = PurePosixPath(member.name.removeprefix("./")).parts
                    if not parts or parts[0] != "srv":
                        continue
                    if ".." in parts or member.issym() or member.islnk():
                        raise ValueError("Unsafe web image artifact path")
                    name = "/".join(parts[1:])
                    if parts[-1] == ".wh..wh..opq":
                        opaque.append("/".join(parts[1:-1]))
                    elif parts[-1].startswith(".wh."):
                        removals.append("/".join([*parts[1:-1], parts[-1][4:]]))
                    elif member.isfile():
                        additions[name] = contents.extractfile(member).read()
            for parent in opaque:
                files = {key: value for key, value in files.items() if not (key.startswith(parent + "/") if parent else True)}
            for removed in removals:
                files = {key: value for key, value in files.items() if key != removed and not key.startswith(removed + "/")}
            files.update(additions)
    result = verify_web_files(files, identity(root, "web", "web-production"))
    result["image"] = image
    result["archive_sha256"] = digest_file(archive)
    return result
