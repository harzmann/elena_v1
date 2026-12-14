"""One-time server preparation for portal-managed SIP accounts. No credentials printed."""

import argparse
import base64
import os
import secrets
from pathlib import Path


def install(directory, public_ip):
    import ipaddress

    ipaddress.IPv4Address(public_ip)
    root = Path(directory)
    envfile = root / ".env"
    lines = envfile.read_text().splitlines()
    env = dict(
        x.split("=", 1) for x in lines if x and not x.startswith("#") and "=" in x
    )
    for key, value in {
        "SIP_SECRET_KEY": base64.urlsafe_b64encode(os.urandom(32)).decode(),
        "SIP_AMI_PASSWORD": secrets.token_urlsafe(36),
    }.items():
        if not env.get(key):
            env[key] = value
            lines.append(key + "=" + value)
    envfile.write_text("\n".join(lines) + "\n")
    os.chmod(envfile, 0o600)
    conf = root / "runtime/asterisk"
    portal = conf / "portal"
    portal.mkdir(mode=0o770, exist_ok=True)
    if os.name == "posix":
        os.chown(portal, -1, conf.stat().st_gid)
    os.chmod(portal, 0o770)
    (portal / "empty.conf").write_text("; Managed by ELENA SIP administration.\n")
    os.chmod(portal / "empty.conf", 0o640)
    pjsip = conf / "pjsip.conf"
    text = pjsip.read_text().replace(
        "endpoint_identifier_order=ip,username",
        "endpoint_identifier_order=line,ip,username",
    )
    if "#tryinclude portal/*.conf" not in text:
        text += "\n#tryinclude portal/*.conf\n"
    pjsip.write_text(text)
    extensions = conf / "extensions.conf"
    text = extensions.read_text()
    if "[from-portal-service]" not in text:
        text += "\n[from-portal-service]\nexten => _.,1,Stasis(elena,service,${EXTEN})\nsame => n,Hangup()\n"
    extensions.write_text(text)
    manager = conf / "manager.conf"
    if manager.exists() and "[elena-status]" not in manager.read_text():
        raise RuntimeError(
            "Existing AMI configuration requires an explicit merge; left untouched"
        )
    manager.write_text(
        "[general]\nenabled=yes\nwebenabled=no\nport=5038\nbindaddr=0.0.0.0\n"
        "displayconnects=no\nauthtimeout=5\nauthlimit=5\n[elena-status]\nsecret="
        + env["SIP_AMI_PASSWORD"]
        + "\ndeny=0.0.0.0/0.0.0.0\npermit=172.30.88.20/255.255.255.255\nread=none\nwrite=reporting\n"
    )
    if os.name == "posix":
        os.chown(manager, -1, conf.stat().st_gid)
    os.chmod(manager, 0o640)
    return {
        "directory": str(portal),
        "public_ip": public_ip,
        "ports": "15060-15084 UDP/TCP",
        "ami": "private network only",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--directory", required=True)
    p.add_argument("--public-ip", required=True)
    args = p.parse_args()
    print(install(args.directory, args.public_ip))
