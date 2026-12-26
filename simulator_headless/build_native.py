"""Build the small C++ plant library on the target Pi (no pip dependencies)."""
import argparse
import json
import os
import platform
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def build(output, development=False):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = HERE / "release-manifest.json"
    if manifest.exists():
        from verify_release import verify
        record = verify(HERE)["identity"]
    elif development:
        record = {"component": "headless", "target": "development", "build": "unreleased"}
    else:
        raise SystemExit("Release manifest missing. Use --development only for local tests.")
    marker = "ELENA-ID/1:" + json.dumps(record, sort_keys=True, separators=(",", ":")) + ":END-ELENA-ID"
    (output / "native_identity.h").write_text("#define ELENA_NATIVE_IDENTITY " + json.dumps(marker) + "\n")
    core = HERE / "core"
    if not core.exists():
        core = HERE.parent / "simulator_rp2040/src"
    destination = output / "libelena_lifts.so"
    command = [os.environ.get("CXX", "g++"), "-std=c++17", "-O2", "-fPIC", "-shared", "-fno-exceptions", "-fno-rtti",
               "-I" + str(core), "-I" + str(output), str(HERE / "native/bridge.cpp"), "-o", str(destination), "-lm"]
    if os.environ.get('ELENA_ARM_TARGET') == 'pi3':
        command[1:1] = ['-marm', '-march=armv7-a', '-mfpu=neon-vfpv4', '-mfloat-abi=hard']
    elif platform.machine() == "armv6l":
        command[1:1] = ["-marm", "-march=armv6", "-mfpu=vfp", "-mfloat-abi=hard"]
    subprocess.run(command, check=True)
    # Copyright (c) 2026 Joerg Harzmann. Keep source-package installs and images equivalent.
    voice = HERE / "voice/bridge.cpp"
    if voice.is_file():
        voice_command = [str(voice) if value == str(HERE / "native/bridge.cpp") else
                         str(output / "libelena_voice.so") if value == str(destination) else value for value in command]
        subprocess.run(voice_command, check=True)
    # Copyright (c) 2026 Joerg Harzmann. Central remains a distinct native module.
    central = HERE / 'voice/central_bridge.cpp'
    if central.is_file():
        central_command = [str(central) if value == str(HERE / 'native/bridge.cpp') else
                           str(output / 'libelena_central.so') if value == str(destination) else value for value in command]
        subprocess.run(central_command, check=True)
    if platform.machine() == "armv6l":
        attributes = subprocess.check_output(["readelf", "-A", str(destination)], text=True)
        if "Tag_CPU_arch: v7" in attributes or "Tag_CPU_arch: v8" in attributes:
            raise SystemExit("ARMv7/ARMv8-Laufzeit in ARMv6-Build erkannt; Raspberry Pi OS 32-bit verwenden")
        if voice.is_file():
            attributes = subprocess.check_output(["readelf", "-A", str(output / "libelena_voice.so")], text=True)
            if "Tag_CPU_arch: v7" in attributes or "Tag_CPU_arch: v8" in attributes:
                raise SystemExit("Sprachbibliothek ist nicht ARMv6-kompatibel")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "build")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    print(build(args.output, args.development))
