"""Copyright (c) 2026 Joerg Harzmann. Official identity-checked SIP reference test build; no flashing."""
import argparse
import atexit
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def build(root, out, local):
    if os.environ.get("ELENA_BUILD_ENTRY") != "1":
        raise RuntimeError("Use tools/build_firmware_v11.py --target fahrkorb_s3_synthetic104")
    sys.path[:0] = [str(root), str(root / "tools")]
    from provenance_gate import require_provenance, require_artifact
    from build_support.binary_identity import source_inventory, identity, wrapped
    require_provenance(root, "publish")
    inventory = source_inventory(root, "firmware")
    record = identity(root, "firmware", "fahrkorb_s3_synthetic104")
    # Each invocation owns a new directory; never let two Ninja jobs share it.
    stage = local / ("synthetic104-" + record["build"][:12] + "-" + str(time.time_ns()))
    stage.mkdir(parents=True, exist_ok=False)
    snapshot = stage / "source"
    for item in inventory:
        dest = snapshot / item["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / item["path"], dest)
    if source_inventory(snapshot, "firmware") != inventory:
        raise RuntimeError("Reference source staging mismatch")
    helper = snapshot / "firmware/scripts/voip_synthetic104"
    spec = importlib.util.spec_from_file_location("synthetic104_prepare", helper / "prepare.py")
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    cache = Path(os.environ.get("ELENA_SIP102_CACHE", str(Path.home() / ".codex/tmp/elena-sip102-reference")))
    env = dict(os.environ, **json.loads((cache / "build-env-paths.json").read_text(encoding="utf-8")))
    env['CMAKE_BUILD_PARALLEL_LEVEL']='2'
    env.update(IDF_TARGET="esp32s3", PYTHONUTF8="1", IDF_COMPONENT_CHECK_NEW_VERSION="0")
    core = Path(env["IDF_PATH"]).parent
    env["PATH"] = os.pathsep.join([str(Path(env["IDF_PYTHON_ENV_PATH"]) / "Scripts"),
        str(core / "tool-cmake/bin"), str(core / "tool-ninja"),
        str(core / "toolchain-xtensa-esp-elf/bin"), env["PATH"]])
    pins = json.loads((helper / "dependency-pins.json").read_text(encoding="utf-8"))
    env["IDF_COMPONENT_CONSTRAINTS"] = ";".join(name + "==" + p["version"] for name, p in pins.items())
    work = stage / "reference"
    project = prepare.prepare(cache, work, env)
    reusable = os.environ.get("ELENA_SYNTH104_WORK")
    if reusable:
        candidate = Path(reusable).resolve()
        if (not candidate.is_relative_to(cache.resolve()) or
                not any((candidate / marker).is_file() for marker in ("NOT_FOR_DEPLOY.txt", "REFERENCE_TEST_ONLY.txt")) or
                not (candidate / "preparation.json").is_file()):
            raise RuntimeError("Reusable work must be an owned compile-only project in the reference cache")
        # Reuse only SDK build objects. Replace and verify every application/vendor
        # input from a fresh canonical preparation; never trust an old image.
        lockfile = candidate / "official-build.lock"
        with lockfile.open("x", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        owner = str(os.getpid())
        def release_owned_lock():
            try:
                if lockfile.is_file() and lockfile.read_text(encoding="utf-8") == owner:
                    lockfile.unlink()
            except OSError:
                print("SYNTHETIC104_LOCK_RELEASE_FAILED", file=sys.stderr)
        atexit.register(release_owned_lock)
        old_project = candidate / "project"
        old_identity = old_project / "main/elena_identity102.c"
        if old_identity.exists():
            if not old_identity.read_text(encoding="utf-8").startswith(
                    '/* Copyright (c) 2026 Joerg Harzmann. Read-only build identity. */'):
                raise RuntimeError("Unexpected previous identity source")
            old_identity.unlink()
        expected = json.loads((work / "preparation.json").read_text(encoding="utf-8"))["files"]
        for directory in (old_project / "main", old_project / "components", old_project / "boards"):
            for path in directory.rglob("*"):
                if (path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
                        and path.relative_to(old_project).as_posix() not in expected):
                    raise RuntimeError("Unexpected source in reusable reference project: " + str(path))
        for relative, wanted in expected.items():
            src = project / relative
            dest = old_project / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            if relative == "sdkconfig" and dest.exists() and prepare.config_values(dest) == prepare.config_values(src):
                continue  # Preserve only an exactly matching complete parameter set.
            if not dest.exists() or prepare.sha(dest) != wanted:
                shutil.copy2(src, dest)
            if prepare.sha(dest) != wanted:
                raise RuntimeError("Reusable project source staging mismatch: " + relative)
        config = old_project / "sdkconfig"
        if config.exists() and not (helper / "sdkconfig.lock").is_file():
            # A previous disabled board feature must not override fresh defaults.
            config.rename(old_project / ("sdkconfig.before-official-" + str(time.time_ns())))
        shutil.copy2(work / "preparation.json", candidate / "official-preparation.json")
        project, work = old_project, candidate
    (work / "NOT_FOR_DEPLOY.txt").unlink(missing_ok=True)
    (work / "REFERENCE_TEST_ONLY.txt").write_text(
        "Identified reference-test build. Not a complete ELENA emergency station: "
        "Synthetic network test only: no microphone, speaker, AEC or physical alarm input; never use as an emergency intercom.\n", encoding="utf-8")
    (project / "main/elena_identity102.c").write_text(
        '/* Copyright (c) 2026 Joerg Harzmann. Read-only build identity. */\n'
        '#include "sdkconfig.h"\n#if !CONFIG_IDF_TARGET_ESP32S3\n#error ESP32_S3_REQUIRED\n#endif\n'
        '__attribute__((used)) const char elena_build_identity[] = ' + json.dumps(wrapped(record)) + ';\n', encoding="utf-8")
    with (project / "main/CMakeLists.txt").open("a", encoding="utf-8") as f:
        trust = ' "-Wl,--undefined=_binary_reference_ca_pem_start"' if (helper / "reference_ca.pem").is_file() else ''
        f.write('\ntarget_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--undefined=elena_build_identity"' + trust + ')\n')
    with (work / "compile.log").open("w", encoding="utf-8") as log:
        result = subprocess.run([str(Path(env["IDF_PYTHON_ENV_PATH"]) / "Scripts/python.exe"),
            str(Path(env["IDF_PATH"]) / "tools/idf.py"), "-B", str(work / "build"),
            "-D", "CMAKE_NINJA_FORCE_RESPONSE_FILE=ON", "build"],
            env=env, cwd=project, stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0))
    if result.returncode:
        print((work / "compile.log").read_text(encoding="utf-8", errors="replace")[-9000:])
        raise RuntimeError("Reference build failed: " + str(work / "compile.log"))
    import yaml
    lock = yaml.safe_load((project / "dependencies.lock").read_text(encoding="utf-8"))
    actual = {name: {"version": p["version"], "component_hash": p["component_hash"]}
              for name, p in lock["dependencies"].items() if p.get("source", {}).get("type") == "service"}
    if actual != pins:
        raise RuntimeError("Reference dependency lock differs from pinned versions/hashes")
    for name, p in pins.items():
        installed = project / "managed_components" / name.replace("/", "__")
        if (installed / ".component_hash").read_text().strip() != p["component_hash"]:
            raise RuntimeError("Installed reference component mismatch: " + name)
    if source_inventory(root, "firmware") != inventory or source_inventory(snapshot, "firmware") != inventory:
        raise RuntimeError("Canonical or staged sources changed while building")
    config = (project / "sdkconfig").read_text(encoding="utf-8")
    if prepare.config_values(project / "sdkconfig") != prepare.config_values(helper / "sdkconfig.lock"):
        raise RuntimeError("Resolved SDK configuration differs from the complete pinned parameter set")
    for setting in ("CONFIG_IDF_TARGET_ESP32S3=y", "CONFIG_ESPTOOLPY_FLASHSIZE_4MB=y",
                    "CONFIG_SPIRAM=y", "CONFIG_SPIRAM_MODE_QUAD=y", "CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y",
                    "CONFIG_MBEDTLS_CERTIFICATE_BUNDLE=y", "CONFIG_SIP_EXAMPLE_TRANSPORT_TLS=y"):
        if setting not in config.splitlines():
            raise RuntimeError("Required reference configuration missing: " + setting)
    dest = out / "firmware/fahrkorb_s3_synthetic104"
    dest.mkdir(parents=True, exist_ok=True)
    images = {"bootloader.bin": work / "build/bootloader/bootloader.bin",
              "partitions.bin": work / "build/partition_table/partition-table.bin",
              "firmware.bin": work / "build/sip_cli.bin"}
    for name, src in images.items():
        shutil.copy2(src, dest / name)
    require_artifact(root, "firmware", dest / "firmware.bin", target="fahrkorb_s3_synthetic104")
    if (dest / "firmware.bin").read_bytes()[3] >> 4 != 2:
        raise RuntimeError("Reference firmware flash header is not4MB")
    receipt = {"identity": record, "files": {name: prepare.sha(dest / name) for name in images},
               "offsets": {"bootloader.bin": 0, "partitions.bin": 32768, "firmware.bin": 65536},
               "dependencies": pins, "reference_only": True, "p100_integrated": True, "aec_integrated": False, "synthetic_only": True, "audio_hardware": False, "operational_acceptance": False,
               "build_directory": str(work)}
    (dest / "Build_Verification.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    shutil.copy2(work / "REFERENCE_TEST_ONLY.txt", dest / "REFERENCE_TEST_ONLY.txt")
    for component in [project / "components/esp_board_manager", project / "components/esp_sip_service",
                      *[project / "managed_components" / name.replace("/", "__") for name in pins]]:
        for source in component.iterdir():
            if source.is_file() and source.name.upper().startswith(("LICENSE", "NOTICE", "COPYING")):
                notice = dest / "licenses" / component.name / source.name
                notice.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, notice)
    print("SIP102_IDENTIFIED_TEST_BUILD", record["build"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--local", type=Path, required=True)
    a = p.parse_args()
    build(a.root.resolve(), a.output.resolve(), a.local.resolve())
