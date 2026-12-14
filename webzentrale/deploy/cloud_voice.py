"""Preprovision the 25 bounded private cloud relay endpoints. No secrets here."""
from pathlib import Path
import argparse


def configuration():
    result = ["; Generated ELENA Internet voice slots. Reachable only from the private API relay.\n"]
    for slot in range(1, 26):
        endpoint, port = f"internet{slot:02d}", 24000 + 2 * slot
        result.append(f"""[{endpoint}](elena-device)
aors={endpoint}
media_address=172.30.88.10
identify_by=ip
[{endpoint}]
type=aor
contact=sip:zentrale@172.30.88.20:{port}
[{endpoint}-identify]
type=identify
endpoint={endpoint}
match=172.30.88.20:{port}/32
""")
    return "\n".join(result)


def install(directory):
    path = Path(directory) / "runtime/asterisk/devices/internet.conf"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(configuration(), encoding="utf-8")
    path.chmod(0o644)  # No credentials; the unprivileged Asterisk process must read this include.
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--directory", default=str(Path(__file__).resolve().parents[1]))
    print(install(p.parse_args().directory))
