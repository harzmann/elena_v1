"""Generate private deployment material locally; never prints secrets."""

import argparse
import ipaddress
import json
import os
import re
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

ROOT = Path(__file__).resolve().parents[1]


def write(path, content, private=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    if os.name != "nt":
        path.chmod(0o640 if private else 0o644)


def key_bytes(key):
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


def certificate(
    runtime, name, common_name, ca=None, ca_key=None, server=False, domain=None
):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    at = datetime.now(UTC)
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca.subject if ca else subject)
    )
    builder = builder.public_key(key.public_key()).serial_number(
        x509.random_serial_number()
    )
    builder = builder.not_valid_before(at - timedelta(minutes=5)).not_valid_after(
        at + timedelta(days=365 if ca else 3650)
    )
    builder = builder.add_extension(
        x509.BasicConstraints(ca=not bool(ca), path_length=0 if not ca else None),
        critical=True,
    )
    if ca:
        builder = builder.add_extension(
            x509.ExtendedKeyUsage(
                [
                    ExtendedKeyUsageOID.SERVER_AUTH
                    if server
                    else ExtendedKeyUsageOID.CLIENT_AUTH
                ]
            ),
            critical=False,
        )
        if domain:
            builder = builder.add_extension(
                x509.SubjectAlternativeName(
                    [x509.DNSName(domain), x509.DNSName("mosquitto")]
                ),
                critical=False,
            )
    cert = builder.sign(ca_key or key, hashes.SHA256())
    directory = runtime / ("pki" if not ca else "certs")
    write(directory / (name + ".key"), key_bytes(key), True)
    if not ca and os.name != "nt":
        (directory / (name + ".key")).chmod(0o600)
    write(
        directory / (name + ".crt"),
        cert.public_bytes(serialization.Encoding.PEM).decode(),
    )
    return cert, key


def mfa_browser_flow():
    # REQUIRED OTP also protects accounts created through the administration API.
    # A default registration action alone does not cover that provisioning path.
    return {
        "browserFlow": "elena-browser",
        "authenticationFlows": [
            {
                "alias": "elena-browser",
                "providerId": "basic-flow",
                "topLevel": True,
                "builtIn": False,
                "authenticationExecutions": [
                    {
                        "authenticator": "auth-cookie",
                        "requirement": "ALTERNATIVE",
                        "priority": 10,
                    },
                    {
                        "authenticatorFlow": True,
                        "flowAlias": "elena-browser-forms",
                        "requirement": "ALTERNATIVE",
                        "priority": 20,
                    },
                ],
            },
            {
                "alias": "elena-browser-forms",
                "providerId": "basic-flow",
                "topLevel": False,
                "builtIn": False,
                "authenticationExecutions": [
                    {
                        "authenticator": "auth-username-password-form",
                        "requirement": "REQUIRED",
                        "priority": 10,
                    },
                    {
                        "authenticator": "auth-otp-form",
                        "requirement": "REQUIRED",
                        "priority": 20,
                    },
                ],
            },
        ],
    }


def initialize(args):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", args.domain):
        raise SystemExit("Gültigen DNS-Namen angeben")
    ipaddress.ip_address(args.public_ip)
    ipaddress.ip_address(args.vpn_address)
    output = Path(args.directory).resolve() if args.directory else ROOT
    if (output / ".env").exists():
        raise SystemExit(".env existiert bereits; keine Geheimnisse überschrieben")
    runtime = output / "runtime"
    env = {
        "DOMAIN": args.domain,
        "PUBLIC_IP": args.public_ip,
        "VPN_ADDRESS": args.vpn_address,
    }
    for name in (
        "POSTGRES_PASSWORD",
        "DB_PASSWORD",
        "KEYCLOAK_DB_PASSWORD",
        "KEYCLOAK_ADMIN_PASSWORD",
        "INTERNAL_TOKEN",
        "TELEMETRY_PEPPER",
        "ARI_PASSWORD",
        "MEDIA_TOKEN",
        "TURN_SECRET",
    ):
        env[name] = secrets.token_urlsafe(36)
    write(
        output / ".env",
        "\n".join(f"{key}={value}" for key, value in env.items()) + "\n",
        True,
    )
    if os.name != "nt":
        (output / ".env").chmod(0o600)
    ca, key = certificate(runtime, "ca", "ELENA Pilot Device CA")
    write(
        runtime / "certs/ca.crt", ca.public_bytes(serialization.Encoding.PEM).decode()
    )
    certificate(runtime, "mqtt", args.domain, ca, key, server=True, domain=args.domain)
    certificate(runtime, "worker", "elena-ingest-worker", ca, key)
    realm = {
        "realm": "elena",
        "enabled": True,
        "registrationAllowed": False,
        "resetPasswordAllowed": False,
        "sslRequired": "external",
        "accessTokenLifespan": 300,
        "ssoSessionIdleTimeout": 1800,
        "revokeRefreshToken": True,
        "refreshTokenMaxReuse": 0,
        "bruteForceProtected": True,
        "passwordPolicy": "length(14) and notUsername()",
        "eventsEnabled": True,
        "requiredActions": [
            {
                "alias": "CONFIGURE_TOTP",
                "name": "Configure OTP",
                "providerId": "CONFIGURE_TOTP",
                "enabled": True,
                "defaultAction": True,
                "priority": 10,
            }
        ],
        "clients": [
            {
                "clientId": "elena-web",
                "publicClient": True,
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": False,
                "implicitFlowEnabled": False,
                "redirectUris": [f"https://{args.domain}/oidc/callback"],
                "webOrigins": [f"https://{args.domain}"],
                "attributes": {
                    "pkce.code.challenge.method": "S256",
                    "post.logout.redirect.uris": f"https://{args.domain}",
                },
                "protocolMappers": [
                    {
                        "name": "elena-api-audience",
                        "protocol": "openid-connect",
                        "protocolMapper": "oidc-audience-mapper",
                        "config": {
                            "included.custom.audience": "elena-api",
                            "access.token.claim": "true",
                            "id.token.claim": "false",
                        },
                    }
                ],
            }
        ],
    }
    realm.update(mfa_browser_flow())
    write(runtime / "keycloak/elena-realm.json", json.dumps(realm, indent=2))
    conf = runtime / "asterisk"
    write(
        conf / "asterisk.conf",
        "[directories]\nastetcdir => /etc/asterisk\nastmoddir => /usr/lib/asterisk/modules\nastvarlibdir => /var/lib/asterisk\nastdbdir => /var/lib/asterisk\nastkeydir => /var/lib/asterisk/keys\nastdatadir => /var/lib/asterisk\nastagidir => /var/lib/asterisk/agi-bin\nastspooldir => /var/spool/asterisk\nastrundir => /var/run/asterisk\nastlogdir => /var/log/asterisk\n[options]\nverbose=0\ndebug=0\nmaxcalls=10\n",
    )
    write(
        conf / "http.conf",
        "[general]\nenabled=yes\nbindaddr=0.0.0.0\nbindport=8088\nsessionlimit=30\n",
    )
    write(
        conf / "ari.conf",
        f"[general]\nenabled=yes\npretty=no\nallowed_origins=https://{args.domain}\n[elena]\ntype=user\nread_only=no\npassword={env['ARI_PASSWORD']}\n",
        True,
    )
    write(
        conf / "websocket_client.conf",
        f"[elena-protocol]\ntype=websocket_client\nuri=ws://protocol:8001/media?token={env['MEDIA_TOKEN']}\nprotocols=media\nconnection_type=per_call_config\n",
        True,
    )
    write(conf / "chan_websocket.conf", "[global]\ncontrol_message_format=json\n")
    write(
        conf / "extensions.conf",
        "[general]\nstatic=yes\nwriteprotect=yes\n[from-elena]\nexten => leitstelle,1,Stasis(elena,incoming)\nsame => n,Hangup()\n[from-operators]\nexten => _.,1,Hangup(21)\n",
    )
    write(
        conf / "modules.conf",
        "[modules]\nautoload=yes\nnoload => res_pjsip_endpoint_identifier_anonymous.so\nnoload => cdr_csv.so\nnoload => cdr_custom.so\nnoload => cel_custom.so\n",
    )
    write(
        conf / "logger.conf", "[general]\n[logfiles]\nconsole => warning,error,notice\n"
    )
    write(
        conf / "rtp.conf",
        f"[general]\nrtpstart=10000\nrtpend=10039\nstrictrtp=yes\nicesupport=yes\n[ice_host_candidates]\n172.30.88.10 => {args.public_ip}\n",
    )
    write(
        conf / "pjsip.conf",
        f"[global]\ntype=global\nendpoint_identifier_order=ip,username\n[transport-vpn]\ntype=transport\nprotocol=udp\nbind=0.0.0.0:5060\n[transport-browser]\ntype=transport\nprotocol=wss\nbind=0.0.0.0\n[elena-device](!)\ntype=endpoint\ntransport=transport-vpn\ncontext=from-elena\ndisallow=all\nallow=alaw\ndirect_media=no\ndtmf_mode=none\nrtp_symmetric=yes\nforce_rport=yes\nmedia_address={args.vpn_address}\n[elena-operator](!)\ntype=endpoint\ntransport=transport-browser\ncontext=from-operators\ndisallow=all\nallow=alaw,ulaw\ndirect_media=no\nwebrtc=yes\ndtls_auto_generate_cert=yes\nrtp_symmetric=yes\nforce_rport=yes\nrewrite_contact=yes\nmedia_address={args.public_ip}\n#include devices/*.conf\n#include operators/*.conf\n",
    )
    write(
        conf / "devices/empty.conf",
        "; Device endpoint files are provisioned explicitly.\n",
    )
    write(
        conf / "operators/empty.conf", "; One authenticated endpoint per dispatcher.\n"
    )
    write(
        runtime / "turnserver.conf",
        f"listening-port=3478\nlistening-ip=0.0.0.0\nexternal-ip={args.public_ip}\nmin-port=49160\nmax-port=49179\nrealm={args.domain}\nfingerprint\nuse-auth-secret\nstatic-auth-secret={env['TURN_SECRET']}\nno-cli\nno-multicast-peers\nno-loopback-peers\nno-tls\nno-dtls\nno-tcp-relay\ntotal-quota=10\nuser-quota=2\nmax-bps=128000\nlog-file=stdout\nsimple-log\n",
        True,
    )
    for subnet in (
        "0.0.0.0-0.255.255.255",
        "10.0.0.0-10.255.255.255",
        "127.0.0.0-127.255.255.255",
        "169.254.0.0-169.254.255.255",
        "172.16.0.0-172.31.255.255",
        "192.168.0.0-192.168.255.255",
    ):
        with (runtime / "turnserver.conf").open("a") as handle:
            handle.write(f"denied-peer-ip={subnet}\n")
    from cloud_voice import install as install_cloud_voice
    install_cloud_voice(output)
    from sip_management import install as install_sip_management
    install_sip_management(output, args.public_ip)
    print(
        f"Private Konfiguration erzeugt: {output / '.env'} und runtime/. CA-Schlüssel offline aufbewahren."
    )


def provision(args):
    root = Path(args.directory).resolve() if args.directory else ROOT
    runtime = root / "runtime"
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", args.endpoint):
        raise SystemExit("Ungültiger Endpunktname")
    if args.action == "device":
        identity = str(UUID(args.id))
        address = str(ipaddress.ip_address(args.ip))
        ca = x509.load_pem_x509_certificate((runtime / "pki/ca.crt").read_bytes())
        key = serialization.load_pem_private_key(
            (runtime / "pki/ca.key").read_bytes(), password=None
        )
        if (runtime / f"certs/{identity}.key").exists():
            raise SystemExit(
                "Gerätezertifikat existiert bereits; keine unbemerkte Rotation"
            )
        certificate(runtime, identity, identity, ca, key)
        write(
            runtime / f"asterisk/devices/{args.endpoint}.conf",
            f"[{args.endpoint}](elena-device)\naors={args.endpoint}\n[{args.endpoint}]\ntype=aor\ncontact=sip:zentrale@{address}:{args.port}\n[{args.endpoint}-identify]\ntype=identify\nendpoint={args.endpoint}\nmatch={address}/32\n",
        )
    else:
        secret = secrets.token_urlsafe(36)
        path = runtime / f"operator-secrets/{args.endpoint}.secret"
        if path.exists():
            raise SystemExit("Arbeitsplatz existiert bereits")
        write(path, secret, True)
        write(
            runtime / f"asterisk/operators/{args.endpoint}.conf",
            f"[{args.endpoint}](elena-operator)\naors={args.endpoint}\nauth={args.endpoint}-auth\n[{args.endpoint}]\ntype=aor\nmax_contacts=1\nremove_existing=yes\n[{args.endpoint}-auth]\ntype=auth\nauth_type=userpass\nusername={args.endpoint}\npassword={secret}\n",
            True,
        )
    print(
        f"{args.action}: Endpunkt {args.endpoint} provisioniert. Asterisk-Konfiguration kontrolliert neu laden."
    )


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init")
    init.add_argument("--domain", required=True)
    init.add_argument("--public-ip", required=True)
    init.add_argument("--vpn-address", default="10.77.0.1")
    init.add_argument("--directory")
    device = sub.add_parser("device")
    device.add_argument("--id", required=True)
    device.add_argument("--endpoint", required=True)
    device.add_argument("--ip", required=True)
    device.add_argument("--port", type=int, default=5070)
    device.add_argument("--directory")
    operator = sub.add_parser("operator")
    operator.add_argument("--endpoint", required=True)
    operator.add_argument("--directory")
    args = parser.parse_args()
    initialize(args) if args.action == "init" else provision(args)


if __name__ == "__main__":
    main()
