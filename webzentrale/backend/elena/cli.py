import argparse
import json
import secrets
from datetime import timedelta
from uuid import uuid4
from sqlalchemy import select
from .db import factory, now
from .models import Asset, Customer, Device, Membership
from .schemas import TelemetryInput, P100Input
from .services import digest_token, ingest, receive_p100
from .analytics import process_dirty
from .settings import settings


def seed(db):
    if settings().environment not in {"development", "test"}:
        raise SystemExit("Demo-Daten sind nur in development/test erlaubt")
    if db.scalar(select(Customer).limit(1)):
        raise SystemExit("Datenbank enthält bereits Kunden; kein Demo-Import durchgeführt")
    db.add(Membership(subject="pilot-admin", role="operator_admin", display_name="Pilot Administration"))
    names = [
        ("Nordquartier Immobilien", "Bürohaus Alster", "Hamburg · Alsterufer 18"),
        ("Westwerk Logistik", "Logistikzentrum West", "Bremen · Hafenstraße 42"),
    ]
    for index, (customer_name, building, address) in enumerate(names):
        customer = Customer(name=customer_name, contact="Pilotkontakt · nur Beispieldaten")
        db.add(customer)
        db.flush()
        for offset in range(2):
            asset = Asset(
                customer_id=customer.id,
                name=f"{building} · Aufzug {offset + 1}",
                building=building,
                address=address,
                floors={"0": "EG", "1": "1. OG", "2": "2. OG", "3": "3. OG", "4": "4. OG"},
                contacts=[{"name": "Bereitschaft", "phone": "Vor Inbetriebnahme eintragen"}],
                rescue_instructions="SIMULATION: Befreiungsanweisung am realen Objekt hinterlegen.",
                commissioned_year=2002 if index else 2018,
                rated_load_kg=630,
            )
            db.add(asset)
            db.flush()
            device = Device(
                asset_id=asset.id,
                name=f"{'ELENA' if offset == 0 else 'Pico'} {index * 2 + offset + 1:02}",
                kind="elena" if offset == 0 else "pico",
                p100_id=f"100000{index}{offset}",
                sip_endpoint=f"elena-{index}{offset}",
                credential_hash=digest_token(secrets.token_urlsafe(36)),
                check_due_at=now() + timedelta(hours=12),
            )
            db.add(device)
            db.flush()
            boot = str(uuid4())
            start = now().replace(second=0, microsecond=0) - timedelta(hours=6)
            for minute in range(360):
                load = 15 + (minute * 13 + index * 11) % 76
                ingest(
                    db,
                    device,
                    TelemetryInput(
                        event_id=uuid4(),
                        boot_id=boot,
                        sequence=minute,
                        measured_at=start + timedelta(minutes=minute),
                        source="simulator",
                        quality="simulated",
                        metrics={
                            "floor": (minute // 3) % 5,
                            "target": ((minute // 3) + 1) % 5,
                            "state": "Cruising" if minute % 3 else "Open",
                            "speed_mm_s": 1000 if minute % 3 else 0,
                            "trips": minute // 3,
                            "door_pct": 0 if minute % 3 else 100,
                            "load_pct": load,
                            "fault": 7 if index and minute % 47 == 0 else 0,
                            "audio_ready": True,
                            "voltage_mv": 12400,
                            "firmware": "ELENA Pilot · Simulation",
                        },
                    ),
                )
                if minute % 60 == 0:
                    db.commit()
            db.commit()
    while process_dirty(db):
        pass
    first = db.scalar(select(Device).order_by(Device.name))
    from .protocol.p100 import encode

    receive_p100(db, P100Input(call_id="demo-call-001", endpoint=first.sip_endpoint, telegram=encode(1, first.p100_id)))
    print("Demo: 2 Kunden, 4 Anlagen/Geräte, 6 Stunden simulierte Daten und ein gekennzeichneter Testvorfall.")


def main():
    parser = argparse.ArgumentParser(description="ELENA pilot administration")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("seed-demo")
    user = sub.add_parser("provision-user")
    user.add_argument("--subject", required=True)
    user.add_argument(
        "--role",
        required=True,
        choices=[
            "operator_admin",
            "dispatcher",
            "sales",
            "customer_admin",
            "customer_reader",
            "service_manager",
            "technician",
        ],
    )
    user.add_argument("--customer")
    user.add_argument("--service-org")
    user.add_argument("--name", default="")
    user.add_argument("--sip-endpoint", default="")
    user.add_argument("--sip-secret-file")
    args = parser.parse_args()
    with factory()() as db:
        if args.action == "seed-demo":
            seed(db)
        elif args.action == "provision-user":
            if args.role.startswith("customer_") != bool(args.customer):
                raise SystemExit("Kundenrolle benötigt --customer; andere Rollen dürfen es nicht verwenden")
            if (args.role in {"service_manager", "technician"}) != bool(args.service_org):
                raise SystemExit("Servicerolle benötigt --service-org")
            if db.scalar(select(Membership).where(Membership.subject == args.subject, Membership.role == args.role)):
                raise SystemExit("Mitgliedschaft bereits vorhanden")
            from pathlib import Path

            secret = Path(args.sip_secret_file).read_text().strip() if args.sip_secret_file else ""
            db.add(
                Membership(
                    subject=args.subject,
                    role=args.role,
                    customer_id=args.customer,
                    service_org_id=args.service_org,
                    display_name=args.name,
                    sip_endpoint=args.sip_endpoint,
                    sip_secret=secret,
                )
            )
            db.commit()
            print(json.dumps({"subject": args.subject, "role": args.role, "provisioned": True}))


if __name__ == "__main__":
    main()
