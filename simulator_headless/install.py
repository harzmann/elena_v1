#!/usr/bin/env python3
"""Apply a previously gated, checksum-verified source release on the target Pi.

Copyright (c) 2026 Jörg Harzmann. Configuration and outbox survive reinstalls.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import platform
import pwd
import shutil
import subprocess
import sys
import tempfile

from verify_release import verify, native_record, sha

HERE = Path(__file__).resolve().parent
TARGET = Path("/opt/elena-simulator")
DATA = Path("/var/lib/elena-simulator")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="Install verified release and enable service")
    args = parser.parse_args()
    record = verify(HERE)
    if not args.install:
        print("Paket gültig. Installation: sudo python3 install.py --install")
        return
    # Source-worktree invocation is never an alternate deployment route.
    source_root = HERE.parent
    if (source_root / "tools/provenance_gate.py").is_file():
        sys.path.insert(0, str(source_root / "tools"))
        from provenance_gate import require_provenance
        require_provenance(source_root, "deploy")
        raise SystemExit("Installation ausschließlich aus dem vorbereiteten Releasepaket.")
    if os.geteuid() != 0:
        raise SystemExit("Bitte mit sudo ausführen")
    if platform.system() != "Linux" or sys.version_info < (3, 9):
        raise SystemExit("Linux mit Python >= 3.9 erforderlich")
    if not Path("/run/systemd/system").is_dir():
        raise SystemExit("Dieses Installationsprogramm benötigt systemd")
    for command in ["g++", "systemctl", "useradd"]:
        if not shutil.which(command):
            raise SystemExit("Abhängigkeit fehlt: " + command + "; siehe INSTALLATION.md")
    if subprocess.run(["systemctl", "is-active", "--quiet", "elena-voice-lab.service"]).returncode == 0:
        raise SystemExit("Aktiver Sprach-Testdienst: zuerst im kontrollierten Leerlauf beenden; Update zurückgestellt")
    previous = TARGET.with_name("elena-simulator.previous")
    if TARGET.exists():
        if TARGET.is_symlink() or TARGET.resolve() != Path("/opt/elena-simulator"):
            raise SystemExit("Unsicheres Installationsziel")
        if previous.exists():
            raise SystemExit("Vorherige Installation liegt noch unter /opt/elena-simulator.previous. Bitte zuerst archivieren.")
    # Compile before stopping the installed service or modifying application state.
    with tempfile.TemporaryDirectory(prefix="elena-native-") as temporary:
        subprocess.run([sys.executable, str(HERE / "build_native.py"), "--output", temporary], check=True)
        library = Path(temporary) / "libelena_lifts.so"
        voice_library = Path(temporary) / "libelena_voice.so"
        if native_record(library) != record["identity"]:
            raise SystemExit("Fertige Bibliothek passt nicht zum Release")
        loaded = ctypes.CDLL(str(library))
        loaded.hs_identity.restype = ctypes.c_char_p
        if loaded.hs_identity().decode() != "ELENA-ID/1:" + json.dumps(record["identity"], sort_keys=True, separators=(",", ":")) + ":END-ELENA-ID":
            raise SystemExit("Geladene Bibliothek meldet eine andere Binäridentität")
        if native_record(voice_library) != record["identity"]:
            raise SystemExit("Sprachbibliothek passt nicht zum Release")
        loaded_voice = ctypes.CDLL(str(voice_library))
        loaded_voice.voice_identity.restype = ctypes.c_char_p
        if loaded_voice.voice_identity() != loaded.hs_identity():
            raise SystemExit("Geladene Sprachbibliothek meldet eine andere Identität")
        subprocess.run(["systemctl", "stop", "elena-simulator.service"], check=False)
        try:
            account = pwd.getpwnam("elena-simulator")
        except KeyError:
            subprocess.run(["useradd", "--system", "--home-dir", str(DATA), "--shell", "/usr/sbin/nologin", "elena-simulator"], check=True)
            account = pwd.getpwnam("elena-simulator")
        if TARGET.exists():
            # Dedicated application directory only; never move/delete user data.
            if TARGET.is_symlink() or TARGET.resolve() != Path("/opt/elena-simulator"):
                raise SystemExit("Unsicheres Installationsziel")
            TARGET.rename(previous)
        TARGET.mkdir(mode=0o755)
        for name in [*record["files"], "release-manifest.json"]:
            destination = TARGET / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE / name, destination)
            destination.chmod(0o644)
        (TARGET / "build").mkdir()
        shutil.copyfile(library, TARGET / "build/libelena_lifts.so")
        (TARGET / "build/libelena_lifts.so").chmod(0o644)
        shutil.copyfile(voice_library, TARGET / "build/libelena_voice.so")
        (TARGET / "build/libelena_voice.so").chmod(0o644)
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    DATA.chmod(0o700)
    os.chown(DATA, account.pw_uid, account.pw_gid)
    config = DATA / "config.json"
    if not config.exists():
        subprocess.run([sys.executable, str(TARGET / "app.py"), "--init-config"], check=True)
        os.chown(config, account.pw_uid, account.pw_gid)
    verify(TARGET)
    receipt = {"identity": record["identity"], "native_sha256": sha(TARGET / "build/libelena_lifts.so"),
               "voice_sha256": sha(TARGET / "build/libelena_voice.so"),
               "machine": platform.machine(), "python": platform.python_version()}
    (TARGET / "build/build-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    (TARGET / "build/build-receipt.json").chmod(0o644)
    shutil.copyfile(TARGET / "elena-simulator.service", "/etc/systemd/system/elena-simulator.service")
    shutil.copyfile(TARGET / "elena-vcan.service", "/etc/systemd/system/elena-vcan.service")
    for name in ["elena-service-ap.service","elena-service-ap.path"]:
        shutil.copyfile(TARGET/name,Path("/etc/systemd/system")/name)
    try:
        voice_account = pwd.getpwnam("elena-voice-lab")
    except KeyError:
        subprocess.run(["useradd", "--system", "--home-dir", "/var/lib/elena-voice-lab", "--shell", "/usr/sbin/nologin", "elena-voice-lab"], check=True)
        voice_account = pwd.getpwnam("elena-voice-lab")
    voice_data = Path("/var/lib/elena-voice-lab")
    voice_data.mkdir(mode=0o700, exist_ok=True); voice_data.chmod(0o700)
    os.chown(voice_data, voice_account.pw_uid, voice_account.pw_gid)
    shutil.copyfile(TARGET/"voice/elena-voice-lab.service", "/etc/systemd/system/elena-voice-lab.service")
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "enable", "--now", "elena-service-ap.path"], check=True)
    subprocess.run(["systemctl", "enable", "--now", "elena-simulator.service"], check=True)
    print("Installiert. Web: http://<IP-des-Pi>:8080 · Benutzer admin")
    print("ELENA-Zugänge und Uhrzeitstatus im Web prüfen. 16 Aufzüge sind vorbereitet.")


if __name__ == "__main__":
    main()
